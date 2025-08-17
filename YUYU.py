#!/usr/bin/env python3
# Simple Car Dodge Game (Pygame, single-file, no assets)
# Controls: ← → (or A/D) to move. Avoid the blocks. If you crash, a black screen shows "I miss you".
# Press R to restart after a crash. Press ESC or close the window to quit.
#
# Setup:
#   pip install pygame
# Run:
#   python car_game.py

import math
import random
import sys
import pygame

# ----------------------------
# Config
# ----------------------------
WIDTH, HEIGHT = 480, 640
FPS = 60

LANE_COUNT = 4
LANE_PADDING = 40
ROAD_WIDTH = WIDTH - 2 * LANE_PADDING
LANE_WIDTH = ROAD_WIDTH // LANE_COUNT

CAR_WIDTH, CAR_HEIGHT = 40, 70
OBSTACLE_MIN_WIDTH, OBSTACLE_MAX_WIDTH = 40, 80
OBSTACLE_HEIGHT = 30
OBSTACLE_SPAWN_TIME = 800  # ms

CAR_SPEED = 6
OBSTACLE_BASE_SPEED = 4

# Colors
ROAD_GRAY = (40, 40, 45)
LANE_YELLOW = (225, 200, 0)
WHITE = (240, 240, 240)
RED = (220, 40, 40)
GREEN = (40, 200, 120)
BLACK = (0, 0, 0)

# ----------------------------
# Helpers
# ----------------------------
def lane_x(lane_index: int) -> int:
    """Return the center x of a lane."""
    return LANE_PADDING + LANE_WIDTH * lane_index + LANE_WIDTH // 2

def draw_text(surf, text, size, color, center):
    font = pygame.font.SysFont("arial", size, bold=True)
    txt = font.render(text, True, color)
    rect = txt.get_rect(center=center)
    surf.blit(txt, rect)

