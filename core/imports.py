import base64
import hashlib
import json
from pathlib import Path
import struct

ROOT=Path(__file__).resolve().parent

def nid(name):
    digest=hashlib.sha1(name.encode()+bytes.fromhex('518D64A635DED8C1E6B039B1C3E55230')).digest()
    return base64.b64encode(digest[:8][::-1]).decode().rstrip('=').replace('/','-')

def imports():
    d=(ROOT/'stock/eboot.elf').read_bytes()
    ph=[struct.unpack_from('<IIQQQQQQ',d,64+56*i) for i in range(struct.unpack_from('<H',d,56)[0])]
    dyn=next(p for p in ph if p[0]==2)
    tags=dict(struct.iter_unpack('<QQ',d[dyn[2]:dyn[2]+dyn[5]]))
    dl=next(p for p in ph if p[0]==0x61000000)[2]
    strings=d[dl+tags[0x61000035]:dl+tags[0x61000035]+tags[0x61000037]]
    symtab=d[dl+tags[0x61000039]:dl+tags[0x61000039]+tags[0x6100003f]]
    symbols=[]
    for name,info,other,section,value,size in struct.iter_unpack('<IBBHQQ',symtab):
        symbols.append(strings[name:].split(b'\x00')[0].decode())
    result={}
    for offset,info,addend in struct.iter_unpack('<QQq',d[dl+tags[0x61000029]:dl+tags[0x61000029]+tags[0x6100002d]]):
        result[symbols[info>>32].split('#')[0]]=offset
    return result

if __name__=='__main__':
    names='sceKernelMprotect sceKernelMmap sceKernelOpen sceKernelClose sceKernelRead sceKernelWrite sceKernelLseek sceKernelStat sceKernelFsync sceKernelRename sceKernelMkdir sceKernelRmdir sceKernelUnlink sceKernelHasNeoMode sceKernelUsleep memcpy memset memmove strlen strcmp strncmp strcpy strcat snprintf sprintf vsnprintf vsprintf sscanf atof fopen fclose putc malloc free open close read write lseek stat'.split()
    im=imports()
    result={n:im[nid(n)] for n in names if nid(n) in im}
    (ROOT/'stock/imports.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    print('missing:',[n for n in names if n not in result])
