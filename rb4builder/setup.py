from pathlib import Path, PurePosixPath
import hashlib
import os
import shutil
import sys
import tarfile
import urllib.request
from .common import ROOT, LOCK, read_json, run, sha256, wsl, write_json


def checkout(name, source):
    target = ROOT / '.cache' / name
    if not (target / '.git').exists():
        target.mkdir(parents=True, exist_ok=True)
        if any(target.iterdir()):
            raise RuntimeError(f'La carpeta de dependencia no está vacía: {target}')
        run(['git', 'init', str(target)], capture=True)
        run(['git', '-C', target, 'config', 'core.autocrlf', 'false'], capture=True)
        run(['git', '-C', target, 'config', 'core.longpaths', 'true'], capture=True)
        run(['git', '-C', target, 'remote', 'add', 'origin', source['url']], capture=True)
        if name == 'openorbis':
            run(['git', '-C', target, 'sparse-checkout', 'set', 'include'], capture=True)
        run(['git', '-C', target, 'fetch', '--filter=blob:none', '--depth', '1', 'origin', source['commit']])
        run(['git', '-C', target, 'checkout', '--detach', 'FETCH_HEAD'], capture=True)
    actual = run(['git', '-C', target, 'rev-parse', 'HEAD'], capture=True)
    if actual != source['commit']:
        raise RuntimeError(f'Commit inesperado en {target}; conserva esa carpeta y vuelve a preparar la caché.')
    dirty = run(['git', '-C', target, 'status', '--porcelain', '--untracked-files=no'], capture=True)
    if name != 'liborbispkg' and dirty:
        raise RuntimeError(f'Hay cambios locales en la dependencia {name}:\n{dirty}')
    return target


def sysroot(spec):
    cache = ROOT / '.cache'
    cache.mkdir(exist_ok=True)
    archive = cache / 'toolchain-llvm-18.tar.gz'
    if not archive.is_file() or sha256(archive) != spec['sha256']:
        partial = archive.with_name(archive.name + '.part')
        print('Descargando headers de OpenOrbis v0.5.4 (~159 MB)...', flush=True)
        request = urllib.request.Request(spec['url'], headers={'User-Agent': 'RB4DX-Static-Builder/0.1'})
        with urllib.request.urlopen(request, timeout=60) as response, partial.open('wb') as output:
            shutil.copyfileobj(response, output, 1024 * 1024)
        if sha256(partial) != spec['sha256']:
            raise RuntimeError('La descarga de OpenOrbis no coincide con su SHA256 fijado.')
        partial.replace(archive)
    destination = cache / 'oo-sdk'
    marker = destination / '.source-sha256'
    if marker.is_file() and marker.read_text().strip() == spec['sha256']:
        return destination
    destination.mkdir(exist_ok=True)
    with tarfile.open(archive, 'r:gz') as source:
        for member in source:
            if not member.name.startswith(spec['prefix']):
                continue
            relative = PurePosixPath(member.name[len(spec['prefix']):])
            if relative.is_absolute() or '..' in relative.parts or '\\' in str(relative):
                raise RuntimeError('Ruta inesperada en el archivo de OpenOrbis.')
            if member.isdir():
                continue
            if not member.isfile():
                raise RuntimeError('Los headers de OpenOrbis contienen un enlace inesperado.')
            target = destination / 'include' / Path(*relative.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            with source.extractfile(member) as stream, target.open('wb') as output:
                shutil.copyfileobj(stream, output)
    if not (destination / 'include/stdio.h').is_file():
        raise RuntimeError('El sysroot no contiene stdio.h.')
    marker.write_text(spec['sha256'] + '\n')
    return destination


def install(distro='Ubuntu', skip_system_packages=False):
    if os.name != 'nt':
        raise RuntimeError('Esta versión del generador se ejecuta en Windows con Ubuntu WSL.')
    if sys.version_info < (3, 11):
        raise RuntimeError('Necesitas Python 3.11 o posterior.')
    if not shutil.which('git'):
        raise RuntimeError('Instala Git para Windows y vuelve a abrir PowerShell.')
    wsl(distro, 'true', capture=True)
    if not skip_system_packages:
        print('Preparando compiladores y .NET 8 en WSL (sudo puede pedir tu contraseña)...', flush=True)
        wsl(distro, 'sudo', 'apt-get', 'update', interactive=True)
        wsl(distro, 'sudo', 'apt-get', 'install', '-y', 'clang-18', 'lld-18', 'dotnet-sdk-8.0', interactive=True)
    versions = {name: wsl(distro, executable, '--version', capture=True)
                for name, executable in (('clang', 'clang-18'), ('lld', 'ld.lld-18'), ('dotnet', 'dotnet'))}
    if '18.' not in versions['clang'].splitlines()[0]:
        raise RuntimeError('El compilador debe ser Clang 18.')
    if not versions['dotnet'].startswith('8.'):
        raise RuntimeError('Selecciona un SDK .NET 8 en WSL; se encontró ' + versions['dotnet'])
    lock = read_json(LOCK)
    for name, source in lock['repositories'].items():
        print(f'Preparando {name} en {source["commit"][:12]}...', flush=True)
        checkout(name, source)
    library = ROOT / '.cache/liborbispkg'
    patch = ROOT / 'patches/liborbispkg.patch'
    try:
        run(['git', '-C', library, 'apply', '--check', patch], capture=True)
    except RuntimeError:
        run(['git', '-C', library, 'apply', '--reverse', '--check', patch], capture=True)
    else:
        run(['git', '-C', library, 'apply', patch], capture=True)
    # Refuse unrelated tracked changes even if our patch itself was already applied.
    changed = run(['git', '-C', library, 'diff', '--name-only'], capture=True).splitlines()
    if set(changed) != {'LibOrbisPkg/PFS/PFSCReader.cs', 'PkgTool/Program.cs'}:
        raise RuntimeError('Cambios inesperados en la copia de LibOrbisPkg.')
    for name, expected in lock['local_overlay_text_sha256'].items():
        text = (library / name).read_text(encoding='utf-8')
        if hashlib.sha256(text.encode('utf-8')).hexdigest() != expected:
            raise RuntimeError('El contenido de la dependencia modificada no coincide: ' + name)
    shutil.copyfile(ROOT / 'patches/PkgTool.Local.csproj', library / 'PkgTool.Local.csproj')
    sysroot(lock['sysroot'])
    output = ROOT / '.cache/pkgtool'
    output.mkdir(exist_ok=True)
    wsl(distro, 'dotnet', 'build', 'PkgTool.Local.csproj', '-c', 'Release', '-o', '../pkgtool',
        '--nologo', '-v', 'quiet', '/p:WarningLevel=0', cwd=library,
        log=ROOT / '.cache/setup-dotnet.log')
    write_json(ROOT / '.cache/setup.json', {'distro': distro, 'versions': versions,
               'dependencies_lock_sha256': sha256(LOCK),
               'liborbispkg_patch_sha256': sha256(patch)})
    print('Dependencias preparadas. No se ha instalado nada en la consola.', flush=True)
