# Clock control

Read `pp_dpm_sclk`, `pp_dpm_mclk`, `pp_dpm_socclk` and
`pp_od_clk_voltage` with `python3 -m control inspect BDF`. Clock state
availability and driver-declared ranges are observable where exported.
Use `--adapters` for an interface report and the runtime planner for
offline clock and DPM state previews. The selected DPM state marker
reports the current state. The previous forced range remains unknown.
See the supported previews and their verification requirements in
[Runtime adapters](RUNTIME_ADAPTERS.md).
