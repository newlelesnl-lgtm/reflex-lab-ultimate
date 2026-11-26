import pygame, random, math, string, datetime, json, sys
from core.shared import *
TRAIN_COLORS = [ACCENT, BAD, GOOD, WARN]
TRAIN_NAMES = ["AZUL", "VERMELHO", "VERDE", "AMARELO"]
TRAIN_LIVES = 4
TRAIN_MAPS = [
    {"entry": [133, 257, 381, 505], "hub": [225, 420], "station": [130, 255, 385, 510], "sx": 270, "hx": 490, "goal": 6, "colors": 2, "speed": 105, "gap": 3.5},
    {"entry": [125, 260, 390, 522], "hub": [190, 450], "station": [130, 255, 385, 510], "sx": 245, "hx": 520, "goal": 9, "colors": 3, "speed": 120, "gap": 3.0},
    {"entry": [152, 275, 390, 515], "hub": [275, 370], "station": [130, 255, 385, 510], "sx": 315, "hx": 555, "goal": 12, "colors": 4, "speed": 132, "gap": 2.65},
    {"entry": [130, 250, 395, 520], "hub": [175, 460], "station": [130, 255, 385, 510], "sx": 290, "hx": 465, "goal": 16, "colors": 4, "speed": 148, "gap": 2.4},
]


def rail_line(surface, a, b, active=False, color=None):
    """Dormentes, duas barras e uma faixa de seleção opcional."""
    ax, ay = a
    bx, by = b
    length = math.hypot(bx-ax, by-ay)
    if length < 1:
        return
    nx, ny = -(by-ay)/length, (bx-ax)/length
    for t in range(0, int(length), 19):
        x, y = ax+(bx-ax)*t/length, ay+(by-ay)*t/length
        pygame.draw.line(surface, (95, 78, 76),
                         (int(x-nx*13), int(y-ny*13)),
                         (int(x+nx*13), int(y+ny*13)), 4)
    for offset in (-6, 6):
        p = (int(ax+nx*offset), int(ay+ny*offset))
        q = (int(bx+nx*offset), int(by+ny*offset))
        pygame.draw.line(surface, (103, 113, 140) if active else (64, 73, 94), p, q, 3)
    if active:
        pygame.draw.line(surface, color or WARN, a, b, 2)


def rail_line(surface, a, b, active=False, color=None):
    """Dormentes, duas barras e uma faixa de seleção opcional."""
    ax, ay = a
    bx, by = b
    length = math.hypot(bx-ax, by-ay)
    if length < 1:
        return
    nx, ny = -(by-ay)/length, (bx-ax)/length
    for t in range(0, int(length), 19):
        x, y = ax+(bx-ax)*t/length, ay+(by-ay)*t/length
        pygame.draw.line(surface, (95, 78, 76),
                         (int(x-nx*13), int(y-ny*13)),
                         (int(x+nx*13), int(y+ny*13)), 4)
    for offset in (-6, 6):
        p = (int(ax+nx*offset), int(ay+ny*offset))
        q = (int(bx+nx*offset), int(by+ny*offset))
        pygame.draw.line(surface, (103, 113, 140) if active else (64, 73, 94), p, q, 3)
    if active:
        pygame.draw.line(surface, color or WARN, a, b, 2)


