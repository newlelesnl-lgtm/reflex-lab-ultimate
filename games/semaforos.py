"""Semáforos em Caos: alterne o sinal antes que os motoristas percam a paciência."""
import random
import pygame
from core.shared import *
from core.arcade import ArcadeScene

CAR_LEN, GAP = 38, 12            # tamanho do carro e distância mínima entre carros (px)
H_START, H_STOP, H_END = 0, 392, 900     # posição da FRENTE do carro na pista horizontal
V_START, V_STOP, V_END = 140, 332, 650   # idem na pista vertical (desce da parte de cima)
SWITCH_TIME = 0.8                # tempo com os dois semáforos vermelhos durante a troca
ROAD = (57, 64, 78)


class TrafficScene(ArcadeScene):
    mode = 'traffic'
    title = 'Semáforos em Caos'
    duration = 120
    LANES = ('h', 'v')

    def setup(self):
        self.message = 'ESPAÇO ou clique: trocar o semáforo'
        self.green = 'h'             # pista com sinal verde (None durante a troca)
        self.next_green = 'h'
        self.switch_left = 0.0
        self.cars = {'h': [], 'v': []}    # o primeiro carro da lista é o mais adiantado
        self.spawn = 0.8
        self.lives = 4
        self.notice = 0.0
        self.notice_text = ''

    def patience(self):
        return max(3.0, 9.0 - 0.45 * self.level)

    def toggle(self):
        if self.switch_left > 0:
            return
        self.next_green = 'v' if self.green == 'h' else 'h'
        self.green = None
        self.switch_left = SWITCH_TIME

    def input(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_SPACE:
            self.toggle()
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and e.pos[1] > HUD_HEIGHT:
            self.toggle()

    def tick(self, dt):
        self.level = 1 + self.hits // 8
        self.notice = max(0.0, self.notice - dt)

        if self.switch_left > 0:
            self.switch_left -= dt
            if self.switch_left <= 0:
                self.green = self.next_green

        # Novos carros (só entram se houver espaço no início da pista)
        self.spawn -= dt
        if self.spawn <= 0:
            lane = random.choice(self.LANES)
            start = H_START if lane == 'h' else V_START
            cars = self.cars[lane]
            if not cars or cars[-1]['pos'] - CAR_LEN - GAP >= start:
                cars.append({'pos': float(start), 'wait': 0.0})
            self.spawn = max(0.28, 1.2 - 0.07 * (self.level - 1))

        speed = min(170, 105 + 5 * self.level)
        patience = self.patience()
        angry = None
        for lane in self.LANES:
            stop = H_STOP if lane == 'h' else V_STOP
            end = H_END if lane == 'h' else V_END
            lead = None
            for car in self.cars[lane]:
                limit = float('inf')
                if lead is not None:
                    limit = lead['pos'] - CAR_LEN - GAP
                if self.green != lane and car['pos'] <= stop:
                    limit = min(limit, stop)           # sinal fechado: para na faixa
                new_pos = min(car['pos'] + speed * dt, max(limit, car['pos']))
                moved = new_pos - car['pos']
                car['pos'] = new_pos
                if moved < 0.01 and car['pos'] <= stop + 1:
                    car['wait'] += dt                  # carro parado: paciência acabando
                    if car['wait'] > patience and angry is None:
                        angry = (lane, car)
                lead = car
            # Carros que saíram da tela
            passed = [c for c in self.cars[lane] if c['pos'] - CAR_LEN > end]
            for car in passed:
                self.cars[lane].remove(car)
                self.hits += 1
                ex, ey = (H_END - 20, 376) if lane == 'h' else (426, V_END - 25)
                self.fx.burst(ex, ey, ACCENT if lane == 'h' else ACCENT_2, count=6, speed=130, size=3, life=0.45)

        if angry:
            lane, car = angry
            self.cars[lane].remove(car)
            self.errors += 1
            self.lives -= 1
            cx, cy = (H_STOP - 25, 376) if lane == 'h' else (426, V_STOP - 25)
            self.blunder(cx, cy)
            self.notice, self.notice_text = 1.6, 'Motorista furioso! -1 vida'
            for cars in self.cars.values():            # alívio: os demais ganham fôlego
                for c in cars:
                    c['wait'] = min(c['wait'], patience * 0.5)
            if self.lives <= 0:
                self.finish()

    def playfield(self, s):
        pygame.draw.rect(s, ROAD, (0, 340, WIDTH, 100))
        pygame.draw.rect(s, ROAD, (400, 110, 100, HEIGHT - 110))
        for x in range(10, WIDTH, 55):
            if not 400 <= x <= 500:
                pygame.draw.line(s, WARN, (x, 390), (x + 28, 390), 3)
        for y in range(120, HEIGHT, 55):
            if not 340 <= y <= 440:
                pygame.draw.line(s, WARN, (450, y), (450, y + 28), 3)
        pygame.draw.line(s, WHITE, (H_STOP + 6, 340), (H_STOP + 6, 440), 3)     # faixa de retenção
        pygame.draw.line(s, WHITE, (400, V_STOP + 6), (500, V_STOP + 6), 3)

        patience = self.patience()
        for lane, cars in self.cars.items():
            for car in cars:
                if lane == 'h':
                    rect = pygame.Rect(int(car['pos']) - CAR_LEN, 364, CAR_LEN, 24)
                    bar = pygame.Rect(rect.x, rect.y - 7, 0, 3)
                    color = ACCENT
                else:
                    rect = pygame.Rect(414, int(car['pos']) - CAR_LEN, 24, CAR_LEN)
                    bar = pygame.Rect(rect.x - 7, rect.y, 3, 0)
                    color = ACCENT_2
                pygame.draw.rect(s, color, rect, border_radius=5)
                if car['wait'] > 0.3:                  # barra de paciência
                    frac = max(0.0, 1.0 - car['wait'] / patience)
                    if lane == 'h':
                        bar.width = max(1, int(CAR_LEN * frac))
                    else:
                        bar.height = max(1, int(CAR_LEN * frac))
                    pygame.draw.rect(s, danger_color(1.0 - frac), bar)

        # Semáforos
        h_color = GOOD if self.green == 'h' else BAD
        v_color = GOOD if self.green == 'v' else BAD
        draw_glow(s, (380, 322), 38, h_color)
        draw_glow(s, (520, 322), 38, v_color)
        pygame.draw.circle(s, DARK, (380, 322), 19)
        pygame.draw.circle(s, h_color, (380, 322), 14)
        pygame.draw.circle(s, DARK, (520, 322), 19)
        pygame.draw.circle(s, v_color, (520, 322), 14)
        draw_text(s, 'Pista →', FONTS['label'], MUTED, center=(380, 298))
        draw_text(s, 'Pista ↓', FONTS['label'], MUTED, center=(520, 298))
        if self.notice > 0:
            draw_text(s, self.notice_text, FONTS['h2'], BAD, center=(450, 590))
