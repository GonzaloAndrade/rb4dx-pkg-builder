/* Private host verification of the exact fs.c, using a separate temporary filesystem. */
#define _GNU_SOURCE
#include "runtime.h"
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>

static int rootfd=-1,index_fd[4096],fail_after=-1;
static const char *relative(const char *path){return path[0]=='/'?path+1:path;}
int kopen(const char *path,int flags,mode_t mode) {
    int f=flags&3;
    if(flags&0x8)f|=O_APPEND;if(flags&0x200)f|=O_CREAT;
    if(flags&0x400)f|=O_TRUNC;if(flags&0x800)f|=O_EXCL;
    int fd=syscall(SYS_openat,rootfd,relative(path),f,mode);
    if(fd>=0 && fd<4096)index_fd[fd]=strstr(path,".index-")!=NULL;
    return fd;
}
int kclose(int fd){if(fd>=0 && fd<4096)index_fd[fd]=0;return syscall(SYS_close,fd);}
int64_t kread(int fd,void *p,size_t n){return syscall(SYS_read,fd,p,n);}
int64_t kwrite(int fd,const void *p,size_t n){
    if(fd>=0 && fd<4096 && index_fd[fd] && fail_after>=0){
        if(!fail_after){errno=EIO;return -1;}
        if(n>(size_t)fail_after)n=fail_after;
        fail_after-=n;
    }
    return syscall(SYS_write,fd,p,n);
}
int64_t kseek(int fd,int64_t offset,int whence){return syscall(SYS_lseek,fd,offset,whence);}
int kstat(const char *path,OrbisKernelStat *unused){struct stat s;return syscall(SYS_newfstatat,rootfd,relative(path),&s,0);}
int kfsync(int fd){return syscall(SYS_fsync,fd);}
int kren(const char *from,const char *to){return syscall(SYS_renameat,rootfd,relative(from),rootfd,relative(to));}
int kunlink(const char *path){return syscall(SYS_unlinkat,rootfd,relative(path),0);}
int krmdir(const char *path){return syscall(SYS_unlinkat,rootfd,relative(path),AT_REMOVEDIR);}
int kmkdir(const char *path,mode_t mode){return syscall(SYS_mkdirat,rootfd,relative(path),mode);}

#include "fs_under_test.c"

static void put(const char *path,const char *text){
    dx_parent_dirs(path);int fd=kopen(path,0x601,0666);assert(fd>=0);
    assert(kwrite(fd,text,strlen(text))==(int64_t)strlen(text));assert(!kclose(fd));
}
static void expect(const char *path,const char *text){
    char buffer[128]={0};int fd=open(path,0);assert(fd>=0);
    ssize_t n=read(fd,buffer,sizeof(buffer)-1);assert(n>=0);assert(!close(fd));
    assert(!strcmp(buffer,text));
}
static void cold_boot(void){
    memset(&current_index,0,sizeof(current_index));memset(&scratch_index,0,sizeof(scratch_index));
    index_valid=0;index_lock=0;assert(dx_fs_init()==0);
}
int main(void){
    char root[]="/tmp/rb4dx-fs-XXXXXX";assert(mkdtemp(root));
    rootfd=syscall(SYS_openat,AT_FDCWD,root,O_RDONLY|O_DIRECTORY,0);assert(rootfd>=0);
    assert(!kmkdir("/data",0777));assert(!kmkdir("/data/RB4DX",0777));
    assert(!kmkdir("/app0",0777));assert(!kmkdir("/app0/RB4DX",0777));
    put("/app0/RB4DX/ps4/dx/config.bin","DEFAULT");
    put("/app0/RB4DX/ps4/dx/other.bin","SECOND");
    put("/data/RB4DX/ps4/dx/config.bin","OLD DATA");
    cold_boot();
    expect("/data/GoldHEN/RB4DX/ps4/config/../dx/config.bin","DEFAULT");
    int fd=open("/data/RB4DX/ps4/dx/config.bin",2);assert(fd>=0);
    assert(write(fd,"N",1)==1);assert(!close(fd));
    expect("/data/RB4DX/ps4/dx/config.bin","NEFAULT");
    cold_boot();expect("/data/RB4DX/ps4/dx/config.bin","NEFAULT");
    // Fail during the next index payload, then simulate a fresh process.
    fail_after=12;assert(open("/data/RB4DX/ps4/dx/other.bin",2)<0);fail_after=-1;
    cold_boot();expect("/data/RB4DX/ps4/dx/config.bin","NEFAULT");
    expect("/data/RB4DX/ps4/dx/other.bin","SECOND");
    fd=open("/data/RB4DX/ps4/dx/other.bin",2);assert(fd>=0);assert(write(fd,"X",1)==1);assert(!close(fd));
    expect("/data/RB4DX/ps4/dx/other.bin","XECOND");
    // Damage the latest checksummed slot; the previous committed slot must win.
    const char *slot=(current_index.generation&1)?"/data/RB4DX/.index-a":"/data/RB4DX/.index-b";
    fd=kopen(slot,2,0);assert(fd>=0);assert(kseek(fd,20,0)==20);
    unsigned char byte;assert(kread(fd,&byte,1)==1);byte^=0x80;
    assert(kseek(fd,20,0)==20);assert(kwrite(fd,&byte,1)==1);assert(!kclose(fd));
    cold_boot();expect("/data/RB4DX/ps4/dx/config.bin","NEFAULT");
    expect("/data/RB4DX/ps4/dx/other.bin","SECOND");
    assert(sceKernelUnlink("/data/RB4DX/ps4/dx/config.bin")==0);
    cold_boot();assert(!dx_exists("/data/RB4DX/ps4/dx/config.bin"));
    assert(open("/data/RB4DX/ps4/dx/config.bin",0)<0);
    fd=open("/normal.bin",0x601,0666);assert(fd>=0);assert(write(fd,"normal",6)==6);assert(!close(fd));
    expect("/normal.bin","normal");
    assert(open("/data/RB4DX/ps4/../../../../normal.bin",0x601,0666)<0);
    expect("/normal.bin","normal");
    assert(open("/data/RB4DX/ps4/../.index-a",0x601,0666)<0);
    puts("PASS: bundled reads, legacy paths, safe normalization, COW, persistence, interrupted index writes, checksum recovery, tombstones, normal file behavior.");
    printf("Isolated fixture: %s\n",root);
    return 0;
}
