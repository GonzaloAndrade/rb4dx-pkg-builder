"""Build a local static derivative of the user's exact executable, with bounded patches."""
from pathlib import Path
import hashlib
import json
import struct
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.venv/Lib/site-packages'))
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'native'))
from imports import imports,nid
from prepare_adapter import replace_function
from capstone import Cs,CS_ARCH_X86,CS_MODE_64,CS_GRP_JUMP,CS_GRP_CALL
from capstone.x86_const import X86_OP_MEM,X86_REG_RIP
from elftools.elf.elffile import ELFFile

BASE=0x400000
CAVE_START=BASE+0x183f480
CAVE_END=BASE+0x18db408
EXPECTED='5aa24d05aff60f87dbf6f4275bfab6ed97ce9de050c684dc1b09d5bc7336672f'

def wsl(*args):
    subprocess.run(['wsl','-d',__import__('os').environ.get('RB4DX_WSL_DISTRO','Ubuntu'),'--cd',str(ROOT),'--exec',*args],check=True)

def kernel_symbols(path):
    data=path.read_bytes()
    ph=[struct.unpack_from('<IIQQQQQQ',data,64+56*i) for i in range(struct.unpack_from('<H',data,56)[0])]
    def offset(va):
        return next(p[2]+va-p[3] for p in ph if p[0]==1 and p[3]<=va<p[3]+p[5])
    dyn=next(p for p in ph if p[0]==2)
    tags=dict(struct.iter_unpack('<QQ',data[dyn[2]:dyn[2]+dyn[5]]))
    st=offset(tags[5]);strings=data[st:st+tags[10]];sy=offset(tags[6]);result={}
    for name,info,other,section,value,size in struct.iter_unpack('<IBBHQQ',data[sy:sy+tags[0x6100003f]]):
        if section:result[strings[name:].split(b'\0')[0].decode().split('#')[0]]=value
    return result

