from pathlib import Path
import hashlib
import json
import shutil
import subprocess
ROOT=Path(__file__).resolve().parents[1]
source=ROOT/'static/fs.c';copy=ROOT/'static/verification/fs_under_test.c'
shutil.copyfile(source,copy)
assert copy.read_bytes()==source.read_bytes()
command=['wsl','-d',__import__('os').environ.get('RB4DX_WSL_DISTRO','Ubuntu'),'--cd',str(ROOT),'--']
subprocess.run(command+['clang-18','-O2','-fno-builtin','-std=c11','static/verification/check_fs.c',
                       '-o','static/verification/check_fs'],check=True)
p=subprocess.run(command+['./static/verification/check_fs'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
(ROOT/'static/verification/output.txt').write_bytes(p.stdout)
print(p.stdout.decode(errors='replace'))
p.check_returncode()
(ROOT/'static/fs-verification.json').write_text(json.dumps({'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
    'result':'passed','scope':'exact C filesystem logic with Linux syscall shim and injected short index write; not PS5 API execution'},indent=2))
