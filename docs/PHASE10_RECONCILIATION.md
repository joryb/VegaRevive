# Phase10 source and evidence reconciliation

Phase10 starts from Phase9 final `2e4a2c7187865c76cbecaae0708b0b15e6e00b3d`.
The repository remains experimental and PARTIAL. Physical MI25 execution,
Windows driver start, display output, tuning and firmware writes are NOT_RUN.

## Why GitHub can show an earlier phase

On 2026-12-06, both the live GitHub repository API and remote symbolic HEAD
identified `main` as the default branch at
`935c0f7802fa64fae3831164e547fb719a65e561` (the original import).
The remote `phase-9` branch points to
`2e4a2c7187865c76cbecaae0708b0b15e6e00b3d`, matching the local Phase9 final.
`main` is an ancestor of Phase9, which contains 55 additional commits. The
Phase3 through Phase9 branch history is present. An older default-branch view
therefore does not demonstrate missing later source. No default-branch change,
merge into main or history rewrite was performed. The initial remote lookup
had no `phase-10` ref; subsequent Phase10 publication is a separate action.

Browse [Phase9 source](https://github.com/joryb/VegaRevive/tree/phase-9) or its
[exact final commit](https://github.com/joryb/VegaRevive/tree/2e4a2c7187865c76cbecaae0708b0b15e6e00b3d).
Use GitHub's branch selector to inspect the requested phase. For a new isolated
source checkout, the pinned reproduction is:

```sh
git clone --branch phase-9 --single-branch https://github.com/joryb/VegaRevive.git VegaRevive-phase9
cd VegaRevive-phase9
git checkout --detach 2e4a2c7187865c76cbecaae0708b0b15e6e00b3d
bash scripts/verify-phase9.sh
```

A moving branch is a discovery convenience; the exact commit and receipt digests
identify a reproducible baseline. The Phase10 report will identify its own
published commit. `main` is preserved independently.

## Evidence reviewed

The Phase9 report, task ledger, QA handoff and verification/SDK/CI/status receipts
were inspected. Saved results report 281 full-source tests with 12 optional
Torch skips, a separate 18-test Torch CPU supplement without skips and a
60-test Phase9 subset without local skips. These are historical receipts,
not Phase10 executions. Source and packaged-code commits differ from later
receipt-only commits; compare each receipt's explicit source binding.

The Phase10 root workstream also reran the complete `verify-phase9.sh` chain
and recorded PASS before edits; its fresh log digest and actual test-run counts
are separate in the reconciliation receipt. This fresh regression does not
upgrade physical qualification.

No independent Blot findings were supplied. The QA handoff is a reproduction
procedure, not evidence that an independent reviewer performed it. Phase9's
PARTIAL label and all physical gates are retained. A Windows prose discrepancy
is reconciled in [PHASE10_WINDOWS.md](PHASE10_WINDOWS.md): the old introduction
says catalog verification is pending, while the final bound receipts show PASS
under a hosted runner policy. Neither implies device initialization.

## Source-only and restricted-file audit

At the clean baseline, the index contained 1,013 regular textual source,
research and evidence files (15,557,018 bytes), no untracked files and 162 ignored
files. Ignored metadata classified 161 Python bytecode caches and one restricted
local firmware image. Those files were preserved. Restricted firmware content,
its original pathname and its digest were not opened or exported by this audit.
No tracked executable, archive or NUL-bearing binary candidate was detected.
A separate metadata-only pass across all reachable refs inspected1,682 named
object entries and found no candidate ROM/driver/archive/model-binary extension
or sensitive credential-file name. Historical object contents were not rescanned.

The literal credential scan covered private-key markers, common GitHub/OpenAI
and AWS token forms and credential-bearing HTTP URLs in regular tracked text.
One URL pattern occurred in an explicit invalid-endpoint rejection fixture;
review resolved it as synthetic. No unresolved literal credential match was
found. This bounded scan is not an exhaustive proof that arbitrary secret
formats cannot occur. Tracked fixture/public PCI metadata is retained; no new
physical intake or unique unit identity was acquired or exported. No private
backup, driver package, original ROM or model weight is added by this workstream.

The sanitized receipt is
[`benchmarks/phase10/reconciliation.json`](../benchmarks/phase10/reconciliation.json).
It records counts, categories, policy boundaries and historical receipt hashes.
External review logs remain outside the source tree. Audit the final tracked
diff separately before publishing because other Phase10 work continues after
this clean-baseline snapshot.
