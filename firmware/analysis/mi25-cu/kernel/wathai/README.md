# Dual MI25 workstation checkpoint · 2026-12-20

The green MI25 drives Ubuntu through MiniDP. Both cards report 64 CUs.
The PSU-powered Wathai follows the hottest of six GPU temperature readings.
The GT 730 still supplies the firmware and GRUB display. Keep it installed.

## What is running

| Component | Verified configuration |
|---|---|
| Host | ASUS X99-A, BIOS 3801, Ubuntu 24.04, 6.8.0-155-generic. Above 4G decoding on, CSM off. |
| Brown MI25, 03:00.0 | Boot-specific 64 CU driver trial. Stock 110 W cap retained. |
| Green MI25, 06:00.0 | Linux DP-4 via MiniDP to HDMI at 1600 × 900, 60 Hz. Display tables supplied in RAM. |
| GT 730, 07:00.0 | Boot VGA. Move the monitor here before using firmware setup or GRUB. |
| Cooling | Wathai 12038, 12 V, 2 A, PSU supply with PWM and tach on CHA_FAN3. Only NCT6791 PWM4 is controlled. |
| Boot | Normal initramfs, display service and fan service. No ROM flash or voltage increase. |

See the [hardware findings](../../FINDINGS.md), [driver build](../display/README.md)
and [64 CU measurements](../../coverage64.txt). Commit 4c3cba5 also preserves
the cooling inventory and supervision fixes, MI25 deployment probe selection,
CPU runtime fixes and tests. Earlier phase release archives have their own
qualification scope.

## Boot and recovery

Seven obsolete custom trials were removed. Ubuntu and its advanced recovery
options remain. The [two current entries](custom.cfg.example) share the tested
PCI resource arguments, stock driver blacklist and VegaRevive display service.

* **vr-dp-fans-155** is the configured default. It adds
  `acpi_enforce_resources=lax modules_load=nct6775`. Linux otherwise refuses
  access to ports 0x295–0x296 reserved by ACPI. Concurrent firmware access
  remains a risk. The profile was booted manually and the generated default
  verified. A subsequent unattended cold boot is still pending.
* **vr-dp-155** retains the same experimental display and CU module with
  BIOS fan control and normal ACPI enforcement. Select it on the GT 730
  if sensor access causes trouble. For distribution driver recovery use
  Ubuntu or Advanced options with the GT 730. MI25 initialization under
  stock settings may fail.

To make the fallback persistent, set `GRUB_DEFAULT=vr-dp-155` in
`/etc/default/grub.d/99-vegarevive.cfg` and run `sudo update-grub`.
Do not remove the kernel or replace the distribution module.

## Restoring this host

1. Preserve the existing GRUB files. Check the kernel, PCI addresses and
   cooling wiring against the table. The example contains machine-specific
   PCI, memory and disk hints. Use the actual root UUID in place of every
   REPLACE_WITH_ROOT_UUID. Preserve any unrelated custom entries.
2. Restore the [display service and matching module](../display/README.md).
   Verify display.ko against [MODULES.sha256](../display/MODULES.sha256).
   Confirm the fallback works before enabling the fan profile.
3. Merge the two entries into /boot/grub/custom.cfg. Run
   `sudo grub-script-check /boot/grub/custom.cfg`. Test the fan entry manually.
   Confirm NCT6791, PWM mode 1, BIOS enable mode 5, and the physical fan mapping
   before enabling software control. Do not infer header numbers from Linux names.
4. From this directory on the verified host, with no other PWM4 controller,
   install the service and check the live readings.

```sh
sudo install -Dm644 control.py /usr/local/lib/vr-wathai/control.py
sudo install -m644 vr-wathai.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now vr-wathai.service
systemctl show vr-wathai -p ActiveState -p StatusText -p NRestarts
```

5. After confirming cooling and display, install the supplied 99-vegarevive.cfg
   in /etc/default/grub.d/, run `sudo update-grub`, then
   `sudo grub-script-check /boot/grub/grub.cfg`. Verify the generated default
   and check `sudo grub-editenv list` for a one-time override.

## Fan behavior and limits

A five-second 70% pulse raised fan4 from 2,896 to 4,153 RPM. The operator
identified the sound. BIOS mode 5 resumed at five seconds and RPM returned
to 2,848. Fan1 and fan2 stayed near their original speeds. At 28 °C the
service recorded 2,606 RPM at 35%. The operator accepted that idle setting.

| Hottest edge, junction or HBM reading across both GPUs | ≤30°C | 40°C | 50°C | 60°C | ≥65°C |
|---|---:|---:|---:|---:|---:|
| PWM duty | 35% | 45% | 60% | 80% | 100% |

The controller interpolates between points every two seconds. Increases
apply on the next sample. Decreases are limited to two percentage points
per sample. Missing or invalid GPU readings and tach below 1,000 RPM request
full duty while PWM access works. The service has a 12-second watchdog and
attempts BIOS restoration on exit. A stalled fan or lost hardware access
can still defeat cooling. There is no workload shutdown or stale-value
detection in this service. Sustained thermal qualification remains open.

Use `sudo systemctl stop vr-wathai` to return PWM4 to BIOS mode 5.
Check RPM and mode after stopping. Use `sudo systemctl disable --now vr-wathai`
to keep it off. The service starts only with the two matching boot parameters.
Run `python3 -B test_control.py` for an offline curve, fault and restoration
test using temporary files. The live controller was left unchanged for this snapshot.
