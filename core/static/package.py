"""Build the staged update against the user's base, keeping the build log."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import xml.etree.ElementTree as ET
from datetime import datetime,timezone

ROOT=Path(__file__).resolve().parents[1]

def main():
    report=json.loads((ROOT/'static/build-report.json').read_text())
    assert report['two_builds_identical'] and (ROOT/'static/binary-audit.json').is_file()
    stage=ROOT/'staging/stock-update';project=ROOT/'staging/RB4DX-static.gp4'
    assert hashlib.sha256((stage/'eboot.bin').read_bytes()).hexdigest()==report['output_sha256']
    xml=ET.parse(project).getroot()
    assert xml.findtext('volume/volume_type')=='pkg_ps4_patch'
    package=xml.find('volume/package')
    base=(project.parent/package.attrib['app_path'].replace('\\','/')).resolve()
    expected_base=Path(json.loads((ROOT/'config.json').read_text())['base_pkg'])
    assert base==expected_base.resolve() and base.is_file()
    targets=[x.attrib['targ_path'] for x in xml.findall('files/file')]
    assert 'eboot.bin' in targets and sum(x.startswith('RB4DX/') for x in targets)==len(json.loads((ROOT/'stock/assets-manifest.json').read_text()))
    assert not any(x.endswith('keystone') or x.endswith('.gp4') for x in targets)
    tool=Path(json.loads((ROOT/'config.json').read_text())['packager'])
    dist=ROOT/'dist';dist.mkdir(exist_ok=True)
    tmp=ROOT/'staging/pkg-tmp';tmp.mkdir(exist_ok=True)
    command=[str(tool),'img_create','--no_progress_bar','--tmp_path',str(tmp),
             '--oformat','pkg','--delete_redundant_file',str(project),str(dist)]
    metadata={'command':command,'tool_sha256':hashlib.sha256(tool.read_bytes()).hexdigest(),
              'input_base':str(base),'static_eboot_sha256':report['output_sha256'],
              'asset_count':len(json.loads((ROOT/'stock/assets-manifest.json').read_text())),'status':'build started'}
    target=dist/'UP8802-CUSA02084_00-ROCKBAND4PS40000-A0221-V0100.pkg'
    if target.exists():
        archived=target.with_suffix('.pkg.previous-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
        assert target.resolve().parent==dist.resolve() and not archived.exists()
        target.rename(archived)
        metadata['previous_output_renamed_to']=str(archived)
    (ROOT/'static/package-status.json').write_text(json.dumps(metadata,indent=2))
    with (ROOT/'staging/img-create.log').open('wb') as log:
        p=subprocess.run(command,cwd=tool.parent,stdout=log,stderr=subprocess.STDOUT,
                         creationflags=0x08000000 if os.name=='nt' else 0)
    metadata['exit_code']=p.returncode
    metadata['status']='built; validation pending' if p.returncode==0 else 'build failed; see log'
    (ROOT/'static/package-status.json').write_text(json.dumps(metadata,indent=2))
    print(metadata['status'],flush=True)
    print((ROOT/'staging/img-create.log').read_text(errors='replace')[-10000:])
    p.check_returncode()

if __name__=='__main__':main()
