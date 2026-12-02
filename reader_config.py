"""Read-only configuration for source and frozen command-line installs."""
import configparser
import os
import sys
from pathlib import Path


def application_path(script):
    return Path(sys.executable if getattr(sys, 'frozen', False) else script).resolve()


def load_paths(app, explicit=None):
    """Return (INI path, path overrides); never read or write leaderboard settings."""
    app = Path(app)
    names = ('pinemhi.ini', 'pinread.ini') if app.stem.lower() == 'pinemhi' else ('pinread.ini',)
    ini = Path(explicit).expanduser().resolve() if explicit is not None else next(
        (app.parent / name for name in names if (app.parent / name).is_file()), None)
    if ini is None:
        return None, {}
    raw = ini.read_bytes()
    if raw.startswith((b'\xff\xfe', b'\xfe\xff')):
        text = raw.decode('utf-16')
    else:
        try:
            text = raw.decode('utf-8-sig')
        except UnicodeDecodeError:
            text = raw.decode('cp1252')
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    parser.read_string(text, source=str(ini))
    section = next((s for s in parser.sections() if s.lower() == 'paths'), None)
    paths = {}
    if section is not None:
        for key, name in (('vp', 'nvram'), ('upstream', 'py-pinmame-nvmaps')):
            value = parser.get(section, key, fallback='').strip().strip('"')
            if value:
                path = Path(os.path.expandvars(value)).expanduser()
                paths[name] = (ini.parent / path).resolve()
    return ini, paths
