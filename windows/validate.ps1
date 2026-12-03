[CmdletBinding()]
param([string]$OutputDirectory = "VegaRevive-qualification")
$ErrorActionPreference = "Stop"
if (Test-Path -LiteralPath $OutputDirectory) { throw "Choose a new output directory." }
$directory = New-Item -ItemType Directory -Path $OutputDirectory
& "$PSScriptRoot/diagnose.ps1" -OutputPath (Join-Path $directory.FullName "diagnostics.json")
$dxdiag = Join-Path $env:SystemRoot "System32/dxdiag.exe"
$destination = '"' + (Join-Path $directory.FullName "dxdiag.xml") + '"'
$process = Start-Process -FilePath $dxdiag -ArgumentList @("/dontskip", "/whql:off", "/x", $destination) -PassThru
if (-not $process.WaitForExit(60000)) { $process.Kill(); throw "dxdiag timed out." }
if ($process.ExitCode -ne 0) { throw "dxdiag failed." }
$xmlPath = Join-Path $directory.FullName "dxdiag.xml"
if (-not (Test-Path -LiteralPath $xmlPath -PathType Leaf)) { throw "dxdiag produced no XML evidence." }
[xml]$xml = Get-Content -LiteralPath $xmlPath -Raw
$display = @($xml.DxDiag.DisplayDevices.DisplayDevice | Select-Object CardName, Manufacturer,
    DriverName, DriverVersion, DriverModel, FeatureLevels, DedicatedMemory, SharedMemory)
$display | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $directory.FullName "dxdiag-summary.json") -Encoding utf8
@{status="PASS"; scope="diagnostic_collection"; compute="NOT_RUN"; directory=$directory.FullName} | ConvertTo-Json
