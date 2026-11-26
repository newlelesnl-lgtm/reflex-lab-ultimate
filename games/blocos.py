"""Blocos em Queda: peça fantasma, reserva, próxima peça, repetição de teclas e efeitos."""
import random
import pygame
from core.shared import *

COLS, ROWS, CELL = 10, 20, 27
OX, OY = 315, 84
# Peças: células (x, y) dentro de uma caixa n×n. I = 4×4, O = 4×4 (não gira), demais = 3×3.
PIECES = [
    ('I', 4, [(0, 1), (1, 1), (2, 1), (3, 1)], (45, 212, 191)),
    ('O', 4, [(1, 0), (2, 0), (1, 1), (2, 1)], WARN),
    ('T', 3, [(1, 0), (0, 1), (1, 1), (2, 1)], (167, 139, 250)),
    ('S', 3, [(1, 0), (2, 0), (0, 1), (1, 1)], GOOD),
    ('Z', 3, [(0, 0), (1, 0), (1, 1), (2, 1)], BAD),
    ('J', 3, [(0, 0), (0, 1), (1, 1), (2, 1)], ACCENT),
    ('L', 3, [(2, 0), (0, 1), (1, 1), (2, 1)], (251, 146, 60)),
]
LINE_POINTS = [0, 100, 300, 500, 800]
DAS_DELAY, DAS_RATE, SOFT_RATE, LOCK_DELAY = 0.16, 0.045, 0.035, 0.5


def draw_cell(s, x, y, size, color, alpha_ghost=False):
    """Bloco com relevo (luz em cima, sombra embaixo)."""
    r = pygame.Rect(x, y, size - 1, size - 1)
    if alpha_ghost:
        pygame.draw.rect(s, color, r, 2, border_radius=5)
        return
    pygame.draw.rect(s, lerp_color(color, DARK, 0.35), r, border_radius=5)
    pygame.draw.rect(s, color, r.inflate(-4, -4), border_radius=4)
    pygame.draw.line(s, lerp_color(color, WHITE, 0.55), (x + 3, y + 3), (x + size - 6, y + 3), 2)


