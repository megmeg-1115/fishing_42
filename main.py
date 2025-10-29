# fishing_42/main.py
import pygame
import random
import math
import sys

WIDTH, HEIGHT = 480, 640
FPS = 60
GAME_TIME = 30

SEA_TOP = 160
BOAT_Y = 110
LINE_X = WIDTH // 2

LINE_MAX_LEN = HEIGHT - SEA_TOP - 20
LINE_SPEED_DOWN = 10
LINE_SPEED_UP = 14

FISH_NUM = 5

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Fishing 42")
clock = pygame.time.Clock()

def jp_font(size):
    path = pygame.font.match_font('meiryo,ms gothic,arial unicode ms,arial')
    return pygame.font.Font(path, size)

FONT = jp_font(18)
BIG  = jp_font(40)
MID  = jp_font(22)

def clamp(v, a, b):
    return max(a, min(b, v))

def ease_inout(t):
    return 0.5 - 0.5*math.cos(math.pi*t)

def point_segment_distance(px, py, x1, y1, x2, y2):
    vx, vy = x2 - x1, y2 - y1
    wx, wy = px - x1, py - y1
    seg_len2 = vx*vx + vy*vy
    if seg_len2 <= 1e-6:
        return math.hypot(px - x1, py - y1)
    t = (wx*vx + wy*vy) / seg_len2
    t = clamp(t, 0.0, 1.0)
    cx, cy = x1 + t*vx, y1 + t*vy
    return math.hypot(px - cx, py - cy)

def draw_sky(surf, t_anim):
    for i in range(SEA_TOP):
        t = i / max(1, SEA_TOP-1)
        t_e = ease_inout(t)
        r = int(170 + 40*t_e)
        g = int(200 + 35*t_e)
        b = int(240 + 15*t_e)
        pygame.draw.line(surf, (r,g,b), (0,i), (WIDTH,i))
    # 雲は描かない（舟に重なって見える原因を排除）

def draw_sea(surf, t_anim):
    sea_h = HEIGHT - SEA_TOP
    for j in range(sea_h):
        t = j / max(1, sea_h-1)
        r = int(60 + 20*t)
        g = int(150 + 25*t)
        b = int(210 - 25*t)
        pygame.draw.line(surf, (r,g,b), (0, SEA_TOP + j), (WIDTH, SEA_TOP + j))
    pygame.draw.line(surf, (255,255,255), (0, SEA_TOP), (WIDTH, SEA_TOP), 2)
    # さざ波は控えめ
    shimmer = pygame.Surface((WIDTH, sea_h), pygame.SRCALPHA)
    for y in range(0, sea_h, 10):
        phase = t_anim*0.7 + y*0.03
        amp   = 4
        x1 = int(amp*math.sin(phase) + 8)
        x2 = WIDTH - int(amp*math.cos(phase*0.9) + 8)
        pygame.draw.line(shimmer, (255,255,255,14), (x1, y), (x2, y), 1)
    surf.blit(shimmer, (0, SEA_TOP))

def draw_vignette(surf):
    v = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    pygame.draw.rect(v, (0,0,0,60), (0,0,WIDTH,HEIGHT), border_radius=20)
    surf.blit(v, (0,0), special_flags=pygame.BLEND_RGBA_SUB)

def draw_boat(surf):
    hull = pygame.Rect(LINE_X-70, BOAT_Y, 140, 26)
    # 木目風の落ち着いた一本塗り（強いハイライトは入れない）
    pygame.draw.rect(surf, (90,72,58), hull, border_radius=8)
    pygame.draw.polygon(surf, (76,60,48), [
        (hull.left, hull.bottom),
        (hull.right, hull.bottom),
        (hull.right-20, hull.bottom+12),
        (hull.left+20, hull.bottom+12)
    ])
    pygame.draw.line(surf, (160,160,165), (LINE_X, BOAT_Y), (LINE_X, BOAT_Y-40), 4)
    pygame.draw.polygon(surf, (220,100,100), [
        (LINE_X, BOAT_Y-40), (LINE_X+36, BOAT_Y-32), (LINE_X, BOAT_Y-24)
    ])

def draw_hud(surf, score, time_left):
    # 透明板の線と影はやめてすっきり表示（文字は単色、影なし）
    panel = pygame.Surface((WIDTH-24, 40), pygame.SRCALPHA)
    pygame.draw.rect(panel, (255,255,255,32), (0,0,panel.get_width(), panel.get_height()), border_radius=12)
    surf.blit(panel, (12,10))
    sc = FONT.render(f"SCORE: {score}", True, (20,30,40))
    tm = FONT.render(f"TIME: {max(0, time_left)}", True, (20,30,40))
    surf.blit(sc, (24,16))
    surf.blit(tm, (WIDTH - tm.get_width() - 24, 16))

