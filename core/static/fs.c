#include "runtime.h"

#define INDEX_MAX 512
#define KEY_MAX 240
typedef struct { uint32_t deleted; char key[KEY_MAX]; } IndexEntry;
typedef struct {
    uint64_t magic,generation;
    uint32_t count,crc;
    IndexEntry entries[INDEX_MAX];
} Index;
static Index current_index,scratch_index;
static unsigned index_lock;
static int index_valid;

static void lock(void) {
    while(__atomic_exchange_n(&index_lock,1,__ATOMIC_ACQUIRE))
        __asm__ volatile("pause");
}
static void unlock(void){__atomic_store_n(&index_lock,0,__ATOMIC_RELEASE);}
static int raw_exists(const char *path){union { OrbisKernelStat stat; unsigned char storage[512]; } s;return kstat(path,&s.stat)==0;}
static uint32_t crc32(const void *data,size_t n) {
    const unsigned char *p=data;uint32_t c=~0U;
    while(n--){c^=*p++;for(unsigned i=0;i<8;i++)c=(c>>1)^((0U-(c&1))&0xedb88320U);}
    return ~c;
}
static size_t index_size(const Index *i){return offsetof(Index,entries)+(size_t)i->count*sizeof(IndexEntry);}
static uint32_t index_crc(Index *i){i->crc=0;return crc32(i,index_size(i));}

int dx_normalize(const char *raw,char *out,size_t limit) {
    size_t used=0;
    for(const char *p=raw;*p;){
        while(*p=='/')p++;
        const char *begin=p;while(*p && *p!='/'){if(*p=='\\' || *p==':')return -1;p++;}
        size_t n=(size_t)(p-begin);if(!n)break;
        if(n==1 && begin[0]=='.')continue;
        if(n==2 && begin[0]=='.' && begin[1]=='.'){
            if(!used)return -1;
            while(used && out[used-1]!='/')used--;
            if(used)used--;
            continue;
        }
        if(used+n+(used?1:0)>=limit)return -1;
        if(used)out[used++]='/';memcpy(out+used,begin,n);used+=n;
    }
    if(!used)return -1;out[used]=0;
    if(!strncmp(out,".index-",7))return -1;
    return 0;
}

const char *dx_key(const char *path) {
    const char *prefixes[]={"/data/GoldHEN/RB4DX/","/data/RB4DX/", "data:/GoldHEN/RB4DX/","data:/RB4DX/"};
    if(!path)return NULL;
    for(unsigned i=0;i<4;i++){
        size_t n=strlen(prefixes[i]);
        if(!strncmp(path,prefixes[i],n)){
            const char *key=path+n;
            char normalized[KEY_MAX];
            if(!*key || key[0]=='/' || dx_normalize(key,normalized,sizeof(normalized))<0)return NULL;
            return key;
        }
    }
    return NULL;
}

int dx_owned(const char *path) {
    const char *prefixes[]={"/data/GoldHEN/RB4DX/","/data/RB4DX/","data:/GoldHEN/RB4DX/","data:/RB4DX/"};
    if(!path)return 0;
    for(unsigned i=0;i<4;i++)if(!strncmp(path,prefixes[i],strlen(prefixes[i])))return 1;
    return 0;
}

static int read_index(const char *path,Index *out) {
    int fd=kopen(path,0,0);if(fd<0)return 0;
    size_t got=0;
    while(got<sizeof(*out)){
        int64_t n=kread(fd,(char *)out+got,sizeof(*out)-got);
        if(n<0){kclose(fd);return 0;}
        if(!n)break;got+=(size_t)n;
    }
    if(got==sizeof(*out)){char extra;int64_t n=kread(fd,&extra,1);if(n!=0){kclose(fd);return 0;}}
    kclose(fd);
    if(got<offsetof(Index,entries) || out->magic!=0x3158443442525844ULL || out->count>INDEX_MAX || got!=index_size(out))return 0;
    uint32_t expected=out->crc,actual=index_crc(out);out->crc=expected;
    if(expected!=actual)return 0;
    for(unsigned i=0;i<out->count;i++){
        if(out->entries[i].deleted>1 || !memchr(out->entries[i].key,0,KEY_MAX))return 0;
        char pathbuf[512];snprintf(pathbuf,sizeof(pathbuf),"/data/RB4DX/%s",out->entries[i].key);
        char canonical[KEY_MAX];
        if(!dx_key(pathbuf) || dx_normalize(out->entries[i].key,canonical,sizeof(canonical))<0 || strcmp(canonical,out->entries[i].key))return 0;
        for(unsigned j=0;j<i;j++)if(!strcmp(out->entries[i].key,out->entries[j].key))return 0;
    }
    return 1;
}

