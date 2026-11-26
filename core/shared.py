
import datetime
import json
import math
import os
import tempfile
import random
import string
import sys
from pathlib import Path

import pygame

from core.fx import Effects, draw_glow

# --------------------------------------------------------------------------
# Configurações gerais
# --------------------------------------------------------------------------
WIDTH, HEIGHT = 900, 650
FPS = 60
HUD_HEIGHT = 64          # altura da barra superior (placar)
MAX_LIVES = 5            # vidas na Chuva de Letras

# Paleta de cores
BG_TOP = (16, 20, 38)
BG_BOTTOM = (38, 22, 62)
WHITE = (240, 242, 250)
MUTED = (140, 148, 175)
DARK = (14, 16, 30)
PANEL = (30, 36, 64)
PANEL_LINE = (58, 66, 104)
ACCENT = (96, 165, 250)      # azul
ACCENT_2 = (244, 114, 182)   # rosa
GOOD = (74, 222, 128)        # verde
WARN = (250, 204, 21)        # amarelo
BAD = (248, 113, 113)        # vermelho
FADE = (24, 26, 48)          # cor de "sumiço" dos efeitos

# Mouse em coordenadas virtuais (mantém a mira correta em tela cheia).
_VIRTUAL_MOUSE = (WIDTH // 2, HEIGHT // 2)

def set_virtual_mouse_pos(pos):
    global _VIRTUAL_MOUSE
    _VIRTUAL_MOUSE = pos

def virtual_mouse_pos():
    return _VIRTUAL_MOUSE

FONTS = {}  # preenchido por init_fonts() depois do pygame.init()
Effects.fonts = FONTS

# Modos de jogo: nome exibido e cor de destaque (usados no menu e no placar)
MODE_INFO = {
    "aim": ("Aim Trainer", ACCENT),
    "rain": ("Chuva de Letras", ACCENT_2),
    "words": ("Digitação de Palavras", GOOD),
    "trains": ("Trens e Trilhos", WARN),
    "air": ("Controle Aéreo", ACCENT),
    "traffic": ("Semáforos", WARN),
    "memory": ("Memória", ACCENT_2),
    "inspector": ("Inspetor", GOOD),
    "metro": ("Metrô", ACCENT),
    "builder": ("Construtor Trilhos", WARN),
    "checkers": ("Damas", GOOD),
    "chess": ("Xadrez", ACCENT),
    "snake": ("Serpente", GOOD),
    "blocks": ("Blocos em Queda", ACCENT_2),
}
# When packaged as an EXE, persist alongside the executable (or LocalAppData).
from app.preferences import data_directory
SCORES_FILE = data_directory() / "scores.json"
MAX_SCORES = 1000        # histórico por modo; exibir top 10 na interface


# --------------------------------------------------------------------------
# Funções utilitárias
# --------------------------------------------------------------------------
def init_fonts():
    """Carrega as fontes usadas no jogo (tenta fontes comuns, com fallback)."""
    names = "segoeui,helveticaneue,arial,dejavusans,freesans"

    def load(size, bold=False):
        return pygame.font.SysFont(names, size, bold=bold)

    FONTS["title"] = load(78, True)
    FONTS["big"] = load(54, True)
    FONTS["h1"] = load(30, True)
    FONTS["h2"] = load(24, True)
    FONTS["huge"] = load(230, True)
    FONTS["body"] = load(20)
    FONTS["small"] = load(16)
    FONTS["label"] = load(14)
    FONTS["value"] = load(26, True)
    FONTS["letter"] = load(40, True)
    FONTS["key"] = load(34, True)


def make_gradient(size, top, bottom):
    """Cria uma superfície com degradê vertical."""
    w, h = size
    surface = pygame.Surface(size)
    for y in range(h):
        t = y / (h - 1)
        color = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        pygame.draw.line(surface, color, (0, y), (w, y))
    return surface


def lerp_color(a, b, t):
    """Interpola linearmente entre duas cores (t de 0 a 1)."""
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def fmt_time(seconds):
    """Formata segundos como m:ss (ex.: 75 -> 1:15)."""
    seconds = int(seconds)
    return f"{seconds // 60}:{seconds % 60:02d}"


def fmt_date(iso):
    """Converte '2026-11-06' em '06/11/2026' (se falhar, devolve o texto original)."""
    try:
        year, month, day = iso.split("-")
        return f"{day}/{month}/{year}"
    except ValueError:
        return iso or "—"


def danger_color(t):
    """Verde -> amarelo -> vermelho conforme a letra se aproxima do chão."""
    if t < 0.5:
        return lerp_color(GOOD, WARN, t * 2)
    return lerp_color(WARN, BAD, (t - 0.5) * 2)


def draw_text(surface, text, font, color, **anchor):
    """Desenha texto posicionado por um anchor do Rect (center=, topleft=...)."""
    image = font.render(text, True, color)
    rect = image.get_rect(**anchor)
    surface.blit(image, rect)
    return rect


def wrap_text(text, font, max_width):
    """Quebra um texto em linhas que cabem em `max_width` pixels."""
    lines, current = [], ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if font.size(trial)[0] <= max_width:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_heart(surface, cx, cy, size, color):
    """Desenha um coraçãozinho (dois círculos + um triângulo)."""
    r = size / 4
    pygame.draw.circle(surface, color, (int(cx - r), int(cy)), int(r) + 1)
    pygame.draw.circle(surface, color, (int(cx + r), int(cy)), int(r) + 1)
    pygame.draw.polygon(
        surface,
        color,
        [
            (int(cx - 2 * r), int(cy + r * 0.2)),
            (int(cx + 2 * r), int(cy + r * 0.2)),
            (int(cx), int(cy + 2.4 * r)),
        ],
    )


# --------------------------------------------------------------------------
# Placar (persistente em scores.json)
# --------------------------------------------------------------------------
class ScoreBoard:
    """Guarda as melhores partidas de cada modo em um arquivo JSON.

    Cada partida registra: acertos, erros, nível, tempo (segundos) e data.
    O ranking é ordenado por acertos (mais), depois erros (menos) e tempo (menos).
    """

    def __init__(self, path=SCORES_FILE):
        self.path = Path(path)
        self.data = {mode: [] for mode in MODE_INFO}
        if not self.path.exists():
            legacy = Path(__file__).resolve().parents[1] / "scores.json"
            if legacy.exists() and legacy != self.path:
                try:
                    self.path.parent.mkdir(parents=True, exist_ok=True)
                    import shutil
                    shutil.copy2(legacy, self.path)
                except OSError:
                    pass
        self._load()

    def _load(self):
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return          # primeira execução ou arquivo corrompido: começa vazio
        if not isinstance(raw, dict):
            return
        for mode in self.data:
            entries = raw.get(mode, [])
            if not isinstance(entries, list):
                continue
            for entry in entries:
                clean = self._clean(entry)
                if clean:
                    self.data[mode].append(clean)
            self._sort(mode)

    @staticmethod
    def _clean(entry):
        """Valida uma partida lida do arquivo (devolve None se estiver inválida)."""
        try:
            level = entry.get("nivel")
            return {
                "acertos": int(entry["acertos"]),
                "erros": int(entry["erros"]),
                "nivel": None if level is None else int(level),
                "tempo": float(entry["tempo"]),
                "resultado": str(entry.get("resultado", "")),
                "adversario": str(entry.get("adversario", "")),
                "dificuldade": str(entry.get("dificuldade", "")),
                "jogadas": int(entry.get("jogadas", 0)),
                "data": str(entry.get("data", "")),
            }
        except (KeyError, TypeError, ValueError, AttributeError):
            return None

    def _sort(self, mode):
        self.data[mode].sort(key=(lambda e: (0 if e.get("resultado")=="Vitória" else 1 if e.get("resultado")=="Empate" else 2, -e["acertos"], e["tempo"])) if mode in ("checkers", "chess") else (lambda e: (-e["acertos"], e["erros"], e["tempo"])))
        del self.data[mode][MAX_SCORES:]

    def _save(self):
        """Grava JSON atomicamente: nunca sobrescreve um arquivo válido pela metade.

        Se a gravação falhar, a partida permanece em memória e a versão antiga
        em disco é preservada. O temporário fica no mesmo diretório para que
        os.replace funcione no mesmo volume do Windows.
        """
        temporary = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            payload = json.dumps(self.data, ensure_ascii=False, indent=2)
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=self.path.parent,
                prefix=".scores-", suffix=".tmp", delete=False
            ) as file:
                temporary = Path(file.name)
                file.write(payload)
                file.flush()
                os.fsync(file.fileno())
            os.replace(temporary, self.path)
        except OSError:
            pass  # Preserva comportamento antigo: sem permissão, jogo continua.
        finally:
            if temporary is not None:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    pass

    def add(self, mode, hits, errors, level, seconds):
        """Registra uma partida. Retorna a posição no ranking (1 = melhor) ou None."""
        entry = {
            "acertos": int(hits),
            "erros": int(errors),
            "nivel": None if level is None else int(level),
            "tempo": round(float(seconds), 1),
            "data": datetime.date.today().isoformat(),
        }
        self.data[mode].append(entry)
        self._sort(mode)
        self._save()
        for position, saved in enumerate(self.data[mode], start=1):
            if saved is entry:
                return position
        return None         # não entrou no top MAX_SCORES

    def add_match(self, mode, result, opponent, difficulty, moves, seconds):
        """Salva resultados de tabuleiro sem misturar vitórias a pontos arcade."""
        if mode not in ("checkers", "chess"):
            raise ValueError("Modo de partida inválido")
        entry = {"acertos": int(result == "Vitória"), "erros": int(result == "Derrota"),
                 "nivel": None, "tempo": round(float(seconds), 1),
                 "data": datetime.date.today().isoformat(), "resultado": result,
                 "adversario": opponent, "dificuldade": difficulty,
                 "jogadas": int(moves)}
        self.data[mode].append(entry)
        self._sort(mode)
        self._save()

    def stats(self, mode):
        matches = [e for e in self.data[mode] if e.get("resultado")]
        return {"total": len(matches), "vitorias": sum(e["resultado"] == "Vitória" for e in matches),
                "empates": sum(e["resultado"] == "Empate" for e in matches),
                "derrotas": sum(e["resultado"] == "Derrota" for e in matches)}

    def top(self, mode, count=None):
        return self.data[mode][:count]

    def best_hits(self, mode):
        entries = self.data[mode]
        return entries[0]["acertos"] if entries else 0


