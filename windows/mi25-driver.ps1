# Runs the repository's driver utility without installing a system Python package.
#Requires -Version 5.1
[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidateSet('Install', 'Uninstall')][string]$Action,
    [Parameter(Mandatory)][string]$OutputPath,
    [string]$CachePath,
    [string]$InstanceId,
    [string]$Installation,
    [string]$SignTool,
    [string]$Extractor,
    [switch]$ReplaceWorkingDriver
)

$ErrorActionPreference = 'Stop'
$py = Get-Command py.exe -CommandType Application -ErrorAction SilentlyContinue
if ($py) {
    $python = $py.Source
    $pythonArgs = @('-3')
} else {
    $python = (Get-Command python.exe -CommandType Application -ErrorAction Stop).Source
    $pythonArgs = @()
}

$driverArgs = @('-m', 'drivers.windows')
if ($Extractor) {
    $driverArgs += @('--extractor', $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Extractor))
}
$output = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputPath)
if ($Action -eq 'Install') {
    if (!$CachePath -or $Installation) { throw 'Install requires -CachePath.' }
    $cache = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($CachePath)
    $driverArgs += @('install', '--cache', $cache, '--output', $output)
    if ($InstanceId) { $driverArgs += @('--instance-id', $InstanceId) }
    if ($SignTool) {
        $driverArgs += @('--signtool', $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($SignTool))
    }
    if ($ReplaceWorkingDriver) { $driverArgs += '--replace-working-driver' }
} else {
    if (!$Installation -or $CachePath -or $InstanceId -or $SignTool -or $Extractor -or $ReplaceWorkingDriver) {
        throw 'Uninstall requires -Installation pointing to the original installation.json.'
    }
    $journal = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Installation)
    $driverArgs += @('uninstall', $journal, '--output', $output)
}

Push-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
try {
    & $python @pythonArgs @driverArgs
    $code = $LASTEXITCODE
} finally {
    Pop-Location
}
exit $code
