from pathlib import Path
import hashlib
import json
import os
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / 'profiles/us-02.21-ps5-13.60.json'
LOCK = ROOT / 'dependencies.lock.json'


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    temporary.replace(path)


def sha256(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def run(args, *, cwd=ROOT, capture=False, log=None, env=None, interactive=False):
    args = [str(arg) for arg in args]
    options = {'cwd': str(cwd), 'env': env}
    if os.name == 'nt' and not interactive:
        options['creationflags'] = subprocess.CREATE_NO_WINDOW
    if log:
        Path(log).parent.mkdir(parents=True, exist_ok=True)
        with Path(log).open('wb') as output:
            result = subprocess.run(args, stdout=output, stderr=subprocess.STDOUT, **options)
        if result.returncode:
            tail = Path(log).read_text(encoding='utf-8', errors='replace')[-5000:]
            raise RuntimeError(f'Falló {args[0]} (código {result.returncode}).\n{tail}\nRegistro: {log}')
        return result
    result = subprocess.run(args, stdout=subprocess.PIPE if capture else None,
                            stderr=subprocess.STDOUT if capture else None, **options)
    if result.returncode:
        detail = result.stdout.decode('utf-8', errors='replace')[-5000:] if capture else ''
        raise RuntimeError(f'Falló {args[0]} (código {result.returncode}). {detail}')
    return result.stdout.decode('utf-8', errors='replace').strip() if capture else result


def wsl(distro, *args, cwd=ROOT, capture=False, log=None, interactive=False):
    return run(['wsl', '-d', distro, '--cd', str(cwd), '--exec', *args],
               capture=capture, log=log, interactive=interactive)


def linux_path(path, distro):
    # Pass paths as arguments, including spaces and brackets; never interpolate shell text.
    return wsl(distro, 'wslpath', '-a', '-u', str(Path(path).resolve()), capture=True)


def profile():
    return read_json(PROFILE)


def environment(distro):
    result = os.environ.copy()
    result['RB4DX_WSL_DISTRO'] = distro
    result['PYTHONUTF8'] = '1'
    return result