def prepare():
    gen=ROOT/'static/generated';gen.mkdir(exist_ok=True)
    for file in (ROOT/'native/generated').glob('*.c'):
        text=file.read_text()
        if file.name=='main.c':
            text=replace_function(text,'NewFile_hook','void *NewFile_hook(const char *path, FileMode mode) { return dx_game_file(path, mode); }')
        if file.name=='plugin_common.c':
            text=replace_function(text,'file_exists','bool file_exists(const char *path) { return dx_exists(path); }')
            text+='''
static unsigned plugin_vars_lock;
static void vars_lock(void){while(__atomic_exchange_n(&plugin_vars_lock,1,__ATOMIC_ACQUIRE))__asm__ volatile("pause");}
static void vars_unlock(void){__atomic_store_n(&plugin_vars_lock,0,__ATOMIC_RELEASE);}
'''
            text='static void vars_lock(void);\nstatic void vars_unlock(void);\n'+text
            text=replace_function(text,'set_plugin_var','''void set_plugin_var(const char *name,int value) {
    if(!name || strlen(name)>=sizeof(variables[0].name))return;
    vars_lock();
    for(int i=0;i<num_vars && i<100;i++)if(!strcmp(variables[i].name,name)){variables[i].value=value;vars_unlock();return;}
    if(num_vars<100){strcpy(variables[num_vars].name,name);variables[num_vars].value=value;num_vars++;}
    vars_unlock();
}''')
            text=replace_function(text,'get_plugin_var','''int get_plugin_var(const char *name) {
    int value=0;vars_lock();for(int i=0;i<num_vars && i<100;i++)if(!strcmp(variables[i].name,name)){value=variables[i].value;break;}vars_unlock();return value;
}''')
            text=replace_function(text,'set_plugin_symvar','''void set_plugin_symvar(const char *name,Symbol value) {
    if(!name || strlen(name)>=sizeof(symvariables[0].name))return;
    vars_lock();
    for(int i=0;i<num_symvars && i<100;i++)if(!strcmp(symvariables[i].name,name)){symvariables[i].value=value;vars_unlock();return;}
    if(num_symvars<100){strcpy(symvariables[num_symvars].name,name);symvariables[num_symvars].value=value;num_symvars++;}
    vars_unlock();
}''')
            text=replace_function(text,'get_plugin_symvar','''Symbol get_plugin_symvar(const char *name) {
    Symbol value={.sym=""};vars_lock();for(int i=0;i<num_symvars && i<100;i++)if(!strcmp(symvariables[i].name,name)){value=symvariables[i].value;break;}vars_unlock();return value;
}''')
        if file.name=='DTAFuncs.c':
            text=replace_function(text,'cp', '''int cp(const char *to,const char *from) {
    int in=open(from,O_RDONLY);if(in<0)return -1;
    int out=open(to,O_WRONLY|O_CREAT|O_EXCL,0666);
    if(out<0){close(in);return -1;}
    char buffer[8192];int result=0;
    for(;;){ssize_t n=read(in,buffer,sizeof(buffer));if(n<0){result=-1;break;}if(!n)break;
        char *p=buffer;while(n){ssize_t w=write(out,p,n);if(w<=0){result=-1;break;}p+=w;n-=w;}if(result<0)break;}
    if(close(out)<0)result=-1;close(in);return result;
}''')
            text=replace_function(text,'DataWriteBinaryFile', '''DataNode *DataWriteBinaryFile(DataNode *ret,DataArray *args) {
    DataNode a=args->mNodes->n[1],b=args->mNodes->n[2];
    Symbol name=DataNodeForceSym(&a,args),hex=DataNodeForceSym(&b,args);
    int fd=open(name.sym,O_WRONLY|O_CREAT|O_TRUNC,0666),ok=fd>=0;
    if(fd>=0){const char *p=hex.sym;while(*p){unsigned value;int n=0;
        if(sscanf(p,"%2x%n",&value,&n)!=1 || n<=0)break;
        unsigned char byte=value;if(write(fd,&byte,1)!=1){ok=0;break;}p+=n;}
        if(close(fd)<0)ok=0;}
    ret->mType=kDataInt;ret->mValue.value=ok;return ret;
}''')
        (gen/file.name).write_text(text)
    im=imports()
    names=['sceKernelOpen','sceKernelClose','sceKernelRead','sceKernelWrite','sceKernelLseek','sceKernelStat',
           'sceKernelFsync','sceKernelRename','sceKernelMkdir','sceKernelUnlink','sceKernelRmdir','sceKernelMprotect',
           'scePthreadKeyCreate','scePthreadGetspecific','scePthreadSetspecific','sceKernelHasNeoMode']
    profile=json.loads((ROOT/'profile.json').read_text())
    modules=profile['kernel_offsets']
    header='typedef struct { '+''.join('unsigned '+n+';' for n in names)+' } KernelOffsets;\n'
    header+='static const KernelOffsets kernel_offsets[]={\n'
    for module in modules:
        symbols={nid(name):value for name,value in module.items()}
        header+='{'+','.join(hex(symbols[nid(n)]) for n in names)+'},\n'
    header+='};\n'
    for name in ['sceKernelOpen','sceKernelClose','sceKernelLseek','sceKernelStat']:
        header+=f'#define GAME_GOT_{name} {hex(BASE+im[nid(name)])}UL\n'
    (gen/'kernel_offsets.h').write_text(header)
    asm=['.text']
    libcs=['memcpy','memset','memmove','strlen','strcmp','strncmp','strcpy','strcat','snprintf',
           'sprintf','vsnprintf','sscanf','atof','malloc','free','strchr','memchr']
    aliases={n:n for n in libcs}
    aliases.update({'GameKernelOpen':'sceKernelOpen','GameKernelClose':'sceKernelClose',
                    'GameKernelLseek':'sceKernelLseek','GameKernelStat':'sceKernelStat'})
    for symbol,target in aliases.items():
        assert nid(target) in im,target
        asm += [f'.globl {symbol}',f'.type {symbol},@function',f'{symbol}:',f'jmp *{hex(BASE+im[nid(target)])}']
    md=Cs(CS_ARCH_X86,CS_MODE_64);md.detail=True
    elf=(ROOT/'stock/eboot.elf').read_bytes()
    info=json.loads((ROOT/'stock/inspection.json').read_text())
    plans=[]
    def trampoline(name,address):
        ins=[];length=0
        for i in md.disasm(elf[address+0x4000:address+0x4000+32],BASE+address):
            ins.append(i);length+=i.size
            if length>=5:break
        assert 5<=length<=32
        asm.extend([f'.globl original_{name}',f'original_{name}:'])
        for i in ins:
            assert not i.group(CS_GRP_JUMP) and not i.group(CS_GRP_CALL),(name,i.mnemonic)
            rip=any(o.type==X86_OP_MEM and o.mem.base==X86_REG_RIP for o in i.operands)
            if rip:
                assert i.disp_size==4
                before=i.bytes[:i.disp_offset];after=i.bytes[i.disp_offset+4:]
                if before:asm.append('.byte '+','.join(str(x) for x in before))
                asm.append(f'.long {i.address+i.size+i.disp} - . - {i.size-i.disp_offset}')
                if after:asm.append('.byte '+','.join(str(x) for x in after))
            else:asm.append('.byte '+','.join(str(x) for x in i.bytes))
        asm.append(f'jmp {hex(BASE+address+length)}')
        return length
    for name,address in info['hooks'].items():
        length=trampoline(name,address)
        gate='gate_'+name
        asm.extend([f'.globl {gate}',f'.type {gate},@function',f'{gate}:'])
        regs=['rax','rcx','rdx','rsi','rdi','r8','r9','r10','r11']
        asm.extend('push %'+reg for reg in regs)
        asm.append('sub $256,%rsp')
        asm.extend(f'movdqu %xmm{i},{i*16}(%rsp)' for i in range(16))
        asm.extend([f'lea {gate}(%rip),%rax',f'movabs ${gate},%rcx','cmp %rcx,%rax',
                    f'jne aslr_fallback_{name}','call dx_bootstrap',f'jmp bootstrap_result_{name}',
                    f'aslr_fallback_{name}:','xor %eax,%eax',f'bootstrap_result_{name}:','test %eax,%eax'])
        asm.extend(f'movdqu {i*16}(%rsp),%xmm{i}' for i in range(16))
        asm.append('lea 256(%rsp),%rsp')
        asm.extend('pop %'+reg for reg in reversed(regs))
        asm.extend([f'jz original_{name}',f'jmp {name}_hook'])
        plans.append({'name':name,'offset':address,'length':length,'gate':gate,
                      'expected':elf[address+0x4000:address+0x4000+length].hex()})
    stars_len=trampoline('SortStars',0xca5f8c)
    asm += ['.globl original_SortByStars','.set original_SortByStars,0x10a5f80']
    asm += ['.globl gate_SortStars','gate_SortStars:','pushfq',
            'cmpl $2,dx_init_state(%rip)','je 1f','popfq','jmp original_SortStars','1:','popfq','jmp 0x10a60b0']
    plans.append({'name':'SortStars','offset':0xca5f8c,'length':stars_len,'gate':'gate_SortStars',
                  'expected':elf[0xca5f8c+0x4000:0xca5f8c+0x4000+stars_len].hex()})
    asm.append('.section .note.GNU-stack,"",@progbits')
    (gen/'gates.S').write_text('\n'.join(asm)+'\n')
    (gen/'plan.json').write_text(json.dumps(plans,indent=2))
    script=f'''SECTIONS {{
      . = {hex(CAVE_START)};
      __blob_start = .;
      .text : {{ *(.text .text.*) }}
      .rodata : {{ *(.rodata .rodata.*) }}
      . = ALIGN(0x4000);
      __state_start = .;
      .state : {{ *(.data .data.*) *(.bss .bss.*) *(COMMON) }}
      . = ALIGN(0x4000);
      __state_end = .;
      __blob_end = .;
      /DISCARD/ : {{ *(.eh_frame*) *(.comment) *(.note*) }}
      ASSERT(__blob_end <= {hex(CAVE_END)}, "RB4DX payload exceeds the verified padding")
    }}
'''
    (gen/'link.ld').write_text(script)

