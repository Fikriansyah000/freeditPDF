# Exercise the real staging scripts in a private temporary project. Only the OS
# signature response is simulated. These tests never trust or install a certificate.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem
$workspace = Join-Path ([IO.Path]::GetTempPath()) ("freedit-test-" + [guid]::NewGuid().ToString('N'))
$folder = New-Item -Path "$workspace/packaging/msix" -ItemType Directory -Force
$public = New-Item -Path "$workspace/deploy/vercel/public" -ItemType Directory -Force
$origin = 'https://downloads.example.invalid/'
$identity = 'CN=Example Publisher'
$entrypoint = Join-Path $folder.FullName 'prepare-vercel-release.ps1'
$signatureStatus = 'Valid'
$timestampPresent = $true
$signerName = $identity

function Get-AuthenticodeSignature {
    param([string]$LiteralPath)
    if (-not (Test-Path -LiteralPath $LiteralPath -PathType Leaf)) { throw 'Signature input missing.' }
    [pscustomobject]@{
        Status = $signatureStatus
        SignerCertificate = [pscustomobject]@{ Subject = $signerName }
        TimeStamperCertificate = $timestampPresent
    }
}

function New-FixturePackage([string] $Version, [string] $Name = 'FreditPDF.Desktop', [string] $Suffix = '') {
    $pkg = Join-Path $workspace "FreditPDF-release-$Version-x64.msix"
    $manifest = "<Package xmlns='http://schemas.microsoft.com/appx/manifest/foundation/windows10'><Identity Name='$Name' Publisher='$identity' ProcessorArchitecture='x64' Version='$Version' /></Package>$Suffix"
    $stream = [IO.File]::Create($pkg)
    try {
        $zip = [IO.Compression.ZipArchive]::new($stream, [IO.Compression.ZipArchiveMode]::Create)
        try {
            $writer = [IO.StreamWriter]::new($zip.CreateEntry('AppxManifest.xml').Open())
            try { $writer.Write($manifest) } finally { $writer.Dispose() }
        } finally { $zip.Dispose() }
    } finally { $stream.Dispose() }
    return $pkg
}

function Confirm-StageFailure([string]$Path, [string]$Reason) {
    try { & $entrypoint -PackagePath $Path -BaseUri $origin | Out-Null }
    catch {
        if ($_.Exception.Message -notlike "*$Reason*") { throw }
        Write-Output "Rejected: $Reason"
        return
    }
    throw "Expected rejection: $Reason"
}

try {
    foreach ($file in 'new-appinstaller.ps1', 'prepare-vercel-release.ps1') {
        Copy-Item -LiteralPath "$PSScriptRoot/../packaging/msix/$file" -Destination $folder.FullName
    }
    $config = Join-Path $public.FullName 'web-release.json'
    $first = New-FixturePackage '1.0.0.0'
    '{"publisher":""}' | Set-Content -LiteralPath $config
    Confirm-StageFailure $first 'approved publisher'
    '{"publisher":"CN=Other"}' | Set-Content -LiteralPath $config
    Confirm-StageFailure $first 'approved publisher'
    @{ publisher = $identity } | ConvertTo-Json | Set-Content -LiteralPath $config
    $signatureStatus = 'NotSigned'
    Confirm-StageFailure $first 'trusted signature'
    $signatureStatus = 'Valid'
    $timestampPresent = $false
    Confirm-StageFailure $first 'timestamp'
    $timestampPresent = $true
    $signerName = 'CN=Other'
    Confirm-StageFailure $first 'manifest publisher'
    $signerName = $identity
    Confirm-StageFailure (New-FixturePackage '1.0.5.0' 'FreditPDF.Desktop.Test') 'Expected an x64 package'
    if (Test-Path -LiteralPath "$public/FreditPDF.appinstaller") { throw 'Invalid release was staged.' }
    $a = & $entrypoint -PackagePath $first -BaseUri $origin
    if ($a.PackageSha256 -cne (Get-FileHash -LiteralPath $first).Hash) { throw 'SHA-256 mismatch.' }
    $second = New-FixturePackage '1.0.1.0'
    $b = & $entrypoint -PackagePath $second -BaseUri $origin
    $before = (Get-FileHash -LiteralPath $b.InstallerPath).Hash
    Confirm-StageFailure $first 'newer version'
    Confirm-StageFailure (New-FixturePackage '1.0.1.0' -Suffix '<!-- modified -->') 'different SHA-256'
    if ((Get-FileHash -LiteralPath $b.InstallerPath).Hash -cne $before -or
        (Get-FileHash -LiteralPath $b.PackagePath).Hash -cne $b.PackageSha256) { throw 'Existing files changed.' }
    $xml = ([xml](Get-Content -Raw -LiteralPath $b.InstallerPath)).AppInstaller
    if ($xml.Version -cne '1.0.1.0' -or $xml.Uri -cne $a.InstallerUrl -or
        $xml.MainPackage.Uri -cne $b.PackageUrl -or $xml.UpdateSettings.OnLaunch.HoursBetweenUpdateChecks -cne '0') {
        throw 'Incorrect update configuration.'
    }
    Write-Output 'Staging tests passed.'
} finally {
    $tmp = Get-Item -LiteralPath $workspace
    if ($tmp.Parent.FullName -eq [IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd('\') -and
        $tmp.Name -match '^freedit-test-[0-9a-f]{32}$' -and -not ($tmp.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        Remove-Item -LiteralPath $tmp.FullName -Recurse -Force
    }
}