class Bubble:
    def __init__(self):
        self.reset()
    def reset(self):
        self.x = random.randint(20, WIDTH-20)
        self.y = random.randint(SEA_TOP+30, HEIGHT-10)
        self.r = random.randint(2,4)
        self.vy = random.uniform(-0.6, -1.2)
        self.alpha = random.randint(35, 70)
    def update(self):
        self.y += self.vy
        if self.y < SEA_TOP + 12 or random.random() < 0.003:
            self.reset()
    def draw(self, surf):
        pygame.draw.circle(surf, (255,255,255,self.alpha), (int(self.x), int(self.y)), self.r)

class Fish:
    def __init__(self):
        self.reset(True)
    def reset(self, new_spawn=False):
        band = random.choice([0,1,2])
        if band == 0:   self.y = random.randint(SEA_TOP+24, SEA_TOP+120)
        elif band == 1: self.y = random.randint(SEA_TOP+130, SEA_TOP+260)
        else:           self.y = random.randint(SEA_TOP+270, HEIGHT-30)
        self.size = random.randint(18, 30)
        base_speed = random.uniform(1.6, 2.6)
        self.vx = random.choice([-1,1]) * base_speed
        self.vy = random.uniform(-0.6, 0.6)
        self.noise_acc = 0.08
        self.max_speed = 3.2
        if self.vx > 0:
            self.x = -40 if new_spawn else random.randint(-40, WIDTH//2)
        else:
            self.x = WIDTH+40 if new_spawn else random.randint(WIDTH//2, WIDTH+40)
        self.caught = False
        depth_bonus = (self.y - SEA_TOP) / (HEIGHT - SEA_TOP)
        self.point = max(1, int(self.size/10 + depth_bonus*3))
        # ハイライトは入れない。落ち着いた中間色。
        self.color = (max(80, 220 - self.size*3),
                      max(60, 120 + self.size*2),
                      max(80, 150 + self.size))
    def update(self):
        if self.caught: return
        self.vx += random.uniform(-self.noise_acc, self.noise_acc)
        self.vy += random.uniform(-self.noise_acc*0.7, self.noise_acc*0.7)
        sp = math.hypot(self.vx, self.vy)
        if sp > self.max_speed:
            s = self.max_speed / max(1e-6, sp)
            self.vx *= s; self.vy *= s
        self.x += self.vx; self.y += self.vy
        if self.x < -60: self.x = -60; self.vx = abs(self.vx)
        if self.x > WIDTH+60: self.x = WIDTH+60; self.vx = -abs(self.vx)
        if self.y < SEA_TOP+20: self.y = SEA_TOP+20; self.vy = abs(self.vy)
        if self.y > HEIGHT-30: self.y = HEIGHT-30; self.vy = -abs(self.vy)
        if random.random() < 0.0015:
            self.reset(True)
    def draw(self, surf):
        if self.caught: return
        body_len = self.size*2
        body_h   = int(self.size*0.9)
        rect = pygame.Rect(int(self.x - body_len//2), int(self.y - body_h//2), body_len, body_h)
        pygame.draw.ellipse(surf, self.color, rect)
        dir_right = self.vx >= 0
        if dir_right:
            tail = [(rect.left, self.y),
                    (rect.left - self.size, self.y - self.size//2),
                    (rect.left - self.size, self.y + self.size//2)]
        else:
            tail = [(rect.right, self.y),
                    (rect.right + self.size, self.y - self.size//2),
                    (rect.right + self.size, self.y + self.size//2)]
        pygame.draw.polygon(surf, self.color, tail)
        eye_r = max(3, self.size//6)
        eye_x = rect.right - int(body_len*0.25) if dir_right else rect.left + int(body_len*0.25)
        pygame.draw.circle(surf, (245,245,245), (eye_x, self.y-1), eye_r)
        pygame.draw.circle(surf, (40,40,40), (eye_x, self.y-1), eye_r//2)

STATE_PLAY = 0
STATE_TIMEUP = 1

def main():
    line_len = 0.0
    dropping = False
    reeling  = False
    hook_radius = 6

    aim_angle = 0.0
    AIM_SPEED = math.radians(3.0)
    AIM_LIMIT = math.radians(90.0)
    aim_show_len = 64
    cast_dir = (0.0, 1.0)
    caught_this_cast = False

    score = 0
    time_left = GAME_TIME
    timer_acc = 0.0

    fishes  = [Fish() for _ in range(FISH_NUM)]
    bubbles = [Bubble() for _ in range(6)]  # 泡をかなり減らす

    state = STATE_PLAY
    t_anim = 0.0

    while True:
        dt = clock.tick(FPS) / 1000.0
        t_anim += dt

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN:
                if state == STATE_PLAY:
                    if event.key == pygame.K_SPACE:
                        if not dropping and not reeling:
                            cast_dir = (math.sin(aim_angle), math.cos(aim_angle))
                            dropping = True
                            reeling = False
                            caught_this_cast = False
                            line_len = 0.0
                    if event.key == pygame.K_ESCAPE:
                        pygame.quit(); sys.exit()
                else:
                    if event.key == pygame.K_r:
                        return
                    if event.key == pygame.K_ESCAPE:
                        pygame.quit(); sys.exit()

        if state == STATE_PLAY:
            keys = pygame.key.get_pressed()
            if not dropping and not reeling:
                if keys[pygame.K_LEFT]:  aim_angle -= AIM_SPEED
                if keys[pygame.K_RIGHT]: aim_angle += AIM_SPEED
                aim_angle = clamp(aim_angle, -AIM_LIMIT, AIM_LIMIT)

            timer_acc += dt
            while timer_acc >= 1.0:
                time_left -= 1
                timer_acc -= 1.0
            if time_left <= 0:
                state = STATE_TIMEUP
                dropping = reeling = False

            if dropping:
                line_len += LINE_SPEED_DOWN
                if line_len >= LINE_MAX_LEN:
                    line_len = LINE_MAX_LEN
                    dropping = False
                    reeling = True
            elif reeling:
                line_len -= LINE_SPEED_UP
                if line_len <= 0:
                    line_len = 0
                    reeling = False

            for f in fishes: f.update()
            for b in bubbles: b.update()

            if (dropping or reeling) and (not caught_this_cast):
                top_x = LINE_X
                top_y = BOAT_Y + 26
                end_x = top_x + cast_dir[0]*line_len
                end_y = top_y + cast_dir[1]*line_len
                for f in fishes:
                    if f.caught: continue
                    body_r = max(f.size*0.9, hook_radius+2)
                    dist = point_segment_distance(f.x, f.y, top_x, top_y, end_x, end_y)
                    if dist <= body_r:
                        f.caught = True
                        score += f.point
                        f.reset(True)
                        caught_this_cast = True
                        dropping = False
                        reeling  = True
                        break

        screen.fill((0,0,0))
        draw_sky(screen, t_anim)
        draw_sea(screen, t_anim)
        for b in bubbles: b.draw(screen)
        draw_boat(screen)

        for f in fishes: f.draw(screen)

        top_x = LINE_X
        top_y = BOAT_Y + 26
        if state == STATE_PLAY and not dropping and not reeling:
            ax = top_x + math.sin(aim_angle) * aim_show_len
            ay = top_y + math.cos(aim_angle) * aim_show_len
            pygame.draw.line(screen, (70,70,70), (top_x, top_y), (ax, ay), 2)

        if line_len > 0:
            dirx, diry = (cast_dir if (dropping or reeling)
                          else (math.sin(aim_angle), math.cos(aim_angle)))
            end_x = top_x + dirx*line_len
            end_y = top_y + diry*line_len
            pygame.draw.line(screen, (90,90,100), (top_x, top_y), (end_x, end_y), 2)
            dy = end_y - top_y
            if abs(dy) > 1e-6:
                t_surface = (SEA_TOP - top_y) / dy
                if 0.0 <= t_surface <= 1.0 and end_y >= SEA_TOP:
                    sx = top_x + (end_x - top_x)*t_surface
                    sy = SEA_TOP
                    pygame.draw.line(screen, (240,240,255), (sx, sy), (end_x, end_y), 2)
                    pygame.draw.circle(screen, (235,235,255), (int(end_x), int(end_y)), hook_radius, 1)
            else:
                if min(top_y, end_y) >= SEA_TOP:
                    pygame.draw.line(screen, (240,240,255), (top_x, top_y), (end_x, end_y), 2)

        draw_hud(screen, score, time_left)
        draw_vignette(screen)

        if state == STATE_TIMEUP:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0,0,0,120))
            screen.blit(overlay, (0,0))
            t1 = BIG.render("TIME UP!", True, (255,255,255))
            t2 = MID.render(f"TOTAL FISH: {score}", True, (255,255,255))
            t3 = FONT.render("Press R to Restart / ESC to Quit", True, (235,235,235))
            screen.blit(t1, (WIDTH//2 - t1.get_width()//2, HEIGHT//2 - 84))
            screen.blit(t2, (WIDTH//2 - t2.get_width()//2, HEIGHT//2 - 28))
            screen.blit(t3, (WIDTH//2 - t3.get_width()//2, HEIGHT//2 + 18))

        pygame.display.flip()

if __name__ == "__main__":
    while True:
        main()
