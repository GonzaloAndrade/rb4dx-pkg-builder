"""Read-only inspection of the user's stock SELF; writes analysis artifacts only."""
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / '.venv/Lib/site-packages'))
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

def inspect():
    data = (ROOT / 'stock/eboot.bin').read_bytes()
    elf_at = data.index(b'\x7fELF')
    phoff = struct.unpack_from('<Q', data, elf_at + 32)[0]
    phnum = struct.unpack_from('<H', data, elf_at + 56)[0]
    ph = [struct.unpack_from('<IIQQQQQQ', data, elf_at + phoff + 56*i) for i in range(phnum)]
    entries = [struct.unpack_from('<QQQQ', data, 32+32*i) for i in range(struct.unpack_from('<H', data, 24)[0])]
    mapped = {}
    for flags, offset, size, unpacked in entries:
        if flags & 0x800:
            assert size == unpacked, 'Compressed SELF needs a different reader'
            index = flags >> 20
            assert ph[index][5] == unpacked
            mapped[index] = (offset, size)
    elf = bytearray(max(p[2]+p[5] for p in ph))
    elf[:64+56*phnum] = data[elf_at:elf_at+64+56*phnum]
    for index, (offset, size) in mapped.items():
        elf[ph[index][2]:ph[index][2]+size] = data[offset:offset+size]
    (ROOT / 'stock/eboot.elf').write_bytes(elf)
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    def read_va(va, size):
        for p in ph:
            if p[0] == 1 and p[3] <= va < p[3]+p[5]:
                return bytes(elf[p[2]+va-p[3]:p[2]+va-p[3]+size])
        raise ValueError(hex(va))
    def disasm(va, size=160):
        return '\n'.join(f'{i.address:08x}  {i.bytes.hex():24} {i.mnemonic} {i.op_str}' for i in md.disasm(read_va(va, size), va))
    hooks = {}
    functions = {}
    for source in (ROOT / 'upstream/source').glob('*.c'):
        text = re.sub(r'/\*.*?\*/|//[^\n]*', '', source.read_text(), flags=re.S)
        addresses = {n:int(a,16) for n,a in re.findall(r'(\w+)\s*=\s*\(void\*\)\(base_address\s*\+\s*(0x[0-9a-f]+)\)', text)}
        functions.update(addresses)
        for name in re.findall(r'(?<!\w)HOOK\((\w+)\)', text):
            if name in addresses:
                hooks[name] = addresses[name]
    report = []
    for name, address in functions.items():
        report += [f'\n{name} @ {address:#x}' + (' [HOOK]' if name in hooks else ''), disasm(address)]
    code = read_va(0, ph[0][5])
    caves = [(m.start(),m.end()-m.start()) for m in re.finditer(b'\x00{256,}',code)]
    report += ['\nZERO RUNS IN EXECUTABLE SEGMENT', str(sorted(caves,key=lambda x:-x[1])[:30])]
    for name in ['SetGameOver','GameRestart','ApplyCameraShake','RBMetaStateGoto']:
        address = functions[name]
        sites=[]
        for match in re.finditer(b'\xe8', code):
            pos=match.start()
            if pos+5 <= len(code) and pos+5+struct.unpack_from('<i',code,pos+1)[0] == address:
                sites.append(pos)
        report += [f'\n{name} possible call sites: '+str([hex(s) for s in sites])]
        for site in sites[:8]:
            report += [disasm(max(0,site-48),90)]
    (ROOT / 'stock/disassembly.txt').write_text('\n'.join(report))
    result = {'self_sha256':hashlib.sha256(data).hexdigest(), 'hooks':hooks,
              'functions':functions,'program_headers':ph,'self_segments':entries,
              'zero_runs':sorted(caves,key=lambda x:-x[1])[:30]}
    (ROOT / 'stock/inspection.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({'self_sha256':result['self_sha256'],'hooks':len(hooks),'zero_runs':result['zero_runs'][:6]},indent=2))

if __name__ == '__main__':
    inspect()
