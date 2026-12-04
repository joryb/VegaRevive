# Synthetic counter fixtures never confer physical sensor certification.
$ErrorActionPreference = "Stop"
$global:VegaReviveCounterMode = "valid"
function Get-Counter {
    param($Counter,$MaxSamples,$ErrorAction)
    if ($global:VegaReviveCounterMode -eq "missing") { throw "Synthetic absent counter." }
    $number = if ($global:VegaReviveCounterMode -eq "invalid") {[double]::NaN} elseif ($global:VegaReviveCounterMode -eq "null") {$null} else {25.0}
    [pscustomobject]@{Timestamp="SYNTHETIC"; CounterSamples=@(
        [pscustomobject]@{InstanceName="pid_1_luid_0x00000000_0x00000123_phys_0_eng_0_engtype_Compute"; CookedValue=$number; Status=0},
        [pscustomobject]@{InstanceName="pid_2_luid_0x00000000_0x00000999_phys_0_eng_0_engtype_Compute"; CookedValue=90; Status=0},
        [pscustomobject]@{InstanceName="pid_3_luid_0x00000000_0x000001234_phys_0_eng_0"; CookedValue=99; Status=0})}
}
try {
    foreach ($mode in @("valid","missing","invalid","null")) {
        $global:VegaReviveCounterMode = $mode
        $document = & "$PSScriptRoot/../windows/compute/telemetry.ps1" -Luid "00000000:00000123" | ConvertFrom-Json
        if ($document.hardware_certification -ne "NOT_RUN" -or $document.temperature_C -ne $null -or $document.power_W -ne $null) { throw "Fabricated physical certification or sensor." }
        if ($mode -eq "valid") {
            if ($document.status -ne "PASS" -or $document.observations.Count -ne 3) { throw "Counter identity selection failed." }
            if (@($document.observations | Where-Object value -ne 25).Count) { throw "Wrong LUID counter leaked." }
        } elseif ($document.status -ne "BLOCKED" -or $document.observations.Count -ne 0 -or $document.unavailable.Count -ne 3) {
            throw "Missing or invalid counters were accepted."
        }
    }
    "PASS: synthetic Windows counters reject missing/NaN data and select the exact LUID"
} finally { Remove-Variable -Name VegaReviveCounterMode -Scope Global }