# --------------------------------------------------------------------------
# Classe base das telas
# --------------------------------------------------------------------------
# Estrelas do fundo (posições fixas) e vinheta nas bordas
_STAR_RNG = random.Random(7)
_STARS = [(_STAR_RNG.uniform(0, WIDTH), _STAR_RNG.uniform(0, HEIGHT), _STAR_RNG.choice((1, 1, 2)),
           _STAR_RNG.uniform(6, 22), _STAR_RNG.uniform(0.25, 0.8)) for _ in range(70)]
_VIGNETTE = {}


def _vignette():
    if "s" not in _VIGNETTE:
        surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for i in range(14):
            alpha = min(7 * (14 - i), 110)
            pygame.draw.rect(surf, (4, 5, 14, alpha), (i * 6, i * 4, WIDTH - i * 12, HEIGHT - i * 8),
                             width=7, border_radius=24)
        _VIGNETTE["s"] = surf
    return _VIGNETTE["s"]


class Scene:
    """Interface comum a todas as telas do programa."""

    def __init__(self):
        self.bg = make_gradient((WIDTH, HEIGHT), BG_TOP, BG_BOTTOM)
        self.fx = Effects((WIDTH, HEIGHT))     # partículas, textos flutuantes, tremida...

    def on_enter(self):
        """Chamado quando a cena se torna ativa."""

    def on_exit(self):
        """Chamado quando a cena deixa de ser ativa."""

    def handle_event(self, event):
        """Processa um evento. Retorna o nome da próxima cena (ou None)."""
        return None

    def update(self, dt):
        """Atualiza a lógica. dt = segundos desde o último quadro."""

    def draw_background(self, surface):
        """Degradê + estrelas que sobem devagar + vinheta nas bordas."""
        surface.blit(self.bg, (0, 0))
        t = pygame.time.get_ticks() / 1000.0
        for x, y, size, speed, bright in _STARS:
            yy = (y - t * speed) % HEIGHT
            color = lerp_color(BG_TOP, (150, 165, 215), bright * (0.55 + 0.45 * math.sin(t + x)))
            pygame.draw.circle(surface, color, (int(x), int(yy)), size)
        surface.blit(_vignette(), (0, 0))

    def draw(self, surface):
        """Desenha a cena."""
        self.draw_background(surface)


