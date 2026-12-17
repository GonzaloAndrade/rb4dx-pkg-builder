from datetime import datetime, timezone
from pathlib import Path
import json
import os
import shutil
import sys
import uuid
from .common import ROOT, LOCK, PROFILE, environment, linux_path, profile, read_json, run, sha256, wsl, write_json
from .inputs import stage_assets

NAME = 'UP8802-CUSA02084_00-ROCKBAND4PS40000-A0221-V0100.pkg'


def source_inventory():
    paths = [path for folder in ('rb4builder', 'core', 'patches', 'profiles')
             for path in (ROOT / folder).rglob('*')
             if path.is_file() and '__pycache__' not in path.parts]
    paths += [ROOT / name for name in ('builder.py', 'build.ps1', 'install.ps1',
                                      'requirements.txt', 'global.json', 'dependencies.lock.json')]
    return {path.relative_to(ROOT).as_posix(): sha256(path) for path in paths}


def assemble_workspace(work):
    shutil.copytree(ROOT / 'core', work)
    for folder in ('stock', 'staging/stock-update', 'dist', 'native/generated',
                   'static/generated', 'static/build1', 'static/build2'):
        (work / folder).mkdir(parents=True, exist_ok=True)
    for source, destination in (
        ('.cache/plugin/source', 'upstream/source'),
        ('.cache/plugin/include', 'upstream/include'),
        ('.cache/openorbis/include', 'tools/OpenOrbis/include'),
        ('.cache/oo-sdk/include', 'tools/oo-sdk/include'),
        ('.cache/pkgtool', 'bin/pkgtool'),
    ):
        shutil.copytree(ROOT / source, work / destination)
    shutil.copyfile(PROFILE, work / 'profile.json')