# ----------------------------
# Game Objects
# ----------------------------
class Car:
    def __init__(self):
        self.w = CAR_WIDTH
        self.h = CAR_HEIGHT
        self.rect = pygame.Rect(0, 0, self.w, self.h)
        self.rect.centerx = lane_x(LANE_COUNT // 2)
        self.rect.bottom = HEIGHT - 20

    def move(self, dx):
        self.rect.x += dx
        # Keep on road
        left_bound = LANE_PADDING + 4
        right_bound = WIDTH - LANE_PADDING - 4 - self.w
        if self.rect.x < left_bound:
            self.rect.x = left_bound
        if self.rect.x > right_bound:
            self.rect.x = right_bound

    def draw(self, surf):
        pygame.draw.rect(surf, GREEN, self.rect, border_radius=8)
        # windshield
        ws = pygame.Rect(self.rect.x + 8, self.rect.y + 8, self.w - 16, 16)
        pygame.draw.rect(surf, WHITE, ws, border_radius=6)
        # taillights
        tl = pygame.Rect(self.rect.x + 6, self.rect.bottom - 8, 10, 5)
        tr = pygame.Rect(self.rect.right - 16, self.rect.bottom - 8, 10, 5)
        pygame.draw.rect(surf, RED, tl, border_radius=2)
        pygame.draw.rect(surf, RED, tr, border_radius=2)

class Obstacle:
    def __init__(self, speed):
        w = random.randint(OBSTACLE_MIN_WIDTH, OBSTACLE_MAX_WIDTH)
        self.rect = pygame.Rect(0, -OBSTACLE_HEIGHT, w, OBSTACLE_HEIGHT)
        lane = random.randrange(LANE_COUNT)
        cx = lane_x(lane)
        self.rect.centerx = cx + random.randint(-LANE_WIDTH//4, LANE_WIDTH//4)
        self.speed = speed

    def update(self):
        self.rect.y += self.speed

    def offscreen(self):
        return self.rect.top > HEIGHT + 10

    def draw(self, surf):
        pygame.draw.rect(surf, RED, self.rect, border_radius=6)

# ----------------------------
# Scenes
# ----------------------------
def draw_road(surf, scroll):
    surf.fill(ROAD_GRAY)
    # lane dividers
    dash_len = 20
    gap = 20
    for i in range(1, LANE_COUNT):
        x = LANE_PADDING + i * LANE_WIDTH
        y = -((scroll // 8) % (dash_len + gap))  # mild parallax scroll
        while y < HEIGHT:
            pygame.draw.line(surf, LANE_YELLOW, (x, y), (x, y + dash_len), 3)
            y += dash_len + gap
    # side borders
    pygame.draw.rect(surf, WHITE, (LANE_PADDING - 6, 0, 3, HEIGHT))
    pygame.draw.rect(surf, WHITE, (WIDTH - LANE_PADDING + 3, 0, 3, HEIGHT))

def play_loop(screen, clock):
    car = Car()
    obstacles = []
    score = 0
    obstacle_timer = 0
    running = True
    crashed = False
    scroll = 0

    while running:
        dt = clock.tick(FPS)
        obstacle_timer += dt
        scroll += dt

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "QUIT", score
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return "QUIT", score

        keys = pygame.key.get_pressed()
        dx = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx -= CAR_SPEED
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx += CAR_SPEED
        car.move(dx)

        # spawn obstacles
        if obstacle_timer >= OBSTACLE_SPAWN_TIME:
            obstacle_timer = 0
            speed = OBSTACLE_BASE_SPEED + score // 10
            obstacles.append(Obstacle(speed))

        # update obstacles
        for ob in obstacles:
            ob.update()

        # remove offscreen & update score
        obstacles = [o for o in obstacles if not o.offscreen()]
        score += dt // 100  # small trickle score

        # collision
        for ob in obstacles:
            if car.rect.colliderect(ob.rect):
                crashed = True
                break

        # draw
        draw_road(screen, scroll)
        for ob in obstacles:
            ob.draw(screen)
        car.draw(screen)

        # HUD
        draw_text(screen, f"Score: {int(score)}", 24, WHITE, (70, 24))

        if crashed:
            return "CRASH", int(score)

        pygame.display.flip()

def crash_screen(screen, clock, score):
    t = 0.0
    while True:
        dt = clock.tick(FPS) / 1000.0
        t += dt

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "QUIT"
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return "QUIT"
                if event.key == pygame.K_r or event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                    return "RESTART"

        # Black background with animated "I miss you"
        screen.fill(BLACK)

        # Pulse the text scale/alpha with sine
        pulse = (math.sin(t * 2.5) + 1) / 2  # 0..1
        size = int(64 + 12 * pulse)
        alpha = int(180 + 60 * pulse)

        # Render text surface with alpha
        font = pygame.font.SysFont("arial", size, bold=True)
        base = font.render("I miss you", True, WHITE)
        base.set_alpha(alpha)

        # Center blit
        rect = base.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 20))
        screen.blit(base, rect)

        # Subtext
        draw_text(screen, "Minumulto na'ko ng damdamin ko", 24, WHITE, (WIDTH // 2, HEIGHT // 2 + 36))
        draw_text(screen, "ng damdamin ko", 20, WHITE, (WIDTH // 2, HEIGHT // 2 + 70))
        draw_text(screen, f"Score: {"aray ko"}", 20, WHITE, (WIDTH // 2, HEIGHT // 2 + 100))

        pygame.display.flip()

def main():
    pygame.init()
    pygame.display.set_caption("HAHAHA mjmj")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()

    # Title flash
    title_time = 0
    title_show = True
    title_duration = 1200  # ms

    # brief title screen
    while title_time < title_duration:
        dt = clock.tick(FPS)
        title_time += dt
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit(0)
        screen.fill(ROAD_GRAY)
        draw_text(screen, "Car Dodge", 42, WHITE, (WIDTH//2, HEIGHT//2 - 40))
        draw_text(screen, "Avoid the blocks", 22, WHITE, (WIDTH//2, HEIGHT//2 + 10))
        draw_text(screen, "Press any key to start", 20, WHITE, (WIDTH//2, HEIGHT//2 + 50))
        pygame.display.flip()
        keys = pygame.key.get_pressed()
        if any(keys):
            break

    # Game loop with scenes
    while True:
        outcome, score = play_loop(screen, clock)
        if outcome == "QUIT":
            break
        next_action = crash_screen(screen, clock, score)
        if next_action == "QUIT":
            break  # exit
        # else restart by continuing the loop

    pygame.quit()
    sys.exit(0)

if __name__ == "__main__":
    main()
