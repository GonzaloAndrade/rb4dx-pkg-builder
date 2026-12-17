#!/usr/bin/env bash
set -euo pipefail
build="static/$1"
sdk=tools/oo-sdk
for source in static/generated/*.c static/fs.c static/bootstrap.c static/generated/gates.S; do
  object="$build/$(basename "${source%.*}").o"
  clang-18 --target=x86_64-pc-freebsd12-elf -ffreestanding -fno-builtin -fno-pic -fno-pie \
    -fno-stack-protector -fno-unwind-tables -fno-asynchronous-unwind-tables -mno-red-zone -O2 \
    -isysroot "$sdk" -isystem tools/OpenOrbis/include -isystem "$sdk/include" \
    -I static/include -I upstream/include -I static -c "$source" -o "$object"
done
ld.lld-18 -m elf_x86_64 --no-undefined -e dx_bootstrap -T static/generated/link.ld \
  "$build"/*.o -Map="$build/payload.map" -o "$build/payload.elf"
