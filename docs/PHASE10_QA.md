# Phase10 independent workstream review

This review is a separate engineering workstream in the Phase10 team. No
independent Blot report was supplied, and no third-party certification is
claimed. Firmware execution, physical MI25 compute, Windows driver start,
clock/voltage/power trials and physical display output remain NOT_RUN.

## Findings repaired and verified

| Finding | Repair / meaningful regression |
|---|---|
| REA CLI timeout could leave Ghidra/Java descendants alive | An owned POSIX session/process group receives TERM then KILL on timeout/interruption. A synthetic parent and SIGTERM-ignoring descendant are both stopped by the regression. |
| REA exit0 alone could label an unrelated/empty result PASS | Bounded typed JSON validation binds doctor to healthy supported Ghidra12.1.4 and REA6.7.0; pseudocode binds operation, provider/profile, subject SHA, requested procedure and nonempty result. Invalid exit0 produces a failed journal. |
| CLI release suffix matching accepted a different version | Exact release equality; a synthetic16.7.0 launcher result is rejected. |
| Early MCP failure could lack evidence.json and lose the failure journal | The journal retains null evidence digest, stdout/stderr hashes, process timeout/failure classification and input stability. Regressions cover nonzero, zero-with-missing-evidence and timeout. |
| MCP client-close failure could interrupt transport cleanup | Explicit transport-close fallback; local mock SDK checks connect, analysis and close failures. Saved tool JSON has a16MiB bound. No real REA process or firmware fixture is needed for these tests. |
| ELF suffix sharing could corrupt another dynamic string | HIP workstream protects complete dynamic-string spans, including symbol, dependency and GNU version references, and rejects overlapping search strings. Synthetic ELF regression covers the shared-suffix case. |
| No-GPU startup guard omitted primary DRM nodes | HIP workstream includes KFD, render and primary DRM nodes and refuses caller access before startup. No masking variable is treated as an OS security boundary. |
| Loader parser skipped resolved paths containing spaces | HIP workstream parses every dependency edge, rejects unparsed/unresolved edges and requires the expected HIP/BLAS dependency closure; a paths-with-spaces regression covers the prior omission. |
| Artifact export could overstate startup provenance | Export requires separate loader/version-startup evidence rather than asserting that staging alone established startup. |

Review also checked archive traversal/link/special/encryption/duplicate/size
refusal, external output containment and preservation, exact pinned source and
runtime boundaries, imported manifest authority and retained licensing notices.
No confirmed new Windows qualification source defect was found in the bounded
Models/intake/SetupAPI/signature review. No Windows source extension was added.
The UMC symbolic index/data writes explicitly require inherited `reg_block==0`;
the pinned top-level interpreter resets it, while nested calls inherit state.
The actual caller state and the physical meaning of selector bit15 remain
UNKNOWN. This is bounded engineering evidence, not a proof that every possible
defect has been excluded.

## Executed evidence and limits

| Execution | Current workstream result | Scope |
|---|---|---|
| Windows qualification Python subset |19 tests PASS, zero skips | Offline/synthetic and retained reports; no installation |
| Windows Phase9 PowerShell smoke | PASS using an existing cached PowerShell on Linux | Synthetic CIM/PnP providers; no Windows hardware provider claim |
| New REA archive/output/process/MCP regressions |11 tests PASS, zero skips | Synthetic source fixtures and owned processes; no ROM needed |
| Combined current HIP and REA regressions |25 tests PASS, zero skips | Offline/synthetic ELF, loader parser, process and report checks |
| Firmware coverage regressions |4 tests PASS, zero skips locally | Synthetic ranges/path conditions plus existing local restricted references; clean CI explicitly skips unavailable original references |
| Existing root-produced doctor and GOP entry JSON | Read-only typed validation PASS | No new decompilation executed by this review; root's actual execution is separate |
| Root Phase10 initial `verify-phase9.sh` baseline chain | PASS before implementation | Fresh regression of the old chain; exact run counts and log digest in reconciliation receipt |

Targeted logs are external under `vegarevive-phase10/review/`; hashes and scope
are recorded in
[`benchmarks/phase10/reconciliation.json`](../benchmarks/phase10/reconciliation.json).
The initial clean tree audit and later integration scans are distinct. The
baseline has1,013 indexed text files and one restricted ignored local firmware
image; that image was preserved and not opened/exported by the audit. The
literal credential scanner's single match was a synthetic invalid-endpoint
fixture, with no unresolved credential match.

The final HIP source review accepted the repaired dynamic-string/version-span
protection, runtime-free export and complete loader-edge parsing. The recorded
new CLI/server native+launcher startup passes after relocation, while bench
startup, GPU correctness and model execution remain NOT_RUN. Fresh application
archive extraction also passes with an explicitly reused matching runtime;
a pristine Noble VM and stock Noble HIP ABI compatibility remain unqualified.

Final source and package tests, SDK byte reproducibility and fresh Linux/Windows CI are separate delivery
levels and require their own exact source/receipt bindings.

## Clean-source reproduction

```sh
python3 -m unittest tests.test_phase10_rea tests.test_phase10_hip -v
python3 -m unittest tests.test_phase9_windows tests.test_phase6_drivers tests.test_phase6_windows -v
```

REA regression tests require no archive or actual target. The synthetic MCP
cleanup test uses an already installed Node and local mock SDK; it explicitly
skips when Node is unavailable. The owned process-group test requires POSIX,
and Linux descendant-state observation skips elsewhere. These platform skips
must remain visible on native Windows. Real supported Ghidra/REA and HIP
startup experiments are separate optional external-environment validations,
not fabricated replacements for these tests or for hardware qualification.

See [reconciliation](PHASE10_RECONCILIATION.md), [native workload matrix](PHASE10_COMPUTE_COMPATIBILITY.md)
and [Windows scope](PHASE10_WINDOWS.md) before interpreting a passing result.
All four firmware foundations remain unqualified; none is selected by this QA.


## Hosted CI follow-up

The first Phase10 Linux run47811366553 rejected a synthetic queue directory
because its test patched the shared os.geteuid to1000 while the actual hosted
runner owns files under a different UID. The private-directory ownership check
correctly failed. Removed that numeric test identity patch; inventory and card
acquisition remain synthetic while actual caller-owned private-directory checks
execute. The physical ownership/admission implementation was not weakened.
The targeted15-test platform rerun passed locally. Final hosted rerun status and
source commit are recorded separately in benchmarks/phase10 CI receipts.