class RailTrain:
    """Cada vagão se desloca continuamente pelos vértices reais da malha."""
    def __init__(self, origin, color_id, speed, rail_map):
        self.origin = origin
        self.color_id = color_id
        self.speed = speed
        self.leg = 0
        self.progress = 0.0
        self.hub = None
        self.dest = None
        self.p0 = (30, rail_map["entry"][origin])
        self.p1 = (rail_map["sx"], rail_map["entry"][origin])
        self.x, self.y = self.p0
        self.completed = False

    def update(self, dt, switches, rail_map):
        travel = self.speed * dt
        while travel > 0 and not self.completed:
            length = math.dist(self.p0, self.p1)
            left = length - self.progress
            step = min(left, travel)
            self.progress += step
            travel -= step
            t = min(1, self.progress / length) if length else 1
            self.x = self.p0[0] + (self.p1[0] - self.p0[0]) * t
            self.y = self.p0[1] + (self.p1[1] - self.p0[1]) * t
            if self.progress >= length - 0.0001:
                self.leg += 1
                self.p0 = self.p1
                self.progress = 0.0
                if self.leg == 1:
                    self.hub = switches[self.origin]
                    self.p1 = (rail_map["hx"], rail_map["hub"][self.hub])
                elif self.leg == 2:
                    self.dest = self.hub * 2 + switches[4+self.hub]
                    self.p1 = (780, rail_map["station"][self.dest])
                else:
                    self.completed = True

    def draw(self, surface):
        x, y = int(self.x), int(self.y)
        color = TRAIN_COLORS[self.color_id]
        angle = math.atan2(self.p1[1]-self.p0[1], self.p1[0]-self.p0[0])
        # Locomotiva em pequeno desenho vetorial, rotacionado na direção do trilho.
        body = pygame.Surface((53, 34), pygame.SRCALPHA)
        pygame.draw.rect(body, color, (3, 4, 45, 26), border_radius=6)
        pygame.draw.rect(body, (232, 240, 250), (29, 9, 11, 10), border_radius=2)
        pygame.draw.circle(body, (16, 20, 38), (10, 29), 4)
        pygame.draw.circle(body, (16, 20, 38), (39, 29), 4)
        pygame.draw.circle(body, WHITE, (48, 17), 3)
        turned = pygame.transform.rotozoom(body, -math.degrees(angle), 1)
        surface.blit(turned, turned.get_rect(center=(x, y)))
        draw_text(surface, str(self.color_id+1), FONTS["label"], DARK, center=(x-4, y-2))


