#pragma once
#include <GoldHEN/Common.h>
#include <fcntl.h>
#include <sys/stat.h>
#include "generated/kernel_offsets.h"

extern uintptr_t dx_kernel_base;
extern unsigned dx_kernel_kind;
#define KFN(name,type) ((type)(dx_kernel_base+kernel_offsets[dx_kernel_kind].name))
#define kopen KFN(sceKernelOpen,int32_t (*)(const char *,int32_t,mode_t))
#define kclose KFN(sceKernelClose,int32_t (*)(int32_t))
#define kread KFN(sceKernelRead,int64_t (*)(int32_t,void *,size_t))
#define kwrite KFN(sceKernelWrite,int64_t (*)(int32_t,const void *,size_t))
#define kseek KFN(sceKernelLseek,int64_t (*)(int32_t,int64_t,int32_t))
#define kstat KFN(sceKernelStat,int32_t (*)(const char *,OrbisKernelStat *))
#define kfsync KFN(sceKernelFsync,int32_t (*)(int32_t))
#define kren KFN(sceKernelRename,int32_t (*)(const char *,const char *))
#define kunlink KFN(sceKernelUnlink,int32_t (*)(const char *))
#define kmkdir KFN(sceKernelMkdir,int32_t (*)(const char *,mode_t))
#define krmdir KFN(sceKernelRmdir,int32_t (*)(const char *))

int dx_fs_init(void);
int dx_resolve(const char *,char *,size_t);
int dx_write_path(const char *,char *,size_t,int);
const char *dx_key(const char *);
int dx_owned(const char *);
int dx_normalize(const char *,char *,size_t);
int dx_copy_raw(const char *,const char *,int);
int dx_parent_dirs(const char *);
