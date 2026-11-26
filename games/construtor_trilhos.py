"""Construtor de Trilhos: ligue a entrada à saída desviando das pedras, com peças limitadas."""
import random
from collections import deque
import pygame
from core.shared import *
from core.arcade import ArcadeScene

# Tipos de peça: 0 vazio, 1 horizontal, 2 vertical e 4 curvas
OPENINGS = {0: set(), 1: {'L', 'R'}, 2: {'U', 'D'}, 3: {'U', 'R'}, 4: {'D', 'R'}, 5: {'D', 'L'}, 6: {'U', 'L'}}
OFFSETS = {'L': (0, -1), 'R': (0, 1), 'U': (-1, 0), 'D': (1, 0)}
OPPOSITE = {'L': 'R', 'R': 'L', 'U': 'D', 'D': 'U'}
SEGMENTS = {0: [], 1: [(-1, 0), (1, 0)], 2: [(0, -1), (0, 1)], 3: [(0, -1), (1, 0)],
            4: [(0, 1), (1, 0)], 5: [(0, 1), (-1, 0)], 6: [(0, -1), (-1, 0)]}


class BuilderScene(ArcadeScene):
    mode = 'builder'
    title = 'Construtor de Trilhos'
    duration = 120
    CELL = 44
    OX, OY = 252, 151
    SIZE = 9
    SKIP_RECT = pygame.Rect(630, 564, 190, 48)

    def setup(self):
        self.puzzles_done = 0
        self.message = 'Clique: girar a peça  |  botão direito: girar ao contrário'
        self.new_puzzle()

    # --- geração do puzzle ------------------------------------------------------
    def shortest_path(self, start, goal, rocks):
        """Caminho mais curto entre duas células livres (colunas 1 a SIZE-2)."""
        size = self.SIZE
        queue, came = deque([start]), {start: None}
        while queue:
            cell = queue.popleft()
            if cell == goal:
                path = []
                while cell is not None:
                    path.append(cell)
                    cell = came[cell]
                return path[::-1]
            for dr, dc in OFFSETS.values():
                nxt = (cell[0] + dr, cell[1] + dc)
                if (0 <= nxt[0] < size and 1 <= nxt[1] <= size - 2
                        and nxt not in rocks and nxt not in came):
                    came[nxt] = cell
                    queue.append(nxt)
        return None

    def new_puzzle(self):
        size = self.SIZE
        for attempt in range(120):
            self.entry = random.randrange(1, size - 1)
            self.exit = random.randrange(1, size - 1)
            first, last = (self.entry, 1), (self.exit, size - 2)
            free = [(r, c) for r in range(size) for c in range(1, size - 1) if (r, c) not in (first, last)]
            count = max(0, min(5 + 3 * self.puzzles_done, 28) - attempt // 20 * 4)
            self.rocks = set(random.sample(free, count))
            path = self.shortest_path(first, last, self.rocks)
            if path:
                break
        else:                                         # garantia: sem pedras, sempre resolvível
            self.rocks = set()
            path = self.shortest_path(first, last, self.rocks)
        slack = max(1, 4 - self.puzzles_done // 3)
        self.budget = len(path) + slack
        self.grid = [[0] * size for _ in range(size)]
        self.grid[self.entry][0] = 1
        self.grid[self.exit][size - 1] = 1
        self.reached = self.flow()

    # --- lógica -----------------------------------------------------------------
    def flow(self):
        """Células alcançadas a partir da entrada, seguindo as aberturas das peças."""
        size = self.SIZE
        seen, todo = set(), [(self.entry, 0)]
        while todo:
            r, c = todo.pop()
            if (r, c) in seen:
                continue
            seen.add((r, c))
            for direction in OPENINGS[self.grid[r][c]]:
                dr, dc = OFFSETS[direction]
                nr, nc = r + dr, c + dc
                if 0 <= nr < size and 0 <= nc < size and OPPOSITE[direction] in OPENINGS[self.grid[nr][nc]]:
                    todo.append((nr, nc))
        return seen

    def skip(self):
        self.errors += 1
        self.blunder(shake=3)
        self.new_puzzle()
        self.message = 'Puzzle trocado (+1 erro)'

    def rotate(self, row, col, step):
        if (row, col) in self.rocks:
            return
        current = self.grid[row][col]
        if current == 0 and self.budget <= 0:
            self.message = 'Sem peças! Gire uma peça até sumir para recuperá-la.'
            return
        new = (current + step) % 7
        self.grid[row][col] = new
        if current == 0:
            self.budget -= 1
        elif new == 0:
            self.budget += 1
        self.reached = self.flow()
        self.fx.burst(self.OX + col * self.CELL + self.CELL // 2, self.OY + row * self.CELL + self.CELL // 2,
                      WARN, count=4, speed=90, size=2, life=0.3)
        if (self.exit, self.SIZE - 1) in self.reached:       # rota completa!
            self.hits += 1
            self.puzzles_done += 1
            self.level = 1 + self.puzzles_done
            self.message = 'Rota concluída! +1'
            ex = self.OX + (self.SIZE - 1) * self.CELL + self.CELL // 2
            ey = self.OY + self.exit * self.CELL + self.CELL // 2
            self.celebrate(ex, ey, GOOD, '+1 rota!')
            self.fx.burst(ex, ey, ACCENT, count=24, speed=300, size=5)
            self.new_puzzle()

    def input(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button in (1, 3):
            col = (e.pos[0] - self.OX) // self.CELL
            row = (e.pos[1] - self.OY) // self.CELL
            if 0 <= row < self.SIZE and 1 <= col <= self.SIZE - 2:
                self.rotate(row, col, 1 if e.button == 1 else -1)
            elif e.button == 1 and self.SKIP_RECT.collidepoint(e.pos):
                self.skip()
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_SPACE:
            self.skip()

    # --- desenho ----------------------------------------------------------------
    def playfield(self, s):
        size = self.SIZE
        for r in range(size):
            for c in range(size):
                x, y = self.OX + c * self.CELL, self.OY + r * self.CELL
                rect = pygame.Rect(x, y, self.CELL - 3, self.CELL - 3)
                if (r, c) in self.rocks:
                    pygame.draw.rect(s, (78, 84, 104), rect, border_radius=8)
                    pygame.draw.line(s, (50, 55, 76), (x + 9, y + 9), (x + self.CELL - 12, y + self.CELL - 12), 4)
                    pygame.draw.line(s, (50, 55, 76), (x + 9, y + self.CELL - 12), (x + self.CELL - 12, y + 9), 4)
                    continue
                pygame.draw.rect(s, (38, 66, 62) if (r, c) in self.reached and self.grid[r][c] else PANEL,
                                 rect, border_radius=6)
                piece = self.grid[r][c]
                if piece:
                    cx, cy = x + self.CELL // 2, y + self.CELL // 2
                    color = GOOD if (r, c) in self.reached else WARN
                    for dx, dy in SEGMENTS[piece]:
                        pygame.draw.line(s, color, (cx, cy), (cx + dx * 24, cy + dy * 24), 7)
        draw_text(s, 'ENTRADA', FONTS['small'], GOOD, center=(self.OX + 26, self.OY + self.entry * self.CELL - 8))
        draw_text(s, 'SAÍDA', FONTS['small'], ACCENT,
                  center=(self.OX + (size - 1) * self.CELL + 25, self.OY + self.exit * self.CELL - 8))
        draw_text(s, f'Peças disponíveis: {self.budget}', FONTS['body'], WHITE, topleft=(255, 560))
        pygame.draw.rect(s, PANEL, self.SKIP_RECT, border_radius=12)
        pygame.draw.rect(s, WARN, self.SKIP_RECT, 2, border_radius=12)
        draw_text(s, 'Pular (ESPAÇO)', FONTS['body'], WARN, center=self.SKIP_RECT.center)