class TrainScene(Scene):
    """Duas experiências: sequência de quatro mapas ou sobrevivência ilimitada."""
    def __init__(self, scores):
        super().__init__()
        self.scores = scores
        self.mode = None
        self.best_stage = 1
        self.select_rects = [pygame.Rect(110, 240, 315, 170),
                             pygame.Rect(475, 240, 315, 170)]
        self.reset("stages")
        self.mode = None

    def reset(self, mode=None):
        if mode:
            self.mode = mode
        self.stage = 1
        self.hits = 0
        self.errors = 0
        self.elapsed = 0.0
        self.finished = False
        self.victory = False
        self.paused = False
        self.saved = False
        self.rank = None
        self.lives = TRAIN_LIVES
        self._load_map()

    def _load_map(self):
        if self.mode == "infinite":
            self.rail_map = dict(TRAIN_MAPS[2])
            self.rail_map["colors"] = 4
        else:
            self.rail_map = dict(TRAIN_MAPS[min(self.stage-1, len(TRAIN_MAPS)-1)])
        self.switches = [0, 0, 0, 0, 0, 0]
        self.trains = []
        self.spawn_wait = 1.0
        self.stage_hits = 0
        self.message = "Escolha os desvios antes que o trem chegue!"
        self.message_timer = 3.0
        self.flash = 0.0

    @property
    def level(self):
        if self.mode == "infinite":
            return 1 + self.hits // 7
        return self.stage

    def speed(self):
        if self.mode == "infinite":
            return min(290, 115 + (self.level-1)*12)
        return self.rail_map["speed"]

    def interval(self):
        if self.mode == "infinite":
            return max(1.05, 3.15 - (self.level-1)*0.17)
        return self.rail_map["gap"]

    def on_enter(self):
        self.mode = None
        self.reset("stages")
        self.mode = None

    def on_exit(self):
        self._save_score()

    def _save_score(self):
        if self.mode and self.hits and not self.saved:
            self.saved = True
            self.rank = self.scores.add("trains", self.hits, self.errors,
                                        self.level, self.elapsed)

    def _spawn(self):
        active = [t.origin for t in self.trains if t.leg == 0 and t.x < 125]
        options = [n for n in range(4) if n not in active]
        if not options:
            return
        origin = random.choice(options)
        color = random.randrange(self.rail_map["colors"])
        self.trains.append(RailTrain(origin, color, self.speed(), self.rail_map))

    def _toggle(self, i):
        self.switches[i] = 1-self.switches[i]

    def _switch_positions(self):
        mp = self.rail_map
        return ([(mp["sx"], y) for y in mp["entry"]] +
                [(mp["hx"], y) for y in mp["hub"]])

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self.mode is not None:
                self._save_score()
                self.mode = None
                return None
            return "menu"
        if self.mode is None:
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_1, pygame.K_KP1):
                    self.reset("stages")
                elif event.key in (pygame.K_2, pygame.K_KP2):
                    self.reset("infinite")
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for i, rect in enumerate(self.select_rects):
                    if rect.collidepoint(event.pos):
                        self.reset("stages" if i == 0 else "infinite")
            return None
        if event.type == pygame.KEYDOWN:
            if self.finished:
                if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    self.reset(self.mode)
                return None
            if event.key == pygame.K_r:
                self._save_score()
                self.reset(self.mode)
            elif event.key == pygame.K_SPACE:
                self.paused = not self.paused
            elif not self.paused:
                keys = [pygame.K_1, pygame.K_2, pygame.K_3,
                        pygame.K_4, pygame.K_5, pygame.K_6]
                numkeys = [pygame.K_KP1, pygame.K_KP2, pygame.K_KP3,
                           pygame.K_KP4, pygame.K_KP5, pygame.K_KP6]
                if event.key in keys:
                    self._toggle(keys.index(event.key))
                elif event.key in numkeys:
                    self._toggle(numkeys.index(event.key))
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and not self.paused and not self.finished:
            for i, pos in enumerate(self._switch_positions()):
                if math.dist(event.pos, pos) < 27:
                    self._toggle(i)
                    break
        return None

    def _penalty(self, why):
        self.errors += 1
        self.lives -= 1
        self.flash = 0.40
        self.fx.shake(8)
        self.fx.flash_screen(BAD, 0.18)
        self.message = why
        self.message_timer = 1.4
        if self.lives <= 0:
            self.lives = 0
            self.finished = True
            self._save_score()

    def update(self, dt):
        if self.mode is None or self.paused or self.finished:
            return
        self.elapsed += dt
        self.message_timer = max(0, self.message_timer-dt)
        self.flash = max(0, self.flash-dt)
        self.spawn_wait -= dt
        if self.spawn_wait <= 0:
            self._spawn()
            self.spawn_wait = self.interval()
        for train in self.trains[:]:
            train.update(dt, self.switches, self.rail_map)
        # Detecta colisões de fato na malha, incluindo cruzamentos e entroncamentos.
        destroyed = set()
        for i, train in enumerate(self.trains):
            if train in destroyed or train.completed or train.x < 90:
                continue
            for other in self.trains[i+1:]:
                if other in destroyed or other.completed or other.x < 90:
                    continue
                if math.dist((train.x, train.y), (other.x, other.y)) < 31:
                    destroyed.update((train, other))
                    break
        if destroyed:
            for t in destroyed:
                self.fx.burst(t.x, t.y, BAD, count=20, speed=280, size=5, life=0.8)
            self.trains = [t for t in self.trains if t not in destroyed]
            self._penalty("Colisão! Dois trens se encontraram no trilho.")
        if self.finished:
            return
        for train in self.trains[:]:
            if not train.completed:
                continue
            self.trains.remove(train)
            if train.dest == train.color_id:
                self.hits += 1
                self.stage_hits += 1
                self.fx.burst(train.x, train.y, GOOD, count=18, speed=250, size=4)
                self.fx.text(train.x, train.y - 22, "+1", GOOD)
                self.message = "+1  Estação correta!"
                self.message_timer = 1.0
            else:
                self.fx.burst(train.x, train.y, BAD, count=14, speed=220, size=4)
                self._penalty("Trem enviado para a estação errada!")
                if self.finished:
                    break
        if not self.finished and self.mode == "stages" and self.stage_hits >= self.rail_map["goal"]:
            self.stage += 1
            if self.stage > len(TRAIN_MAPS):
                self.finished = True
                self.victory = True
                self._save_score()
            else:
                self._load_map()
                self.message = f"FASE {self.stage} — novo desafio!"
                self.message_timer = 3.0

    def _draw_map(self, surface):
        mp = self.rail_map
        sx, hx = mp["sx"], mp["hx"]
        for i, y in enumerate(mp["entry"]):
            rail_line(surface, (30, y), (sx, y), True, (89, 97, 118))
            for hub in range(2):
                rail_line(surface, (sx, y), (hx, mp["hub"][hub]),
                          self.switches[i] == hub, TRAIN_COLORS[hub*2])
        for hub, hy in enumerate(mp["hub"]):
            for choice in range(2):
                dest = hub*2+choice
                rail_line(surface, (hx, hy), (780, mp["station"][dest]),
                          self.switches[4+hub] == choice, TRAIN_COLORS[dest])
        for i, (x, y) in enumerate(self._switch_positions()):
            color = TRAIN_COLORS[self.switches[i]*2] if i < 4 else TRAIN_COLORS[(i-4)*2+self.switches[i]]
            pygame.draw.circle(surface, DARK, (x, y), 23)
            pygame.draw.circle(surface, color, (x, y), 21, 4)
            draw_text(surface, str(i+1), FONTS["body"], WHITE, center=(x, y))
        for i, y in enumerate(mp["station"]):
            rect = pygame.Rect(782, y-27, 112, 55)
            pygame.draw.rect(surface, PANEL, rect, border_radius=11)
            pygame.draw.rect(surface, TRAIN_COLORS[i], rect, 3, border_radius=11)
            draw_text(surface, TRAIN_NAMES[i], FONTS["label"], TRAIN_COLORS[i], center=(rect.centerx, rect.centery-9))
            draw_text(surface, f"ESTAÇÃO {i+1}", FONTS["label"], WHITE, center=(rect.centerx, rect.centery+11))

    def _selection(self, surface):
        draw_text(surface, "ESTAÇÕES EM CRISE", FONTS["big"], WHITE,
                  center=(WIDTH//2, 125))
        draw_text(surface, "Planeje as rotas e evite colisões!", FONTS["body"], MUTED,
                  center=(WIDTH//2, 178))
        cards = [("1 — MODO FASES", "4 mapas com rotas e desafios", "progressivos. Conclua todas as fases.", ACCENT),
                 ("2 — MODO INFINITO", "4 estações e trens sem fim.", "A cada nível, tudo acelera.", GOOD)]
        for rect, (name, desc1, desc2, color) in zip(self.select_rects, cards):
            pygame.draw.rect(surface, PANEL, rect, border_radius=17)
            pygame.draw.rect(surface, color, rect, 2, border_radius=17)
            draw_text(surface, name, FONTS["h2"], color, center=(rect.centerx, rect.y+48))
            draw_text(surface, desc1, FONTS["small"], WHITE, center=(rect.centerx, rect.y+93))
            draw_text(surface, desc2, FONTS["small"], MUTED, center=(rect.centerx, rect.y+122))
        draw_text(surface, "Clique no modo ou pressione 1 ou 2   |   ESC voltar", FONTS["body"], MUTED,
                  center=(WIDTH//2, 515))

    def draw(self, surface):
        surface.blit(self.bg, (0, 0))
        if self.mode is None:
            self._selection(surface)
            return
        self._draw_map(surface)
        for train in self.trains:
            train.draw(surface)
        if self.message_timer > 0:
            draw_text(surface, self.message, FONTS["small"],
                      BAD if self.flash else WHITE, center=(WIDTH//2, 573))
        draw_hud_panel(surface)
        mode_title = "FASES" if self.mode == "stages" else "INFINITO"
        draw_hud_stat(surface, 0, 5, "Entregas", self.hits, GOOD)
        draw_hud_stat(surface, 1, 5, "Erros", self.errors, BAD)
        draw_hud_stat(surface, 2, 5, mode_title, self.level, WARN)
        draw_hud_stat(surface, 3, 5, "Vidas", self.lives, BAD)
        draw_hud_stat(surface, 4, 5, "Tempo", fmt_time(self.elapsed))
        if self.mode == "stages":
            draw_text(surface, f"Fase {self.stage}/4   |   Entregas nesta fase: {self.stage_hits}/{self.rail_map['goal']}",
                      FONTS["small"], WHITE, center=(WIDTH//2, 98))
        draw_text(surface, "Clique nos desvios ou use 1-6  |  ESPAÇO pausa  |  R reinicia  |  ESC modos",
                  FONTS["small"], MUTED, center=(WIDTH//2, HEIGHT-19))
        if self.paused or self.finished:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((8, 10, 22, 205))
            surface.blit(overlay, (0, 0))
            rect = pygame.Rect(140, 181, 620, 270)
            pygame.draw.rect(surface, PANEL, rect, border_radius=18)
            pygame.draw.rect(surface, WARN, rect, 2, border_radius=18)
            heading = "TODAS AS FASES CONCLUÍDAS!" if self.victory else ("FIM DE JOGO" if self.finished else "PAUSADO")
            draw_text(surface, heading, FONTS["h1"], WHITE, center=(WIDTH//2, 239))
            draw_text(surface, f"Entregas: {self.hits}    Erros: {self.errors}",
                      FONTS["h2"], GOOD, center=(WIDTH//2, 302))
            draw_text(surface, f"Recorde geral: {self.scores.best_hits('trains')}",
                      FONTS["body"], WARN, center=(WIDTH//2, 345))
            draw_text(surface, "ENTER reiniciar  |  ESC modos" if self.finished else "ESPAÇO continuar  |  ESC modos",
                      FONTS["body"], WHITE, center=(WIDTH//2, 406))