def build_one(label,stock):
    build=ROOT/'static'/label;build.mkdir(exist_ok=True)
    wsl('bash','static/compile.sh',label)
    with (build/'payload.elf').open('rb') as stream:
        elf=ELFFile(stream)
        syms={s.name:s['st_value'] for s in elf.get_section_by_name('.symtab').iter_symbols()}
        undefined=[s.name for s in elf.get_section_by_name('.symtab').iter_symbols() if s['st_shndx']=='SHN_UNDEF' and s.name]
        assert not undefined,undefined
        start,end=syms['__blob_start'],syms['__blob_end']
        assert start==CAVE_START and end<=CAVE_END
        assert syms['__state_start']%0x4000==syms['__state_end']%0x4000==0
        blob=bytearray(end-start)
        for section in elf.iter_sections():
            if section['sh_flags']&2 and section['sh_size']:
                address=section['sh_addr'];assert start<=address and address+section['sh_size']<=end
                if section['sh_type']!='SHT_NOBITS':blob[address-start:address-start+section['sh_size']]=section.data()
    # Map executable VAs into the unchanged SELF text segment.
    self_text_offset=0xcfd0
    def file_offset(va):return self_text_offset+va-BASE
    result=bytearray(stock)
    at=file_offset(start);assert not any(result[at:at+len(blob)])
    result[at:at+len(blob)]=blob
    plans=json.loads((ROOT/'static/generated/plan.json').read_text())
    changed=[(at,at+len(blob))]
    for plan in plans:
        pos=file_offset(BASE+plan['offset']);length=plan['length']
        assert stock[pos:pos+length].hex()==plan['expected']
        displacement=syms[plan['gate']]-(BASE+plan['offset']+5)
        assert -(1<<31)<=displacement<(1<<31)
        result[pos:pos+length]=b'\xe9'+struct.pack('<i',displacement)+b'\x90'*(length-5)
        changed.append((pos,pos+length))
    # The SELF digest entries in this specific fake SELF are all zero and remain so.
    assert not any(stock[0x8f0:0x8f0+0xc6e0])
    assert len(result)==len(stock) and result[:0x8f0]==stock[:0x8f0]
    for i,(a,b) in enumerate(sorted(changed)):
        if i:assert sorted(changed)[i-1][1]<=a
    cursor=0
    for a,b in sorted(changed):assert result[cursor:a]==stock[cursor:a];cursor=b
    assert result[cursor:]==stock[cursor:]
    (build/'eboot.bin').write_bytes(result)
    report={'input_sha256':EXPECTED,'output_sha256':hashlib.sha256(result).hexdigest(),
            'blob_start':hex(start),'blob_end':hex(end),'blob_size':end-start,
            'writable_start':hex(syms['__state_start']),'writable_end':hex(syms['__state_end']),
            'hook_sites':19,'additional_sort_gate':True,'headers_unchanged':True,
            'console_status':'not installed or tested','changed_file_ranges':sorted(changed)}
    (build/'report.json').write_text(json.dumps(report,indent=2))
    return bytes(result),report

def main():
    stock=(ROOT/'stock/eboot.bin').read_bytes();assert hashlib.sha256(stock).hexdigest()==EXPECTED
    prepare()
    first,report=build_one('build1',stock);second,_=build_one('build2',stock)
    assert first==second,'Non-reproducible executable'
    report['two_builds_identical']=True
    (ROOT/'static/build-report.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
