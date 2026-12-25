"""Optional, local-first cover lookup for the library and iPhone build."""
import json
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).parent
CATALOG = 'https://raw.githubusercontent.com/blawar/titledb/master/US.en.json'
CDN = re.compile(r'https://img-eshop\.cdn\.nintendo\.net/i/[a-fA-F0-9]{64}\.jpg')


def download(url, dest, limit, timeout):
    subprocess.run(['curl', '-q', '-fsS', '--connect-timeout', '5',
                    '--max-time', str(timeout), '--max-filesize', str(limit),
                    '--output', str(dest), url], check=True)


def lookup(tid, cache):
    for index in (ROOT / 'icons.json', cache / 'catalog.json'):
        if index.exists():
            try:
                url = json.loads(index.read_text()).get(tid)
                if isinstance(url, str) and CDN.fullmatch(url):
                    return url
            except (ValueError, AttributeError):
                continue
    if index.exists() and time.time() - index.stat().st_mtime < 7 * 86400:
        return None
    print('Checking TitleDB for missing artwork…', flush=True)
    with tempfile.TemporaryDirectory(dir=cache) as folder:
        raw = Path(folder) / 'titles.json'
        download(CATALOG, raw, 160_000_000, 60)
        titles = json.loads(raw.read_bytes())
        icons = {g['id'].upper(): g['iconUrl'] for g in titles.values()
                 if isinstance(g, dict) and isinstance(g.get('id'), str)
                 and CDN.fullmatch(str(g.get('iconUrl')))}
        if not icons:
            raise ValueError('Empty artwork catalog')
        raw.write_text(json.dumps(icons))
        raw.replace(index)
        return icons.get(tid)


def local_art(src):
    updates = [p for p in src.glob('updates/*') if p.name.isdecimal()]
    for folder in [*sorted(updates, key=lambda p: int(p.name), reverse=True), src, src / 'base']:
        for name in ('icon.png', 'icon.jpg', 'icon.jpeg', 'AppIcon.png'):
            if (folder / name).is_file():
                return folder / name
        for directory in (folder / 'control/Acd_1', folder / 'control', folder):
            for icon in sorted(directory.glob('icon_*.dat')):
                if icon.is_file():
                    return icon


def fallback(src, tid):
    tid = tid.upper()
    if not re.fullmatch('[0-9A-F]{16}', tid):
        return []
    try:
        cache = ROOT / 'Icons'
        cache.mkdir(exist_ok=True)
        path = cache / (tid + '.jpg')
        source = local_art(src)
        if not source and path.exists():
            try:
                with Image.open(path) as image:
                    image.load()
                return ['--fallback-icon', str(path)]
            except (OSError, ValueError):
                pass
        with tempfile.TemporaryDirectory(dir=cache) as folder:
            if not source:
                if os.getenv('NX_ARTWORK_OFFLINE') == '1':
                    return []
                url = lookup(tid, cache)
                if not url:
                    print('No artwork match for', tid)
                    return []
                source = Path(folder) / 'download'
                download(url, source, 8_000_000, 15)
            temp = Path(folder) / 'icon.jpg'
            with Image.open(source, formats=['JPEG', 'PNG']) as image:
                if max(image.size) > 8192:
                    raise ValueError('Artwork dimensions too large')
                image.thumbnail((1024, 1024))
                image.convert('RGB').save(temp, quality=95)
            temp.replace(path)
        print('Game artwork cached:', path)
        return ['--fallback-icon', str(path)]
    except Exception as error:
        print('Artwork unavailable:', error)
        return []
