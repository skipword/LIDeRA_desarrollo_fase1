"""Instala una vez los WOFF2 de Google Fonts en static/lidera/fonts.

Los archivos no se sirven desde Google durante la navegación.
Uso: python scripts/descargar_fuentes.py [--check]
"""
import argparse
from pathlib import Path
import re
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT / 'static' / 'lidera' / 'fonts'
FONTS = [
    ('Newsreader', 'normal', 400, 'newsreader-400.woff2'),
    ('Newsreader', 'normal', 500, 'newsreader-500.woff2'),
    ('Newsreader', 'normal', 600, 'newsreader-600.woff2'),
    ('Newsreader', 'italic', 400, 'newsreader-italic-400.woff2'),
    ('Inter', 'normal', 400, 'inter-400.woff2'),
    ('Inter', 'normal', 500, 'inter-500.woff2'),
    ('Inter', 'normal', 600, 'inter-600.woff2'),
    ('Inter', 'normal', 700, 'inter-700.woff2'),
    ('IBM Plex Mono', 'normal', 400, 'ibmplexmono-400.woff2'),
    ('IBM Plex Mono', 'normal', 500, 'ibmplexmono-500.woff2'),
]
LICENSES = {
    'newsreader-OFL.txt': 'https://raw.githubusercontent.com/google/fonts/main/ofl/newsreader/OFL.txt',
    'inter-OFL.txt': 'https://raw.githubusercontent.com/google/fonts/main/ofl/inter/OFL.txt',
    'ibmplexmono-OFL.txt': 'https://raw.githubusercontent.com/google/fonts/main/ofl/ibmplexmono/OFL.txt',
}
CHROME_UA = (
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
    'AppleWebKit/537.36 (KHTML, like Gecko) '
    'Chrome/131.0.0.0 Safari/537.36'
)


def download(url):
    with urlopen(Request(url, headers={'User-Agent': CHROME_UA}), timeout=30) as response:
        return response.read()


def font_url(family, style, weight):
    if style == 'italic':
        param = f'{family}:ital,wght@1,{weight}'
    else:
        param = f'{family}:wght@{weight}'
    stylesheet = 'https://fonts.googleapis.com/css2?' + urlencode({'family': param, 'display': 'swap'})
    css = download(stylesheet).decode('utf-8')
    # Google Fonts devuelve subconjuntos separados. Elegimos latin para español.
    pairs = re.findall(r'/\*\s*([^*]+?)\s*\*/\s*@font-face\s*\{([^}]+)\}', css, re.S)
    latin = [body for name, body in pairs if name.strip() == 'latin']
    if not latin:
        raise RuntimeError(f'No se encontró el subconjunto latin para {family}, {weight}.')
    src = re.search(r'src:\s*url\([\'\"]?([^\)\'\"]+)', latin[0])
    if not src:
        raise RuntimeError('El CSS de Google Fonts no contiene la URL de la fuente.')
    return src.group(1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true', help='Valida archivos ya descargados')
    args = parser.parse_args()
    DEST.mkdir(parents=True, exist_ok=True)
    for family, style, weight, filename in FONTS:
        target = DEST / filename
        if args.check:
            if not target.is_file() or target.read_bytes()[:4] != b'wOF2':
                raise SystemExit(f'Falta o no es WOFF2: {target}')
            print(f'OK {filename}')
            continue
        if target.is_file() and target.read_bytes()[:4] == b'wOF2':
            print(f'Ya existe: {filename}')
            continue
        print(f'Descargando {family} {weight} {style}...')
        data = download(font_url(family, style, weight))
        if data[:4] != b'wOF2':
            raise RuntimeError(f'La respuesta para {filename} no es WOFF2.')
        temp = target.with_suffix('.tmp')
        temp.write_bytes(data)
        temp.replace(target)
        print(f'Guardada: {target.relative_to(ROOT)} ({len(data)} bytes)')
    licenses_dir = DEST / 'licenses'
    licenses_dir.mkdir(exist_ok=True)
    for filename, url in LICENSES.items():
        license_path = licenses_dir / filename
        if args.check:
            if not license_path.is_file() or 'SIL OPEN FONT LICENSE' not in license_path.read_text(encoding='utf-8').upper():
                raise SystemExit(f'Falta licencia OFL: {license_path}')
            continue
        if not license_path.exists():
            content = download(url)
            if b'SIL OPEN FONT LICENSE' not in content.upper():
                raise RuntimeError(f'No se reconoció la licencia: {filename}')
            license_path.write_bytes(content)
            print(f'Licencia guardada: {filename}')
    print('Fuentes locales y licencias verificadas.')


if __name__ == '__main__':
    main()
