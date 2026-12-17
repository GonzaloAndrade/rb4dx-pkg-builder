"""Preserve the 29 logical chunks required by this exact US base package."""
from pathlib import Path
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
path=ROOT/'staging/RB4DX-static.gp4'
tree=ET.parse(path);root=tree.getroot();info=root.find('volume/chunk_info')
info.set('chunk_count','29')
chunks=info.find('chunks');chunks.clear()
for i in range(29):ET.SubElement(chunks,'chunk',{'id':str(i),'layer_no':'0','label':f'Chunk #{i}'})
scenario=info.find('scenarios/scenario');scenario.text='0-28';scenario.set('initial_chunk_count','18')
for file in root.findall('files/file'):file.set('chunks','0-28')
files=root.find('files')
managed={'sce_sys/about/right.sprx','sce_sys/app/playgo-chunk.dat','sce_sys/origin-deltainfo.dat',
         'sce_sys/icon0.dds','sce_sys/pic0.dds','sce_sys/pic1.dds','sce_sys/pronunciation.sig','sce_sys/npbind.dat',
         'sce_discmap.plt','sce_discmap_patch.plt'}
for file in list(files):
    if file.attrib.get('targ_path') in managed:files.remove(file)
sysdir=next((d for d in root.findall('rootdir/dir') if d.attrib.get('targ_name')=='sce_sys'),None)
if sysdir is not None:
    for directory in list(sysdir):
        if directory.attrib.get('targ_name') in ['about','app']:sysdir.remove(directory)
ET.indent(tree,space='  ');tree.write(path,encoding='utf-8',xml_declaration=True)
print('GP4 preserves 29 logical chunks; full local installation contains all file data.')
