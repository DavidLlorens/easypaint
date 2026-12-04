import importlib
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / 'src'

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

mods = []
for path in sorted(SRC.rglob('*.py')):
    if path.name == '__init__.py':
        rel = path.relative_to(SRC)
        if rel.parts[:-1]:
            module = '.'.join(rel.with_suffix('').parts)
        else:
            module = rel.with_suffix('').name
    else:
        rel = path.relative_to(SRC)
        module = '.'.join(rel.with_suffix('').parts)
    mods.append(module)

print("mods:", mods)
failed = []
for module in mods:
    try:
        importlib.import_module(module)
    except Exception as exc:  # pragma: no cover - diagnostic script
        failed.append((module, type(exc).__name__, str(exc)))

print(f'mods_checked={len(mods)}')
print(f'failed_imports={len(failed)}')
for module, exc_type, msg in failed:
    print(f'{module}: {exc_type}: {msg}')

if failed:
    raise SystemExit(1)