static int write_all(int fd,const void *data,size_t n) {
    const char *p=data;
    while(n){int64_t w=kwrite(fd,p,n);if(w<=0)return -1;p+=w;n-=(size_t)w;}
    return 0;
}
static int commit(void) {
    current_index.generation++;
    current_index.magic=0x3158443442525844ULL;
    current_index.crc=index_crc(&current_index);
    const char *target=(current_index.generation&1)?"/data/RB4DX/.index-a":"/data/RB4DX/.index-b";
    const char *temp=(current_index.generation&1)?"/data/RB4DX/.index-a.tmp":"/data/RB4DX/.index-b.tmp";
    int fd=kopen(temp,0x601,0666);if(fd<0)return -1;
    int result=write_all(fd,&current_index,index_size(&current_index));
    if(!result)result=kfsync(fd);
    int closed=kclose(fd);if(closed<0)result=-1;
    if(result<0)return -1;
    if(kren(temp,target)<0)return -1;
    // Each slot is replaced only after its complete payload was written and synced.
    int dir=kopen("/data/RB4DX",0,0);if(dir>=0){kfsync(dir);kclose(dir);}
    return 0;
}
static int find(const char *key) {
    for(unsigned i=0;i<current_index.count;i++)if(!strcmp(current_index.entries[i].key,key))return (int)i;
    return -1;
}
static int mark(const char *key,int deleted) {
    if(!index_valid)return -1;
    int i=find(key);unsigned old_count=current_index.count;IndexEntry old={0};
    if(i<0){if(current_index.count>=INDEX_MAX)return -1;i=current_index.count++;}
    else old=current_index.entries[i];
    memset(&current_index.entries[i],0,sizeof(IndexEntry));
    snprintf(current_index.entries[i].key,KEY_MAX,"%s",key);
    current_index.entries[i].deleted=deleted!=0;
    if(commit()<0){current_index.entries[i]=old;current_index.count=old_count;return -1;}
    return 0;
}

int dx_fs_init(void) {
    kmkdir("/data/RB4DX",0777);
    int a=read_index("/data/RB4DX/.index-a",&current_index);
    int b=read_index("/data/RB4DX/.index-b",&scratch_index);
    if(b && (!a || scratch_index.generation>current_index.generation))memcpy(&current_index,&scratch_index,sizeof(Index));
    if(!a && !b){
        // Keep damaged slots for examination; do not overwrite both recovery copies.
        if(raw_exists("/data/RB4DX/.index-a") || raw_exists("/data/RB4DX/.index-b"))return -1;
        memset(&current_index,0,sizeof(current_index));
    }
    index_valid=1;
    return 0;
}

static int resolve_locked(const char *key,char *out,size_t n) {
    int i=find(key);
    if(i>=0 && current_index.entries[i].deleted)return -1;
    char bundled[512],overlay[512];
    snprintf(bundled,sizeof(bundled),"/app0/RB4DX/%s",key);
    snprintf(overlay,sizeof(overlay),"/data/RB4DX/%s",key);
    int bundled_exists=raw_exists(bundled);
    if((i>=0 || !bundled_exists) && raw_exists(overlay))snprintf(out,n,"%s",overlay);
    else if(bundled_exists)snprintf(out,n,"%s",bundled);
    else return -1;
    return 0;
}
int dx_resolve(const char *key,char *out,size_t n) {
    char canonical[KEY_MAX];if(dx_normalize(key,canonical,sizeof(canonical))<0)return -1;
    lock();int result=resolve_locked(canonical,out,n);unlock();return result;
}
int dx_parent_dirs(const char *path) {
    char p[512];if(strlen(path)>=sizeof(p))return -1;
    strcpy(p,path);
    for(char *s=p+1;*s;s++)if(*s=='/'){*s=0;kmkdir(p,0777);*s='/';}
    return 0;
}
int dx_copy_raw(const char *from,const char *to,int truncate) {
    int in=kopen(from,0,0);if(in<0)return -1;
    dx_parent_dirs(to);
    int out=kopen(to,0x201|(truncate?0x400:0x800),0666);
    if(out<0){kclose(in);return -1;}
    char buffer[8192];int result=0;
    for(;;){int64_t n=kread(in,buffer,sizeof(buffer));if(n<0){result=-1;break;}if(!n)break;if(write_all(out,buffer,n)<0){result=-1;break;}}
    if(!result)result=kfsync(out);
    if(kclose(out)<0)result=-1;kclose(in);return result;
}
static int write_path_locked(const char *key,char *out,size_t n,int truncate) {
    char source[512];int i=find(key);
    if(i<0 && current_index.count>=INDEX_MAX)return -1;
    int exists=resolve_locked(key,source,sizeof(source))==0;
    snprintf(out,n,"/data/RB4DX/%s",key);dx_parent_dirs(out);
    if(!truncate && exists && strcmp(source,out)){
        char temp[540];snprintf(temp,sizeof(temp),"%s.rb4dx-cow",out);
        if(dx_copy_raw(source,temp,1)<0 || kren(temp,out)<0)return -1;
    }else if(truncate || !exists){
        int fd=kopen(out,0x601,0666);if(fd<0)return -1;
        if(kfsync(fd)<0){kclose(fd);return -1;}kclose(fd);
    }
    if(i<0 || current_index.entries[i].deleted)return mark(key,0);
    return 0;
}
int dx_write_path(const char *key,char *out,size_t n,int truncate) {
    char canonical[KEY_MAX];if(dx_normalize(key,canonical,sizeof(canonical))<0)return -1;
    lock();int result=write_path_locked(canonical,out,n,truncate);unlock();return result;
}

