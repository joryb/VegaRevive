# Windows hardware validation

Run `python3 -m validation.research_queue windows` for the ordered
17-stage qualification queue. Each stage records required evidence scope,
dependency, test procedure and recovery action.

Begin with physical board identity, independent original SPI and
external recovery. Collect Windows PCI enumeration and match actual
hardware IDs against an unmodified signed candidate. Driver installation
is an explicit operator action. Verify initialization and resource status
before VRAM allocation and device-bound Vulkan/OpenCL correctness.
DirectX and MiniDP are independent optional graphics stages. A working
headless compute mode can progress through stability without display.

The later stages require sustained correctness, Linux regression on the
same ROM, secondary GPU operation, multiple independently tested cards,
and Universal evaluation. The evaluator rejects missing prerequisites and
changed board/ROM/device bindings. Imported labels alone grant no hardware
write authority. All current physical stages are BLOCKED.

During a failure stop workloads and retain the driver/event/PCI evidence.
Use the diagnostic display GPU where necessary. Firmware recovery requires
the independent programmer and exact original verified bytes. No firmware
write is part of this queue.
