"""Download the reviewed photo references, or verify the bundled image assets.

The manifest records the original source and its reuse terms; it does not
relicense third-party photography. Downloads preserve the supplied image bytes.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / 'frontend/src/data/photoReferences.json'
PUBLIC = ROOT / 'frontend/public'
PHOTOS = (PUBLIC / 'photos').resolve()


def asset_path(url):
    if not url.startswith('/photos/'):
        raise ValueError(f'Expected a bundled photo URL: {url}')
    path = (PUBLIC / url.lstrip('/')).resolve()
    if path.parent != PHOTOS:
        raise ValueError('Photo path must remain in frontend/public/photos')
    return path


def image_type(content):
    if content.startswith(b'\xff\xd8\xff'):
        return '.jpg'
    if content.startswith(b'\x89PNG\r\n\x1a\n'):
        return '.png'
    if content.startswith(b'RIFF') and content[8:12] == b'WEBP':
        return '.webp'
    return None


def download(item, refresh=()):
    slug, photo = item
    path = asset_path(photo['url'])
    if slug not in refresh and path.exists() and image_type(path.read_bytes()):
        return slug, photo, None
    if not photo.get('download_url'):
        return slug, photo, 'Original curated asset missing'
    try:
        with httpx.Client(follow_redirects=True, timeout=40, headers={'User-Agent': 'Bhatkanti/1.0 (tourism photo references)'}) as client:
            response = client.get(photo['download_url'])
            response.raise_for_status()
            extension = image_type(response.content)
            if not extension or not response.headers.get('content-type', '').startswith('image/'):
                raise ValueError('Source did not return a supported image')
            path = path.with_suffix(extension)
            path.write_bytes(response.content)
            photo['url'] = '/photos/' + path.name
            photo['bytes'] = len(response.content)
            return slug, photo, None
    except Exception as exc:
        return slug, photo, str(exc)


def check(manifest):
    failures = []
    for slug, photo in manifest['photos'].items():
        path = asset_path(photo['url'])
        if not path.exists() or not image_type(path.read_bytes()):
            failures.append(f'{slug}: missing or invalid asset')
        if not all(photo.get(key) for key in ('subject', 'source', 'author', 'license')):
            failures.append(f'{slug}: incomplete attribution')
    districts = json.loads((ROOT / 'data/geojson/maharashtra_districts.geojson').read_text(encoding='utf-8'))
    for feature in districts['features']:
        slug = feature['properties']['slug']
        if manifest['districts'].get(slug) not in manifest['photos']:
            failures.append(f'{slug}: missing district cover')
    for failure in failures:
        print(failure)
    print(f"{len(manifest['photos'])} photo references; {len(manifest['districts'])} district covers; {len(failures)} errors")
    return bool(failures)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Validate assets without network access')
    parser.add_argument('--refresh', nargs='*', default=[], metavar='SLUG', help='Redownload selected references after updating their source URLs')
    args = parser.parse_args()
    manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
    if not args.check:
        PHOTOS.mkdir(exist_ok=True)
        with ThreadPoolExecutor(max_workers=4) as pool:
            for slug, photo, error in pool.map(lambda item: download(item, args.refresh), manifest['photos'].items()):
                manifest['photos'][slug] = photo
                print(slug, error or 'ready', flush=True)
        MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    raise SystemExit(check(manifest))
