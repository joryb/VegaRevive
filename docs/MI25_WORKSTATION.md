# VegaRevive workstation installer

This installer restores the tested X99-A dual MI25 workstation. Run it from the Ubuntu desktop account. Keep the private installer off public repositories. It contains the reviewed patched module with donor-derived display tables and a digest of the onboard Ethernet identity. It does not contain your keys, chat history or GGUF files.

## Restore

Keep a copy of the installer off the system disk before reinstalling Ubuntu. Use Ubuntu 24.04 amd64 with the tested 6.8.0-155-generic kernel, matching modules, stock initramfs, Python 3.12, Ubuntu GRUB with 41_custom, UEFI and the original ext4 root layout. The installer will stop on a kernel mismatch. It does not downgrade the kernel, change Secure Boot, or rewrite the firmware. The pinned experimental kernel needs separate maintenance and testing before any upgrade.

Keep the GT 730 installed for GRUB. Check BIOS 3801, Above 4G decoding on, CSM off and the original slots. Check both cards' power and forced airflow. Confirm the 12 V 2 A Wathai receives power from the PSU and only PWM and tach signals from CHA_FAN3. The physical air path and adapter cannot be identified from sysfs.

Run the following from the directory containing your personal installer. If copying removed the executable bit, use chmod 700 on the file first.

```bash
./VegaRevive-Installer.pyz --check
./VegaRevive-Installer.pyz --apply --confirm-wiring
```

A fresh install needs network access to Ubuntu packages, npm and Hugging Face. Budget at least 36 GiB of free space on one filesystem. Use `--cache /path/to/cache` to reuse the three exact Qwen4 shards and the matching Q8_0 vision projector in [the manifest](../firmware/analysis/mi25-cu/inference-8k-20261220/artifacts.json). The installer verifies each SHA-256. Cache and app files use hard links when possible. Treat cached models as immutable. On separate filesystems allow space for a second copy.

If the installer reports that the host has been staged, reboot manually and select **VegaRevive - MiniDP + fan sensors** (vr-dp-fans-155) from GRUB. The entry label includes “default” from the original checkpoint. The installer does not change which entry GRUB selects automatically. Verify airflow after boot, then finish with the same installer.

```bash
./VegaRevive-Installer.pyz --apply
./VegaRevive-Installer.pyz --verify
```

Verification reads approximately 32 GiB. It checks the deployed system files, driver switches, cooling, Qwen model digests, authenticated models endpoint and CCR gateway/profile. It runs no stress test. Existing compatible user installations are reused in place. Conflicting files stop installation. A missing dependency in a pre-existing unmanaged deployment can require separate repair.

## What gets installed

* The exact [64 CU and MiniDP build](../firmware/analysis/mi25-cu/kernel/display/README.md) is installed as a separate module under /usr/local/lib/vegarevive-dp-155. Only the custom entries request the loader. The normal Ubuntu driver stays in place. The in-memory patches are specific to the two firmware identities. No VBIOS write, voltage change or power-cap override occurs.
* [Fan control](../firmware/analysis/mi25-cu/kernel/wathai/README.md) uses the hottest of six GPU sensors. Only the fans profile opts into ACPI lax resource enforcement. That parameter can allow conflicts with firmware access. The fallback profile uses BIOS cooling. The lm-sensors configuration changes the displayed channels.
* A fresh deployment uses ~/.local/share/vegarevive/ai. It installs llama.cpp Vulkan b13548, Qwen4-35B-A3B Q4_K_M with the CPU-hosted Q8_0 image encoder, Node.js 24.24.0, npm, Claude Code 2.1.353 and CCR 3.1.6. The installer uses application-local tools and a separate CCR directory. The isolated profile routes to the local Qwen server. It does not need an Anthropic model key. Keep the installation directory private.
* The service retains its historical qwen3268 name. The actual settings are 12 Brown and 28 Green transformer blocks, output weights on the host, 65,536 context allocation, batch 8 and microbatch 1. The 109 W and 250 W software stops use sampled readings and cannot prevent transients. Sessions have a four-hour time limit. Use attended with working airflow. One 65,212-token uncached text retrieval passed. See [the measured run](../firmware/analysis/mi25-cu/inference-8k-20261220/prefill/live-64k.json).

Open Qwen Local from the applications menu, or run `qwen-local` after ~/.local/bin is on PATH. Use Qwen Local Key for the browser prompt. Run `claude-qwen` from the project directory. Web chat listens on 127.0.0.1 port 8080. CCR uses loopback ports 3456 and 3458. The router client key differs from the Qwen key.

