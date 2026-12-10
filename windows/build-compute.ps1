# Build only. No driver installation, registry changes or system-wide setup.
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$OutputDirectory, [switch]$WithPinnedDirectML, [switch]$RuntimeOnly)
$ErrorActionPreference = "Stop"
if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) { throw "A Windows x64 SDK and MSVC toolchain are required." }
$sourceRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot ".."))
$destination = [IO.Path]::GetFullPath($OutputDirectory)
if ($destination -eq $sourceRoot -or $destination.StartsWith($sourceRoot + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
    throw "Choose an artifact directory outside the source checkout."
}
if (Test-Path -LiteralPath $destination) { throw "Choose a new artifact directory." }
$null = New-Item -ItemType Directory -Path $destination
if (-not $RuntimeOnly) {
if (-not (Get-Command cl.exe -ErrorAction SilentlyContinue)) {
    $vswhere = Join-Path ${env:ProgramFiles(x86)} "Microsoft Visual Studio/Installer/vswhere.exe"
    if (-not (Test-Path -LiteralPath $vswhere -PathType Leaf)) { throw "MSVC discovery is unavailable." }
    $installation = & $vswhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
    if ($LASTEXITCODE -ne 0 -or -not $installation) { throw "No existing x64 MSVC installation found." }
    $setup = Join-Path $installation "Common7/Tools/VsDevCmd.bat"
    if (-not (Test-Path -LiteralPath $setup -PathType Leaf)) { throw "Visual Studio environment script is unavailable." }
    # Keep PowerShell's native argument quoting out of the batch-script path.
    # The temporary script executes only the installed Microsoft toolchain setup.
    $temporary = Join-Path ([IO.Path]::GetTempPath()) ("vr-msvc-" + [guid]::NewGuid())
    $null = New-Item -ItemType Directory -Path $temporary
    $bootstrap = Join-Path $temporary "bootstrap.cmd"
    $environmentFile = Join-Path $temporary "environment.txt"
    @("@echo off", 'call "%VR_MSVC_SETUP_PATH%" -arch=x64 -host_arch=x64 >nul 2>&1',
      "if errorlevel 1 exit /b 1", 'set > "%VR_MSVC_ENV_OUT%"') | Set-Content -LiteralPath $bootstrap -Encoding ascii
    $startup = [Diagnostics.ProcessStartInfo]::new()
    $startup.FileName = Join-Path $env:SystemRoot "System32/cmd.exe"
    $startup.Arguments = '/d /u /s /c ""' + $bootstrap + '""'
    $startup.UseShellExecute = $false
    # Some vendor setup helpers outlive cmd and retain redirected pipes. Capture
    # only the completed cmd environment in an owned temporary UTF-16 file.
    $startup.Environment["VR_MSVC_SETUP_PATH"] = $setup
    $startup.Environment["VR_MSVC_ENV_OUT"] = $environmentFile
    $setupProcess = [Diagnostics.Process]::new()
    $setupProcess.StartInfo = $startup
    try {
        if (-not $setupProcess.Start()) { throw "MSVC environment process did not start." }
        if (-not $setupProcess.WaitForExit(60000)) {
            $setupProcess.Kill()
            if (-not $setupProcess.WaitForExit(3000)) { throw "MSVC environment timeout; cleanup failed." }
            throw "MSVC environment setup timed out."
        }
        if ($setupProcess.ExitCode -ne 0) { throw "MSVC environment initialization failed." }
        if (-not (Test-Path -LiteralPath $environmentFile -PathType Leaf) -or (Get-Item -LiteralPath $environmentFile).Length -gt 2MB) { throw "MSVC environment output is unavailable or oversized." }
        $environment = Get-Content -LiteralPath $environmentFile -Encoding Unicode
    } finally {
        try {
            if (-not $setupProcess.HasExited) { $setupProcess.Kill(); $null = $setupProcess.WaitForExit(3000) }
        } catch { Write-Warning "MSVC setup process cleanup failed." }
        $setupProcess.Dispose()
        Remove-Item -LiteralPath $temporary -Recurse -Force
    }
    foreach ($line in $environment) {
        if ($line -match '^VR_MSVC_(SETUP_PATH|ENV_OUT)=') { continue }
        if ($line -match '^([^=]+)=(.*)$') { Set-Item -LiteralPath ("Env:" + $matches[1]) -Value $matches[2] }
    }
}
$compiler = (Get-Command cl.exe -ErrorAction Stop).Source
$source = Join-Path $PSScriptRoot "compute/probe.cpp"
$binary = Join-Path $destination "vr-windows-compute.exe"
$arguments = @("/nologo", "/std:c++17", "/EHsc", "/W4", "/O2", "/MT", "/utf-8", "/DUNICODE", "/D_UNICODE",
    $source, ("/Fe:" + $binary), ("/Fo:" + (Join-Path $destination "probe.obj")),
    "/link", "dxgi.lib", "d3d12.lib", "d3dcompiler.lib", "bcrypt.lib")
Push-Location $destination
try {
    $messages = & $compiler @arguments 2>&1
    $code = $LASTEXITCODE
    $messages | ForEach-Object {[string]$_} | Set-Content -LiteralPath (Join-Path $destination "compile.log") -Encoding utf8
    if ($code -ne 0 -or -not (Test-Path -LiteralPath $binary -PathType Leaf)) {
        $messages | ForEach-Object {Write-Host ([string]$_)}
        throw "Windows collector compilation failed ($code)."
    }
} finally { Pop-Location }
}
$runtimeReport = $null
if ($WithPinnedDirectML -or $RuntimeOnly) {
    $lock = Get-Content -LiteralPath (Join-Path $PSScriptRoot "compute/runtime-lock.json") -Raw | ConvertFrom-Json
    $archive = Join-Path $destination "directml.nupkg"
    Invoke-WebRequest -Uri $lock.url -OutFile $archive
    if ((Get-Item -LiteralPath $archive).Length -ne $lock.bytes -or
        (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash -ne $lock.sha256) { throw "DirectML package digest mismatch." }
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $zip = [IO.Compression.ZipFile]::OpenRead($archive)
    try {
        foreach ($entry in @(@{name=$lock.member; output="DirectML.dll"; sha256=$lock.member_sha256},
                             @{name=$lock.license_member; output="DirectML-LICENSE.txt"; sha256=$lock.license_sha256})) {
            $member = $zip.GetEntry($entry.name)
            if ($null -eq $member -or $member.Length -gt 64MB) { throw "Pinned DirectML archive member is absent or oversized." }
            $path = Join-Path $destination $entry.output
            [IO.Compression.ZipFileExtensions]::ExtractToFile($member,$path,$false)
            if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $entry.sha256) { throw "DirectML member digest mismatch." }
        }
    } finally { $zip.Dispose() }
    $runtimeReport = @{path=(Join-Path $destination "DirectML.dll"); sha256=$lock.member_sha256; version=$lock.version}
}
if ($RuntimeOnly) {
    $runtimeReport | ConvertTo-Json
    return
}
$report = [ordered]@{
    schema=1; status="BUILD_PASS"; scope="Windows x64 native collector build"
    source_sha256=(Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant()
    executable=$binary; executable_sha256=(Get-FileHash -LiteralPath $binary -Algorithm SHA256).Hash.ToLowerInvariant()
    compiler=$compiler; compiler_version=(Get-Item -LiteralPath $compiler).VersionInfo.FileVersion
    windows_sdk=$env:WindowsSDKVersion; architecture="x64"; directml_runtime="System32/DirectML.dll"
    numerical_execution="NOT_RUN"; hardware_certification="NOT_RUN"; pinned_directml=$runtimeReport
}
$report | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $destination "build.json") -Encoding utf8
$report | ConvertTo-Json -Depth 5
