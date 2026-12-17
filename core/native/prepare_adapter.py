"""Generate an isolated, reviewable derivative; never edit the upstream checkout."""
from pathlib import Path
import difflib
import json
import re
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.venv/Lib/site-packages'))
from capstone import Cs,CS_ARCH_X86,CS_MODE_64,CS_GRP_JUMP,CS_GRP_CALL
from capstone.x86_const import X86_OP_MEM,X86_REG_RIP

def replace_function(text,name,body):
    match=re.search(r'^[^\n;]*\b'+re.escape(name)+r'\([^;{}]*\)\s*\{',text,re.M)
    assert match,name
    pos=match.end();depth=1
    while depth:
        if text[pos]=='{':depth+=1
        elif text[pos]=='}':depth-=1
        pos+=1
    return text[:match.start()]+body+text[pos:]

def swap(text,old,new,count=1):
    assert text.count(old)==count,(old,text.count(old),count)
    return text.replace(old,new)

def main():
    out=ROOT/'native/generated';out.mkdir(exist_ok=True)
    diff=[]
    for file in (ROOT/'upstream/source').glob('*.c'):
        original=file.read_text();text=original
        if file.name=='plugin_common.c':
            text=replace_function(text,'get_base_address','uint64_t get_base_address(void) { return 0x400000; }')
            text=swap(text,'strcpy(variables[num_vars].name, name);',
                'if (num_vars >= 100 || strlen(name) >= sizeof(variables[0].name)) return;\n    strcpy(variables[num_vars].name, name);')
            text=swap(text,'strcpy(symvariables[num_symvars].name, name);',
                'if (num_symvars >= 100 || strlen(name) >= sizeof(symvariables[0].name)) return;\n    strcpy(symvariables[num_symvars].name, name);')
        if file.name=='main.c':
            text=replace_function(text,'NewFile_hook', '''void *NewFile_hook(const char *path, FileMode mode) {
    if (mode <= kReadNoBuffer && path && path[0] != '/' && !strchr(path, ':')) {
        char rawpath[2048], gamepath[2048];
        int a=snprintf(rawpath,sizeof(rawpath),"%s%s",RawfilesFolder,path);
        int b=snprintf(gamepath,sizeof(gamepath),"%s%s",GameRawfilesFolder,path);
        if(a>=0 && a<(int)sizeof(rawpath) && b>=0 && b<(int)sizeof(gamepath) && file_exists(rawpath))
            return HOOK_CONTINUE(NewFile, void *(*)(const char *,FileMode),gamepath,kReadNoArk);
    }
    return HOOK_CONTINUE(NewFile, void *(*)(const char *,FileMode),path,mode);
}''')
            text=swap(text,'void(*GameRestart)(void*, bool);','void(*GameRestart)(void*, bool, int, float);')
            text=swap(text,'void GameRestart_hook(void* thisGame, bool restart)',
                'void GameRestart_hook(void* thisGame, bool restart, int restart_count, float start_time)')
            text=swap(text,'HOOK_CONTINUE(GameRestart, void (*)(void*, bool), thisGame, restart);',
                'HOOK_CONTINUE(GameRestart, void (*)(void*, bool, int, float), thisGame, restart, restart_count, start_time);')
            text=swap(text,'void(*RBMetaStateGoto)(void*, int);','void(*RBMetaStateGoto)(void*, int, bool);')
            text=swap(text,'void RBMetaStateGoto_hook(void* thisMetaState, int state)',
                'void RBMetaStateGoto_hook(void* thisMetaState, int state, bool skip)')
            text=swap(text,'HOOK_CONTINUE(RBMetaStateGoto, void (*)(void*, int), thisMetaState, state);',
                'HOOK_CONTINUE(RBMetaStateGoto, void (*)(void*, int, bool), thisMetaState, state, skip);')
            text=swap(text,'void(*ApplyCameraShake)(long, void*, void*, void*);',
                'void(*ApplyCameraShake)(long, void*, void*, void*, float, float, float);')
            text=swap(text,'void ApplyCameraShake_hook(long param_1, void* param_2, void* param_3, void* param_4)',
                'void ApplyCameraShake_hook(long param_1, void* param_2, void* param_3, void* param_4, float f0, float f1, float f2)')
            text=swap(text,'HOOK_CONTINUE(ApplyCameraShake, void (*)(long, void*, void*, void*), param_1, param_2, param_3, param_4);',
                'HOOK_CONTINUE(ApplyCameraShake, void (*)(long, void*, void*, void*, float, float, float), param_1, param_2, param_3, param_4, f0, f1, f2);')
            for name in ['origin','aptitle','dmtitle','speedtitle']:
                text=text.replace('return '+name+';',f'return native_return_text(0, {name});')
            # The artist branch also has a local "origin"; select its buffer slot.
            start=text.index('char* GetArtist_hook(');end=text.index('//read lightbar status',start)
            part=text[start:end].replace('native_return_text(0, origin)','native_return_text(1, origin)')
            part=part.replace('return detailed;','return native_return_text(1, detailed);')
            part=part.replace('char year[4]','char year[16]')
            text=text[:start]+part+text[end:]
            # Repair the upstream malformed multi-color predicate without changing its intent.
            a=text.index('    //smasher (already set colors, dont set again)')
            b=text.index('    //green',a)
            conditions=[]
            for color in ['g','r','y','b','o']:
                conditions.append('('+' && '.join(f'{channel} == get_plugin_var("gemcol{color}{suffix}")' for channel,suffix in [('red','r'),('green','g'),('blue','b')])+')')
            predicate='    if (color != NULL && ('+' ||\n        '.join(conditions)+'))\n'
            predicate+='        return HOOK_CONTINUE(DoSetColor, bool(*)(void*, void*, void*, Color*, Color*, bool), component, proppath, propinfo, color, toset, param_6);\n'
            text=text[:a]+predicate+text[b:]
        if file.name=='Autoplay.c':
            text=swap(text,'void(*SetGameOver)(void*, bool);','void(*SetGameOver)(void*, bool, bool);')
            text=swap(text,'void SetGameOver_hook(void* thisGame,  bool won)',
                'void SetGameOver_hook(void* thisGame, bool won, bool result_flag)')
            text=swap(text,'HOOK_CONTINUE(SetGameOver, void (*)(void*, bool), thisGame, won);',
                'HOOK_CONTINUE(SetGameOver, void (*)(void*, bool, bool), thisGame, won, result_flag);')
            text=swap(text,'HOOK_CONTINUE(SetGameOver, void (*)(void*, bool), thisGame, true);',
                'HOOK_CONTINUE(SetGameOver, void (*)(void*, bool, bool), thisGame, true, result_flag);')
        if file.name=='sorthooks.c':
            a=text.index('    char SortByStarsPatch[]')
            b=text.index('    HOOK(SortByArtist);',a)
            text=text[:a]+'    native_sort_patch();\n\n'+text[b:]
        (out/file.name).write_text(text)
        diff.extend(difflib.unified_diff(original.splitlines(True),text.splitlines(True),fromfile='upstream/source/'+file.name,tofile='native/generated/'+file.name))
    (ROOT/'native/upstream-changes.patch').write_text(''.join(diff))
    info=json.loads((ROOT/'stock/inspection.json').read_text())
    elf=(ROOT/'stock/eboot.elf').read_bytes();md=Cs(CS_ARCH_X86,CS_MODE_64);md.detail=True
    replacements={'GetTitle','GetArtist','GetPadExtraLag','IsEmoteCamGroup'}
    entries=[]
    for name,address in info['hooks'].items():
        length=0;instructions=[]
        for i in md.disasm(elf[address+0x4000:address+0x4000+32],address):
            length+=i.size;instructions.append(i)
            if length>=14:break
        assert 14<=length<=32
        if name not in replacements:
            assert not any(i.group(CS_GRP_JUMP) or i.group(CS_GRP_CALL) or any(o.type==X86_OP_MEM and o.mem.base==X86_REG_RIP for o in i.operands) for i in instructions),name
        raw=elf[address+0x4000:address+0x4000+length]
        entries.append('    {"'+name+'",'+hex(address)+','+str(length)+',{'+','.join(hex(x) for x in raw)+'}}')
    header='typedef struct { const char *name; unsigned offset,length; unsigned char bytes[32]; } HookMetadata;\n'
    header+='static const HookMetadata hook_metadata[]={\n'+',\n'.join(entries)+'\n};\n'
    stars=elf[0xca5f8c+0x4000:0xca5f8c+0x4000+5]
    header+='static const unsigned char stars_expected[]={'+','.join(hex(x) for x in stars)+'};\n'
    (out/'hook_metadata.h').write_text(header)
    print('Generated derivative source and 19 instruction-checked hook records.')

if __name__=='__main__':main()
