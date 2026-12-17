#pragma once
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
#include <orbis/libkernel.h>
struct proc_info { int unused; };
typedef struct NativeHook { void *stub; } NativeHook;
void native_log(const char *, ...);
void native_sort_patch(void);
char *native_return_text(int,const char *);
int dx_exists(const char *);
void *dx_game_file(const char *,int);
#define klog native_log
#define HOOK_INIT(name) extern void original_##name(void); NativeHook Detour_##name={.stub=original_##name}
#define HOOK_EXTERN(name) extern NativeHook Detour_##name
#define HOOK(name) ((void)0)
#define HOOK_CONTINUE(name,type,...) ((type)Detour_##name.stub)(__VA_ARGS__)
#define UNHOOK(name) ((void)0)
