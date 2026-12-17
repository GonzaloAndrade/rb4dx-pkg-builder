#pragma once
#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <stdarg.h>
#include <string.h>
#include <sys/types.h>
typedef uint16_t OrbisKernelMode;
typedef struct { unsigned char unused[256]; } OrbisKernelStat;
int kopen(const char *,int,mode_t);
int kclose(int);
int64_t kread(int,void *,size_t);
int64_t kwrite(int,const void *,size_t);
int64_t kseek(int,int64_t,int);
int kstat(const char *,OrbisKernelStat *);
int kfsync(int);
int kren(const char *,const char *);
int kunlink(const char *);
int kmkdir(const char *,mode_t);
int krmdir(const char *);
int dx_fs_init(void);
const char *dx_key(const char *);
int dx_owned(const char *);
int dx_normalize(const char *,char *,size_t);
int dx_resolve(const char *,char *,size_t);
int dx_parent_dirs(const char *);
int dx_copy_raw(const char *,const char *,int);
