"""Metrô Inteligente: ligue as estações certas para a demanda atual de passageiros."""
import math
import random
import pygame
from core.shared import *
from core.arcade import ArcadeScene

STATION_COLORS = [ACCENT, ACCENT_2, GOOD, WARN, (167, 139, 250), (45, 212, 191)]


class MetroScene(ArcadeScene):
    mode = 'metro'
    title = 'Metrô Inteligente'
    duration = 120
    POS = [(200, 225), (450, 225), (700, 225), (200, 430), (450, 430), (700, 430)]
    MAX_LINKS = 4
    QUEUE_MAX = 6

    def setup(self):
        self.links = set()
        self.pending = None
        self.queues = [[] for _ in range(6)]     # cada passageiro: {'dest': n, 'wait': s}
        self.proc = [0.0] * 6                    # progresso do embarque do 1º da fila
        self.lives = 4
        self.spawn = 1.0
        self.demand_timer = 0.0
        self.pairs = self.new_pairs()
        self.notice = 0.0
        self.notice_text = ''
        self.message = 'Clique em 2 estações para criar/remover uma linha'

    # --- demanda ------------------------------------------------------------
    def new_pairs(self):
        count = 2 if self.level < 3 else 3
        if self.level < 5:
            chosen = random.sample(range(6), count * 2)           # pares sem estação repetida
            return [tuple(sorted((chosen[2 * i], chosen[2 * i + 1]))) for i in range(count)]
        pairs = set()
        while len(pairs) < count:
            pairs.add(tuple(sorted(random.sample(range(6), 2))))
        return sorted(pairs)

    def demand_period(self):
        return max(14.0, 26.0 - 2.0 * self.level)

    def patience(self):
        return max(8.0, 16.0 - self.level)

    # --- rede ---------------------------------------------------------------
    def hops(self, start, goal):
        """Número de trechos do menor caminho entre duas estações (None = sem ligação)."""
        frontier, seen, dist = [start], {start}, 0
        while frontier:
            if goal in frontier:
                return dist
            nxt = []
            for node in frontier:
                for a, b in self.links:
                    other = b if a == node else a if b == node else None
                    if other is not None and other not in seen:
                        seen.add(other)
                        nxt.append(other)
            frontier, dist = nxt, dist + 1
        return None

    def input(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i, p in enumerate(self.POS):
                if math.dist(e.pos, p) < 38:
                    if self.pending is None:
                        self.pending = i
                    else:
                        if i != self.pending:
                            edge = tuple(sorted((i, self.pending)))
                            if edge in self.links:
                                self.links.remove(edge)
                            elif len(self.links) < self.MAX_LINKS:
                                self.links.add(edge)
                            else:
                                self.notice, self.notice_text = 1.8, f'Limite de {self.MAX_LINKS} linhas! Remova uma.'
                        self.pending = None
                    return
            self.pending = None

    def tick(self, dt):
        self.level = 1 + self.hits // 10
        self.notice = max(0.0, self.notice - dt)

        # A demanda muda de tempos em tempos
        self.demand_timer += dt
        if self.demand_timer >= self.demand_period():
            self.demand_timer = 0.0
            self.pairs = self.new_pairs()
            self.notice, self.notice_text = 2.0, 'Nova demanda de passageiros!'

        # Novos passageiros entre os pares da demanda atual
        self.spawn -= dt
        if self.spawn <= 0:
            a, b = random.choice(self.pairs)
            origin, dest = (a, b) if random.random() < 0.5 else (b, a)
            if len(self.queues[origin]) < self.QUEUE_MAX:
                self.queues[origin].append({'dest': dest, 'wait': 0.0})
            self.spawn = max(0.35, 1.1 - 0.06 * (self.level - 1))

        # Embarque: precisa de caminho até o destino; mais trechos = mais demora
        for i, queue in enumerate(self.queues):
            if not queue:
                self.proc[i] = 0.0
                continue
            hops = self.hops(i, queue[0]['dest'])
            if hops:
                self.proc[i] += dt
                if self.proc[i] >= 0.45 + 0.5 * hops:
                    queue.pop(0)
                    self.proc[i] = 0.0
                    self.hits += 1
                    self.celebrate(self.POS[i][0], self.POS[i][1] - 30, STATION_COLORS[i])
            else:
                self.proc[i] = 0.0

        # Paciência dos passageiros
        angry = None
        for i, queue in enumerate(self.queues):
            for passenger in queue:
                passenger['wait'] += dt
                if passenger['wait'] > self.patience() and angry is None:
                    angry = (queue, passenger, i)
        if angry:
            angry[0].remove(angry[1])
            self.errors += 1
            self.lives -= 1
            self.blunder(self.POS[angry[2]][0], self.POS[angry[2]][1])
            self.notice, self.notice_text = 1.8, 'Passageiro desistiu! -1 vida'
            for queue in self.queues:                  # alívio: os demais ganham fôlego
                for passenger in queue:
                    passenger['wait'] = min(passenger['wait'], self.patience() * 0.6)
            if self.lives <= 0:
                self.finish()

    def playfield(self, s):
        # Demanda atual: linhas tracejadas entre os pares
        for a, b in self.pairs:
            (x1, y1), (x2, y2) = self.POS[a], self.POS[b]
            length = math.dist((x1, y1), (x2, y2))
            for k in range(0, int(length), 22):
                t0, t1 = k / length, min(1.0, (k + 10) / length)
                pygame.draw.line(s, WARN, (x1 + (x2 - x1) * t0, y1 + (y2 - y1) * t0),
                                 (x1 + (x2 - x1) * t1, y1 + (y2 - y1) * t1), 2)
        for a, b in self.links:
            pygame.draw.line(s, (50, 90, 150), self.POS[a], self.POS[b], 13)
            pygame.draw.line(s, ACCENT, self.POS[a], self.POS[b], 7)

        for i, p in enumerate(self.POS):
            color = STATION_COLORS[i]
            draw_glow(s, p, 62, color)
            pygame.draw.circle(s, PANEL, p, 35)
            pygame.draw.circle(s, color, p, 35, 4)
            draw_text(s, str(i + 1), FONTS['h2'], WHITE, center=p)
            if self.pending == i:
                pygame.draw.circle(s, WHITE, p, 42, 2)
            # Fila: um quadradinho por passageiro, com o número do destino
            for k, passenger in enumerate(self.queues[i]):
                box = pygame.Rect(p[0] - 54 + k * 19, p[1] + 44, 17, 19)
                urgent = passenger['wait'] > self.patience() * 0.7
                pygame.draw.rect(s, BAD if urgent else STATION_COLORS[passenger['dest']], box, border_radius=4)
                draw_text(s, str(passenger['dest'] + 1), FONTS['label'], DARK, center=box.center)
            if self.queues[i] and self.proc[i] > 0:               # embarque em andamento
                hops = self.hops(i, self.queues[i][0]['dest']) or 1
                frac = min(1.0, self.proc[i] / (0.45 + 0.5 * hops))
                pygame.draw.rect(s, GOOD, (p[0] - 30, p[1] + 66, int(60 * frac), 4))

        pairs_text = '    '.join(f'{a + 1} ↔ {b + 1}' for a, b in self.pairs)
        left = max(0.0, self.demand_period() - self.demand_timer)
        draw_text(s, f'Demanda (linhas amarelas): {pairs_text}   |   muda em {left:.0f}s',
                  FONTS['body'], WARN, center=(450, 140))
        draw_text(s, f'Linhas: {len(self.links)}/{self.MAX_LINKS}', FONTS['body'], WHITE, center=(450, 548))
        if self.notice > 0:
            draw_text(s, self.notice_text, FONTS['h2'], BAD, center=(450, 590))
