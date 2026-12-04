# Documented Windows performance counters. No configuration writes.
[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern("^[0-9a-f]{8}:[0-9a-f]{8}$")][string]$Luid)
$ErrorActionPreference = "Stop"
$parts = $Luid.Split(':')
$marker = "luid_0x" + $parts[0] + "_0x" + $parts[1]
$instancePattern = "(?i)(?:^|_)" + [regex]::Escape($marker) + "(?:_|$)"
$channels = @(
    @{counter='\GPU Engine(*)\Utilization Percentage'; unit="percent"},
    @{counter='\GPU Adapter Memory(*)\Dedicated Usage'; unit="bytes"},
    @{counter='\GPU Adapter Memory(*)\Shared Usage'; unit="bytes"}
)
$observations = @()
$failures = @()
foreach ($channel in $channels) {
    try {
        $sample = Get-Counter -Counter $channel.counter -MaxSamples 1 -ErrorAction Stop
        $selected = @($sample.CounterSamples | Where-Object { $_.InstanceName -match $instancePattern })
        if ($selected.Count -eq 0) { throw "No counter instance matched the requested LUID." }
        if ($selected.Count -gt 256) { throw "Counter instance bound exceeded." }
        foreach ($value in $selected) {
            if ($null -eq $value.CookedValue -or $value.CookedValue -is [bool] -or $value.CookedValue -isnot [ValueType]) {
                throw "Missing or malformed counter value."
            }
            $number = [double]$value.CookedValue
            if ($value.Status -notin @(0,1) -or [double]::IsNaN($number) -or [double]::IsInfinity($number) -or
                $number -lt 0 -or ($channel.unit -eq "percent" -and $number -gt 100)) {
                throw "Invalid counter sample."
            }
        }
        foreach ($value in $selected) {
            $observations += @{instance=$value.InstanceName; counter=$channel.counter;
                value=[double]$value.CookedValue; unit=$channel.unit; timestamp=[string]$sample.Timestamp;
                status="PASS"}
        }
    } catch { $failures += @{counter=$channel.counter; status="BLOCKED"; reason=$_.Exception.Message} }
}
@{schema=1; scope="windows_performance_counter_observation"; luid=$Luid;
  status=$(if ($observations.Count) {"PASS"} else {"BLOCKED"}); observations=$observations; unavailable=$failures;
  aggregate_utilization=$null; temperature_C=$null; hotspot_C=$null; hbm_temperature_C=$null; power_W=$null;
  hardware_certification="NOT_RUN"; requires="Contemporaneous DXGI identity binding. English counter names may be unavailable on localized systems."} |
    ConvertTo-Json -Depth 8
