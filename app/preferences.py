"""Small JSON preferences, no SQL. Portable when folder is writable."""
import json
import os
import sys
import tempfile
from pathlib import Path


def data_directory():
    if getattr(sys,'frozen',False):
        base=Path(sys.executable).resolve().parent
    else:
        base=Path(__file__).resolve().parents[1]
    target=base/'data'
    try:
        target.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryFile(dir=target):pass
        return target
    except OSError:
        fallback=Path(os.environ.get('LOCALAPPDATA') or Path.home())/'ReflexLabUltimate'
        fallback.mkdir(parents=True,exist_ok=True)
        return fallback

def load_settings():
    try:
        raw=json.loads((data_directory()/'settings.json').read_text(encoding='utf8'))
        return {'muted':bool(raw.get('muted',False)),'fullscreen':bool(raw.get('fullscreen',True))}
    except (OSError,ValueError,TypeError,AttributeError):
        return {'muted':False,'fullscreen':True}

def save_settings(settings):
    path=data_directory()/'settings.json'
    temporary=None
    try:
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf8',dir=path.parent,delete=False,prefix='.settings-',suffix='.tmp') as fp:
            temporary=Path(fp.name)
            json.dump(settings,fp,indent=2)
            fp.flush();os.fsync(fp.fileno())
        os.replace(temporary,path)
    except OSError:
        pass
    finally:
        if temporary:
            try:temporary.unlink(missing_ok=True)
            except OSError:pass
