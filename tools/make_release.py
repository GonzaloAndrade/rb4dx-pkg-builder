"""Create a deterministic source ZIP from an allowlist, excluding all local build data."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
TOP_FILES = ('README.md', 'LICENSE', 'LICENSE-GPL-3.0.txt', 'THIRD_PARTY.md',
             '.gitignore', '.gitattributes', 'requirements.txt', 'global.json',
             'dependencies.lock.json', 'builder.py', 'build.ps1', 'install.ps1')
FOLDERS = ('core', 'rb4builder', 'patches', 'profiles', 'docs', 'tests', 'tools')
FORBIDDEN = {'.pkg', '.prx', '.sprx', '.elf', '.bin', '.exe', '.dll', '.zip', '.7z', '.log', '.pyc'}


def export(destination=None):
    destination = Path(destination or ROOT.parent / 'rb4dx-pkg-builder-0.1.0-source.zip').resolve()
    if destination.suffix.lower() != '.zip' or destination.is_relative_to(ROOT):
        raise ValueError('La distribución debe ser un ZIP fuera de la carpeta del proyecto.')
    if destination.exists():
        with zipfile.ZipFile(destination) as existing:
            required = {'rb4dx-pkg-builder/README.md', 'rb4dx-pkg-builder/SOURCE-SHA256SUMS.txt'}
            if not required.issubset(existing.namelist()):
                raise ValueError('El archivo de salida ya existe y no es una distribución de este proyecto.')
    files = [ROOT / name for name in TOP_FILES] + [ROOT / 'inputs/README.md']
    files += [path for folder in FOLDERS for path in (ROOT / folder).rglob('*')
              if path.is_file() and '__pycache__' not in path.parts]
    files = sorted(files, key=lambda path: path.relative_to(ROOT).as_posix())
    payloads = {}
    for path in files:
        relative = path.relative_to(ROOT).as_posix()
        if path.is_symlink():
            raise ValueError('No se publican enlaces: ' + relative)
        if path.suffix.lower() in FORBIDDEN or any(part in {'stock', 'staging', 'generated', 'build1', 'build2', '.git'} for part in path.relative_to(ROOT).parts):
            raise ValueError('Archivo no publicable dentro de las carpetas de fuentes: ' + relative)
        data = path.read_bytes()
        if re.search(rb'[A-Za-z]:[\\/]+Users[\\/]+[^\\/\s]+', data) or re.search(rb'\b192\.168\.\d{1,3}\.\d{1,3}\b', data):
            raise ValueError('Referencia al entorno privado detectada en: ' + relative)
        payloads[relative] = data
    manifest = ''.join(hashlib.sha256(data).hexdigest() + '  ' + name + '\n'
                       for name, data in payloads.items()).encode('utf-8')
    payloads['SOURCE-SHA256SUMS.txt'] = manifest
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.name + '.part')
    with zipfile.ZipFile(temporary, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in payloads.items():
            entry = zipfile.ZipInfo('rb4dx-pkg-builder/' + name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data)
    temporary.replace(destination)
    with destination.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    report = {'path': str(destination), 'files': len(payloads), 'size': destination.stat().st_size, 'sha256': digest}
    print(json.dumps(report, indent=2))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output')
    export(parser.parse_args().output)
