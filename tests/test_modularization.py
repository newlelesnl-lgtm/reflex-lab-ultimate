"""Testes sem janela, áudio ou dependência de pygame instalado."""
import ast
from pathlib import Path
from app.scene_manager import SceneManager

ROOT = Path(__file__).resolve().parents[1]


def test_registry_has_14_unique_entries():
    tree=ast.parse((ROOT/'app/game_registry.py').read_text(encoding='utf-8'))
    entries=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='GameSpec']
    assert len(entries)==14
    keys=[n.args[0].value for n in entries]
    assert len(keys)==len(set(keys))
    assert set(keys)=={'aim','rain','words','trains','air','traffic','memory','inspector','metro','builder','checkers','chess','snake','blocks'}
    for node in entries:
        module=node.args[1].value
        assert (ROOT/(module.replace('.','/')+'.py')).is_file()


class FakeScene:
    def __init__(self, name, events):
        self.name=name;self.events=events;self.destination=None
    def on_enter(self):self.events.append((self.name,'enter'))
    def on_exit(self):self.events.append((self.name,'exit'))
    def handle_event(self,event):return self.destination
    def update(self,dt):self.events.append((self.name,'update'))
    def draw(self,surface):self.events.append((self.name,'draw'))


def test_scene_lifecycle_and_unknown_destination():
    events=[];a=FakeScene('menu',events);b=FakeScene('aim',events)
    mgr=SceneManager({'menu':a,'aim':b})
    assert events==[('menu','enter')]
    a.destination='nonexistent'
    assert mgr.handle_event(None) is True
    assert mgr.name=='menu'
    a.destination='aim'
    assert mgr.handle_event(None) is True
    assert mgr.name=='aim'
    mgr.update(0.01);mgr.draw(None)
    mgr.close();mgr.close()
    assert events==[('menu','enter'),('menu','exit'),('aim','enter'),('aim','update'),('aim','draw'),('aim','exit')]


def test_quit_does_not_enter_another_scene():
    events=[];a=FakeScene('menu',events)
    mgr=SceneManager({'menu':a})
    a.destination='quit'
    assert mgr.handle_event(None) is False
    mgr.close()
    assert events==[('menu','enter'),('menu','exit')]


def test_main_is_thin_entry_point():
    source=(ROOT/'main.py').read_text(encoding='utf-8')
    assert 'from app.runtime import main' in source
    assert 'from games.' not in source
