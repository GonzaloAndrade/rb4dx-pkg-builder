from pathlib import Path, PurePosixPath
import hashlib
import json
import os
import shutil
import stat
import zipfile
from .common import ROOT, LOCK, profile, read_json, sha256


def normalized(name):
    name = name.replace('\\', '/')
    parts = PurePosixPath(name).parts
    reserved = {'CON', 'PRN', 'AUX', 'NUL', *(f'COM{i}' for i in range(1, 10)),
                *(f'LPT{i}' for i in range(1, 10))}
    if not parts or name.startswith('/') or any(
        p in {'.', '..'} or ':' in p or p.rstrip(' .') != p or
        p.split('.')[0].upper() in reserved for p in parts
    ):
        raise ValueError('Ruta inválida en Deluxe: ' + name)
    return '/'.join(parts)


def bundle_files(source):
    """Yield (relative bundle name, opener, size); validate all paths before extraction."""
    source = Path(source)
    if source.is_dir():
        for item in sorted(source.rglob('*')):
            attributes = getattr(item.lstat(), 'st_file_attributes', 0)
            if item.is_symlink() or attributes & 0x400:
                raise ValueError('Deluxe contiene un enlace: ' + str(item))
            if item.is_file():
                yield normalized(item.relative_to(source).as_posix()), item.open, item.stat().st_size
    else:
        if source.suffix.lower() != '.zip':
            raise ValueError('Deluxe debe ser una carpeta o un ZIP que contenga RB4DX; un PRX solo no basta.')
        with zipfile.ZipFile(source) as archive:
            entries = []
            for item in archive.infolist():
                name = normalized(item.filename.rstrip('/'))
                if stat.S_ISLNK(item.external_attr >> 16):
                    raise ValueError('El ZIP de Deluxe contiene un enlace: ' + name)
                if item.flag_bits & 1:
                    raise ValueError('El ZIP de Deluxe está cifrado.')
                if not item.is_dir():
                    entries.append((name, item))
            if len(entries) > 20000 or sum(item.file_size for _, item in entries) > 4 * 1024**3:
                raise ValueError('El ZIP supera los límites previstos para un paquete de assets de Deluxe.')
            for name, item in entries:
                yield name, lambda mode='rb', entry=item: archive.open(entry), item.file_size


def asset_prefix(names):
    marker = 'ps4/config/rb_config.dta_dta_ps4'
    candidates = [name[:-len(marker)] for name in names if name.endswith(marker)]
    candidates = [prefix for prefix in candidates if prefix == '' or prefix.rstrip('/').split('/')[-1] == 'RB4DX']
    if len(candidates) != 1:
        raise ValueError('No encuentro una única carpeta RB4DX completa. Selecciona el ZIP completo de Deluxe o GoldHEN/RB4DX; la carpeta hen no contiene los assets.')
    return candidates[0]


def inspect_bundle(source):
    entries = []
    seen = set()
    plugin_hashes = []
    for name, opener, size in bundle_files(source):
        if name.casefold() in seen:
            raise ValueError('Rutas duplicadas en Deluxe: ' + name)
        seen.add(name.casefold())
        if name.rsplit('/', 1)[-1].casefold() == 'rb4dx-plugin.prx':
            with opener('rb') as stream:
                plugin_hashes.append(hashlib.file_digest(stream, 'sha256').hexdigest())
        entries.append((name, size))
    prefix = asset_prefix([name for name, _ in entries])
    assets = [(name[len(prefix):], size) for name, size in entries if name.startswith(prefix)]
    if not any(name.startswith('ps4/dx/') for name, _ in assets):
        raise ValueError('La carpeta RB4DX no contiene los menús ps4/dx de Deluxe.')
    expected_plugin = profile()['plugin_prx_sha256']
    if any(value != expected_plugin for value in plugin_hashes):
        raise ValueError('Este paquete trae otro RB4DX-Plugin.prx. El adaptador actual solo admite el plugin fijado en el perfil; no puede integrar automáticamente código de otra revisión.')
    return {'prefix': prefix, 'asset_count': len(assets), 'asset_bytes': sum(size for _, size in assets),
            'bundled_plugin_sha256': plugin_hashes,
            'plugin_evidence': 'reference PRX matched' if plugin_hashes else 'assets only; required plugin revision not established by the bundle'}


