"""Regras de Damas e efeitos visuais: rodam sem abrir janela do Pygame."""
import importlib
import random
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _import(name):
    try:
        import pygame  # noqa: F401
    except ImportError:
        sys.modules.setdefault('pygame', types.ModuleType('pygame'))
    sys.path.insert(0, str(ROOT))
    return importlib.import_module(name)


def _empty_board():
    return [[0] * 8 for _ in range(8)]


def test_capture_through_promotion_row_continues():
    """Um homem que chega à última fileira capturando e ainda pode capturar continua a jogada."""
    dm = _import('games.damas')
    b = _empty_board()
    b[2][1], b[1][2], b[1][4] = 1, -1, -1
    moves = dm.possible(b, 1)
    assert len(moves) == 1
    assert moves[0][0] == [(2, 1), (0, 3), (2, 5)] and len(moves[0][1]) == 2


def test_initial_position_has_seven_moves():
    dm = _import('games.damas')
    assert len(dm.possible(dm.initial(), 1)) == 7


def test_no_piece_is_captured_twice_in_one_move():
    dm = _import('games.damas')
    rnd = random.Random(11)
    for _ in range(300):
        b = _empty_board()
        for _ in range(rnd.randint(4, 14)):
            r, c = rnd.randrange(8), rnd.randrange(8)
            if (r + c) % 2:
                b[r][c] = rnd.choice((-2, -1, 1, 2))
        for turn in (1, -1):
            for path, caps in dm.possible(b, turn):
                assert len(set(caps)) == len(caps)
                assert all(b[r][c] * turn < 0 for r, c in caps)


def test_effects_expire_and_shake_decays():
    fx = _import('core.fx').Effects()
    fx.burst(10, 10, (255, 0, 0), count=10)
    fx.text(5, 5, '+1', (0, 255, 0))
    fx.shake(8)
    assert len(fx.particles) == 10 and len(fx.texts) == 1
    for _ in range(200):
        fx.update(0.05)
    assert fx.particles == [] and fx.texts == [] and fx.offset() == (0, 0)
    fx.burst(0, 0, (1, 2, 3), count=10)
    fx.clear()
    assert fx.particles == []
