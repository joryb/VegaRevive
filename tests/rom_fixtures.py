"""Paths to supplied firmware fixtures, kept outside Git."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "firmware/reference"
REA_RESULTS = ROOT / "firmware/analysis/rea-wx9100"
LEGACY_WX = ROOT.parent / "AMD.WX9100.16384.180922.rom"
LEGACY_EFI = ROOT.parent / "wx9100-decompiled/images/uefi-driver.efi"
LOCAL_WX = REFERENCE / "wx9100.local.rom"
LOCAL_EFI = REFERENCE / "wx9100-extracted.local/pci-1-uefi.efi"

WX = Path(os.environ.get("VEGAREVIVE_WX_ROM", LOCAL_WX if LOCAL_WX.exists() else LEGACY_WX))
EFI = Path(os.environ.get("VEGAREVIVE_WX_EFI", LOCAL_EFI if LOCAL_EFI.exists() else LEGACY_EFI))
MI25 = REFERENCE / "mi25-community.local.rom"
