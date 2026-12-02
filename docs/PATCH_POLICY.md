# Patch policy

Use `python3 -m firmware.powerplay ROM` to inspect the known PowerPlay layout.
Pass a named frequency field, its verified original and proposed 10 kHz
value for a byte preview. `firmware.patcher` keeps the approved ROM policy
empty. Real ROM dry runs requiring that policy are rejected. Checksum repair
and reversible bytes were tested on synthetic data. Live compatibility,
CA or signature coverage, thermal and electrical dependencies, three
independent physical reads and user authorization precede a candidate image.