def build(values, evidence, distro='Ubuntu', compile_only=False):
    identity = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:8]
    work = ROOT / '.work' / identity
    state = {'id': identity, 'status': 'started', 'scope': 'local build; no console operations',
             'inputs': evidence, 'plugin_commit': profile()['plugin_commit']}
    print('Carpeta de trabajo: ' + str(work), flush=True)
    source_hashes = source_inventory()
    assemble_workspace(work)
    write_json(work / 'source-snapshot.json', source_hashes)
    env = environment(distro)

    def step(label, action):
        print('\n' + label, flush=True)
        state['current_step'] = label
        write_json(work / 'build-state.json', state)
        return action()

    def core(script):
        return run([sys.executable, work / script], cwd=work, env=env,
                   log=work / 'logs' / (Path(script).stem + '.log'))

    def pkg(*args):
        return wsl(distro, 'dotnet', 'bin/pkgtool/PkgTool.Local.dll', *args, cwd=work, capture=True)

    try:
        config = {name: str(path) for name, path in values.items()}
        config['update_linux'] = linux_path(values['update_pkg'], distro)
        config['base_linux'] = linux_path(values['base_pkg'], distro)
        write_json(work / 'config.json', config)
        manifest, selection = step('1/8 · Preparando la versión de assets de Deluxe seleccionada...',
                                   lambda: stage_assets(values['deluxe'], work / 'assets'))
        write_json(work / 'stock/assets-manifest.json', manifest)
        write_json(work / 'deluxe-selection.json', selection)
        if not selection['reference_assets_match']:
            print('Estos assets difieren de la versión probada: se registrarán como compatibilidad no comprobada.', flush=True)
        step('2/8 · Extrayendo y verificando el ejecutable original...',
             lambda: pkg('pkg_extractfile', config['update_linux'], 'eboot.bin', 'stock/eboot.bin'))
        if sha256(work / 'stock/eboot.bin') != profile()['eboot_sha256']:
            raise RuntimeError('El ejecutable no coincide con el perfil admitido.')
        core('inspect_eboot.py')
        if len(read_json(work / 'stock/inspection.json')['hooks']) != 19:
            raise RuntimeError('El conjunto de hooks no coincide con el perfil validado.')
        core('imports.py')
        step('3/8 · Comprobando el sistema de archivos y compilando dos ejecutables...',
             lambda: [core(script) for script in ('native/prepare_adapter.py', 'static/verify_fs.py',
                                                 'static/build.py', 'static/audit_binary.py')])
        compiled = read_json(work / 'static/build-report.json')
        state['eboot_sha256'] = compiled['output_sha256']
        state['two_builds_identical'] = compiled['two_builds_identical']
        if compiled['output_sha256'] != profile()['reference_eboot_sha256']:
            raise RuntimeError('El ejecutable compilado difiere del ejecutable de referencia. Conserva los registros y revisa las versiones del compilador; no se empaquetará un resultado distinto automáticamente.')
        if compile_only:
            state['status'] = 'compiled and statically audited; package not built'
            write_json(work / 'build-state.json', state)
            print('Compilación y auditoría completadas; no se generó un PKG.', flush=True)
            return work
        stage = work / 'staging/stock-update'
        step('4/8 · Extrayendo los archivos originales y conservando metadatos del juego...',
             lambda: core('static/recover_original.py'))
        metadata = stage / 'sce_sys'
        metadata.mkdir(exist_ok=True)
        run([values['packager'], 'img_extract', '--passcode', '0'*32,
             str(values['update_pkg']) + ':Sc0', metadata], cwd=values['packager'].parent,
            log=work / 'logs/extract-metadata.log')
        for required in ('param.sfo', 'nptitle.dat', 'npbind.dat', 'trophy/trophy00.trp'):
            if not (metadata / required).is_file():
                raise RuntimeError('Falta un metadato original del juego: ' + required)
        # Keep SDK-generated metadata outside the game staging tree. Do not feed it back as input.
        generated = work / 'stock/generated-metadata'
        generated.mkdir()
        for name in ('playgo-chunk.dat', 'playgo-chunk.sha', 'playgo-manifest.xml', 'psreserved.dat'):
            if (metadata / name).exists():
                (metadata / name).replace(generated / name)
        for name in ('PUBTOOLVER', 'PUBTOOLINFO'):
            pkg('sfo_deleteentry', 'staging/stock-update/sce_sys/param.sfo', name)
        shutil.copyfile(work / 'stock/eboot.bin', stage / 'eboot.bin')
        step('5/8 · Preparando el proyecto de actualización contra la base 01.00...',
             lambda: [core(script) for script in ('static/stage_package.py', 'static/fix_playgo.py')])
        step('6/8 · Construyendo el PKG completo; esta etapa puede tardar varios minutos...',
             lambda: core('static/package.py'))
        step('7/8 · Restaurando el vínculo original de trofeos y verificando el paquete...',
             lambda: [core(script) for script in ('static/restore_npbind.py', 'static/verify_package.py')])
        verification = read_json(work / 'static/package-verification.json')
        tool_versions = read_json(ROOT / '.cache/setup.json')
        if source_inventory() != source_hashes:
            raise RuntimeError('Los fuentes del constructor cambiaron durante la ejecución. El paquete queda en .work y no se publica en dist.')
        report = {'builder_version': '0.1.0', 'id': identity, 'inputs': evidence,
                  'deluxe': selection, 'compiled_plugin_commit': profile()['plugin_commit'],
                  'dependency_lock_sha256': sha256(LOCK), 'tools': tool_versions,
                  'source_file_sha256': source_hashes, 'executable': compiled,
                  'package': {key: value for key, value in verification.items() if key != 'path'},
                  'console_test': 'not installed or tested for this generated package',
                  'reference_hardware_validation': profile()['hardware_validation'],
                  'previous_hardware_validation': profile().get('previous_hardware_validation')}
        destination = ROOT / 'dist' / identity
        destination.mkdir(parents=True, exist_ok=False)
        step('8/8 · Guardando el PKG verificado y su informe...',
             lambda: shutil.move(str(work / 'dist' / NAME), str(destination / NAME)))
        write_json(destination / 'build-report.json', report)
        (destination / 'SHA256SUMS.txt').write_text(verification['sha256'] + '  ' + NAME + '\n', encoding='utf-8')
        (destination / 'INSTALL.txt').write_text(
            'PKG generated and verified locally; not installed by this program.\n'
            '1. Close RB4 and disable RB4DX PRX autoload entries.\n'
            '2. Back up your save data and /data/RB4DX, and keep your working update.\n'
            '3. Install this PKG as an update for CUSA02084, keeping the base game and DLC.\n'
            '4. Check the Deluxe logo and options, and play a full song through the results screen.\n'
            'The integrated code is the commit pinned in build-report.json; the assets are those selected.\n', encoding='utf-8')
        state.update(status='verified package generated', output=str(destination))
        write_json(work / 'build-state.json', state)
        write_json(ROOT / '.work/latest.json', {'work': str(work), 'output': str(destination)})
        print('\nListo. PKG e informe: ' + str(destination), flush=True)
        return destination
    except Exception as error:
        state.update(status='failed', error=str(error))
        write_json(work / 'build-state.json', state)
        raise
