"""Compiled MIDXEMPIRE checks (not tamper-proof)."""
import hashlib
import importlib
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
ALLOWED_PREFIXES = {
    Path('/data/data/com.termux/files/usr'),
    Path('/data/user/0/ai.antigem/files/usr'),
}
MODULES = {
    'requests': 'requests',
    'urllib3': 'urllib3',
    'pycryptodome': 'Crypto',
    'pysocks': 'socks',
}
DATA_FILES = ('accounts.json', 'proxies.txt', 'map_config.json',
              'likes_stats.json', '.gen_progress.json', 'time_config.json',
              'like_config.json', 'maps_played.json', 'follow_config.json')


def _sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


def cache_dir():
    manifest = json.loads((ROOT / 'manifest.json').read_text(encoding='utf-8'))
    key = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()[:16]
    home = os.environ.get('HOME') or os.path.expanduser('~')
    path = os.path.join(home, '.midx_cache', key)
    os.makedirs(path, exist_ok=True)
    return path


def verify():
    prefix = Path(os.environ.get('PREFIX', '')).resolve() if os.environ.get('PREFIX') else None
    if not prefix or not any(prefix == p for p in ALLOWED_PREFIXES):
        raise RuntimeError('Ye program Termux/native app me hi chalega.')
    manifest = json.loads((ROOT / 'manifest.json').read_text(encoding='utf-8'))
    cache = cache_dir()
    for name, expected in manifest.items():
        src = ROOT / name
        dst = Path(cache) / name
        if not src.is_file() or _sha(src) != expected:
            raise RuntimeError('Compiled module missing or modified: ' + name)
        if not dst.is_file() or _sha(dst) != expected:
            shutil.copy2(src, dst)
    return manifest, cache


def _version_ok(name):
    for candidate in (name, name.lower()):
        try:
            importlib.metadata.version(candidate)
            return True
        except Exception:
            continue
    return False


def missing_requirements():
    missing = []
    for raw in (ROOT / 'requirements.txt').read_text(encoding='utf-8').splitlines():
        name = raw.strip()
        if not name or name.startswith('#'):
            continue
        canonical = name.split('==')[0].split('>=')[0].strip().lower()
        if canonical not in MODULES:
            raise ValueError('Unsupported requirement entry: ' + name)
        spec = None
        if _version_ok(name) or _version_ok(canonical):
            try:
                spec = importlib.util.find_spec(MODULES[canonical])
            except (ImportError, ModuleNotFoundError, ValueError):
                spec = None
        if spec is None:
            missing.append(canonical)
    return missing


def ensure_requirements():
    missing = missing_requirements()
    if not missing:
        return
    print('  Missing requirements: ' + ', '.join(missing), flush=True)
    print('  Auto-installing...', flush=True)
    try:
        subprocess.run([sys.executable, '-m', 'pip', 'install',
                        '-r', str(ROOT / 'requirements.txt')], check=True)
    except Exception:
        if os.path.exists('/data/data/com.termux'):
            try:
                import pip  # noqa
            except Exception:
                os.system('pkg install -y python-pip 2>/dev/null')
            for m in missing:
                if m == 'pycryptodome':
                    os.system('pkg install -y python-pycryptodome 2>/dev/null')
                elif m == 'requests':
                    os.system('pkg install -y python-requests 2>/dev/null')
                else:
                    os.system(f'pkg install -y python-{m} 2>/dev/null')
        else:
            subprocess.run([sys.executable, '-m', 'pip', 'install'] + missing, check=True)
    importlib.invalidate_caches()
    missing = missing_requirements()
    if missing:
        raise RuntimeError('Requirements still unavailable: ' + ', '.join(missing))
