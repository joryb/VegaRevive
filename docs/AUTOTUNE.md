# AutoTune

The offline engine proposes a bounded decreasing cap ladder and ranks
repeat measurements with matched card and workload evidence. It discards
unrestored or failed candidates and requires a minimum improvement.
Selection is an experimental recommendation. It cannot schedule or apply
a profile. Managed trial execution currently permits cap reductions under
a reviewed per-board envelope. Core, HBM2, SoC, voltage and fan changes
require measured controls. Profile admission requires physical evidence
and all staged correctness reviews.
