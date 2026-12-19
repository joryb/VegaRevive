"""Verify the one-boot selector diagnostic. Run unprivileged with journal access."""
import pathlib, subprocess, re
P = pathlib.Path
base = P(__file__).resolve().parent
def require(ok, message):
    if not ok:
        raise SystemExit(message)
require((base/'prior-boot-id').read_text() != P('/proc/sys/kernel/random/boot_id').read_text(), 'Pending reboot')
cmd = P('/proc/cmdline').read_text().split()
require('systemd.wants=vegarevive-cu60-155.service' in cmd, 'Not the diagnostic boot')
note = P('/sys/module/amdgpu/notes/.note.gnu.build-id').read_bytes()
require(note[-20:].hex() == '5f5db1813dffb5b2b83ba0f066295590f0252d11', 'Diagnostic module build ID not loaded')
log = subprocess.check_output(['journalctl','-k','-b','--no-pager','-o','cat'],text=True)
matches = [line for line in log.splitlines() if 'VegaRevive: brown MI25 60 CUs enumerated' in line]
require(matches and all('0000:03:00.0' in line for line in matches), 'Check selector log or journal access')
for bus,version,cap,count in [('03','113-D0513500-S00',110,60),('06','113-D0513300-C104',260,64)]:
    bdf = f'0000:{bus}:00.0'
    dev = P('/sys/bus/pci/devices')/bdf
    require((dev/'vbios_version').read_text().strip()==version, bdf+' VBIOS mismatch')
    require(int(next(dev.glob('hwmon/*/power1_cap')).read_text())==cap*1000000,bdf+' cap mismatch')
    output = subprocess.check_output([base.parent.parent/'cu-review/cu',f'/dev/dri/by-path/pci-{bdf}-render'],text=True)
    require(re.search(r'active '+str(count)+r'$',output.splitlines()[0]),bdf+' CU mismatch')
    print(output.splitlines()[0])
print('PASS: diagnostic build, brown-only match, stock limits and expected test counts')
