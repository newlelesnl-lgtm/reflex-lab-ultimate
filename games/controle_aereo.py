"""Controle Aéreo: guie cada avião até a pista da mesma cor antes que saia do radar."""
import math
import random
import pygame
from core.shared import *
from core.arcade import ArcadeScene


class AirScene(ArcadeScene):
    mode = 'air'
    title = 'Controle Aéreo'
    duration = 110
    COLORS = [ACCENT, BAD, GOOD, WARN]
    STATIONS = [(145, 215), (755, 215), (145, 540), (755, 540)]

    def setup(self):
        self.lives = 4
        self.planes = []
        self.spawn = 0.6
        self.selected = None
        self.notice = 0.0
        self.notice_text = ''
        self.message = 'Clique no avião e depois na pista da mesma cor'

    def input(self, e):
        if e.type != pygame.MOUSEBUTTONDOWN or e.button != 1:
            return
        for plane in reversed(self.planes):                       # primeiro tenta escolher um avião
            if math.dist(e.pos, (plane['x'], plane['y'])) < 26:
                self.selected = plane
                return
        if self.selected in self.planes:                          # depois, escolher a pista
            for i, station in enumerate(self.STATIONS):
                if math.dist(e.pos, station) < 62:
                    self.selected['target'] = i
                    self.selected = None
                    return
        self.selected = None

    def note(self, text, seconds=1.6):
        self.notice, self.notice_text = seconds, text

    def tick(self, dt):
        self.level = 1 + self.hits // 7
        self.notice = max(0.0, self.notice - dt)
        speed = 95 + self.level * 7
        drift = speed * 0.55                                      # voo "em cruzeiro", sem destino

        self.spawn -= dt
        if self.spawn <= 0:
            side = random.choice((-1, 1))
            x, y = (-25 if side == 1 else 925), random.uniform(290, 470)
            if all(math.dist((x, y), (p['x'], p['y'])) > 70 for p in self.planes):
                self.planes.append({'x': float(x), 'y': y, 'dir': side, 'ang': 0.0 if side == 1 else math.pi,
                                    'color': random.randrange(4), 'target': None})
            self.spawn = max(0.9, 2.8 - 0.14 * self.level)

        for plane in self.planes[:]:
            if plane['target'] is None:
                plane['x'] += plane['dir'] * drift * dt
                if plane['x'] < -80 or plane['x'] > 980:         # saiu do radar sem comando
                    self.planes.remove(plane)
                    self.errors += 1
                    self.lives -= 1
                    self.blunder()
                    self.note('Avião saiu do radar! -1 vida')
            else:
                tx, ty = self.STATIONS[plane['target']]
                dx, dy = tx - plane['x'], ty - plane['y']
                dist = math.hypot(dx, dy)
                if dist < 22:                                     # pousou
                    self.planes.remove(plane)
                    if plane['target'] == plane['color']:
                        self.hits += 1
                        self.celebrate(tx, ty, self.COLORS[plane['color']])
                    else:
                        self.errors += 1
                        self.lives -= 1
                        self.blunder(tx, ty)
                        self.note('Pista errada! -1 vida')
                else:
                    plane['ang'] = math.atan2(dy, dx)
                    plane['x'] += dx / dist * speed * dt
                    plane['y'] += dy / dist * speed * dt

        # colisões em voo
        crashed = set()
        for i, a in enumerate(self.planes):
            for j in range(i + 1, len(self.planes)):
                b = self.planes[j]
                if math.dist((a['x'], a['y']), (b['x'], b['y'])) < 28:
                    crashed.update((i, j))
        if crashed:
            for i in crashed:
                self.fx.burst(self.planes[i]['x'], self.planes[i]['y'], BAD, count=14, speed=260, size=4)
            self.planes = [p for i, p in enumerate(self.planes) if i not in crashed]
            self.errors += 1
            self.lives -= 1
            self.blunder(shake=9)
            self.note('Colisão! -1 vida')
        if self.selected not in self.planes:
            self.selected = None
        if self.lives <= 0:
            self.finish()

    def playfield(self, s):
        for y in range(120, HEIGHT, 70):                          # grade de radar
            pygame.draw.line(s, (36, 44, 74), (0, y), (WIDTH, y), 1)
        for x in range(0, WIDTH, 75):
            pygame.draw.line(s, (36, 44, 74), (x, 110), (x, HEIGHT), 1)
        for i, (x, y) in enumerate(self.STATIONS):
            color = self.COLORS[i]
            draw_glow(s, (x, y), 90, color)
            pygame.draw.circle(s, PANEL, (x, y), 52)
            pygame.draw.circle(s, color, (x, y), 52, 4)
            pygame.draw.circle(s, color, (x, y), 30, 2)
            draw_text(s, 'PISTA', FONTS['small'], WHITE, center=(x, y))
        for plane in self.planes:
            color = self.COLORS[plane['color']]
            x, y, a = plane['x'], plane['y'], plane['ang']
            if plane is self.selected:
                pygame.draw.circle(s, WHITE, (int(x), int(y)), 30, 2)
                for sx, sy in self.STATIONS:
                    pygame.draw.circle(s, (70, 80, 120), (sx, sy), 62, 1)
            if plane['target'] is not None:                       # linha de rota
                tx, ty = self.STATIONS[plane['target']]
                pygame.draw.line(s, (70, 80, 120), (x, y), (tx, ty), 1)
            pts = [(16, 0), (-12, -12), (-6, 0), (-12, 12)]
            poly = [(x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a)) for px, py in pts]
            draw_glow(s, (x, y), 26, color)
            pygame.draw.polygon(s, color, poly)
            pygame.draw.polygon(s, WHITE, poly, 2)
        if self.notice > 0:
            draw_text(s, self.notice_text, FONTS['h2'], BAD, center=(450, 600))
