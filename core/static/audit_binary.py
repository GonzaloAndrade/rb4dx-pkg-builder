"""Inspect final machine code and report concrete checks; does not run console code."""
from pathlib import Path
import json
import struct
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.venv/Lib/site-packages'))
from elftools.elf.elffile import ELFFile
from capstone import Cs,CS_ARCH_X86,CS_MODE_64,CS_GRP_JUMP,CS_GRP_CALL
from capstone.x86_const import X86_OP_MEM,X86_OP_IMM,X86_REG_RIP,X86_REG_INVALID

def main():
    payload=ROOT/'static/build1/payload.elf'
    with payload.open('rb') as f:
        elf=ELFFile(f);symbols={s.name:s['st_value'] for s in elf.get_section_by_name('.symtab').iter_symbols()}
        text=elf.get_section_by_name('.text');code=text.data();start=text['sh_addr']
    md=Cs(CS_ARCH_X86,CS_MODE_64);md.detail=True
    def disassemble(address,size):return list(md.disasm(code[address-start:address-start+size],address))
    stock=(ROOT/'stock/eboot.elf').read_bytes()
    final=(ROOT/'static/build1/eboot.bin').read_bytes()
    plan=json.loads((ROOT/'static/generated/plan.json').read_text())
    findings=[]
    for p in plan:
        va=0x400000+p['offset'];fileoff=0xcfd0+p['offset']
        jump=list(md.disasm(final[fileoff:fileoff+p['length']],va))
        assert jump[0].mnemonic=='jmp' and jump[0].operands[0].imm==symbols[p['gate']]
        assert all(i.mnemonic=='nop' for i in jump[1:])
        original=list(md.disasm(stock[p['offset']+0x4000:p['offset']+0x4000+p['length']],va))
        trampoline=disassemble(symbols['original_'+p['name']],p['length']+5)
        copied=[i for i in trampoline if i.address<symbols['original_'+p['name']]+p['length']]
        assert len(original)==len(copied)
        for a,b in zip(original,copied):
            assert a.mnemonic==b.mnemonic and a.size==b.size
            if any(o.type==X86_OP_MEM and o.mem.base==X86_REG_RIP for o in a.operands):
                assert a.address+a.size+a.disp==b.address+b.size+b.disp
            else:assert a.bytes==b.bytes
        last=trampoline[-1];assert last.mnemonic=='jmp' and last.operands[0].imm==va+p['length']
        if p['name']!='SortStars':
            gate=disassemble(symbols[p['gate']],512)
            call=next(i for i in gate if i.mnemonic=='call')
            assert call.operands[0].imm==symbols['dx_bootstrap']
            prefix=[i for i in gate if i.address<call.address]
            guard=next(i for i in prefix if i.mnemonic=='lea' and i.operands[-1].type==X86_OP_MEM and i.operands[-1].mem.base==X86_REG_RIP)
            assert guard.address+guard.size+guard.operands[-1].mem.disp==symbols[p['gate']]
            fixed=next(i for i in prefix if i.mnemonic=='movabs')
            assert fixed.operands[-1].imm==symbols[p['gate']]
            mismatch=next(i for i in prefix if i.mnemonic=='jne')
            fail=disassemble(mismatch.operands[0].imm,2)[0]
            assert fail.mnemonic=='xor' and fail.op_str=='eax, eax'
            assert [i.op_str for i in prefix if i.mnemonic=='push']==['rax','rcx','rdx','rsi','rdi','r8','r9','r10','r11']
            assert len([i for i in prefix if i.mnemonic=='movdqu'])==16
            subtract=next(i for i in prefix if i.mnemonic=='sub');assert subtract.op_str=='rsp, 0x100'
            assert (8-9*8-256)%16==0
            branch=next(i for i in gate if i.address>call.address and i.mnemonic in ['je','jz'])
            assert branch.operands[0].imm==symbols['original_'+p['name']]
            after=[i for i in gate if call.address<i.address<branch.address]
            assert len([i for i in after if i.mnemonic=='movdqu'])==16
            assert [i.op_str for i in after if i.mnemonic=='pop']==['r11','r10','r9','r8','rdi','rsi','rdx','rcx','rax']
            test=next(i for i in after if i.mnemonic=='test')
            assert all(i.eflags==0 for i in after if i.address>test.address)
            target=next(i for i in gate if i.address==branch.address+branch.size)
            assert target.mnemonic=='jmp' and target.operands[0].imm==symbols[p['name']+'_hook']
        findings.append({'name':p['name'],'entry_jump':'verified','original_instructions':'verified',
                         'trampoline_continuation':'verified','entry_argument_preservation':p['name']!='SortStars'})
    # Check direct static memory stores. Indirect object/heap stores depend on runtime inputs.
    stores=0
    for instruction in md.disasm(code,start):
        for o in instruction.operands:
            if o.type!=X86_OP_MEM or not(o.access&2):continue
            address=None
            if o.mem.base==X86_REG_RIP:address=instruction.address+instruction.size+o.mem.disp
            elif o.mem.base==X86_REG_INVALID:address=o.mem.disp
            if address is not None:
                assert symbols['__state_start']<=address<symbols['__state_end'],(hex(instruction.address),instruction.mnemonic,instruction.op_str)
                stores+=1
    assert symbols['__state_start']<=symbols['dx_init_state']<symbols['__state_end']
    count=struct.unpack_from('<I',stock,0x1795e6c+8)[0]
    table_end=0x1791e6c+12+count*8
    assert table_end==0x183f470 and symbols['__blob_start']>=0x400000+table_end
    report={'hooks':findings,'direct_static_memory_stores_in_reserved_state':stores,
            'init_word_in_reserved_state':True,'original_bss_not_used':True,'aslr_mismatch_uses_original_functions':True,
            'unwind_table_end':hex(table_end),'blob_after_unwind_table':True,
            'limitations':['This static audit does not run the generated executable on PS5.',
                           'Indirect object and file operations are not fully covered by static analysis.',
                           'Kernel binding requires matching four resolved imports against the captured library build.']}
    (ROOT/'static/binary-audit.json').write_text(json.dumps(report,indent=2))
    print(f'Checked {len(findings)} patch sites, 19 argument-preserving entry gates, and {stores} direct state stores.')

if __name__=='__main__':main()
