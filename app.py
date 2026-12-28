#!/usr/bin/env python3
"""MIDXEMPIRE compiled — ALL-FOLDER launcher (home / /storage kahin bhi chalega)."""
import hashlib
import json
import os
import shutil
import sys

DATA_FILES = ('accounts.json', 'proxies.txt', 'map_config.json',
              'likes_stats.json', '.gen_progress.json', 'time_config.json',
              'like_config.json', 'maps_played.json', 'follow_config.json')
SYNC_BACK = ('accounts.json', 'map_config.json', 'likes_stats.json',
             '.gen_progress.json', 'time_config.json', 'like_config.json',
             'maps_played.json', 'follow_config.json')


def _root():
    return os.path.dirname(os.path.abspath(__file__))


def _sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


def _sync_in(cache):
    """Root folder ke data files → cache (taaki modules wahi padhein)."""
    for f in DATA_FILES:
        src = os.path.join(_root(), f)
        if os.path.isfile(src):
            try:
                shutil.copy2(src, os.path.join(cache, f))
            except Exception:
                pass


def _sync_out(cache):
    """Cache ke data files → root folder (GEN results wapas dikhne ke liye)."""
    for f in SYNC_BACK:
        src = os.path.join(cache, f)
        if os.path.isfile(src):
            try:
                shutil.copy2(src, os.path.join(_root(), f))
            except Exception:
                pass


def main():
    from midx_guard import verify, ensure_requirements
    manifest, cache = verify()
    ensure_requirements()
    _sync_in(cache)
    sys.path.insert(0, cache)
    os.environ['MIDX_ROOT'] = _root()
    os.chdir(cache)
    import midx_app
    try:
        midx_app.main()
    finally:
        _sync_out(cache)
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print('\n  Stopped.')
        raise SystemExit(130)
    except Exception as exc:
        print('  Startup error: ' + str(exc), file=sys.stderr)
        raise SystemExit(1)
