# Device-bound numerical collector. This never installs or modifies a driver.
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$Executable,
      [Parameter(Mandatory=$true)][ValidatePattern("^[0-9a-fA-F]{64}$")][string]$ExpectedSha256,
      [Parameter(Mandatory=$true)][ValidateSet("inventory","d3d12","directml")][string]$Probe,
      [ValidatePattern("^[0-9a-f]{8}:[0-9a-f]{8}$")][string]$Luid,
      [switch]$SoftwareFixture,
      [ValidateRange(1,10)][int]$Repeats=3,
      [ValidateRange(1,120)][int]$TimeoutSeconds=60,
      [string]$OutputPath,
      [string]$DirectMLRuntime,
      [ValidatePattern("^[0-9a-fA-F]{64}$")][string]$ExpectedRuntimeSha256)
$ErrorActionPreference = "Stop"
if ($Probe -eq "inventory") {
    if ($Luid -or $SoftwareFixture) { throw "Inventory takes no device selection." }
} elseif (([bool]$Luid) -eq ([bool]$SoftwareFixture)) { throw "Specify one LUID or explicitly request a software fixture." }
$item = Get-Item -LiteralPath $Executable -ErrorAction Stop
if ($item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw "A regular collector executable is required." }
if ((Get-FileHash -LiteralPath $item.FullName -Algorithm SHA256).Hash -ne $ExpectedSha256) { throw "Collector digest mismatch." }
$runtime = $null
$arguments = @($Probe)
if ($Probe -ne "inventory") {
    if ($SoftwareFixture) { $arguments += "--software-fixture" } else { $arguments += @("--luid",$Luid) }
    $arguments += @("--repeats",[string]$Repeats)
}
if ($DirectMLRuntime -or $ExpectedRuntimeSha256) {
    if ($Probe -ne "directml" -or -not $DirectMLRuntime -or -not $ExpectedRuntimeSha256) { throw "DirectML runtime path and digest are required together." }
    $runtime = (Resolve-Path -LiteralPath $DirectMLRuntime).Path
    if ((Get-FileHash -LiteralPath $runtime -Algorithm SHA256).Hash -ne $ExpectedRuntimeSha256) { throw "DirectML runtime digest mismatch." }
    $arguments += @("--directml-runtime", ('"' + $runtime + '"'), "--runtime-sha256", $ExpectedRuntimeSha256.ToLowerInvariant())
}
$start = [Diagnostics.ProcessStartInfo]::new()
$start.FileName=$item.FullName
# All argument values are fixed keywords, bounded integers or a validated LUID.
$start.Arguments=[string]::Join(" ",$arguments)
$start.UseShellExecute=$false
$start.RedirectStandardOutput=$true
$start.RedirectStandardError=$true
$start.CreateNoWindow=$true
$process = [Diagnostics.Process]::new()
$process.StartInfo=$start
$started=$false
try {
    if (-not $process.Start()) { throw "Collector failed to start." }
    $started=$true
    $stdout = $process.StandardOutput.ReadToEndAsync()
    $stderr = $process.StandardError.ReadToEndAsync()
    if (-not $process.WaitForExit($TimeoutSeconds*1000)) {
        $process.Kill()
        if (-not $process.WaitForExit(3000)) { throw "Collector timeout; cleanup failed." }
        throw "Collector timed out and was terminated."
    }
    if (-not $stdout.Wait(3000) -or -not $stderr.Wait(3000)) { throw "Collector output stream did not close." }
    $text = $stdout.Result
    if ($text.Length -gt 65536 -or $stderr.Result.Length -gt 65536) { throw "Collector output exceeds bounds." }
    $report = $text | ConvertFrom-Json
    if ($report.hardware_certification -ne "NOT_RUN" -or $report.status -notin @("PASS","FAIL","BLOCKED")) { throw "Invalid collector evidence." }
    if ($report.status -eq "PASS") {
        if ($process.ExitCode -ne 0 -or $report.schema -ne 1) { throw "Collector exit or schema mismatch." }
        if ($Probe -eq "inventory") {
            if ($report.scope -ne "dxgi_read_only_inventory" -or @($report.adapters).Count -gt 64) { throw "Invalid inventory scope." }
        } else {
            if ($report.backend -ne $Probe -or $report.checked_elements_per_dispatch -ne 64 -or
                @($report.repeated_ms).Count -ne $Repeats) { throw "Numerical collector coverage differs." }
            foreach ($sample in $report.repeated_ms) {
                if ($sample -is [bool] -or $sample -isnot [ValueType] -or [double]::IsNaN([double]$sample) -or
                    [double]::IsInfinity([double]$sample) -or [double]$sample -le 0) { throw "Invalid timing sample." }
            }
            if ($report.cpu_fallback -isnot [bool] -or $report.adapter.software_adapter -isnot [bool]) { throw "Boolean evidence types differ." }
            if ($SoftwareFixture) {
                if ($report.scope -ne "software_fixture" -or $report.cpu_fallback -ne $true -or
                    $report.adapter.software_adapter -ne $true -or $report.evidence_class -ne "CPU_NUMERICAL_PASS") { throw "Software evidence scope differs." }
            } elseif ($report.scope -ne "physical_gpu" -or $report.cpu_fallback -ne $false -or
                $report.adapter.software_adapter -ne $false -or $report.adapter.luid -ne $Luid -or
                $report.adapter.vendor_id -ne 4098 -or $report.adapter.device_id -notin @(26720,26721) -or
                $report.evidence_class -ne "GPU_NUMERICAL_PASS") { throw "Hardware device identity or execution scope differs." }
        }
    } elseif ($process.ExitCode -eq 0) { throw "Failure evidence has a success exit." }
    $report | Add-Member -NotePropertyName collector_binary_sha256 -NotePropertyValue $ExpectedSha256.ToLowerInvariant()
    $report | Add-Member -NotePropertyName collector_exit_code -NotePropertyValue $process.ExitCode
    if ($Probe -eq "directml" -and $env:SystemRoot) {
        if (-not $runtime) { $runtime = Join-Path $env:SystemRoot "System32/DirectML.dll" }
        if (Test-Path -LiteralPath $runtime -PathType Leaf) {
            $report | Add-Member -NotePropertyName directml_runtime_version -NotePropertyValue (Get-Item -LiteralPath $runtime).VersionInfo.FileVersion
            $report | Add-Member -NotePropertyName directml_runtime_sha256 -NotePropertyValue (Get-FileHash -LiteralPath $runtime -Algorithm SHA256).Hash.ToLowerInvariant()
        }
    }
    $json = $report | ConvertTo-Json -Depth 12
    if ($OutputPath) {
        $stream = [IO.File]::Open($OutputPath,[IO.FileMode]::CreateNew)
        try { $bytes=[Text.UTF8Encoding]::new($false).GetBytes($json); $stream.Write($bytes,0,$bytes.Length) }
        finally { $stream.Dispose() }
    }
    $json
    if ($process.ExitCode -ne 0) { exit $process.ExitCode }
} finally {
    try {
        if ($started -and -not $process.HasExited) {
            $process.Kill()
            if (-not $process.WaitForExit(3000)) { throw "Collector cleanup failed." }
        }
    } finally { $process.Dispose() }
}
