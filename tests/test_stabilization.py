"""Regressão da fase 1: pode rodar mesmo sem abrir janela do Pygame."""
import ast
import importlib
import json
from pathlib import Path
import sys
import types

ROOT = Path(__file__).resolve().parents[1]


def load_shared():
    # Pygame é opcional nos testes de persistência, pois a classe não o utiliza.
    try:
        import pygame  # noqa: F401
    except ImportError:
        sys.modules.setdefault('pygame', types.ModuleType('pygame'))
    sys.path.insert(0, str(ROOT))
    return importlib.import_module('core.shared')


def test_all_python_files_compile():
    for path in ROOT.rglob('*.py'):
        compile(path.read_bytes(), str(path), 'exec')


def test_expected_games_and_scene_contract():
    expected = {
        'aim_trainer', 'chuva_letras', 'digitacao', 'trens', 'controle_aereo',
        'semaforos', 'memoria', 'inspetor', 'metro', 'construtor_trilhos',
        'damas', 'xadrez', 'serpente', 'blocos',
    }
    for game in expected:
        path = ROOT / 'games' / f'{game}.py'
        assert path.is_file(), f'Módulo ausente: {game}'
        tree = ast.parse(path.read_text(encoding='utf-8'))
        assert any(isinstance(node, ast.ClassDef) and node.name.endswith('Scene')
                   for node in tree.body), f'Cena ausente: {game}'


def test_json_round_trip_preserves_match_metadata(tmp_path):
    shared = load_shared()
    path = tmp_path / 'scores.json'
    board = shared.ScoreBoard(path)
    board.add_match('checkers', 'Vitória', 'Computador', 'Broken', 73, 194.5)
    board.add_match('chess', 'Empate', 'Pessoa', '', 41, 220.0)
    restored = shared.ScoreBoard(path)
    assert restored.stats('checkers')['vitorias'] == 1
    assert restored.stats('chess')['empates'] == 1
    assert restored.top('checkers')[0]['jogadas'] == 73
    assert restored.top('checkers')[0]['dificuldade'] == 'Broken'
    assert restored.top('chess')[0]['adversario'] == 'Pessoa'
    assert json.loads(path.read_text(encoding='utf-8'))['checkers'][0]['jogadas'] == 73
    assert not list(tmp_path.glob('.scores-*.tmp'))


def test_legacy_scores_remain_readable(tmp_path):
    shared = load_shared()
    path = tmp_path / 'scores.json'
    path.write_text(json.dumps({'aim': [{'acertos': 22, 'erros': 2,
        'nivel': 5, 'tempo': 10.0, 'data': '2026-01-01'}]}), encoding='utf-8')
    restored = shared.ScoreBoard(path)
    assert restored.best_hits('aim') == 22
    assert restored.top('aim')[0]['jogadas'] == 0


def test_atomic_write_failure_preserves_old_file(tmp_path, monkeypatch):
    shared = load_shared()
    path = tmp_path / 'scores.json'
    initial = '{"original":"sem alteração"}'
    path.write_text(initial, encoding='utf-8')
    board = shared.ScoreBoard(path)
    def fail_replace(*args):
        raise OSError('Falha simulada antes de substituir')
    monkeypatch.setattr(shared.os, 'replace', fail_replace)
    board.add('aim', 10, 1, 1, 5)
    assert path.read_text(encoding='utf-8') == initial
    assert not list(tmp_path.glob('.scores-*.tmp'))
