# Stability evidence

`python3 -m control.research stability REQUEST.json` admits synchronized
samples carrying monotonic elapsed seconds, maximum temperature, correctness
events and observed fault information. A missing fault record is unknown.
Tests require progressively longer durations and repeated correctness.
Inputs are operator-collected evidence. A trial rollback PASS means
correctness and a restored cap, not production certification. Long-run
fault collection, thermal equilibrium measurement and reset recovery tests
are pending physical hardware.
