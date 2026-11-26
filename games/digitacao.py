import pygame, random, math, string, datetime, json, sys
from core.shared import *
WORD_TIME = 30.0         # duração da partida (segundos)
MAX_TYPED = 16           # limite de letras no campo de digitação

# Termos técnicos e do dia a dia (sem acentos, para qualquer teclado digitar)
WORDS = [
    # tecnologia
    "algoritmo", "variavel", "servidor", "compilador", "processador", "memoria",
    "software", "hardware", "python", "funcao", "programa", "interface",
    "navegador", "arquivo", "senha", "criptografia", "protocolo", "roteador",
    "backup", "sistema", "codigo", "depuracao", "biblioteca", "framework",
    "pixel", "binario", "nuvem", "aplicativo", "usuario", "teclado", "monitor",
    "internet", "banco", "dados", "rede", "mouse", "download", "login",
    "comando", "terminal", "pacote", "versao", "teste", "erro", "sensor",
    # dia a dia
    "janela", "cadeira", "caderno", "mochila", "cafe", "garrafa", "relogio",
    "chave", "bicicleta", "viagem", "cozinha", "telefone", "carregador",
    "fone", "tomada", "escada", "geladeira", "ventilador", "semaforo",
    "padaria", "calcada", "almoco", "janta", "estrada", "ferramenta",
]


