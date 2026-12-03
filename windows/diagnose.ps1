# Read-only diagnostics. No evidence grants firmware or tuning authority.
[CmdletBinding()]
param([string]$OutputPath)
$ErrorActionPreference = "Stop"
$controllers = @(Get-CimInstance Win32_VideoController | ForEach-Object {
    $device = $_
    $hardware = @()
    if (Get-Command Get-PnpDeviceProperty -ErrorAction SilentlyContinue) {
        $hardware = @((Get-PnpDeviceProperty -InstanceId $device.PNPDeviceID -KeyName "DEVPKEY_Device_HardwareIds" -ErrorAction SilentlyContinue).Data)
    }
    [ordered]@{
        name=$device.Name; instance_id=$device.PNPDeviceID; hardware_ids=$hardware
        driver_version=$device.DriverVersion; driver_date=[string]$device.DriverDate
        config_manager_error=$device.ConfigManagerErrorCode
        adapter_ram_wmi_uint32=$device.AdapterRAM
        vram_bytes=$null; vram_status="UNKNOWN_WMI_UINT32_NOT_TRUSTED_FOR_16GB"
        firmware_version=$null; utilization=$null; temperature_C=$null; clocks=$null; power_W=$null
        compatibility_mode="UNIVERSAL-NATIVE"; physical_compute="NOT_RUN"
    }
})
$drivers = @(Get-CimInstance Win32_PnPSignedDriver | Where-Object DeviceClass -eq "DISPLAY" |
    Select-Object DeviceID, DriverVersion, DriverDate, InfName, IsSigned, Signer, Manufacturer)
$events = @()
$failures = @()
try {
    $events = @(Get-WinEvent -FilterHashtable @{LogName="System"; StartTime=(Get-Date).AddHours(-24)} -MaxEvents 500 -ErrorAction Stop |
        Where-Object { $_.ProviderName -match 'Display|amdkmd|Kernel-PnP|WHEA' } |
        Select-Object TimeCreated, Id, LevelDisplayName, ProviderName, Message)
} catch { $failures += @{step="system_events"; error=$_.Exception.Message} }
$report = [ordered]@{
    schema=1; scope="windows_read_only_observation"; generated_at=(Get-Date).ToUniversalTime().ToString("o")
    os=(Get-CimInstance Win32_OperatingSystem | Select-Object Caption, Version, BuildNumber)
    board=(Get-CimInstance Win32_BaseBoard | Select-Object Manufacturer, Product, Version)
    bios=(Get-CimInstance Win32_BIOS | Select-Object Manufacturer, SMBIOSBIOSVersion)
    cpu=@(Get-CimInstance Win32_Processor | Select-Object Name, NumberOfCores)
    memory=@(Get-CimInstance Win32_PhysicalMemory | Select-Object Capacity, Speed)
    devices=$controllers; signed_drivers=$drivers; events=$events; failures=$failures
    benchmark_status="NOT_RUN"; hardware_qualification="NOT_RUN"
}
$json = $report | ConvertTo-Json -Depth 12
if ($OutputPath) {
    $stream = [System.IO.File]::Open($OutputPath, [System.IO.FileMode]::CreateNew)
    try {
        $bytes = [System.Text.UTF8Encoding]::new($false).GetBytes($json)
        $stream.Write($bytes, 0, $bytes.Length)
    } finally { $stream.Dispose() }
} else { $json }
