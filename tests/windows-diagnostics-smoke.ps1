# Synthetic CIM fixtures to verify read-only diagnostics on any PowerShell host.
$ErrorActionPreference = "Stop"
function Get-CimInstance {
    param([string]$ClassName)
    if ($ClassName -eq "Win32_VideoController") {
        [pscustomobject]@{Name="SYNTHETIC MI25"; PNPDeviceID="PCI\VEN_1002&DEV_6860"; DriverVersion="fixture"; ConfigManagerErrorCode=28; AdapterRAM=0}
    } elseif ($ClassName -eq "Win32_PnPSignedDriver") {
        [pscustomobject]@{DeviceClass="DISPLAY"; DeviceID="fixture"; IsSigned=$false}
    } elseif ($ClassName -eq "Win32_PnPEntity") {
        [pscustomobject]@{Name="UNMATCHED SYNTHETIC MI25"; PNPDeviceID="PCI\VEN_1002&DEV_6860\SECOND";
            HardwareID=@("PCI\VEN_1002&DEV_6860"); ConfigManagerErrorCode=28}
    } else { [pscustomobject]@{Name="SYNTHETIC"; Version="fixture"} }
}
function Get-WinEvent { throw "Synthetic event permission denial" }
function Get-PnpDeviceProperty { [pscustomobject]@{Data=@("PCI\VEN_1002&DEV_6860")} }
$document = & "$PSScriptRoot/../windows/diagnose.ps1" | ConvertFrom-Json
if ($document.scope -ne "windows_read_only_observation" -or $document.hardware_qualification -ne "NOT_RUN") {
    throw "Unexpected qualification or telemetry scope."
}
if ($document.devices.Count -ne 2 -or $document.devices[0].vram_bytes -ne $null -or $document.failures.Count -ne 1) {
    throw "Synthetic controller or unavailable measurements were misreported."
}
if ($document.devices[1].video_controller_record -ne "UNAVAILABLE_USE_PNP_OBSERVATION" -or $document.devices[1].config_manager_error -ne 28) {
    throw "Unmatched PCI device was omitted."
}
"PASS: synthetic CIM and missing event permission"

# Exercise successful process exit with missing evidence, then a valid fixture.
$originalSystemRoot = $env:SystemRoot
$env:SystemRoot = [System.IO.Path]::GetTempPath()
$testRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("vega-windows-smoke-" + [guid]::NewGuid())
$null = New-Item -ItemType Directory -Path $testRoot
$global:VegaReviveSmokeDxdiag = $false
function Start-Process {
    param($FilePath, $ArgumentList, [switch]$PassThru)
    if ($global:VegaReviveSmokeDxdiag) {
        '<DxDiag><DisplayDevices><DisplayDevice><CardName>SYNTHETIC</CardName><DriverModel>FixtureWDDM</DriverModel></DisplayDevice></DisplayDevices></DxDiag>' |
            Set-Content -LiteralPath $ArgumentList[3].Trim('"') -Encoding utf8
    }
    $process = [pscustomobject]@{ExitCode=0}
    $process | Add-Member -MemberType ScriptMethod -Name WaitForExit -Value {param($milliseconds) return $true}
    $process | Add-Member -MemberType ScriptMethod -Name Kill -Value {}
    return $process
}
try {
    try {
        & "$PSScriptRoot/../windows/validate.ps1" -OutputDirectory (Join-Path $testRoot "missing")
        throw "Missing dxdiag evidence was accepted."
    } catch {
        if ($_.Exception.Message -notmatch "dxdiag produced no XML evidence") { throw }
    }
    $global:VegaReviveSmokeDxdiag = $true
    $result = & "$PSScriptRoot/../windows/validate.ps1" -OutputDirectory (Join-Path $testRoot "present") | ConvertFrom-Json
    if ($result.scope -ne "diagnostic_collection" -or $result.compute -ne "NOT_RUN") { throw "Invalid scope." }
    $summary = Get-Content -LiteralPath (Join-Path $testRoot "present/dxdiag-summary.json") -Raw | ConvertFrom-Json
    if ($summary.DriverModel -ne "FixtureWDDM") { throw "dxdiag metadata was not retained." }
    "PASS: missing XML rejected and synthetic WDDM metadata retained"
} finally {
    $env:SystemRoot = $originalSystemRoot
    Remove-Variable -Name VegaReviveSmokeDxdiag -Scope Global
    Remove-Item -LiteralPath $testRoot -Recurse -Force
}
