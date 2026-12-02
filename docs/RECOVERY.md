# Recovery

See the [CH341A guide](../firmware/recovery/CH341A.md) for safe chip
identification and voltage checks. Add `--chip-model` and `--chip-bytes`
to backup intake when physical measurements establish them. The utility
checks recorded capacity against all three byte-identical files and writes
a read-only copy in a new board-specific directory. Keep another copy
offline. For restoration use the original chip-specific image and verify a
separate complete readback. There is no web flash or automated programmer.
