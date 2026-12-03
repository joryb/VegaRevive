# Firmware optimization

The profile engine reuses the revision-aware PowerPlay editor, parser,
protected-region checks and source-digest validation. Its output is an
EXPERIMENTAL JSON research manifest. It records exact changed and reverse
bytes, a preview digest, checksum compensation still required, and a
deterministic manifest digest. Verification reconstructs the proposal from
the original ROM and rejects edited manifests even when their checksum
has been recomputed.

```sh
python3 -m firmware.research profile ROM COMPUTE-ECO --board D05133 --request edits.json > proposal.json
python3 -m firmware.research verify ROM proposal.json
python3 -m firmware.research graph ROM --module core_clock --module powerplay --donor DONOR
python3 -m firmware.research graph ROM --module core_clock --format markdown
```

Graph nodes link modules, physical dependencies and evidence. Donor
table revisions are compared by name. A different ROM digest retains
unresolved board, initialization and electrical dependencies. The graph
reports UNKNOWN and HARDWARE_VALIDATION_REQUIRED where runtime behavior
is unmeasured. Existing decoded fields retain VERIFIED or INFERRED
classifications and their source references.

Read-only inspection is available for all supported tables. Only the
existing PowerPlay editor's supported named fields accept proposals.
Protection thresholds, signed firmware, unknown fields and display
transplants have no new write path. The original input remains the
rollback source. The output never becomes hardware-qualified through
JSON labels. Physical comparison needs the card's independently verified
stock image, cooling, admitted runtime tests and recovery capability.

The runtime system continues to require the root-owned admission record,
matching policy bytes, live VBIOS and selected device identity. Its only
admitted live write is a bounded power-cap decrease. Clock, voltage, SoC,
fan and raw PowerPlay changes remain offline previews or simulations.
The 150, 175, 200, 250 and 300 W targets remain NOT_RUN.

The graph includes transitive module dependencies, ATOM command and data
fields, master directories and opaque byte ranges. VERIFIED classifies a
source-defined binary field encoding; it does not certify physical
behavior or donor compatibility. Unknown byte spans retain UNKNOWN even
when their containing structure has a documented layout.

```sh
python3 -m firmware.research profiles ROM --board 'D05133 community reference'
```

The batch summary reproduces all ten unchanged research-profile manifest
digests. The Phase 5 verifier checks it when the local MI25 comparison ROM
is available. Clean-clone tests use synthetic ROMs instead.
