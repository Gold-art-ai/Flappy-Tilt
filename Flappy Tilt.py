import pygame
import random
import serial
import time
import numpy as np

# --- Arduino Serial Setup ---
ser = serial.Serial("COM6", 9600)  # adjust COM port
time.sleep(2)

# --- Pygame Setup ---
pygame.init()
pygame.mixer.init() 
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Flappy Tilt Game (MPU6050)")

# Colors
SKY = (135, 206, 250)
GREEN = (34, 139, 34)
YELLOW = (255, 255, 0)
WHITE = (255, 255, 255)
RED = (200, 0, 0)


def make_sound(frequency=440, duration_ms=200, volume=0.5):
    sample_rate = 44100
    n_samples = int(sample_rate * duration_ms / 1000)
    t = np.linspace(0, duration_ms / 1000, n_samples, False)
    waveform = np.sin(frequency * 2 * np.pi * t)
    waveform = (waveform * 32767 * volume).astype(np.int16)
    sound = pygame.sndarray.make_sound(waveform)
    return sound

score_sound = make_sound(frequency=600, duration_ms=150, volume=0.3)
hit_sound = make_sound(frequency=200, duration_ms=300, volume=0.5)
win_sound = make_sound(frequency=1000, duration_ms=500, volume=0.5)

# Bird Setup
bird_size = 35
bird_x = 150
bird_y = HEIGHT // 2
bird_speed = 6
gravity = 2

# Pipe Setup
pipe_width = 80
pipe_gap = 200
pipes = []
pipe_speed = 5
spawn_delay = 90
frame_count = 0

# Game State
score = 0
target_score = 10
font = pygame.font.Font(None, 48)
clock = pygame.time.Clock()
running = True
game_over = False
won = False

# --- Main Game Loop ---
while running:
    screen.fill(SKY)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    if not game_over and not won:
        # --- MPU6050 Sensor Control ---
        if ser.in_waiting > 0:
            line = ser.readline().decode(errors='ignore').strip()
            parts = line.split(",")
            if len(parts) == 3:
                try:
                    ax, ay, az = map(int, [p.strip() for p in parts])
                    # Tilt Y axis for up/down control
                    if ay > 2000:
                        bird_y -= bird_speed
                    elif ay < -2000:
                        bird_y += bird_speed
                except ValueError:
                    pass

        # --- Gravity ---
        bird_y += gravity

        # --- Boundary Checks ---
        if bird_y < 0:
            bird_y = 0
        if bird_y + bird_size > HEIGHT:
            bird_y = HEIGHT - bird_size

        # --- Pipe Spawning ---
        frame_count += 1
        if frame_count >= spawn_delay:
            frame_count = 0
            gap_y = random.randint(100, HEIGHT - 100 - pipe_gap)
            pipes.append([WIDTH, gap_y])

        # --- Move Pipes ---
        for pipe in pipes:
            pipe[0] -= pipe_speed

        # Remove offscreen pipes
        pipes = [p for p in pipes if p[0] + pipe_width > 0]

        # --- Collision & Scoring ---
        bird_rect = pygame.Rect(bird_x, bird_y, bird_size, bird_size)
        for pipe in pipes:
            top_rect = pygame.Rect(pipe[0], 0, pipe_width, pipe[1])
            bottom_rect = pygame.Rect(pipe[0], pipe[1] + pipe_gap, pipe_width, HEIGHT - (pipe[1] + pipe_gap))

            # Collision check
            if bird_rect.colliderect(top_rect) or bird_rect.colliderect(bottom_rect):
                hit_sound.play()
                game_over = True

            # Score check
            if pipe[0] + pipe_width == bird_x:
                score += 1
                score_sound.play()

        # --- Win Condition ---
        if score >= target_score:
            win_sound.play()
            won = True

        # --- Drawing ---
        pygame.draw.ellipse(screen, YELLOW, bird_rect)  # Bird
        for pipe in pipes:
            pygame.draw.rect(screen, GREEN, (pipe[0], 0, pipe_width, pipe[1]))
            pygame.draw.rect(screen, GREEN, (pipe[0], pipe[1] + pipe_gap, pipe_width, HEIGHT - (pipe[1] + pipe_gap)))
        score_text = font.render(f"Score: {score}", True, WHITE)
        screen.blit(score_text, (20, 20))

    else:
        # --- End Screen ---
        if game_over:
            msg = font.render("GAME OVER! Press ESC to quit", True, RED)
        elif won:
            msg = font.render("YOU WIN! Press ESC to quit", True, GREEN)
        screen.blit(msg, (WIDTH // 2 - 200, HEIGHT // 2))
        keys = pygame.key.get_pressed()
        if keys[pygame.K_ESCAPE]:
            running = False

    pygame.display.flip()
    clock.tick(30)

pygame.quit()
