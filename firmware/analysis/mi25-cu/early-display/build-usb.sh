#!/bin/sh
set -eu
u=${EFI_PREFIX:-/usr}
gcc -I"$u/include/efi" -I"$u/include/efi/x86_64" -fpic -fshort-wchar -mno-red-zone -fno-stack-protector -ffreestanding -DEFI_FUNCTION_WRAPPER -c inventory.c
ld -nostdlib -znocombreloc -T "$u/lib/elf_x86_64_efi.lds" -shared -Bsymbolic "$u/lib/crt0-efi-x86_64.o" inventory.o -L"$u/lib" -lefi -lgnuefi -o inventory.so
objcopy -j .text -j .sdata -j .data -j .rodata -j .dynamic -j .dynsym -j .rel -j .rela -j .reloc --target=efi-app-x86_64 inventory.so BOOTX64.EFI
test ! -e inventory.img
truncate -s 32M inventory.img
mkfs.vfat inventory.img
mmd -i inventory.img ::EFI ::EFI/BOOT
mcopy -i inventory.img BOOTX64.EFI ::EFI/BOOT/
