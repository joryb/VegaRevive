# Read-only catalog/INF verification. Never installs or alters a driver package.
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$InfPath,
      [Parameter(Mandatory=$true)][string]$CatalogPath,
      [Parameter(Mandatory=$true)][string]$SignTool,
      [string]$OutputPath)
$ErrorActionPreference = 'Stop'
$inf = (Get-Item -LiteralPath $InfPath).FullName
$catalog = (Get-Item -LiteralPath $CatalogPath).FullName
$tool = (Get-Item -LiteralPath $SignTool).FullName
foreach ($path in @($inf,$catalog,$tool)) {
    if ((Get-Item -LiteralPath $path).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Reparse-point inputs are unsupported.' }
}
if ([IO.Path]::GetExtension($tool) -ne '.exe') { throw 'A Windows SDK SignTool executable is required.' }
$bindingOutput = @(& $tool verify /kp /v /c $catalog $inf 2>&1 | ForEach-Object { [string]$_ })
$bindingExit = $LASTEXITCODE
$catalogOutput = @(& $tool verify /kp /v $catalog 2>&1 | ForEach-Object { [string]$_ })
$catalogExit = $LASTEXITCODE
$signature = Get-AuthenticodeSignature -LiteralPath $catalog
$report = [ordered]@{
    schema=1; scope='windows_kernel_policy_catalog_verification'
    os=[Environment]::OSVersion.VersionString
    inf_sha256=(Get-FileHash -LiteralPath $inf -Algorithm SHA256).Hash.ToLowerInvariant()
    catalog_sha256=(Get-FileHash -LiteralPath $catalog -Algorithm SHA256).Hash.ToLowerInvariant()
    signtool_sha256=(Get-FileHash -LiteralPath $tool -Algorithm SHA256).Hash.ToLowerInvariant()
    inf_catalog_membership=@{status=$(if($bindingExit -eq 0){'PASS'}else{'FAIL'}); exit_code=$bindingExit; output=$bindingOutput}
    catalog_kernel_policy=@{status=$(if($catalogExit -eq 0){'PASS'}else{'FAIL'}); exit_code=$catalogExit; output=$catalogOutput}
    authenticode=@{status=[string]$signature.Status; signer=$signature.SignerCertificate.Subject; thumbprint=$signature.SignerCertificate.Thumbprint}
    driver_installation='NOT_RUN'; driver_initialization='NOT_RUN'; mi25_gpu_execution='NOT_RUN'
    windows11_target_validation='NOT_RUN'; hardware_write_authority=$false
}
$json=$report | ConvertTo-Json -Depth 8
if ($OutputPath) {
    $stream=[IO.File]::Open($OutputPath,[IO.FileMode]::CreateNew)
    try {$bytes=[Text.UTF8Encoding]::new($false).GetBytes($json);$stream.Write($bytes,0,$bytes.Length)} finally {$stream.Dispose()}
} else {$json}
# A failed verification remains recorded evidence and does not weaken policy.
