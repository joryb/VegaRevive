[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidateSet("vulkan-enumeration","opencl-enumeration")][string]$Probe,
      [Parameter(Mandatory=$true)][string]$Executable,
      [Parameter(Mandatory=$true)][ValidatePattern("^[0-9a-fA-F]{64}$")][string]$ExpectedSha256)
$ErrorActionPreference = "Stop"
$path = (Resolve-Path -LiteralPath $Executable).Path
if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $ExpectedSha256) { throw "Executable digest mismatch." }
$arguments = if ($Probe -eq "vulkan-enumeration") { @("--summary") } else { @("-l") }
$output = & $path @arguments 2>&1
@{status= $(if ($LASTEXITCODE -eq 0) {"PASS"} else {"FAIL"}); scope="enumeration";
  numerical_gpu_execution="NOT_RUN"; probe=$Probe; sha256=$ExpectedSha256; output=@($output | ForEach-Object {[string]$_})} | ConvertTo-Json -Depth 5