class WordScene(Scene):
    def __init__(self, scores):
        super().__init__()
        self.scores = scores
        self.best = scores.best_hits("words")   # recorde salvo
        self.clock = 0.0              # relógio de animação (cursor, tremida...)
        self.reset()

    # --- estado -----------------------------------------------------------
    def reset(self):
        self.score = 0                # palavras corretas
        self.errors = 0
        self.typed = ""               # o que o jogador digitou até agora
        self.time_left = WORD_TIME
        self.finished = False
        self.new_record = False
        self.rank = None              # posição no placar ao fim da partida
        self.result_time = 0.0        # tempo desde que o resultado apareceu
        self.wrong_time = 0.0         # feedback visual de erro
        self.right_time = 0.0         # feedback visual de acerto
        self.bag = []                 # "sacola" de palavras (sem repetir até esvaziar)
        self.word = ""
        self.word = self._next_word()

    def _next_word(self):
        if not self.bag:
            self.bag = WORDS[:]
            random.shuffle(self.bag)
            # Evita repetir a mesma palavra na virada da sacola
            if self.bag[-1] == self.word:
                self.bag[0], self.bag[-1] = self.bag[-1], self.bag[0]
        return self.bag.pop()

    def _submit(self):
        """ENTER: confere o que foi digitado."""
        if not self.typed:
            return                    # ENTER com campo vazio é ignorado
        if self.typed == self.word:
            self.score += 1
            self.right_time = 0.35
            self.fx.burst(450, 385, GOOD, count=24, speed=280, size=5)
            self.fx.text(450, 335, "+1", GOOD, "h1")
            self.word = self._next_word()
        else:
            self.errors += 1
            self.wrong_time = 0.35
            self.fx.shake(5)
            self.fx.burst(450, 385, BAD, count=10, speed=190, size=3)
        self.typed = ""               # o campo é limpo (acerto ou erro)

    def _finish(self):
        self.time_left = 0.0
        self.finished = True
        self.result_time = 0.0
        self.new_record = self.score > self.best
        self.best = max(self.best, self.score)
        if self.score > 0:
            self.rank = self.scores.add("words", self.score, self.errors, None, WORD_TIME)

    # --- ciclo da cena ----------------------------------------------------
    def on_enter(self):
        self.reset()

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return None
        if event.key == pygame.K_ESCAPE:
            return "menu"

        enter = event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)

        if self.finished:
            # Pequena trava para não reiniciar sem querer com o último ENTER
            if enter and self.result_time > 0.6:
                self.reset()
            return None

        if enter:
            self._submit()
        elif event.key == pygame.K_BACKSPACE:
            self.typed = self.typed[:-1]
        else:
            char = event.unicode.lower() if event.unicode else ""
            if len(char) == 1 and char in string.ascii_lowercase \
                    and len(self.typed) < MAX_TYPED:
                self.typed += char
        return None

    def update(self, dt):
        self.clock += dt
        self.wrong_time = max(0.0, self.wrong_time - dt)
        self.right_time = max(0.0, self.right_time - dt)

        if self.finished:
            self.result_time += dt
            return

        self.time_left -= dt
        if self.time_left <= 0:
            self._finish()

    # --- desenho ----------------------------------------------------------
    def _timer_color(self):
        color = danger_color(1.0 - self.time_left / WORD_TIME)
        if self.time_left <= 5:       # pulsa em vermelho/branco nos últimos 5 s
            pulse = (math.sin(self.clock * 12) + 1) / 2
            color = lerp_color(BAD, WHITE, pulse)
        return color

    def _draw_hud(self, surface):
        draw_hud_panel(surface)
        draw_hud_stat(surface, 0, 3, "Palavras", self.score, GOOD)
        draw_hud_stat(surface, 1, 3, "Erros", self.errors, BAD)

        # Cronômetro no canto superior direito
        color = self._timer_color()
        if self.time_left > 10:
            shown = f"{math.ceil(self.time_left)} s"
        else:
            shown = f"{self.time_left:.1f} s"
        draw_text(surface, "TEMPO", FONTS["label"], MUTED, midright=(WIDTH - 30, 17))
        draw_text(surface, shown, FONTS["value"], color, midright=(WIDTH - 30, 42))

        # Barra de tempo restante na base do placar
        pygame.draw.rect(surface, DARK, (0, HUD_HEIGHT - 4, WIDTH, 4))
        pygame.draw.rect(surface, color,
                         (0, HUD_HEIGHT - 4, int(WIDTH * self.time_left / WORD_TIME), 4))

    def _draw_word(self, surface):
        """Desenha a palavra letra por letra: verde = certa, vermelha = errada."""
        font = FONTS["big"]
        widths = [font.size(ch)[0] for ch in self.word]
        x = (WIDTH - sum(widths)) // 2
        y = 230
        for i, ch in enumerate(self.word):
            if i < len(self.typed):
                color = GOOD if self.typed[i] == ch else BAD
            else:
                color = WHITE
            image = font.render(ch, True, color)
            surface.blit(image, image.get_rect(midleft=(x, y)))
            x += widths[i]
        draw_text(surface, "Digite a palavra acima e aperte ENTER", FONTS["body"], MUTED,
                  center=(WIDTH // 2, 295))

    def _draw_input(self, surface):
        # Campo de digitação (treme ao errar, brilha ao acertar)
        shake = 0
        if self.wrong_time > 0:
            shake = int(math.sin(self.clock * 70) * 10 * (self.wrong_time / 0.35))
        box = pygame.Rect(0, 0, 520, 76)
        box.center = (WIDTH // 2 + shake, 385)

        border = PANEL_LINE
        if self.wrong_time > 0:
            border = BAD
        elif self.right_time > 0:
            border = GOOD
        pygame.draw.rect(surface, PANEL, box, border_radius=16)
        pygame.draw.rect(surface, border, box, width=3, border_radius=16)

        left = box.x + 26
        if self.typed:
            ok = self.word.startswith(self.typed)
            image = FONTS["letter"].render(self.typed, True, GOOD if ok else BAD)
            rect = image.get_rect(midleft=(left, box.centery))
            surface.blit(image, rect)
            cursor_x = rect.right + 4
        else:
            draw_text(surface, "digite aqui...", FONTS["body"], MUTED,
                      midleft=(left, box.centery))
            cursor_x = left
        if int(self.clock * 2) % 2 == 0:      # cursor piscando
            pygame.draw.line(surface, WHITE, (cursor_x, box.centery - 20),
                             (cursor_x, box.centery + 20), 3)

    def _draw_result(self, surface):
        panel = pygame.Rect(0, 0, 580, 400)
        panel.center = (WIDTH // 2, HEIGHT // 2)
        pygame.draw.rect(surface, PANEL, panel, border_radius=22)
        pygame.draw.rect(surface, GOOD, panel, width=2, border_radius=22)

        cx, top = panel.centerx, panel.y
        draw_text(surface, "TEMPO ESGOTADO", FONTS["big"], WHITE, center=(cx, top + 60))
        draw_text(surface, "Palavras corretas", FONTS["body"], MUTED, center=(cx, top + 125))
        draw_text(surface, str(self.score), FONTS["title"], GOOD, center=(cx, top + 185))

        attempts = self.score + self.errors
        accuracy = (self.score / attempts * 100) if attempts else 0
        draw_text(surface, f"Erros: {self.errors}    |    Precisão: {accuracy:.0f}%",
                  FONTS["body"], MUTED, center=(cx, top + 245))
        record = "  (novo recorde!)" if self.new_record else ""
        draw_text(surface, f"Recorde: {self.best}{record}", FONTS["body"], WARN,
                  center=(cx, top + 280))
        if self.rank:
            draw_text(surface, f"Posição no placar: #{self.rank}", FONTS["body"], ACCENT,
                      center=(cx, top + 315))
        draw_text(surface, "ENTER — jogar de novo    |    ESC — menu", FONTS["small"], WHITE,
                  center=(cx, top + 358))

    def draw(self, surface):
        self.draw_background(surface)

        if self.finished:
            self._draw_result(surface)
            return

        # Contagem gigante e translúcida ao fundo nos últimos 5 segundos
        if self.time_left <= 5:
            big = FONTS["huge"].render(str(math.ceil(self.time_left)), True, BAD)
            big.set_alpha(45)
            surface.blit(big, big.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 40)))

        self._draw_word(surface)
        self._draw_input(surface)
        self._draw_hud(surface)
        draw_text(surface, "ENTER — confirmar    |    BACKSPACE — apagar    |    ESC — menu",
                  FONTS["small"], MUTED, center=(WIDTH // 2, HEIGHT - 20))

