import pygame, random, math, string, datetime, json, sys
from core.shared import *
LEVELS = [
    (55, 0, None), (45, 0, None),
    (36, 0, None), (28, 0, None),
    (30, 160, None), (26, 220, None), (23, 290, None), (20, 360, None),
    (20, 440, None), (20, 530, None),
    (48, 0, 2.00), (46, 0, 1.60), (44, 0, 1.30), (42, 0, 1.05),
    (40, 170, 0.90), (38, 210, 0.75), (36, 250, 0.62), (34, 300, 0.50),
]
# Níveis extras 19–50: rapidez, precisão e tempo de reação crescentes.
# Mantemos raio mínimo de 12 px e tempo mínimo de 0,28 s para evitar alvos impossíveis.
LEVELS.extend([
    (max(12, 34 - (n - 18) // 2),
     min(670, 310 + (n - 18) * 12),
     max(0.28, round(0.60 - (n - 18) * 0.010, 2)))
    for n in range(19, 51)
])

HITS_PER_LEVEL = 5       # acertos necessários para subir de nível


class Target:
    """Alvo circular, fixo ou em movimento."""

    def __init__(self, radius, speed, area, lifetime=None, avoid=None):
        self.radius = radius
        self.lifetime = lifetime      # segundos até sumir (None = não some)
        self.area = area              # Rect da área onde o alvo pode existir
        self.age = 0.0                # usado na animação de surgimento

        # Sorteia uma posição; se houver `avoid`, tenta ficar longe dele
        for _ in range(25):
            self.x = random.uniform(area.left + radius, area.right - radius)
            self.y = random.uniform(area.top + radius, area.bottom - radius)
            if avoid is None or math.hypot(self.x - avoid[0], self.y - avoid[1]) > 180:
                break

        # Direção aleatória (se speed == 0, o alvo fica parado)
        angle = random.uniform(0, math.tau)
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed

    def update(self, dt):
        self.age += dt
        if self.vx == 0 and self.vy == 0:
            return
        self.x += self.vx * dt
        self.y += self.vy * dt
        # Quica nas bordas da área de jogo
        a, r = self.area, self.radius
        if self.x - r < a.left:
            self.x, self.vx = a.left + r, abs(self.vx)
        elif self.x + r > a.right:
            self.x, self.vx = a.right - r, -abs(self.vx)
        if self.y - r < a.top:
            self.y, self.vy = a.top + r, abs(self.vy)
        elif self.y + r > a.bottom:
            self.y, self.vy = a.bottom - r, -abs(self.vy)

    @property
    def expired(self):
        """True quando o alvo ficou tempo demais na tela sem ser clicado."""
        return self.lifetime is not None and self.age >= self.lifetime

    def contains(self, pos):
        return math.hypot(pos[0] - self.x, pos[1] - self.y) <= self.radius

    def draw(self, surface):
        scale = min(1.0, self.age / 0.10)          # "pop" ao aparecer
        r = max(2, int(self.radius * scale))
        center = (int(self.x), int(self.y))
        draw_glow(surface, center, r * 2.4, ACCENT_2)
        pygame.draw.circle(surface, ACCENT_2, center, r)
        pygame.draw.circle(surface, WHITE, center, max(1, int(r * 0.72)))
        pygame.draw.circle(surface, ACCENT_2, center, max(1, int(r * 0.44)))
        pygame.draw.circle(surface, WHITE, center, max(1, int(r * 0.16)))

        # Alvos que desaparecem: anel que "esvazia" mostrando o tempo restante
        if self.lifetime is not None:
            remaining = max(0.0, 1.0 - self.age / self.lifetime)
            if remaining > 0:
                ring = pygame.Rect(0, 0, (r + 9) * 2, (r + 9) * 2)
                ring.center = center
                pygame.draw.arc(surface, danger_color(1.0 - remaining), ring,
                                math.pi / 2, math.pi / 2 + math.tau * remaining, 4)


class AimScene(Scene):
    def __init__(self, scores):
        super().__init__()
        self.scores = scores
        # Área onde os alvos aparecem (abaixo do placar, acima da dica inferior)
        self.area = pygame.Rect(0, HUD_HEIGHT, WIDTH, HEIGHT - HUD_HEIGHT - 34)
        self.reset()

    # --- estado -----------------------------------------------------------
    def reset(self):
        self.hits = 0
        self.misses = 0
        self.effects = []          # anéis de acerto / X de erro
        self.banner_time = 0.0     # tempo restante do aviso "NÍVEL N"
        self.streak = 0            # acertos seguidos (combo)
        self.elapsed = 0.0         # tempo total da partida (segundos)
        self.saved = False         # a partida já foi gravada no placar?
        self.target = self._spawn_target()

    def _save_session(self):
        """Grava a partida no placar (só se houve acertos e ainda não foi salva)."""
        if self.saved or self.hits == 0:
            return
        self.saved = True
        self.scores.add("aim", self.hits, self.misses, self.level_index + 1, self.elapsed)

    @property
    def level_index(self):
        return min(self.hits // HITS_PER_LEVEL, len(LEVELS) - 1)

    @property
    def is_max_level(self):
        return self.level_index == len(LEVELS) - 1

    def _spawn_target(self, avoid=None):
        radius, speed, lifetime = LEVELS[self.level_index]
        return Target(radius, speed, self.area, lifetime, avoid)

    # --- ciclo da cena ----------------------------------------------------
    def on_enter(self):
        pygame.mouse.set_visible(False)    # usamos uma mira própria
        self.reset()

    def on_exit(self):
        self._save_session()               # sair da partida salva o resultado
        pygame.mouse.set_visible(True)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return "menu"
            if event.key == pygame.K_r:
                self._save_session()       # reiniciar também salva a partida atual
                self.reset()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            if pos[1] < HUD_HEIGHT:        # cliques no placar não contam
                return None
            if self.target.contains(pos):
                old_level = self.level_index
                self.hits += 1
                self.streak += 1
                self.effects.append({"kind": "hit", "pos": pos, "t": 0.0})
                tx, ty = self.target.x, self.target.y
                self.fx.burst(tx, ty, ACCENT_2, count=14 + min(self.streak, 20), speed=240, size=4)
                self.fx.burst(tx, ty, WHITE, count=6, speed=140, size=2, life=0.4)
                self.fx.text(tx, ty - self.target.radius - 6, "+1", GOOD, "body")
                if self.streak % 5 == 0:
                    self.fx.text(WIDTH // 2, HEIGHT // 2 - 70, f"COMBO x{self.streak}!", WARN, "h1", life=1.0, rise=30)
                    self.fx.flash_screen(WARN, 0.12)
                if self.level_index != old_level:
                    self.fx.flash_screen(WARN, 0.25)
                    self.fx.burst(WIDTH // 2, HEIGHT // 2, WARN, count=30, speed=340, size=5, life=0.9)
                    self.banner_time = 1.6
                self.target = self._spawn_target(avoid=(self.target.x, self.target.y))
            else:
                self.misses += 1
                self.streak = 0
                self.fx.shake(2)
                self.fx.burst(pos[0], pos[1], BAD, count=5, speed=110, size=2, life=0.35)
                self.effects.append({"kind": "miss", "pos": pos, "t": 0.0})
        return None

    def update(self, dt):
        self.elapsed += dt
        self.target.update(dt)
        self.banner_time = max(0.0, self.banner_time - dt)

        # Alvo que sumiu sem ser clicado conta como erro e gera um novo alvo
        if self.target.expired:
            t = self.target
            self.misses += 1
            self.streak = 0
            self.fx.shake(4)
            self.fx.burst(t.x, t.y, BAD, count=12, speed=200, size=3)
            self.effects.append({"kind": "expire", "pos": (int(t.x), int(t.y)),
                                 "t": 0.0, "r": t.radius})
            self.target = self._spawn_target(avoid=(t.x, t.y))

        for fx in self.effects:
            fx["t"] += dt / 0.4
        self.effects = [fx for fx in self.effects if fx["t"] < 1.0]

    # --- desenho ----------------------------------------------------------
    def _draw_hud(self, surface):
        draw_hud_panel(surface)
        total = self.hits + self.misses
        accuracy = (self.hits / total * 100) if total else 100
        level_text = f"{self.level_index + 1}" + ("  (MÁX)" if self.is_max_level else "")
        draw_hud_stat(surface, 0, 5, "Acertos", self.hits, GOOD)
        draw_hud_stat(surface, 1, 5, "Erros", self.misses, BAD)
        draw_hud_stat(surface, 2, 5, "Precisão", f"{accuracy:.0f}%", ACCENT)
        draw_hud_stat(surface, 3, 5, "Nível", level_text, WARN)
        draw_hud_stat(surface, 4, 5, "Tempo", fmt_time(self.elapsed), WHITE)

        # Barra de progresso para o próximo nível
        if self.is_max_level:
            progress = 1.0
        else:
            progress = (self.hits % HITS_PER_LEVEL) / HITS_PER_LEVEL
        pygame.draw.rect(surface, DARK, (0, HUD_HEIGHT - 4, WIDTH, 4))
        pygame.draw.rect(surface, WARN, (0, HUD_HEIGHT - 4, int(WIDTH * progress), 4))

    def draw(self, surface):
        self.draw_background(surface)
        self.target.draw(surface)

        # Efeitos de acerto (anel verde) e erro (X vermelho)
        for fx in self.effects:
            t, (x, y) = fx["t"], fx["pos"]
            if fx["kind"] == "hit":
                pygame.draw.circle(surface, lerp_color(GOOD, FADE, t),
                                   (x, y), int(12 + 40 * t), 3)
            elif fx["kind"] == "expire":
                pygame.draw.circle(surface, lerp_color(BAD, FADE, t),
                                   (x, y), int(fx["r"] * (1 + 0.5 * t)), 3)
            else:
                color = lerp_color(BAD, FADE, t)
                s = 9
                pygame.draw.line(surface, color, (x - s, y - s), (x + s, y + s), 3)
                pygame.draw.line(surface, color, (x - s, y + s), (x + s, y - s), 3)

        if self.streak >= 3:
            draw_text(surface, f"COMBO x{self.streak}", FONTS["h1"],
                      lerp_color(WARN, ACCENT_2, min(1.0, self.streak / 30)), center=(WIDTH // 2, HEIGHT - 54))

        # Aviso de novo nível (some gradualmente)
        if self.banner_time > 0:
            alpha = int(255 * min(1.0, self.banner_time / 0.6))
            banner = FONTS["big"].render(f"NÍVEL {self.level_index + 1}", True, WARN)
            banner.set_alpha(alpha)
            surface.blit(banner, banner.get_rect(center=(WIDTH // 2, HEIGHT // 2)))
            lifetime = LEVELS[self.level_index][2]
            if lifetime is not None:
                note = f"O alvo some em {lifetime:.2f} s".replace(".", ",")
                sub = FONTS["h1"].render(note, True, WHITE)
                sub.set_alpha(alpha)
                surface.blit(sub, sub.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 50)))

        self._draw_hud(surface)
        draw_text(surface, "R — reiniciar  |  ESC — menu  |  a partida é salva no placar ao sair", FONTS["small"], MUTED,
                  center=(WIDTH // 2, HEIGHT - 17))

        # Mira personalizada no lugar do cursor do sistema
        mx, my = virtual_mouse_pos()
        pygame.draw.circle(surface, WHITE, (mx, my), 11, 2)
        pygame.draw.line(surface, WHITE, (mx - 17, my), (mx - 5, my), 2)
        pygame.draw.line(surface, WHITE, (mx + 5, my), (mx + 17, my), 2)
        pygame.draw.line(surface, WHITE, (mx, my - 17), (mx, my - 5), 2)
        pygame.draw.line(surface, WHITE, (mx, my + 5), (mx, my + 17), 2)

