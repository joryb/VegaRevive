# Actual Windows API execution on an explicitly selected WARP CPU fixture.
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$BuildDirectory)
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $false
$build = Get-Content -LiteralPath (Join-Path $BuildDirectory "build.json") -Raw | ConvertFrom-Json
$binary = $build.executable
if ((Get-FileHash -LiteralPath $binary -Algorithm SHA256).Hash -ne $build.executable_sha256) { throw "Build digest mismatch." }
$run = Join-Path $PSScriptRoot "../windows/run-compute.ps1"
$inventory = & $run -Executable $binary -ExpectedSha256 $build.executable_sha256 -Probe inventory | ConvertFrom-Json
if ($inventory.scope -ne "dxgi_read_only_inventory" -or $inventory.hardware_certification -ne "NOT_RUN") { throw "Inventory scope changed." }
foreach ($probe in @("d3d12","directml")) {
    $output = Join-Path $BuildDirectory ($probe + "-fixture.json")
    $runtimeArguments = @{}
    if ($probe -eq "directml" -and $build.pinned_directml) {
        $runtimeArguments = @{DirectMLRuntime=$build.pinned_directml.path; ExpectedRuntimeSha256=$build.pinned_directml.sha256}
    }
    $result = & $run -Executable $binary -ExpectedSha256 $build.executable_sha256 -Probe $probe -SoftwareFixture -OutputPath $output @runtimeArguments | ConvertFrom-Json
    if ($result.status -ne "PASS" -or $result.scope -ne "software_fixture" -or
        $result.evidence_class -ne "CPU_NUMERICAL_PASS" -or $result.cpu_fallback -ne $true) { throw "$probe fixture evidence is invalid." }
}
function Test-Rejection([string[]]$Arguments,[int]$ExpectedCode,[string]$ExpectedStatus) {
    $text = & $binary @Arguments
    $code = $LASTEXITCODE
    $result = $text | ConvertFrom-Json
    if ($code -ne $ExpectedCode -or $result.status -ne $ExpectedStatus -or $result.hardware_certification -ne "NOT_RUN") {
        throw "Invalid selector was accepted or misclassified: $Arguments"
    }
}
Test-Rejection @("d3d12") 1 "FAIL"
Test-Rejection @("d3d12","--luid","not-a-luid") 1 "FAIL"
Test-Rejection @("directml","--software-fixture","--luid","00000000:00000000") 1 "FAIL"
Test-Rejection @("d3d12","--software-fixture","--repeats","0") 1 "FAIL"
Test-Rejection @("d3d12","--luid","ffffffff:ffffffff") 2 "BLOCKED"
"PASS: Windows DXGI inventory, D3D12/DirectML CPU numerical fixtures and selector rejection"
# Expected native rejection cases leave LASTEXITCODE nonzero. Reaching this
# point means every positive and negative assertion above succeeded.
$global:LASTEXITCODE = 0
