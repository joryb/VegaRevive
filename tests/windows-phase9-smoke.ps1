# Generated CIM/PnP/log fixtures only. Never installs or exercises a device.
$ErrorActionPreference='Stop'
$temporary=Join-Path ([IO.Path]::GetTempPath()) ('vegarevive-p9-win-'+[guid]::NewGuid().ToString('N'))
[IO.Directory]::CreateDirectory($temporary) > $null
$previousArch=$env:PROCESSOR_ARCHITECTURE; $env:PROCESSOR_ARCHITECTURE='AMD64'
$previousWow=$env:PROCESSOR_ARCHITEW6432; Remove-Item Env:PROCESSOR_ARCHITEW6432 -ErrorAction SilentlyContinue
$fixtureId='PCI\VEN_1002&DEV_6860&SUBSYS_0C341002&REV_01\CARD_A'
$global:VegaReviveFixtureMissing=$false
function Get-CimInstance {
    param($ClassName,$Namespace,$ErrorAction)
    if ($ClassName -eq 'Win32_OperatingSystem') {return [pscustomobject]@{Caption='SYNTHETIC_WINDOWS';Version='10.0.22631';BuildNumber='22631';ProductType=1;SuiteMask=256}}
    if ($ClassName -eq 'Win32_PnPEntity') {
        return @([pscustomobject]@{PNPDeviceID=$fixtureId;Name='SYNTHETIC_MI25';ClassGuid='FIXTURE';HardwareID=@('PCI\VEN_1002&DEV_6860&REV_01');CompatibleID=@('PCI\CC_0300');Service='fixture-service';ConfigManagerErrorCode=28;Status='Error'},
                 [pscustomobject]@{PNPDeviceID=($fixtureId+'2');Name='OTHER_CARD';HardwareID=@('PCI\VEN_1002&DEV_6860&REV_01');CompatibleID=@('PCI\CC_0300')})
    }
    throw 'Synthetic monitor provider unavailable.'
}
function Get-PnpDeviceProperty {
    param($InstanceId,$KeyName,$ErrorAction)
    if ($global:VegaReviveFixtureMissing) {throw 'Synthetic PnP property absent.'}
    if ($InstanceId -ne $fixtureId) {throw 'Wrong instance selected.'}
    switch ($KeyName) {
        'DEVPKEY_Device_HardwareIds' {return [pscustomobject]@{Data=@('PCI\VEN_1002&DEV_6860&REV_01')}}
        'DEVPKEY_Device_CompatibleIds' {return [pscustomobject]@{Data=@('PCI\CC_0300')}}
        'DEVPKEY_Device_DriverRank' {return [pscustomobject]@{Data=0x00ff0001}}
        default {throw 'Synthetic unsupported property.'}
    }
}
function Set-ItemProperty {throw 'A read-only collector attempted a registry write.'}
try {
    $log=Join-Path $temporary 'setupapi.dev.log'
    [IO.File]::WriteAllText($log,">>> [Device Install - $fixtureId]`n<<< Section end`n<<< [Exit status: SUCCESS]`n>>> [Device Install - $($fixtureId)2]`n!!! dvi: other card failed`n<<< Section end`n<<< [Exit status: FAILURE(0x1)]`n")
    $output=Join-Path $temporary 'intake.json'
    & "$PSScriptRoot/../windows/qualify-driver.ps1" -InstanceId $fixtureId -SetupApiPath $log -IncludeSetupApi -OutputPath $output
    $report=Get-Content -LiteralPath $output -Raw | ConvertFrom-Json
    if ($report.os_target.build -ne 22631 -or $report.os_target.suite_mask -ne 256) {throw 'NT target metadata differs.'}
    if ($report.devices.Count -ne 1 -or $report.devices[0].revision_id -ne '01' -or $report.devices[0].subsystem_id -ne '0C341002') {throw 'Per-device identity collection failed.'}
    if ($report.devices[0].hardware_ids -isnot [array] -or $report.devices[0].hardware_ids.Count -ne 1) {throw 'Single HardwareId lost list semantics.'}
    if ($report.devices[0].compatible_ids -isnot [array]) {throw 'CompatibleIds lost list semantics.'}
    if ($report.setupapi.sections.Count -ne 1 -or $report.setupapi.sections[0] -match 'other card failed') {throw 'Exact SetupAPI instance selection failed.'}
    if ($report.native_driver_initialization -ne 'NOT_RUN' -or $report.gpu_compute_correctness -ne 'NOT_RUN' -or $report.firmware_write_authority) {throw 'Read-only evidence promoted to hardware authority.'}
    $duplicateRejected=$false
    try {& "$PSScriptRoot/../windows/qualify-driver.ps1" -InstanceId $fixtureId -SetupApiPath $log -OutputPath $output} catch {$duplicateRejected=$true}
    if (-not $duplicateRejected) {throw 'Existing report was overwritten.'}
    $global:VegaReviveFixtureMissing=$true
    $missing=& "$PSScriptRoot/../windows/qualify-driver.ps1" -InstanceId $fixtureId -SetupApiPath (Join-Path $temporary 'missing.log') -IncludeSetupApi | ConvertFrom-Json
    if ($missing.setupapi.status -ne 'BLOCKED' -or $missing.devices[0].unavailable_properties.Count -ne 16) {throw 'Missing log/properties were not reported.'}
    'PASS: synthetic Windows identity, exact SetupAPI selection, missing data and read-only authority'
} finally {
    $env:PROCESSOR_ARCHITECTURE=$previousArch
    if ($previousWow) {$env:PROCESSOR_ARCHITEW6432=$previousWow}
    Remove-Variable VegaReviveFixtureMissing -Scope Global
    [IO.Directory]::Delete($temporary,$true)
}
