# Isolated REA and Ghidra compatibility

Actual offline native decompilation passed through both the public CLI and a
new MCP child session. REA6.7.0 accepts Ghidra12.1.4. The old connected process
finds12.2 and rejects that version; its headless executable, native decompiler
and Java checks had passed. Replacing firmware inputs would not fix that
provider-version rejection. No client configuration or global Java was changed.
The already-running connection remains unchanged; use the isolated command
below or reconnect a client explicitly configured with this environment.

The toolchain locks the [official12.1.4 release](https://github.com/NationalSecurityAgency/ghidra/releases/tag/Ghidra_12.1.4_build)
archive to569,649,598bytes and SHA-256
`ddac49f903da9d5bac833e5cc79395098b9c33cfd3279be5f31bd00387d2d4db`.
The release asset's published digest was independently retrieved from GitHub's
release API. Existing Ghidra12.2 is preserved. The isolated installation uses
the existing full JDK25.0.5, a768MiB Java heap and external temporary storage.
This is a tested combination, not a statement that12.1.4 requires Java25.

```sh
python3 -m firmware.rea_env acquire /external/rea-cache
python3 -m firmware.rea_env stage /external/rea-cache/ghidra_12.1.4_PUBLIC_20260921.zip \
  /external/new-rea-env --java-home /existing/full-jdk \
  --rea /existing/rea6.7.0/bin/rea
python3 -m firmware.rea_env doctor /external/new-rea-env --output /external/new-doctor
python3 -m firmware.rea_env decompile /external/new-rea-env /external/uefi-driver.efi \
  --procedure 0x14e4 --output /external/new-entry-evidence
python3 -m firmware.rea_env mcp /external/new-rea-env /external/uefi-driver.efi \
  --procedure 0x15c4 --output /external/new-mcp-evidence
```

The supplied-ROM fixture is extracted with the existing parser/GOP tooling.
Its SHA-256 is
`e941ec7b857c6b4581223a916375425bd306a60094f322501cc57756ad540100`.
Both runs read the same file without modifying it. CLI entry0x14e4 and MCP
Supported0x15c4 returned typed subject-bound Ghidra12.1.4 evidence. MCP also
retained assembly, function/body metadata, incoming/outgoing references, callers
and callees, and closed the target/session. The latter resolves calls0x3114,
0x3284 and0x51a0. Files and original evidence hashes are indexed in
[rea-verification.json](../firmware/analysis/phase10/rea-verification.json).
Full public tool responses remain in the external directories recorded there;
only selected research text/metadata are checked in, not the EFI or ROM.

The wrapper rejects unsafe archive members, expansion beyond its resource
budget, unsupported versions and mismatched Java/launcher identity. It does
not rehash the entire expanded Ghidra tree before every run; protect the staged
toolchain as operator-controlled executable software. The manifest is an
integrity record, not remote authorization. Analysis subprocesses run in one
owned POSIX process group. Timeout/interruption cleanup covers Node, REA and
Java descendants, with logs and failure journal preserved. A zero exit code
alone cannot pass: typed operation, provider, subject hash, procedure and
nonempty pseudocode must match. Synthetic failure tests exercise these rules.

Pseudocode is a reconstruction. Ghidra reports an unreachable-block removal
near0x17a8 and an unresolved return register in this function. The retained
assembly is therefore authoritative for the alternate ROM branch and return
flow; the C output cannot establish that this branch is impossible at runtime.
No protocol name, physical connector, SMU architecture or original source is
inferred solely from an automatically named function. All physical execution,
display output, firmware writes and hardware certification remain NOT_RUN.
