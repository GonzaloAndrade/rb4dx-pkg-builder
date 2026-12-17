#include "runtime.h"

uintptr_t dx_kernel_base;
unsigned dx_kernel_kind;
static OrbisPthreadKey text_key;
extern char __state_start[],__state_end[];
extern int module_start(size_t,const void *);
extern int GameKernelOpen(const char *,int,mode_t);
extern int GameKernelClose(int);
extern int64_t GameKernelLseek(int,int64_t,int);
extern int GameKernelStat(const char *,OrbisKernelStat *);

unsigned dx_init_state;
#define INIT_WORD (&dx_init_state)

static int resolve_kernel(uintptr_t *base,unsigned *kind) {
    // Resolve these existing imports without reading execute-only library pages.
    int fd=GameKernelOpen("/app0/sce_sys/param.sfo",0,0);
    if(fd>=0){GameKernelLseek(fd,0,0);GameKernelClose(fd);}
    else {GameKernelLseek(-1,0,0);GameKernelClose(-1);}
    union { OrbisKernelStat stat; unsigned char storage[512]; } statbuf;
    GameKernelStat("/app0/sce_sys/param.sfo",&statbuf.stat);
    uintptr_t op=*(const uintptr_t *)(uintptr_t)GAME_GOT_sceKernelOpen;
    uintptr_t cl=*(const uintptr_t *)(uintptr_t)GAME_GOT_sceKernelClose;
    uintptr_t sk=*(const uintptr_t *)(uintptr_t)GAME_GOT_sceKernelLseek;
    uintptr_t st=*(const uintptr_t *)(uintptr_t)GAME_GOT_sceKernelStat;
    for(unsigned i=0;i<sizeof(kernel_offsets)/sizeof(kernel_offsets[0]);i++){
        uintptr_t candidate=op-kernel_offsets[i].sceKernelOpen;
        if(cl==candidate+kernel_offsets[i].sceKernelClose &&
           sk==candidate+kernel_offsets[i].sceKernelLseek &&
           st==candidate+kernel_offsets[i].sceKernelStat){*base=candidate;*kind=i;return 1;}
    }
    return 0;
}

int dx_bootstrap(void) {
    unsigned state=__atomic_load_n(INIT_WORD,__ATOMIC_ACQUIRE);
    if(state==2)return 1;
    if(state==3)return 0;
    if(state==1){
        do{__asm__ volatile("pause");state=__atomic_load_n(INIT_WORD,__ATOMIC_ACQUIRE);}while(state==1);
        return state==2;
    }
    uintptr_t base=0;unsigned kind=0;
    if(!resolve_kernel(&base,&kind))return 0;
    int (*protect)(void *,size_t,int)=(void *)(base+kernel_offsets[kind].sceKernelMprotect);
    if(protect(__state_start,(size_t)(__state_end-__state_start),3)<0)return 0;
    // Multiple threads may request the same RW protection; only one initializes state.
    unsigned expected=0;
    if(!__atomic_compare_exchange_n(INIT_WORD,&expected,1,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE)){
        do{__asm__ volatile("pause");state=__atomic_load_n(INIT_WORD,__ATOMIC_ACQUIRE);}while(state==1);
        return state==2;
    }
    dx_kernel_base=base;dx_kernel_kind=kind;
    if(dx_fs_init()<0)goto failed;
    if(KFN(scePthreadKeyCreate,int32_t (*)(OrbisPthreadKey *,void (*)(void *)))(&text_key,free)<0)goto failed;
    if(module_start(0,NULL)<0)goto failed;
    native_log("RB4DX static initialization complete; 19 hooks active\n");
    __atomic_store_n(INIT_WORD,2,__ATOMIC_RELEASE);
    return 1;
failed:
    __atomic_store_n(INIT_WORD,3,__ATOMIC_RELEASE);
    return 0;
}

void native_log(const char *format,...) {
    char buf[1024];va_list ap;va_start(ap,format);
    int n=vsnprintf(buf,sizeof(buf),format,ap);va_end(ap);
    if(n<0)return;if(n>=(int)sizeof(buf))n=sizeof(buf)-1;
    int fd=kopen("/data/RB4DX/static.log",0x209,0666);
    if(fd>=0){kwrite(fd,buf,n);kclose(fd);}
}
void native_sort_patch(void){}

void *calloc(size_t n,size_t size){if(n && size>SIZE_MAX/n)return NULL;void *p=malloc(n*size);if(p)memset(p,0,n*size);return p;}
char *native_return_text(int slot,const char *text) {
    char *buffer=KFN(scePthreadGetspecific,void *(*)(OrbisPthreadKey))(text_key);
    if(!buffer){buffer=calloc(1,8192);if(!buffer)return "";
        if(KFN(scePthreadSetspecific,int32_t (*)(OrbisPthreadKey,const void *))(text_key,buffer)<0){free(buffer);return "";}}
    char *out=buffer+(slot?4096:0);if(out!=text)snprintf(out,4096,"%s",text);return out;
}
int vsprintf(char *out,const char *format,va_list ap){return vsnprintf(out,1024,format,ap);}
int32_t sceKernelSendNotificationRequest(int32_t device,OrbisNotificationRequest *request,size_t size,int32_t blocking){return 0;}
int32_t sceKernelHasNeoMode(void){return KFN(sceKernelHasNeoMode,int32_t (*)(void))();}

extern NativeHook Detour_NewFile;
void *dx_game_file(const char *path,int mode) {
    void *(*original)(const char *,int)=(void *)Detour_NewFile.stub;
    if(!path)return original(path,mode);
    const char *key=dx_key(path);int managed=key!=NULL;
    if(!key && dx_owned(path))return NULL;
    char prefixed[512];
    if(!key && path[0]!='/' && !strchr(path,':')){
        int n=snprintf(prefixed,sizeof(prefixed),"/data/RB4DX/%s",path);
        if(n>0 && n<(int)sizeof(prefixed))key=dx_key(prefixed);
    }
    if(!key)return original(path,mode);
    char actual[512],gamepath[528];
    if(mode<=2){
        if(dx_resolve(key,actual,sizeof(actual))<0)return managed ? NULL : original(path,mode);
        const char *drive=!strncmp(actual,"/app0/",6)?"app0:":"data:";
        snprintf(gamepath,sizeof(gamepath),"%s%s",drive,actual+5);
        return original(gamepath,mode==2?2:1);
    }
    if(!managed)return original(path,mode);
    if(dx_write_path(key,actual,sizeof(actual),mode==4 || mode==5)<0)return NULL;
    snprintf(gamepath,sizeof(gamepath),"data:%s",actual+5);
    return original(gamepath,mode);
}
