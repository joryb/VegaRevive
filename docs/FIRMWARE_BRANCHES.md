# Firmware branches

| Branch | Foundation | Present status |
| --- | --- | --- |
| Stock | Verified physical MI25 image | VR-0 BLOCKED. Community MI25 is a reference. |
| Pro | Supplied WX 9100 firmware | VR-1 VERIFIED for reference byte identity. Its compatibility with D05133 is BLOCKED. |
| Hybrid | Physical MI25 base and independently qualified modules | VR-5 BLOCKED. Dependencies enumerated without transplanting bytes. |

The named branches are logical project lanes in this workspace, which has
no Git checkout. Each may progress through independent tests. The catalog
covers VR-0 through VR-7 and has no selected production foundation.
`python3 -m firmware.branches list` exposes the machine-readable catalog.
Use `python3 -m firmware.branches plan --help` for module planning.
