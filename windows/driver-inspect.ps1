[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$PackagePath)
$ErrorActionPreference = "Stop"
Get-ChildItem -LiteralPath $PackagePath -Recurse -File |
    Where-Object Extension -in ".sys", ".dll", ".cat", ".inf" |
    ForEach-Object {
        $signature = Get-AuthenticodeSignature -LiteralPath $_.FullName
        [pscustomobject]@{
            path=$_.FullName; sha256=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
            file_version=$_.VersionInfo.FileVersion; status=[string]$signature.Status
            signer=$signature.SignerCertificate.Subject; thumbprint=$signature.SignerCertificate.Thumbprint
        }
    } | ConvertTo-Json -Depth 5
