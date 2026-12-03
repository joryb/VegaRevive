# Firmware branches

| Branch | Foundation | Present status |
| --- | --- | --- |
| Stock | Verified physical MI25 image | VR-0 BLOCKED. Community MI25 is a reference. |
| Pro | Supplied WX 9100 firmware | VR-1 VERIFIED for reference byte identity. Its compatibility with D05133 is BLOCKED. |
| Hybrid | Physical MI25 base and independently qualified modules | VR-5 BLOCKED. Dependencies enumerated without transplanting bytes. |

Stock, Pro and Hybrid are firmware development lanes tracked on the
`phase-3` Git branch. Each progresses through independent tests. The
catalog covers VR-0 through VR-7 and leaves the production foundation open.
`python3 -m firmware.branches list` exposes the machine-readable catalog.
Use `python3 -m firmware.branches plan --help` for module planning.

Use `python3 -m firmware.branches.composition spec.json` to check a base
ROM and named module donors. The spec provides `branch`, `board`,
`base`, `donors` (alias to relative ROM file) and `modules` (module
ID to donor alias). The planner checks Vega 10 identity and checksums,
orders selected dependencies and records donor mismatches. Placement,
integrity, physical routing and electrical compatibility remain gates.