## Recovery

Stop inference with `systemctl --user stop qwen3268`. Review `journalctl --user -u qwen3268` and `systemctl status vr-wathai` before retrying a power or cooling stop. For the managed installation, stop the router with the following command.

```bash
app="$HOME/.local/share/vegarevive/ai"
PATH="$app/node/bin:$PATH" CCR_INTERNAL_HOME_DIR="$app/router" "$app/tools/bin/ccr" stop
```

If the boot profile fails, use the GT 730 to select ordinary Ubuntu, or the display-only fallback for a fan issue. Avoid GPU loads until verified cooling is restored. The installer removes newly copied system files on a failed system-file install. It does not automatically remove packages, cached models or previously completed steps.

## Source and tests

On this branch, `./install.sh --workstation --check` enters the same workflow. To export a private installer from the working host, use `./install.sh --workstation --pack "$HOME/VegaRevive-Installer.pyz"`. The packer checks the published module digest and collects only the listed payloads. Never publish the resulting archive. See the [kernel build notes](../firmware/analysis/mi25-cu/kernel/README.md) for provenance.

```bash
python3 -m unittest discover -s scripts/workstation -p 'test_*.py'
```

## VegaRevive Astra

Open **VegaRevive Astra** from Ubuntu's application menu. This native GTK window plots 120 samples at one-second intervals and reads GPU identity, clock, voltage, VRAM, load, cooling, and system CPU telemetry. The CPU ID is the family/model/stepping signature, not a serial number. The temperature pair is package temperature and the critical value from coretemp. Memory totals are usable capacities reported by Linux.

Use **Settings** to stage changes. **Reload** discards staged values. **Stage defaults** fills in the original OEM caps, automatic GPU clocks, a 35% fan minimum, CPU maximum at 100% and Turbo allowed. Review the diff before applying. Only the fixed root-owned helper uses pkexec. Settings are runtime-only and are reset at reboot. Existing benchmark launchers still expect factory caps and automatic clocks.

- The power controls use whole watts. The administrator helper checks the driver range, OEM default and fixed maxima of 110 W Brown and 260 W Green. The exposed zero minimum is excluded. Very low caps may be rejected or cause instability. Keep access to the GT 730 and prefer small changes.
- GPU core ceilings select the existing performance states up to that level. These are requests to the driver. Confirm actual clocks in the monitor. The green card runs the display. Avoid tuning it during a session you cannot afford to lose. GPU changes require idle cards and pause Qwen Local after confirmation. This clears its prompt cache. Qwen's watchdog checks the approved caps and DPM modes at startup and throughout a session. The 109 W and 250 W software stops stay in place. A lower configured cap can stop a run sooner.
- The Wathai control sets a shared minimum duty cycle. The original temperature curve or full-speed fault response takes priority whenever it requests more airflow. Neither MI25 has an onboard fan.
- Intel Turbo Boost and maximum performance percentage use the existing Intel P-state interface. Voltage, multipliers, overclocking, HBM tuning, BIOS writes and firmware changes are excluded.
- A failed transaction attempts to restore the previous settings. If a rollback fails, stop workloads and check the settings or reboot. The GUI is a monitor, not a substitute for the independent watchdog.

The installer provisions Astra from scripts/workstation/astra. The original Qwen monitor experiment is preserved separately. Run the fixture tests from scripts/workstation/astra using python3 -m unittest test_astra. The graphical smoke test uses the installed helper and live sensors but cancels the confirmation dialog.

## December 22 workstation checkpoint

Astra includes Monitor, Settings and Inference. The NCT6791 controller uses 254/255 at the top of its curve because 255 read back as disabled manual control on this machine. The optional 91-vegarevive-green.rules selects the display MI25 at PCI 06 for GNOME. Verify PCI layout first. A windowed 1280×720 Godot training test reached 59–60 FPS with VSync after reboot.

Brown's 661-byte PowerPlay table is smaller than both studied WX9100 tables (674 and 681 bytes). The kernel's table setter rejects oversized writes. Neither donor's regulator sequence matched. No firmware change. At microbatch 32 the guarded 90 W and 80 W Brown trials reached 110 and 109 W respectively. A microbatch 24 repeat at 109 W reported 124 W. These stopped trials provide no throughput measurement.

See the [standalone H3 test](../scripts/workstation/h3/README.md) for the gfx900 workaround and render limitations.
