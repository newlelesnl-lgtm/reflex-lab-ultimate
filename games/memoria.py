"""Memória de Sequências: observe as luzes e repita na mesma ordem."""
import random
import pygame
from core.shared import *
from core.arcade import ArcadeScene


class MemoryScene(ArcadeScene):
    mode = 'memory'
    title = 'Memória de Sequências'
    duration = 150
    COLORS = [ACCENT, BAD, GOOD, WARN]
    NAMES = ['1', '2', '3', '4']
    RECTS = [pygame.Rect(270 + (i % 2) * 190, 190 + (i // 2) * 170, 170, 150) for i in range(4)]

    def setup(self):
        self.lives = 3
        self.sequence = []
        self.flash = -1                  # botão aceso por clique do jogador
        self.flash_t = 0.0
        self.wrong_t = 0.0
        self.message = 'Observe e repita (clique ou teclas 1-4)'
        self.next_round()

    # --- rodadas ------------------------------------------------------------
    def step_time(self):
        """Duração de cada luz: acelera conforme a sequência cresce."""
        return max(0.28, 0.75 - 0.03 * len(self.sequence))

    def next_round(self):
        self.sequence.append(random.randrange(4))
        self.level = len(self.sequence)
        self.start_show()

    def start_show(self):
        self.phase = 'pause'
        self.timer = 0.7
        self.show_index = 0
        self.index = 0

    def press(self, i):
        self.flash, self.flash_t = i, 0.22
        center = self.RECTS[i].center
        if i == self.sequence[self.index]:
            self.index += 1
            self.fx.burst(center[0], center[1], self.COLORS[i], count=10, speed=180, size=3)
            if self.index == len(self.sequence):                 # rodada completa
                self.hits += 1
                self.celebrate(450, 150, GOOD, f'Rodada {len(self.sequence)}!')
                self.next_round()
        else:
            self.errors += 1
            self.lives -= 1
            self.wrong_t = 0.45
            self.blunder(center[0], center[1])
            if self.lives <= 0:
                self.finish()
            else:
                self.start_show()                                # repete a mesma sequência

    def input(self, e):
        if self.phase != 'input':
            return
        if e.type == pygame.KEYDOWN and pygame.K_1 <= e.key <= pygame.K_4:
            self.press(e.key - pygame.K_1)
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i, rect in enumerate(self.RECTS):
                if rect.collidepoint(e.pos):
                    self.press(i)
                    return

    def tick(self, dt):
        self.flash_t = max(0.0, self.flash_t - dt)
        self.wrong_t = max(0.0, self.wrong_t - dt)
        self.timer -= dt
        if self.phase == 'pause' and self.timer <= 0:
            self.phase, self.timer, self.show_index = 'show', self.step_time(), 0
        elif self.phase == 'show' and self.timer <= 0:
            self.show_index += 1
            if self.show_index >= len(self.sequence):
                self.phase = 'input'
            else:
                self.timer = self.step_time()

    def playfield(self, s):
        lit = -1
        if self.phase == 'show' and self.show_index < len(self.sequence) and self.timer > self.step_time() * 0.35:
            lit = self.sequence[self.show_index]
        for i, rect in enumerate(self.RECTS):
            color = self.COLORS[i]
            on = (i == lit) or (i == self.flash and self.flash_t > 0)
            if on:
                draw_glow(s, rect.center, 150, color)
            pygame.draw.rect(s, color if on else lerp_color(PANEL, color, 0.28), rect, border_radius=22)
            pygame.draw.rect(s, WHITE if on else color, rect, 4 if on else 2, border_radius=22)
            draw_text(s, self.NAMES[i], FONTS['title'], DARK if on else lerp_color(PANEL, color, 0.6), center=rect.center)
        if self.wrong_t > 0:
            draw_text(s, 'ERROU! Observe de novo', FONTS['h2'], BAD, center=(450, 545))
        else:
            status = {'pause': 'Prepare-se...', 'show': 'Observe a sequência', 'input': 'Sua vez!'}[self.phase]
            draw_text(s, f'{status}   |   Sequência: {len(self.sequence)}', FONTS['body'], WHITE, center=(450, 545))
