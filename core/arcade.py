"""Base reutilizável para minigames com cronômetro, vidas opcionais, pausa e ranking."""
import pygame
from core.shared import *


class ArcadeScene(Scene):
    """Subclasses definem `mode`, `title`, `duration` e implementam setup/input/tick/playfield.

    Atributos que o jogo pode alterar: hits, errors, level e, opcionalmente, lives
    (quando `lives` não é None, o placar superior mostra as vidas).
    Chame `self.finish()` para encerrar a partida antes do tempo acabar.
    """
    mode = 'arcade'
    title = 'Arcade'
    duration = 75

    def __init__(self, scores):
        super().__init__()
        self.scores = scores
        self.reset()

    def reset(self):
        self.hits = 0
        self.errors = 0
        self.elapsed = 0.0
        self.done = False
        self.done_time = 0.0
        self.paused = False
        self.saved = False
        self.rank = None
        self.new_record = False
        self.level = 1
        self._last_level = 1
        self.lives = None
        self.message = ''
        self.setup()

    def setup(self):
        pass

    def on_enter(self):
        self.reset()

    def on_exit(self):
        self.save()

    def save(self):
        """Grava a partida no placar (uma única vez, e só se houve acertos)."""
        if self.saved or not self.hits:
            return
        self.saved = True
        self.new_record = self.hits > self.scores.best_hits(self.mode)
        self.rank = self.scores.add(self.mode, self.hits, self.errors, self.level, self.elapsed)

    def finish(self):
        if not self.done:
            self.done = True
            self.done_time = 0.0
            self.save()

    def handle_event(self, e):
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                return 'menu'
            if e.key == pygame.K_r:
                self.save()
                self.reset()
                return None
            if self.done:
                if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and self.done_time > 0.5:
                    self.reset()
                return None
            if e.key == pygame.K_p:
                self.paused = not self.paused
                return None
        if not self.done and not self.paused:
            self.input(e)
        return None

    def input(self, e):
        pass

    # --- efeitos de feedback (todo jogo arcade usa estes dois) --------------------
    def celebrate(self, x, y, color=GOOD, text='+1'):
        """Acerto: explosão de partículas e texto subindo."""
        self.fx.burst(x, y, color, count=16, speed=240, size=4)
        if text:
            self.fx.text(x, y - 12, text, color)

    def blunder(self, x=None, y=None, shake=6):
        """Erro: tremida de tela, clarão vermelho e (se houver posição) faíscas."""
        self.fx.shake(shake)
        self.fx.flash_screen(BAD, 0.18)
        if x is not None:
            self.fx.burst(x, y, BAD, count=12, speed=200, size=3)

    def update(self, dt):
        if self.done:
            self.done_time += dt
            return
        if self.paused:
            return
        self.elapsed += dt
        self.tick(dt)
        if self.level > self._last_level:                      # subiu de nível: clarão e aviso
            self._last_level = self.level
            self.fx.flash_screen(WARN, 0.22)
            self.fx.burst(WIDTH // 2, HEIGHT // 2, WARN, count=26, speed=320, size=5, life=0.9)
            self.fx.text(WIDTH // 2, HEIGHT // 2 - 20, f'NÍVEL {self.level}', WARN, 'big', life=1.3, rise=30)
        if not self.done and self.elapsed >= self.duration:
            self.finish()

    def tick(self, dt):
        pass

    def playfield(self, s):
        pass

    def draw(self, s):
        super().draw(s)
        self.playfield(s)
        draw_hud_panel(s)
        stats = [('Acertos', self.hits, GOOD), ('Erros', self.errors, BAD), ('Nível', self.level, WARN)]
        if self.lives is not None:
            stats.append(('Vidas', self.lives, BAD))
        stats.append(('Restante', f'{max(0, self.duration - self.elapsed):.0f}s', ACCENT))
        for i, (label, value, color) in enumerate(stats):
            draw_hud_stat(s, i, len(stats), label, value, color)
        draw_text(s, self.title, FONTS['h1'], WHITE, center=(WIDTH // 2, 96))
        draw_text(s, 'P pausa  |  R reiniciar  |  ESC menu  |  ' + self.message,
                  FONTS['small'], MUTED, center=(WIDTH // 2, HEIGHT - 20))
        if self.done:
            best = self.scores.best_hits(self.mode)
            draw_result_panel(s, 'FIM DE JOGO',
                              result_lines(self.hits, self.errors, self.level, self.elapsed,
                                           best, self.new_record, self.rank),
                              'ENTER jogar de novo  |  ESC menu', color=ACCENT_2, height=340)
        elif self.paused:
            draw_result_panel(s, 'PAUSADO', [], 'P continuar  |  R reiniciar  |  ESC menu',
                              color=WARN, height=220)
