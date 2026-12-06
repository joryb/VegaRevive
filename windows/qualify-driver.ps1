# Read-only Windows driver/identity evidence. No driver install, registry writes,
# settings changes, register access or hardware-control authority is provided.
[CmdletBinding()]
param([string]$InstanceId,
      [string]$SetupApiPath = (Join-Path $env:SystemRoot 'INF/setupapi.dev.log'),
      [switch]$IncludeSetupApi,
      [string]$OutputPath)
$ErrorActionPreference = 'Stop'
if ($InstanceId -and ($InstanceId.Length -gt 512 -or $InstanceId -notmatch '^PCI\\VEN_[0-9A-F]{4}&DEV_[0-9A-F]{4}')) {
    throw 'Use an exact PCI device-instance identifier copied from Windows.'
}
$failures = @()
$os = Get-CimInstance Win32_OperatingSystem
$version = [version]$os.Version
$native = if ($env:PROCESSOR_ARCHITEW6432) { $env:PROCESSOR_ARCHITEW6432 } elseif ($env:PROCESSOR_ARCHITECTURE) { $env:PROCESSOR_ARCHITECTURE } else { 'UNKNOWN' }
$architecture = switch ($native.ToUpperInvariant()) { 'AMD64' {'amd64'} 'ARM64' {'arm64'} 'X86' {'x86'} default {'UNKNOWN'} }
$osTarget = [ordered]@{
    architecture=$architecture; major=$version.Major; minor=$version.Minor
    build=[int]$os.BuildNumber; product_type=$os.ProductType; suite_mask=$os.SuiteMask
}
# SuiteMask is retained as unknown if this provider does not expose it. Do not
# substitute OSProductSuite: Windows uses a separate ProductSuite definition.
$properties = @(
    'DEVPKEY_Device_HardwareIds','DEVPKEY_Device_CompatibleIds',
    'DEVPKEY_Device_DriverInfPath','DEVPKEY_Device_DriverVersion','DEVPKEY_Device_DriverDate',
    'DEVPKEY_Device_DriverProvider','DEVPKEY_Device_MatchingDeviceId','DEVPKEY_Device_DriverRank',
    'DEVPKEY_Device_DriverNodeStrongName','DEVPKEY_Device_Service',
    'DEVPKEY_Device_ProblemCode','DEVPKEY_Device_ProblemStatus','DEVPKEY_Device_LocationPaths',
    'DEVPKEY_Device_BusNumber','DEVPKEY_Device_Address','DEVPKEY_Device_ContainerId'
)
$entities = @(Get-CimInstance Win32_PnPEntity | Where-Object {
    if ($InstanceId) { $_.PNPDeviceID -ieq $InstanceId }
    else { $_.PNPDeviceID -match '^PCI\\VEN_1002&DEV_(6860|6861|686C)' }
})
if ($InstanceId -and $entities.Count -ne 1) { throw 'Requested instance is absent or ambiguous.' }
$devices = @()
foreach ($entity in $entities) {
    $observed = [ordered]@{}
    $unavailable = @()
    foreach ($key in $properties) {
        try {
            if (-not (Get-Command Get-PnpDeviceProperty -ErrorAction SilentlyContinue)) { throw 'Get-PnpDeviceProperty unavailable.' }
            $property = Get-PnpDeviceProperty -InstanceId $entity.PNPDeviceID -KeyName $key -ErrorAction Stop
            if ($null -eq $property.Data) { throw 'Property not exposed.' }
            $observed[$key] = $property.Data
        } catch { $unavailable += @{key=$key; reason=$_.Exception.Message} }
    }
    $hardware = $null; $compatible = $null
    if ($observed.Contains('DEVPKEY_Device_HardwareIds')) { $hardware=@($observed['DEVPKEY_Device_HardwareIds']) } elseif ($null -ne $entity.HardwareID) { $hardware=@($entity.HardwareID) }
    if ($observed.Contains('DEVPKEY_Device_CompatibleIds')) { $compatible=@($observed['DEVPKEY_Device_CompatibleIds']) } elseif ($null -ne $entity.CompatibleID) { $compatible=@($entity.CompatibleID) }
    $pci = [regex]::Match($entity.PNPDeviceID,'(?i)^PCI\\VEN_(?<vendor>[0-9A-F]{4})&DEV_(?<device>[0-9A-F]{4})(?<tail>[^\\]*)')
    $rev = [regex]::Match($pci.Groups['tail'].Value,'(?i)(?:^|&)REV_([0-9A-F]{2})(?:&|$)')
    $sub = [regex]::Match($pci.Groups['tail'].Value,'(?i)(?:^|&)SUBSYS_([0-9A-F]{8})(?:&|$)')
    $devices += [ordered]@{
        instance_id=$entity.PNPDeviceID; name=$entity.Name; class_guid=$entity.ClassGuid
        vendor_id=$pci.Groups['vendor'].Value.ToUpperInvariant(); device_id=$pci.Groups['device'].Value.ToUpperInvariant()
        revision_id=$(if($rev.Success){$rev.Groups[1].Value.ToUpperInvariant()}else{$null})
        subsystem_id=$(if($sub.Success){$sub.Groups[1].Value.ToUpperInvariant()}else{$null})
        hardware_ids=$hardware; compatible_ids=$compatible; service=$entity.Service
        config_manager_error=$entity.ConfigManagerErrorCode; status=$entity.Status
        properties=$observed; unavailable_properties=$unavailable
        dxgi_luid=$null; vram_bytes=$null; physical_gpu_execution='NOT_RUN'
        note='Use the native DXGI collector for LUID and dedicated memory; CIM AdapterRAM is not trusted for16GB.'
    }
}
$monitorInventory = @()
try {
    function Convert-MonitorText($value) {
        if ($null -eq $value) { return $null }
        return -join @($value | Where-Object { $_ -ne 0 } | ForEach-Object {[char]$_})
    }
    $monitorInventory = @(Get-CimInstance -Namespace root/wmi -ClassName WmiMonitorID -ErrorAction Stop | ForEach-Object {
        [ordered]@{instance_name=$_.InstanceName; active=$_.Active
            manufacturer=(Convert-MonitorText $_.ManufacturerName); product_code=(Convert-MonitorText $_.ProductCodeID)
            serial=(Convert-MonitorText $_.SerialNumberID); friendly_name=(Convert-MonitorText $_.UserFriendlyName)
            adapter_binding='UNKNOWN'; physical_mi25_port='UNKNOWN'}
    })
} catch { $failures += @{step='monitor_inventory'; reason=$_.Exception.Message} }
$setup = [ordered]@{path=$SetupApiPath; status='NOT_COLLECTED'; source_sha256=$null; sections=@(); installation_result='NOT_RUN'}
if ($IncludeSetupApi) {
    try {
        $item = Get-Item -LiteralPath $SetupApiPath
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint -or $item.Length -gt 32MB) { throw 'Bounded regular SetupAPI log required.' }
        $before = (Get-FileHash -LiteralPath $item.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
        $allIds = @($devices | ForEach-Object { $_.instance_id })
        $selected = @(); $buffer = [Collections.Generic.List[string]]::new(); $matchSection = $false
        $total = 0
        foreach ($line in [IO.File]::ReadLines($item.FullName)) {
            if ($line.Length -gt 65536) { throw 'SetupAPI line exceeds limit.' }
            if ($line -match '^\s*>>>\s*\[(.+)\]\s*$') {
                if ($matchSection) { $selected += ($buffer -join "`n") }
                $buffer.Clear(); $matchSection = $false
                if ($Matches[1] -match ' - (PCI\\VEN_[^\]]+)$') { $matchSection = $Matches[1].Trim() -iin $allIds }
            }
            if ($matchSection) {
                $lineBytes=[Text.Encoding]::UTF8.GetByteCount($line)+1
                if ($buffer.Count -ge 16384 -or $total+$lineBytes -gt 2MB) { throw 'Selected SetupAPI sections exceed capture bounds.' }
                $buffer.Add($line); $total += $lineBytes
            }
        }
        if ($matchSection) { $selected += ($buffer -join "`n") }
        $after = (Get-FileHash -LiteralPath $item.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($before -ne $after) { throw 'Live SetupAPI log changed during collection; copy a stable snapshot and retry.' }
        $setup.source_sha256=$before; $setup.sections=@($selected); $setup.status='READ_ONLY_SNAPSHOT'
    } catch { $setup.status='BLOCKED'; $setup.sections=@(); $failures += @{step='setupapi'; reason=$_.Exception.Message} }
}
$report = [ordered]@{
    schema=1; scope='WINDOWS_READ_ONLY_DRIVER_QUALIFICATION_INTAKE'; generated_at=(Get-Date).ToUniversalTime().ToString('o')
    os=@{caption=$os.Caption; version=$os.Version; build=$os.BuildNumber}; os_target=$osTarget
    devices=$devices; monitors=$monitorInventory; setupapi=$setup; failures=$failures
    native_driver_initialization='NOT_RUN'; gpu_compute_correctness='NOT_RUN'; display_output='NOT_RUN'
    firmware_write_authority=$false; tuning_write_authority=$false; hardware_certification='NOT_RUN'
    next_step='Analyze captured identifiers and SetupAPI transactions offline; use separate native compute collectors after stock admission.'
}
$json = $report | ConvertTo-Json -Depth 16
if ($OutputPath) {
    $stream=[IO.File]::Open($OutputPath,[IO.FileMode]::CreateNew)
    try { $bytes=[Text.UTF8Encoding]::new($false).GetBytes($json); $stream.Write($bytes,0,$bytes.Length) } finally { $stream.Dispose() }
} else { $json }
