"""Efeitos visuais compartilhados: partículas, textos flutuantes, brilho e tremida de tela.

Cada cena tem um objeto `self.fx`. O laço principal (main.py) atualiza e desenha esses
efeitos por cima da cena, então os jogos só precisam *disparar* os efeitos:

    self.fx.burst(x, y, GOOD)                 # explosão de partículas
    self.fx.text(x, y, "+1", GOOD)            # texto que sobe e some
    self.fx.shake(6)                          # tremida de tela
    self.fx.flash_screen(WARN, 0.3)           # clarão rápido
"""
import math
import random

import pygame

DARKEST = (14, 16, 30)


def _lerp(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


_GLOW_CACHE = {}


def glow_sprite(radius, color):
    """Disco de brilho (centro claro, borda preta) para ser somado ao fundo."""
    key = (radius, tuple(color))
    if key not in _GLOW_CACHE:
        surf = pygame.Surface((radius * 2, radius * 2))
        surf.fill((0, 0, 0))
        for r in range(radius, 0, -2):
            k = (1 - r / radius) ** 2 * 0.6
            pygame.draw.circle(surf, tuple(int(c * k) for c in color), (radius, radius), r)
        _GLOW_CACHE[key] = surf
    return _GLOW_CACHE[key]


def draw_glow(surface, pos, radius, color):
    """Brilho suave centrado em `pos` (soma de luz, não cobre o que está embaixo)."""
    radius = max(4, int(radius))
    surface.blit(glow_sprite(radius, color), (int(pos[0] - radius), int(pos[1] - radius)),
                 special_flags=pygame.BLEND_RGB_ADD)


class Effects:
    fonts = {}                     # preenchido por core.shared (mesmo dicionário FONTS)

    def __init__(self, size=(900, 650)):
        self.size = size
        self.particles = []        # [x, y, vx, vy, vida, vida_max, cor, tamanho]
        self.texts = []            # [x, y, texto, cor, fonte, vida, vida_max, subida]
        self.shake_amount = 0.0
        self.flash_alpha = 0.0
        self.flash_color = (255, 255, 255)
        self._flash_surface = None

    def clear(self):
        self.particles.clear()
        self.texts.clear()
        self.shake_amount = 0.0
        self.flash_alpha = 0.0

    # --- disparadores -----------------------------------------------------
    def burst(self, x, y, color, count=14, speed=220, size=4, life=0.6, gravity=260):
        for _ in range(count):
            angle = random.uniform(0, math.tau)
            v = random.uniform(0.3, 1.0) * speed
            life_i = life * random.uniform(0.6, 1.0)
            self.particles.append([x, y, math.cos(angle) * v, math.sin(angle) * v - speed * 0.15,
                                   life_i, life_i, color, size * random.uniform(0.6, 1.2), gravity])
        if len(self.particles) > 500:
            del self.particles[:len(self.particles) - 500]

    def text(self, x, y, string, color, font="h2", life=0.9, rise=55):
        self.texts.append([x, y, string, color, font, life, life, rise])

    def shake(self, amount):
        self.shake_amount = max(self.shake_amount, amount)

    def flash_screen(self, color, strength=0.4):
        self.flash_color = color
        self.flash_alpha = max(self.flash_alpha, strength)

    # --- ciclo ----------------------------------------------------------------
    def update(self, dt):
        for p in self.particles:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[3] += p[8] * dt
            p[4] -= dt
        self.particles = [p for p in self.particles if p[4] > 0]
        for t in self.texts:
            t[5] -= dt
        self.texts = [t for t in self.texts if t[5] > 0]
        self.shake_amount = max(0.0, self.shake_amount - 30 * dt)
        self.flash_alpha = max(0.0, self.flash_alpha - 1.6 * dt)

    def offset(self):
        if self.shake_amount < 0.5:
            return (0, 0)
        a = self.shake_amount
        return (int(random.uniform(-a, a)), int(random.uniform(-a, a)))

    def draw(self, surface):
        for x, y, _, _, life, life_max, color, size, _ in self.particles:
            k = life / life_max
            radius = max(1, int(size * (0.4 + 0.6 * k)))
            pygame.draw.circle(surface, _lerp(DARKEST, color, k * 1.2), (int(x), int(y)), radius)
        for x, y, string, color, font, life, life_max, rise in self.texts:
            k = 1 - life / life_max
            image = self.fonts[font].render(string, True, color)
            image.set_alpha(int(255 * min(1.0, life / (life_max * 0.5))))
            surface.blit(image, image.get_rect(center=(int(x), int(y - rise * k))))
        if self.flash_alpha > 0.01:
            if self._flash_surface is None:
                self._flash_surface = pygame.Surface(self.size)
            self._flash_surface.fill(self.flash_color)
            self._flash_surface.set_alpha(int(255 * min(1.0, self.flash_alpha)))
            surface.blit(self._flash_surface, (0, 0))
