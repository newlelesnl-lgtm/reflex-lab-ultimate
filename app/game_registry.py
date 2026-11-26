"""Registro declarativo de jogos. Não importa módulos gráficos até instanciar cenas.

Para incluir um jogo novo, adicione um GameSpec aqui e o módulo em games/.
O registro conserva as IDs antigas usadas por scores.json.
"""
from dataclasses import dataclass
from importlib import import_module
from core.shared import MODE_INFO

@dataclass(frozen=True)
class GameSpec:
    key: str
    module: str
    scene_class: str
    description: str

SPECS = (
    GameSpec('aim', 'games.aim_trainer', 'AimScene', 'Clique nos alvos'),
    GameSpec('rain', 'games.chuva_letras', 'RainScene', 'Digite antes de cair'),
    GameSpec('words', 'games.digitacao', 'WordScene', 'Digite palavras'),
    GameSpec('trains', 'games.trens', 'TrainScene', 'Fases e infinito'),
    GameSpec('air', 'games.controle_aereo', 'AirScene', 'Guie aviões às pistas'),
    GameSpec('traffic', 'games.semaforos', 'TrafficScene', 'Controle os semáforos'),
    GameSpec('memory', 'games.memoria', 'MemoryScene', 'Repita sequências'),
    GameSpec('inspector', 'games.inspetor', 'InspectorScene', 'Compare os documentos'),
    GameSpec('metro', 'games.metro', 'MetroScene', 'Conecte estações'),
    GameSpec('builder', 'games.construtor_trilhos', 'BuilderScene', 'Monte rotas de trilhos'),
    GameSpec('checkers', 'games.damas', 'CheckersScene', 'Contra PC ou 2 pessoas'),
    GameSpec('chess', 'games.xadrez', 'ChessScene', 'Contra PC ou 2 pessoas'),
    GameSpec('snake', 'games.serpente', 'SnakeScene', 'Fases e modo infinito'),
    GameSpec('blocks', 'games.blocos', 'BlocksScene', 'Encaixe blocos e complete linhas'),
)

ORDER = tuple(spec.key for spec in SPECS)
DESCRIPTIONS = tuple(spec.description for spec in SPECS)
PAGE_COUNT = (len(SPECS) + 4) // 5


def validate_registry():
    if len(ORDER) != len(set(ORDER)):
        raise ValueError('Há identificadores duplicados no registro de jogos.')
    if set(ORDER) != set(MODE_INFO):
        raise ValueError('MODE_INFO e o registro de jogos devem ter as mesmas IDs.')


def create_game_scenes(scores):
    """Instancia cenas sob demanda após a inicialização do Pygame/fontes."""
    validate_registry()
    scenes = {}
    for spec in SPECS:
        module = import_module(spec.module)
        cls = getattr(module, spec.scene_class)
        scenes[spec.key] = cls(scores)
    return scenes
