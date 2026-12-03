# Synthetic CIM fixtures to verify read-only diagnostics on any PowerShell host.
$ErrorActionPreference = "Stop"
function Get-CimInstance {
    param([string]$ClassName)
    if ($ClassName -eq "Win32_VideoController") {
        [pscustomobject]@{Name="SYNTHETIC MI25"; PNPDeviceID="PCI\VEN_1002&DEV_6860"; DriverVersion="fixture"; ConfigManagerErrorCode=28; AdapterRAM=0}
    } elseif ($ClassName -eq "Win32_PnPSignedDriver") {
        [pscustomobject]@{DeviceClass="DISPLAY"; DeviceID="fixture"; IsSigned=$false}
    } else { [pscustomobject]@{Name="SYNTHETIC"; Version="fixture"} }
}
function Get-WinEvent { throw "Synthetic event permission denial" }
function Get-PnpDeviceProperty { [pscustomobject]@{Data=@("PCI\VEN_1002&DEV_6860")} }
$document = & "$PSScriptRoot/../windows/diagnose.ps1" | ConvertFrom-Json
if ($document.scope -ne "windows_read_only_observation" -or $document.hardware_qualification -ne "NOT_RUN") {
    throw "Unexpected qualification or telemetry scope."
}
if ($document.devices.Count -ne 1 -or $document.devices[0].vram_bytes -ne $null -or $document.failures.Count -ne 1) {
    throw "Synthetic controller or unavailable measurements were misreported."
}
"PASS: synthetic CIM and missing event permission"
