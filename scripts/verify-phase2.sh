#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
out=firmware/analysis/phase2
wx_local=firmware/reference/wx9100.local.rom
efi_local=firmware/reference/wx9100-extracted.local/pci-1-uefi.efi
[[ -f "$wx_local" ]] || wx_local=../AMD.WX9100.16384.180922.rom
[[ -f "$efi_local" ]] || efi_local=../wx9100-decompiled/images/uefi-driver.efi
wx="${VEGAREVIVE_WX_ROM:-$wx_local}"
efi="${VEGAREVIVE_WX_EFI:-$efi_local}"
mi=firmware/reference/mi25-community.local.rom
python3 -m unittest discover -s tests -v
python3 -m firmware.parser inspect "$wx" | cmp - "$out/wx9100.json"
python3 -m firmware.parser inspect "$mi" | cmp - "$out/mi25-community.json"
python3 -m firmware.parser compare "$wx" "$mi" | cmp - "$out/wx9100-vs-mi25.json"
python3 -m firmware.gop "$efi" | cmp - "$out/gop.json"
printf '%s\n' 'PASS: Phase 2 firmware reports reproduced byte for byte.'