def draw_hud_panel(surface):
    """Barra superior dos minigames (painel com brilho sutil e linha de destaque)."""
    pygame.draw.rect(surface, (24, 29, 54), (0, 0, WIDTH, HUD_HEIGHT))
    pygame.draw.rect(surface, PANEL, (0, 0, WIDTH, HUD_HEIGHT // 2))
    pygame.draw.line(surface, PANEL_LINE, (0, HUD_HEIGHT), (WIDTH, HUD_HEIGHT), 2)
    pygame.draw.line(surface, (80, 90, 140), (0, 1), (WIDTH, 1), 1)


def draw_hud_stat(surface, index, count, label, value, color=WHITE):
    """Desenha um indicador (rótulo + valor) na coluna `index` de `count`."""
    cx = int(WIDTH * (index + 0.5) / count)
    draw_text(surface, label.upper(), FONTS["label"], MUTED, center=(cx, 17))
    draw_text(surface, str(value), FONTS["value"], color, center=(cx, 42))


def draw_result_panel(surface, heading, lines, footer, color=GOOD, height=360, heading_font="big"):
    """Painel central usado em pausa e fim de jogo. `lines` = [(texto, fonte, cor), ...]."""
    shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    shade.fill((8, 10, 22, 200))
    surface.blit(shade, (0, 0))
    panel = pygame.Rect(0, 0, 600, height)
    panel.center = (WIDTH // 2, HEIGHT // 2)
    draw_glow(surface, panel.center, 330, color)
    pygame.draw.rect(surface, PANEL, panel, border_radius=20)
    pygame.draw.rect(surface, color, panel, width=2, border_radius=20)
    draw_text(surface, heading, FONTS[heading_font], WHITE, center=(panel.centerx, panel.y + 55))
    y = panel.y + 120
    for text, font, line_color in lines:
        draw_text(surface, text, FONTS[font], line_color, center=(panel.centerx, y))
        y += 44 if font in ("h1", "h2") else 32
    draw_text(surface, footer, FONTS["small"], WHITE, center=(panel.centerx, panel.bottom - 32))


def result_lines(hits, errors, level, seconds, best, new_record, rank):
    """Linhas padrão do painel de fim de jogo."""
    lines = [
        (f"{hits} acertos  |  {errors} erros", "h1", GOOD),
        (f"Nível {level}   |   Tempo {fmt_time(seconds)}", "body", MUTED),
        (f"Recorde: {best}" + ("  (novo recorde!)" if new_record else ""), "body", WARN),
    ]
    if rank:
        lines.append((f"Posição no placar: #{rank}", "body", ACCENT))
    return lines
