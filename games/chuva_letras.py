import pygame, random, math, string, datetime, json, sys
from core.shared import *
FLOOR_Y = HEIGHT - 50
class FallingLetter:
    """Uma letra maiúscula descendo pela tela."""

    def __init__(self, char, x, speed):
        self.char = char
        self.x = x
        self.y = HUD_HEIGHT + 10.0
        self.speed = speed


class RainScene(Scene):
    def __init__(self, scores):
        super().__init__()
        self.scores = scores
        self.best = scores.best_hits("rain")           # recorde salvo
        self.flash_surface = pygame.Surface((WIDTH, HEIGHT))
        self.flash_surface.fill(BAD)
        self.zone = pygame.Surface((WIDTH, HEIGHT - FLOOR_Y), pygame.SRCALPHA)
        self.zone.fill((*BAD, 36))
        self.reset()

    # --- estado -----------------------------------------------------------
    def reset(self):
        self.letters = []
        self.effects = []
        self.score = 0
        self.errors = 0
        self.lives = MAX_LIVES
        self.spawn_timer = 0.6
        self.flash = 0.0          # piscada vermelha ao perder vida
        self.game_over = False
        self.new_record = False
        self.elapsed = 0.0        # tempo de partida (segundos)
        self.rank = None          # posição no placar ao fim da partida

    @property
    def level(self):
        """Nível exibido: sobe a cada 10 pontos (a velocidade cresce junto)."""
        return 1 + self.score // 10

    def current_speed(self):
        """Velocidade base (px/s): sobe de leve com os pontos, com um teto."""
        return 90 + min(self.score * 2.0, 170)

    def spawn_interval(self):
        """Intervalo entre letras (s): diminui devagar, com um piso."""
        return max(0.55, 1.4 - self.score * 0.012)

    def _spawn_letter(self):
        # Evita repetir uma letra que já está na tela (deixa a digitação clara)
        on_screen = {l.char for l in self.letters}
        options = [c for c in string.ascii_uppercase if c not in on_screen]
        if not options:
            return
        x = random.randint(45, WIDTH - 45)
        speed = self.current_speed() * random.uniform(0.9, 1.1)
        self.letters.append(FallingLetter(random.choice(options), x, speed))

    # --- ciclo da cena ----------------------------------------------------
    def on_enter(self):
        self.reset()

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return None
        if event.key == pygame.K_ESCAPE:
            return "menu"

        if self.game_over:
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.reset()
            return None

        # Converte a tecla digitada em letra maiúscula (A-Z)
        char = event.unicode.upper() if event.unicode else ""
        if len(char) == 1 and char in string.ascii_uppercase:
            matches = [l for l in self.letters if l.char == char]
            if matches:
                # Se houver mais de uma igual, acerta a que está mais baixa
                target = max(matches, key=lambda l: l.y)
                self.letters.remove(target)
                self.score += 1
                self.effects.append({"x": target.x, "y": target.y, "t": 0.0})
                self.fx.burst(target.x, target.y, GOOD, count=16, speed=240, size=4)
                self.fx.text(target.x, target.y - 28, "+1", GOOD)
            else:
                self.errors += 1
                self.fx.shake(3)
        return None

    def update(self, dt):
        # Efeitos visuais continuam mesmo no fim de jogo
        for fx in self.effects:
            fx["t"] += dt / 0.4
        self.effects = [fx for fx in self.effects if fx["t"] < 1.0]
        self.flash = max(0.0, self.flash - dt)

        if self.game_over:
            return

        self.elapsed += dt

        # Cria novas letras
        self.spawn_timer -= dt
        if self.spawn_timer <= 0:
            self._spawn_letter()
            self.spawn_timer = self.spawn_interval()

        # Move as letras e detecta as que chegaram ao chão
        for letter in self.letters:
            letter.y += letter.speed * dt
        fallen = [l for l in self.letters if l.y >= FLOOR_Y]
        for letter in fallen:
            self.letters.remove(letter)
            self.lives -= 1
            self.flash = 0.35
            self.fx.burst(letter.x, FLOOR_Y, BAD, count=18, speed=260, size=4)
            self.fx.shake(8)

        if self.lives <= 0:
            self.lives = 0
            self.game_over = True
            self.new_record = self.score > self.best
            self.best = max(self.best, self.score)
            if self.score > 0:
                self.rank = self.scores.add("rain", self.score, self.errors,
                                            self.level, self.elapsed)

    # --- desenho ----------------------------------------------------------
    def _draw_hud(self, surface):
        draw_hud_panel(surface)
        draw_hud_stat(surface, 0, 5, "Pontos", self.score, GOOD)
        draw_hud_stat(surface, 1, 5, "Erros", self.errors, BAD)
        draw_hud_stat(surface, 2, 5, "Nível", self.level, WARN)
        draw_hud_stat(surface, 3, 5, "Tempo", fmt_time(self.elapsed), WHITE)

        # Vidas (corações)
        cx = int(WIDTH * 4.5 / 5)
        draw_text(surface, "VIDAS", FONTS["label"], MUTED, center=(cx, 17))
        spacing = 30
        start = cx - (MAX_LIVES - 1) * spacing / 2
        for i in range(MAX_LIVES):
            color = BAD if i < self.lives else (62, 68, 98)
            draw_heart(surface, start + i * spacing, 38, 22, color)

    def _draw_letter(self, surface, letter):
        danger = letter.y / FLOOR_Y
        color = danger_color(danger)
        center = (int(letter.x), int(letter.y))
        draw_glow(surface, center, 46, color)
        pygame.draw.circle(surface, PANEL, center, 30)
        pygame.draw.circle(surface, color, center, 30, 3)
        draw_text(surface, letter.char, FONTS["letter"], WHITE, center=center)

    def draw(self, surface):
        self.draw_background(surface)

        # Zona de perigo no fundo da tela
        surface.blit(self.zone, (0, FLOOR_Y))
        pygame.draw.line(surface, BAD, (0, FLOOR_Y), (WIDTH, FLOOR_Y), 2)

        for letter in self.letters:
            self._draw_letter(surface, letter)

        # Anel verde quando a letra é acertada
        for fx in self.effects:
            t = fx["t"]
            pygame.draw.circle(surface, lerp_color(GOOD, FADE, t),
                               (int(fx["x"]), int(fx["y"])), int(30 + 36 * t), 3)

        # Piscada vermelha ao perder uma vida
        if self.flash > 0:
            self.flash_surface.set_alpha(int(110 * self.flash / 0.35))
            surface.blit(self.flash_surface, (0, 0))

        self._draw_hud(surface)
        draw_text(surface, "Digite as letras  |  ESC — menu", FONTS["small"], MUTED,
                  center=(WIDTH // 2, HEIGHT - 20))

        if self.game_over:
            self._draw_game_over(surface)

    def _draw_game_over(self, surface):
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((8, 10, 22, 190))
        surface.blit(shade, (0, 0))

        panel = pygame.Rect(0, 0, 500, 350)
        panel.center = (WIDTH // 2, HEIGHT // 2)
        pygame.draw.rect(surface, PANEL, panel, border_radius=20)
        pygame.draw.rect(surface, ACCENT_2, panel, width=2, border_radius=20)

        cx, top = panel.centerx, panel.y
        draw_text(surface, "FIM DE JOGO", FONTS["big"], WHITE, center=(cx, top + 55))
        draw_text(surface, f"Pontos: {self.score}", FONTS["h1"], GOOD, center=(cx, top + 118))
        record = "  (novo recorde!)" if self.new_record else ""
        draw_text(surface, f"Melhor: {self.best}{record}", FONTS["body"], WARN,
                  center=(cx, top + 158))
        draw_text(surface,
                  f"Erros: {self.errors}   |   Nível: {self.level}   |   Tempo: {fmt_time(self.elapsed)}",
                  FONTS["body"], MUTED, center=(cx, top + 195))
        if self.rank:
            draw_text(surface, f"Posição no placar: #{self.rank}", FONTS["body"], ACCENT,
                      center=(cx, top + 228))
        draw_text(surface, "ENTER — jogar de novo    |    ESC — menu", FONTS["small"], WHITE,
                  center=(cx, top + 300))