class BlocksScene(Scene):
    def __init__(self, scores):
        super().__init__()
        self.scores = scores
        self.reset()

    # --- estado ---------------------------------------------------------------
    def reset(self):
        self.board = [[None] * COLS for _ in range(ROWS)]
        self.bag = []
        self.next_kind = self.draw_from_bag()
        self.hold = None
        self.can_hold = True
        self.score = 0
        self.lines = 0
        self.elapsed = 0.0
        self.fall = 0.0
        self.lock_timer = 0.0
        self.lock_resets = 0
        self.das = 0.0
        self.last_move = 0
        self.soft = 0.0
        self.clearing = []           # linhas em animação de limpeza: [(y, tempo_restante)]
        self.finished = False
        self.paused = False
        self.saved = False
        self.rank = None
        self.new_record = False
        self.result_time = 0.0
        self.spawn()

    @property
    def level(self):
        return 1 + self.lines // 10

    def draw_from_bag(self):
        if not self.bag:                                  # "sacola de 7": sequência justa
            self.bag = list(range(len(PIECES)))
            random.shuffle(self.bag)
        return self.bag.pop()

    def shape(self, kind):
        return list(PIECES[kind][2])

    def spawn(self, kind=None):
        self.kind = self.next_kind if kind is None else kind
        if kind is None:
            self.next_kind = self.draw_from_bag()
        self.cells = self.shape(self.kind)
        self.pos = [3, 0]
        self.can_hold = True
        self.lock_timer, self.lock_resets = 0.0, 0
        if not self.valid(self.cells, self.pos):
            self.game_over()

    def valid(self, cells, pos):
        for x, y in cells:
            px, py = pos[0] + x, pos[1] + y
            if px < 0 or px >= COLS or py >= ROWS or (py >= 0 and self.board[py][px]):
                return False
        return True

    def grounded(self):
        return not self.valid(self.cells, [self.pos[0], self.pos[1] + 1])

    # --- movimento ------------------------------------------------------------
    def touched(self):
        """Mexer na peça apoiada reinicia o tempo de travamento (até 15 vezes)."""
        if self.grounded() and self.lock_resets < 15:
            self.lock_timer = 0.0
            self.lock_resets += 1

    def move(self, dx):
        if self.valid(self.cells, [self.pos[0] + dx, self.pos[1]]):
            self.pos[0] += dx
            self.touched()
            return True
        return False

    def rotate(self, turns=1):
        name, size, _, _ = PIECES[self.kind]
        if name == 'O':
            return
        cells = self.cells
        for _ in range(turns % 4):
            cells = [(size - 1 - y, x) for x, y in cells]          # giro de 90° dentro da caixa n×n
        for dx, dy in ((0, 0), (-1, 0), (1, 0), (-2, 0), (2, 0), (0, -1), (-1, -1), (1, -1)):
            if self.valid(cells, [self.pos[0] + dx, self.pos[1] + dy]):
                self.cells = cells
                self.pos = [self.pos[0] + dx, self.pos[1] + dy]
                self.touched()
                return

    def ghost_y(self):
        y = self.pos[1]
        while self.valid(self.cells, [self.pos[0], y + 1]):
            y += 1
        return y

    def soft_drop(self):
        if self.valid(self.cells, [self.pos[0], self.pos[1] + 1]):
            self.pos[1] += 1
            self.score += 1
            self.fall = 0.0
            return True
        return False

    def hard_drop(self):
        dist = self.ghost_y() - self.pos[1]
        self.pos[1] += dist
        self.score += 2 * dist
        for x, y in self.cells:                            # rastro do impacto
            self.fx.burst(OX + (self.pos[0] + x) * CELL + CELL // 2, OY + (self.pos[1] + y) * CELL + CELL,
                          PIECES[self.kind][3], count=2, speed=120, size=3, life=0.35)
        self.lock()

    def swap_hold(self):
        if not self.can_hold:
            return
        previous = self.hold
        self.hold = self.kind
        self.spawn(previous)               # None = pega a próxima da fila
        self.can_hold = False

    # --- travar e limpar linhas -----------------------------------------------
    def lock(self):
        color = PIECES[self.kind][3]
        for x, y in self.cells:
            py, px = self.pos[1] + y, self.pos[0] + x
            if py < 0:
                return self.game_over()
            self.board[py][px] = color
        full = [y for y in range(ROWS) if all(self.board[y])]
        if full:
            level_before = self.level
            for y in full:
                for x in range(COLS):
                    self.fx.burst(OX + x * CELL + CELL // 2, OY + y * CELL + CELL // 2,
                                  self.board[y][x], count=2, speed=180, size=4, life=0.6)
            self.board = [row for y, row in enumerate(self.board) if y not in full]
            self.board = [[None] * COLS for _ in full] + self.board
            self.lines += len(full)
            gained = LINE_POINTS[len(full)] * level_before
            self.score += gained
            cy = OY + (sum(full) / len(full)) * CELL
            label = {1: 'LINHA', 2: 'DUPLA!', 3: 'TRIPLA!', 4: 'TETRIS!'}[len(full)]
            self.fx.text(OX + COLS * CELL // 2, cy, f'{label} +{gained}', WARN if len(full) < 4 else ACCENT_2,
                         'h1' if len(full) < 4 else 'big', life=1.2, rise=40)
            self.fx.shake(3 + 3 * len(full))
            if len(full) == 4:
                self.fx.flash_screen(ACCENT_2, 0.3)
            if self.level > level_before:
                self.fx.text(OX - 130, 300, f'NÍVEL {self.level}', GOOD, 'h1', life=1.3, rise=30)
        self.spawn()

    def game_over(self):
        if self.finished:
            return
        self.finished = True
        self.result_time = 0.0
        self.fx.shake(10)
        self.fx.flash_screen(BAD, 0.3)
        self.save()

    def save(self):
        if self.saved or self.score <= 0:
            return
        self.saved = True
        self.new_record = self.score > self.scores.best_hits('blocks')
        self.rank = self.scores.add('blocks', self.score, self.lines, self.level, self.elapsed)

    # --- ciclo ---------------------------------------------------------------
    def on_enter(self):
        self.reset()

    def on_exit(self):
        self.save()

    def handle_event(self, e):
        if e.type != pygame.KEYDOWN:
            return None
        if e.key == pygame.K_ESCAPE:
            return 'menu'
        if e.key == pygame.K_r:
            self.save()
            self.reset()
            return None
        if self.finished:
            if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and self.result_time > 0.5:
                self.reset()
            return None
        if e.key == pygame.K_p:
            self.paused = not self.paused
            return None
        if self.paused:
            return None
        if e.key in (pygame.K_LEFT, pygame.K_a):
            self.move(-1)
        elif e.key in (pygame.K_RIGHT, pygame.K_d):
            self.move(1)
        elif e.key in (pygame.K_UP, pygame.K_x, pygame.K_w):
            self.rotate(1)
        elif e.key == pygame.K_z:
            self.rotate(3)
        elif e.key in (pygame.K_DOWN, pygame.K_s):
            self.soft_drop()
            self.soft = SOFT_RATE * 3
        elif e.key == pygame.K_SPACE:
            self.hard_drop()
        elif e.key in (pygame.K_c, pygame.K_LSHIFT):
            self.swap_hold()
        return None

    def update(self, dt):
        if self.paused:
            return
        if self.finished:
            self.result_time += dt
            return
        self.elapsed += dt
        keys = pygame.key.get_pressed()
        # Repetição automática (DAS): segurar esquerda/direita desliza a peça
        move = (1 if (keys[pygame.K_RIGHT] or keys[pygame.K_d]) else 0) - (1 if (keys[pygame.K_LEFT] or keys[pygame.K_a]) else 0)
        if move != self.last_move:
            self.last_move, self.das = move, DAS_DELAY
        elif move:
            self.das -= dt
            while self.das <= 0:
                self.move(move)
                self.das += DAS_RATE
        # Queda suave: segurar para baixo desce rápido
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            self.soft -= dt
            while self.soft <= 0 and self.soft_drop():
                self.soft += SOFT_RATE
            self.soft = max(self.soft, 0.0)
        # Gravidade e tempo de travamento
        if self.grounded():
            self.lock_timer += dt
            if self.lock_timer >= LOCK_DELAY:
                self.lock()
        else:
            self.lock_timer = 0.0
            self.fall += dt
            interval = max(0.06, 0.8 * (0.87 ** (self.level - 1)))
            while self.fall >= interval and not self.grounded():
                self.fall -= interval
                self.pos[1] += 1

    # --- desenho ---------------------------------------------------------------
    def draw_piece_box(self, s, kind, rect, label):
        pygame.draw.rect(s, PANEL, rect, border_radius=12)
        pygame.draw.rect(s, PANEL_LINE, rect, 2, border_radius=12)
        draw_text(s, label, FONTS['label'], MUTED, center=(rect.centerx, rect.y + 16))
        if kind is None:
            return
        cells, color = PIECES[kind][2], PIECES[kind][3]
        xs, ys = [c[0] for c in cells], [c[1] for c in cells]
        size = 20
        w, h = (max(xs) - min(xs) + 1) * size, (max(ys) - min(ys) + 1) * size
        x0, y0 = rect.centerx - w // 2, rect.centery + 8 - h // 2
        for x, y in cells:
            draw_cell(s, x0 + (x - min(xs)) * size, y0 + (y - min(ys)) * size, size, color)

    def draw(self, s):
        self.draw_background(s)
        board = pygame.Rect(OX - 6, OY - 6, COLS * CELL + 12, ROWS * CELL + 12)
        draw_glow(s, board.center, 330, PIECES[self.kind][3] if not self.finished else BAD)
        pygame.draw.rect(s, (16, 19, 38), board, border_radius=10)
        pygame.draw.rect(s, PANEL_LINE, board, 3, border_radius=10)
        for gx in range(COLS):
            for gy in range(ROWS):
                if (gx + gy) % 2 == 0:
                    pygame.draw.rect(s, (21, 25, 47), (OX + gx * CELL, OY + gy * CELL, CELL, CELL))
        for y in range(ROWS):
            for x in range(COLS):
                if self.board[y][x]:
                    draw_cell(s, OX + x * CELL, OY + y * CELL, CELL, self.board[y][x])
        if not self.finished:
            color = PIECES[self.kind][3]
            gy = self.ghost_y()
            for x, y in self.cells:                                        # peça fantasma
                draw_cell(s, OX + (self.pos[0] + x) * CELL, OY + (gy + y) * CELL, CELL, color, alpha_ghost=True)
            for x, y in self.cells:
                if self.pos[1] + y >= 0:
                    draw_cell(s, OX + (self.pos[0] + x) * CELL, OY + (self.pos[1] + y) * CELL, CELL, color)

        self.draw_piece_box(s, self.hold, pygame.Rect(95, 84, 170, 110), 'RESERVA (C)')
        self.draw_piece_box(s, self.next_kind, pygame.Rect(635, 84, 170, 110), 'PRÓXIMA')
        stats = [('PONTOS', self.score, GOOD), ('LINHAS', self.lines, ACCENT), ('NÍVEL', self.level, WARN),
                 ('TEMPO', fmt_time(self.elapsed), WHITE),
                 ('RECORDE', max(self.scores.best_hits('blocks'), self.score), ACCENT_2)]
        for i, (label, value, color) in enumerate(stats):
            y = 230 + i * 68
            draw_text(s, label, FONTS['label'], MUTED, midleft=(655, y))
            draw_text(s, str(value), FONTS['value'], color, midleft=(655, y + 26))
        for i, line in enumerate(['← → mover (segure)', '↑ / X girar   Z girar ao contrário', '↓ descer rápido',
                                  'ESPAÇO queda total', 'C reservar peça', 'P pausa  |  R reiniciar']):
            draw_text(s, line, FONTS['label'], MUTED, topleft=(30, 250 + i * 26))
        draw_text(s, 'ESC menu', FONTS['label'], MUTED, center=(450, HEIGHT - 14))
        if self.finished:
            draw_result_panel(s, 'FIM DE JOGO',
                              [(f'{self.score} pontos', 'h1', GOOD),
                               (f'{self.lines} linhas  |  Nível {self.level}  |  {fmt_time(self.elapsed)}', 'body', MUTED),
                               (f"Recorde: {self.scores.best_hits('blocks')}" + ('  (novo recorde!)' if self.new_record else ''), 'body', WARN)]
                              + ([(f'Posição no placar: #{self.rank}', 'body', ACCENT)] if self.rank else []),
                              'ENTER jogar de novo  |  ESC menu', color=BAD, height=320)
        elif self.paused:
            draw_result_panel(s, 'PAUSADO', [], 'P continuar  |  R reiniciar  |  ESC menu', color=WARN, height=220)