def stage_assets(source, destination):
    if destination.exists() and any(destination.iterdir()):
        raise ValueError('El destino de assets debe estar vacío para no mezclar versiones de Deluxe.')
    selection = inspect_bundle(source)
    manifest = {}
    for name, opener, size in bundle_files(source):
        if not name.startswith(selection['prefix']):
            continue
        relative = name[len(selection['prefix']):]
        if not relative:
            continue
        target = destination / Path(*PurePosixPath(relative).parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        with opener('rb') as stream, target.open('wb') as output:
            shutil.copyfileobj(stream, output, 1024 * 1024)
        if target.stat().st_size != size:
            raise ValueError('El tamaño de un asset cambió durante la copia: ' + relative)
        manifest[relative] = {'size': size, 'sha256': sha256(target)}
    digest = hashlib.sha256(json.dumps(manifest, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    selection['manifest_sha256'] = digest
    selection['reference_assets_match'] = digest == profile()['known_assets_manifest_sha256']
    return manifest, selection


def resolve_inputs(base=None, update=None, deluxe=None, packager=None):
    packager = packager or os.environ.get('RB4DX_PACKAGER') or ROOT / 'inputs/tools/orbis-pub-cmd.exe'
    values = {'base_pkg': Path(base or ROOT / 'inputs/base.pkg').resolve(),
              'update_pkg': Path(update or ROOT / 'inputs/update.pkg').resolve(),
              'deluxe': Path(deluxe or ROOT / 'inputs/RB4DX-PS4.zip').resolve(),
              'packager': Path(packager).resolve()}
    if values['packager'].is_dir():
        values['packager'] /= 'orbis-pub-cmd.exe'
    if not values['deluxe'].exists() and deluxe is None:
        legacy_zip = ROOT / 'inputs/Deluxe.zip'
        asset_folder = ROOT / 'inputs/RB4DX'
        if legacy_zip.is_file():
            values['deluxe'] = legacy_zip.resolve()
        elif asset_folder.is_dir():
            values['deluxe'] = asset_folder.resolve()
    for label, path in values.items():
        if not path.exists() or (label != 'deluxe' and not path.is_file()):
            raise ValueError(f'Falta {label}: {path}. Consulta el paso de archivos del README.')
    if values['base_pkg'] == values['update_pkg']:
        raise ValueError('La base 01.00 y el update 02.21 deben ser archivos distintos.')
    if any(path.is_relative_to(ROOT / '.work') or path.is_relative_to(ROOT / 'dist') for path in values.values()):
        raise ValueError('Los inputs no pueden estar dentro de .work o dist; usa inputs o una carpeta externa.')
    return values


def preflight(values):
    expected = profile()
    evidence = {}
    for key, version in (('base_pkg', '01.00'), ('update_pkg', '02.21')):
        path = values[key]
        print(f'Comprobando Rock Band 4 {version}: {path.name}...', flush=True)
        with path.open('rb') as stream:
            header = stream.read(0x438)
        if len(header) < 0x438 or header[:4] != b'\x7fCNT' or header[0x40:0x64].decode(errors='replace') != expected['content_id']:
            raise ValueError(f'{path.name} no es un PKG de la edición US CUSA02084 esperada.')
        digest = sha256(path)
        if digest != expected[key + '_sha256']:
            raise ValueError(f'La huella de {key} no está soportada por este perfil. SHA256 recibido: {digest}. No se modifica el archivo; consulta docs/COMPATIBILITY.md.')
        evidence[key] = {'size': path.stat().st_size, 'sha256': digest}
    digest = sha256(values['packager'])
    if digest != read_json(LOCK)['packager_sha256']:
        raise ValueError('El empaquetador no coincide con la versión 3.87 validada. Consulta docs/COMPATIBILITY.md.')
    evidence['packager_sha256'] = digest
    evidence['deluxe'] = inspect_bundle(values['deluxe'])
    if shutil.disk_usage(ROOT).free < 60 * 1024**3:
        raise ValueError('Se necesitan al menos 60 GiB libres para una compilación nueva; se recomiendan 80 GiB.')
    return evidence