int dx_exists(const char *path) {
    const char *key=dx_key(path);if(!key)return dx_owned(path)?0:raw_exists(path);
    char actual[512];return dx_resolve(key,actual,sizeof(actual))==0;
}
int open(const char *path,int flags,...) {
    const char *key=dx_key(path);
    mode_t mode=0666;
    if(flags&0x200){va_list ap;va_start(ap,flags);mode=(mode_t)va_arg(ap,int);va_end(ap);}
    if(!key)return dx_owned(path)?-1:kopen(path,flags,mode);
    char actual[512];int writing=(flags&3)!=0 || (flags&0x600)!=0;
    if(writing){
        if((flags&0x800) && dx_exists(path))return -1;
        if(!(flags&0x200) && !dx_exists(path))return -1;
        if(dx_write_path(key,actual,sizeof(actual),(flags&0x400)!=0)<0)return -1;
        flags&=~0x800; // The checked COW transaction already created the new inode.
    }else if(dx_resolve(key,actual,sizeof(actual))<0)return -1;
    return kopen(actual,flags,mode);
}
int close(int fd){return kclose(fd);}
ssize_t read(int fd,void *p,size_t n){return kread(fd,p,n);}
ssize_t write(int fd,const void *p,size_t n){return kwrite(fd,p,n);}
off_t lseek(int fd,off_t offset,int whence){return kseek(fd,offset,whence);}

int32_t sceKernelUnlink(const char *path) {
    const char *key=dx_key(path);if(!key)return dx_owned(path)?-1:kunlink(path);
    char canonical[KEY_MAX];if(dx_normalize(key,canonical,sizeof(canonical))<0)return -1;
    lock();int result=mark(canonical,1);unlock();return result;
}
int32_t sceKernelMkdir(const char *path,OrbisKernelMode mode) {
    const char *key=dx_key(path);if(!key)return dx_owned(path)?-1:kmkdir(path,mode);
    char actual[512],canonical[KEY_MAX];if(dx_normalize(key,canonical,sizeof(canonical))<0)return -1;
    snprintf(actual,sizeof(actual),"/data/RB4DX/%s",canonical);
    dx_parent_dirs(actual);return kmkdir(actual,mode);
}
int32_t sceKernelRmdir(const char *path) {
    const char *key=dx_key(path);if(!key)return dx_owned(path)?-1:krmdir(path);
    char actual[512],canonical[KEY_MAX];if(dx_normalize(key,canonical,sizeof(canonical))<0)return -1;
    snprintf(actual,sizeof(actual),"/data/RB4DX/%s",canonical);return krmdir(actual);
}
int32_t sceKernelRename(const char *from,const char *to) {
    const char *a=dx_key(from),*b=dx_key(to);
    if(!a && !b)return (dx_owned(from)||dx_owned(to))?-1:kren(from,to);
    if(!a || !b)return -1;
    char canonical_a[KEY_MAX],canonical_b[KEY_MAX];
    if(dx_normalize(a,canonical_a,sizeof(canonical_a))<0 || dx_normalize(b,canonical_b,sizeof(canonical_b))<0)return -1;
    a=canonical_a;b=canonical_b;
    lock();char source[512],target[512];
    unsigned needed=(find(a)<0)+(find(b)<0 && strcmp(a,b)!=0);
    if(current_index.count+needed>INDEX_MAX){unlock();return -1;}
    if(resolve_locked(a,source,sizeof(source))<0){unlock();return -1;}
    snprintf(target,sizeof(target),"/data/RB4DX/%s",b);dx_parent_dirs(target);
    char temp[540];snprintf(temp,sizeof(temp),"%s.rb4dx-move",target);
    if(dx_copy_raw(source,temp,1)<0 || kren(temp,target)<0){unlock();return -1;}
    // Publish both logical changes in one checksummed generation.
    memcpy(&scratch_index,&current_index,sizeof(Index));
    int ia=find(a),ib=find(b);
    if(ia<0){if(current_index.count>=INDEX_MAX){unlock();return -1;}ia=current_index.count++;memset(&current_index.entries[ia],0,sizeof(IndexEntry));strcpy(current_index.entries[ia].key,a);}
    if(ib<0){if(current_index.count>=INDEX_MAX){memcpy(&current_index,&scratch_index,sizeof(Index));unlock();return -1;}ib=current_index.count++;memset(&current_index.entries[ib],0,sizeof(IndexEntry));strcpy(current_index.entries[ib].key,b);}
    current_index.entries[ia].deleted=1;current_index.entries[ib].deleted=0;
    int result=commit();if(result<0)memcpy(&current_index,&scratch_index,sizeof(Index));unlock();return result;
}
