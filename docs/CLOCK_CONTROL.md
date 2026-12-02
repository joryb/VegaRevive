# Clock control

Read `pp_dpm_sclk`, `pp_dpm_mclk`, `pp_dpm_socclk` and
`pp_od_clk_voltage` with `python3 -m control inspect BDF`. Clock state
availability and driver-declared ranges are observable where exported.
A writable path is an ABI observation. It does not establish that the SMU
will apply a clock. Clock and state writes remain blocked. Clock field edits
in the PowerPlay tool are offline, fixed-width previews.
