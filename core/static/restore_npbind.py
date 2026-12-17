"""Keep the matching game's original NP title/trophy binding in SDK-built updates."""
from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[1]
NAME='UP8802-CUSA02084_00-ROCKBAND4PS40000-A0221-V0100.pkg'

def wsl(*args):
    return subprocess.check_output(['wsl','-d',__import__('os').environ.get('RB4DX_WSL_DISTRO','Ubuntu'),'--cd',str(ROOT),'--exec',*args],stderr=subprocess.STDOUT)

def main():
    tool=['dotnet','bin/pkgtool/PkgTool.Local.dll']
    original=json.loads((ROOT/'config.json').read_text())['update_linux']
    entries=wsl(*tool,'pkg_listentries',original).decode()
    indexes={line.split()[-1]:line.split()[3] for line in entries.splitlines() if line.startswith('0x')}
    for label,filename in [('NPBIND_DAT','npbind.dat'),('NPTITLE_DAT','nptitle.dat')]:
        wsl(*tool,'pkg_extractentry','--passcode','0'*32,original,indexes[label],'stock/'+filename)
    binding=(ROOT/'stock/npbind.dat').read_bytes()
    assert len(binding)==532 and binding[:4]==bytes.fromhex('d294a018')
    assert hashlib.sha1(binding[:-20]).digest()==binding[-20:]
    assert b'NPWR09056_00' in binding
    current_entries=wsl(*tool,'pkg_listentries','dist/'+NAME).decode()
    current_index=next(line.split()[3] for line in current_entries.splitlines() if line.rstrip().endswith('NPBIND_DAT'))
    wsl(*tool,'pkg_extractentry','--passcode','0'*32,'dist/'+NAME,current_index,'staging/current-npbind.dat')
    current=(ROOT/'staging/current-npbind.dat').read_bytes()
    if current==binding:
        print('Original NP binding already present and SHA1 footer verified')
        return
    assert not any(current),'Refusing to replace an unrecognized nonempty NP binding'
    result=wsl(*tool,'pkg_restorenpbind','dist/'+NAME,'stock/npbind.dat')
    report=json.loads(result)
    (ROOT/'static/npbind-build-repair.json').write_text(json.dumps(report,indent=2))
    print('Restored original NP binding and outer metadata digests; package validation follows',flush=True)

if __name__=='__main__':main()
