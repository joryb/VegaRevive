# Initial attended commissioning

Keep each card on its original firmware. Treat MI25-A/B independently despite
matching part numbers. Follow FIRST_BOOT_RUNBOOK.md for power, cooling, SPI chip
voltage, three distinct matching reads, private archives and Stock intake.

```sh
python3 -m validation.commission discover
python3 -m validation.commission procedure
python3 -m validation.commission init /private/MI25-A --board MI25-A --serial ACTUAL_SERIAL --manufacturing ACTUAL_ID --pcb-color OBSERVED_COLOR --operator OPERATOR
python3 -m validation.commission plan /private/MI25-A
```

Existing inspect/backup/pci/driver/monitoring commands forward to validation.stock.
They do not install drivers or flash firmware. After monitoring admission:

```sh
python3 -m validation.commission run /private/MI25-A vram --hip-index ACTUAL_INDEX --hip-lab HIP_LAB --vram-build NEW_BUILD_DIRECTORY --attended
python3 -m validation.commission run /private/MI25-A hip --hip-index ACTUAL_INDEX --hip-lab HIP_LAB --attended
```

Continue Vulkan/OpenCL/BLAS/Torch and progressive thermal stages using the Stock
runbook. Once vram and thermal_30m pass, additional supervised collectors are:

```sh
python3 -m validation.commission run /private/MI25-A transfers --hip-index ACTUAL_INDEX --transfer-binary PINNED_BINARY --transfer-sha256 SHA256 --library-dir ISOLATED_LIBRARY_DIRECTORY --attended
python3 -m validation.commission run /private/MI25-A inference --llama-bin PINNED_LLAMA_BIN_DIRECTORY --model-cache LOCKED_TINY_MODEL_CACHE --attended
python3 -m validation.commission report --board-state /private/MI25-A --board-state /private/MI25-B --output /private/commissioning-report.json
```

Use real observed values and existing private parent directories. The report
binds validated Stock attempt pointers, detects stale live identity and enforces
its ordered prerequisites. PASS is scoped to the named source evidence; the
report grants no hardware-control authority. The VRAM test covers only the
allocated64MiB buffer, not all16GiB of HBM. Multi-device distribution, full HBM
coverage, recovery qualification and production workload certification remain
separate requirements. Missing execution appears BLOCKED or NOT_TESTED.

A developer SDK built with --vram-build includes the compiled pattern collector
and its source/executable hashes in SDK_DIRECTORY/bin. Pass that bin directory
as --vram-build to avoid recompilation. The isolated HIP runtime is still
required; executable presence is not proof of GPU compatibility.
