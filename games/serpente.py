"""Serpente: fases com obstáculos ou modo infinito, com frutas bônus e efeitos."""
import math
import random
import pygame
from core.shared import *

W, H, CELL = 26, 20, 23
OX, OY = 151, 113
DIRS = {pygame.K_UP: (0, -1), pygame.K_w: (0, -1), pygame.K_DOWN: (0, 1), pygame.K_s: (0, 1),
        pygame.K_LEFT: (-1, 0), pygame.K_a: (-1, 0), pygame.K_RIGHT: (1, 0), pygame.K_d: (1, 0)}


def cell_center(c):
    return OX + c[0] * CELL + CELL // 2, OY + c[1] * CELL + CELL // 2


class SnakeScene(Scene):
    def __init__(self, scores):
        super().__init__()
        self.scores = scores
        self.mode = None
        self.reset()

    # --- estado -------------------------------------------------------------
    def reset(self):
        self.snake = [(12, 10), (11, 10), (10, 10)]
        self.direction = (1, 0)
        self.queue = []                    # até 2 viradas guardadas: respostas rápidas aos toques
        self.score = 0
        self.eaten = 0
        self.timer = 0.0
        self.elapsed = 0.0
        self.finished = False
        self.paused = False
        self.saved = False
        self.rank = None
        self.new_record = False
        self.result_time = 0.0
        self.walls = set()
        self.bonus = None                  # fruta dourada: vale 3 pontos e some em 6 s
        self.last_level = 1
        self.update_walls()
        self.food = (17, 10)
        self.food_spawn()

    @property
    def level(self):
        return 1 + self.score // 6

    def interval(self):
        return max(0.07, 0.18 - self.score * 0.0025)

    def update_walls(self):
        """Fase: a cada nível surge uma nova fileira de obstáculos (nunca sobre a cobra)."""
        if self.mode != 'stages':
            return
        for i in range(1, min(5, self.level)):
            self.walls.update((x, 4 + i * 3) for x in range(5, 20)
                              if x not in (8, 15) and (x, 4 + i * 3) not in self.snake)

    def free_cell(self):
        while True:
            cell = (random.randrange(W), random.randrange(H))
            if cell not in self.snake and cell not in self.walls and cell != self.food \
                    and (self.bonus is None or cell != self.bonus['pos']):
                return cell

    def food_spawn(self):
        self.food = self.free_cell()

    # --- placar -------------------------------------------------------------
    def save(self):
        if self.saved or self.score <= 0:
            return
        self.saved = True
        self.new_record = self.score > self.scores.best_hits('snake')
        self.rank = self.scores.add('snake', self.score, int(self.finished), self.level, self.elapsed)

    def on_enter(self):
        self.mode = None
        self.reset()

    def on_exit(self):
        self.save()

    # --- eventos --------------------------------------------------------------
    def handle_event(self, e):
        if e.type != pygame.KEYDOWN:
            return None
        if e.key == pygame.K_ESCAPE:
            if self.mode:
                self.save()
                self.mode = None
                self.reset()
                return None
            return 'menu'
        if self.mode is None:
            if e.key in (pygame.K_1, pygame.K_KP1):
                self.mode = 'stages'
                self.reset()
            elif e.key in (pygame.K_2, pygame.K_KP2):
                self.mode = 'endless'
                self.reset()
            return None
        if e.key == pygame.K_r:
            self.save()
            self.reset()
        elif self.finished:
            if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and self.result_time > 0.5:
                self.reset()
        elif e.key in (pygame.K_p, pygame.K_SPACE):
            self.paused = not self.paused
        elif e.key in DIRS and not self.paused and len(self.queue) < 2:
            nxt = DIRS[e.key]
            last = self.queue[-1] if self.queue else self.direction
            if nxt != last and nxt != (-last[0], -last[1]):
                self.queue.append(nxt)
        return None

    # --- lógica ---------------------------------------------------------------
    def die(self):
        self.finished = True
        self.result_time = 0.0
        head = cell_center(self.snake[0])
        self.fx.burst(head[0], head[1], BAD, count=30, speed=300, size=5, life=0.9)
        self.fx.shake(10)
        self.fx.flash_screen(BAD, 0.3)
        self.save()

    def step(self):
        if self.queue:
            self.direction = self.queue.pop(0)
        head = (self.snake[0][0] + self.direction[0], self.snake[0][1] + self.direction[1])
        if self.mode == 'stages':
            hit_edge = not (0 <= head[0] < W and 0 <= head[1] < H)
        else:
            head = (head[0] % W, head[1] % H)                 # infinito: atravessa as bordas
            hit_edge = False
        if hit_edge or head in self.walls or head in self.snake[:-1]:
            return self.die()
        self.snake.insert(0, head)
        if head == self.food:
            self.score += 1
            self.eaten += 1
            x, y = cell_center(head)
            self.fx.burst(x, y, GOOD, count=16, speed=210, size=4)
            self.fx.text(x, y - 10, '+1', GOOD)
            self.update_walls()
            self.food_spawn()
            if self.eaten % 5 == 0:
                self.bonus = {'pos': self.free_cell(), 't': 6.0}
            if self.level > self.last_level:
                self.last_level = self.level
                self.fx.flash_screen(WARN, 0.2)
                self.fx.text(WIDTH // 2, HEIGHT // 2, f'NÍVEL {self.level}', WARN, 'big', life=1.3, rise=30)
        elif self.bonus and head == self.bonus['pos']:
            self.score += 3
            x, y = cell_center(head)
            self.fx.burst(x, y, WARN, count=30, speed=300, size=5, life=0.8)
            self.fx.text(x, y - 10, '+3 BÔNUS', WARN)
            self.bonus = None
            self.snake.pop()
            self.snake.append(self.snake[-1])                 # cresce 1 mesmo comendo a bônus
        else:
            self.snake.pop()

    def update(self, dt):
        if self.mode is None or self.paused:
            return
        if self.finished:
            self.result_time += dt
            return
        self.elapsed += dt
        if self.bonus:
            self.bonus['t'] -= dt
            if self.bonus['t'] <= 0:
                self.bonus = None
        self.timer += dt
        while self.timer >= self.interval() and not self.finished:
            self.timer -= self.interval()
            self.step()

    # --- desenho --------------------------------------------------------------
    def draw_select(self, s):
        draw_text(s, 'SERPENTE', FONTS['title'], WHITE, center=(450, 140))
        cards = [('1', 'Fases', 'Obstáculos novos a cada nível.\nBater na borda ou na parede termina.', ACCENT, 'stages'),
                 ('2', 'Infinito', 'Sem paredes: atravesse as bordas.\nSó o próprio corpo é perigoso.', GOOD, 'endless')]
        for i, (key, title, text, color, _) in enumerate(cards):
            rect = pygame.Rect(95 + i * 380, 230, 330, 230)
            draw_glow(s, rect.center, 190, color)
            pygame.draw.rect(s, PANEL, rect, border_radius=18)
            pygame.draw.rect(s, color, rect, 2, border_radius=18)
            badge = pygame.Rect(rect.x + 24, rect.y + 24, 54, 54)
            pygame.draw.rect(s, color, badge, border_radius=12)
            draw_text(s, key, FONTS['key'], DARK, center=badge.center)
            draw_text(s, title, FONTS['h1'], WHITE, midleft=(badge.right + 16, badge.centery))
            for k, line in enumerate(text.split('\n')):
                draw_text(s, line, FONTS['small'], MUTED, topleft=(rect.x + 24, rect.y + 104 + k * 24))
            draw_text(s, f"Recorde: {self.scores.best_hits('snake')}", FONTS['small'], color, bottomleft=(rect.x + 24, rect.bottom - 18))
        draw_text(s, '1 ou 2 escolhem  |  ESC menu', FONTS['small'], MUTED, center=(450, 560))

    def draw(self, s):
        self.draw_background(s)
        if self.mode is None:
            return self.draw_select(s)
        board = pygame.Rect(OX - 6, OY - 6, W * CELL + 12, H * CELL + 12)
        pygame.draw.rect(s, (16, 19, 38), board, border_radius=10)
        pygame.draw.rect(s, PANEL_LINE, board, 3, border_radius=10)
        for gx in range(W):
            for gy in range(H):
                if (gx + gy) % 2 == 0:
                    pygame.draw.rect(s, (21, 25, 47), (OX + gx * CELL, OY + gy * CELL, CELL, CELL))
        for wx, wy in self.walls:
            r = pygame.Rect(OX + wx * CELL, OY + wy * CELL, CELL, CELL)
            pygame.draw.rect(s, (96, 104, 134), r, border_radius=4)
            pygame.draw.rect(s, (60, 66, 92), r.inflate(-8, -8), border_radius=3)

        t = pygame.time.get_ticks() / 1000.0
        fx_, fy_ = cell_center(self.food)
        pulse = 1 + 0.12 * math.sin(t * 6)
        draw_glow(s, (fx_, fy_), 26 * pulse, BAD)
        pygame.draw.circle(s, BAD, (fx_, fy_), int(8 * pulse))
        pygame.draw.circle(s, (255, 190, 190), (fx_ - 3, fy_ - 3), 3)
        if self.bonus:
            bx, by = cell_center(self.bonus['pos'])
            blink = self.bonus['t'] > 2 or int(t * 8) % 2 == 0
            if blink:
                draw_glow(s, (bx, by), 34, WARN)
                pygame.draw.circle(s, WARN, (bx, by), int(10 * pulse))
                pygame.draw.circle(s, WHITE, (bx, by), int(10 * pulse), 2)

        n = len(self.snake)
        for i, cell in enumerate(self.snake):
            color = lerp_color(GOOD, (28, 120, 84), i / max(1, n - 1))
            r = pygame.Rect(OX + cell[0] * CELL + 1, OY + cell[1] * CELL + 1, CELL - 2, CELL - 2)
            pygame.draw.rect(s, color, r, border_radius=7 if i else 9)
        hx, hy = cell_center(self.snake[0])
        dx, dy = self.direction
        for side in (-1, 1):
            ex = hx + dx * 5 - dy * 5 * side
            ey = hy + dy * 5 + dx * 5 * side
            pygame.draw.circle(s, WHITE, (int(ex), int(ey)), 3)
            pygame.draw.circle(s, DARK, (int(ex + dx), int(ey + dy)), 1)

        draw_text(s, f'Pontos {self.score}', FONTS['value'], GOOD, midleft=(OX, 52))
        draw_text(s, f'Nível {self.level}', FONTS['value'], WARN, center=(450, 52))
        draw_text(s, f"Recorde {max(self.scores.best_hits('snake'), self.score)}", FONTS['value'], ACCENT, midright=(OX + W * CELL, 52))
        draw_text(s, 'Setas/WASD  |  P pausa  |  R reiniciar  |  ESC modos' + ('  |  fruta dourada = +3' if self.bonus else ''),
                  FONTS['small'], MUTED, center=(450, HEIGHT - 26))
        if self.finished:
            lines = result_lines(self.score, 0, self.level, self.elapsed,
                                 self.scores.best_hits('snake'), self.new_record, self.rank)
            lines[0] = (f'{self.score} pontos', 'h1', GOOD)
            draw_result_panel(s, 'FIM DE JOGO', lines, 'ENTER jogar de novo  |  ESC modos', color=BAD, height=320)
        elif self.paused:
            draw_result_panel(s, 'PAUSADO', [], 'P continuar  |  R reiniciar  |  ESC modos', color=WARN, height=220)
