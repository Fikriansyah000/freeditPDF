[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [string] $PackagePath,

    [Parameter(Mandatory)]
    [uri] $InstallerUri,

    [Parameter(Mandatory)]
    [uri] $PackageUri,

    [string] $OutputDirectory,

    [ValidateRange(0, 255)]
    [int] $HoursBetweenUpdateChecks = 24,

    [switch] $Test
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

foreach ($url in @($InstallerUri, $PackageUri)) {
    if (-not $url.IsAbsoluteUri -or $url.Scheme -ne 'https' -or $url.UserInfo -or $url.Fragment) {
        throw 'Use an absolute HTTPS download URL without credentials or a fragment.'
    }
}
if (-not $InstallerUri.AbsolutePath.EndsWith('/FreditPDF.appinstaller', [StringComparison]::Ordinal) -or
    -not $PackageUri.AbsolutePath.EndsWith('.msix', [StringComparison]::OrdinalIgnoreCase)) {
    throw 'The installer URL must end in /FreditPDF.appinstaller and the package URL must end in .msix.'
}

$package = Get-Item -LiteralPath $PackagePath
if ($package.PSIsContainer -or $package.Extension -ine '.msix') {
    throw 'Select a Freedit PDF MSIX file.'
}
Add-Type -AssemblyName System.IO.Compression.FileSystem
$archive = [IO.Compression.ZipFile]::OpenRead($package.FullName)
try {
    $entry = $archive.GetEntry('AppxManifest.xml')
    if (-not $entry) { throw 'AppxManifest.xml is missing from the package.' }
    $stream = $entry.Open()
    try {
        $manifest = [xml]::new()
        $manifest.Load($stream)
    } finally {
        $stream.Dispose()
    }
} finally {
    $archive.Dispose()
}

$identity = $manifest.SelectSingleNode(
    '/*[local-name()="Package" and namespace-uri()="http://schemas.microsoft.com/appx/manifest/foundation/windows10"]/*[local-name()="Identity"]'
)
$packageName = if ($Test) { 'FreditPDF.Desktop.Test' } else { 'FreditPDF.Desktop' }
if (-not $identity -or $identity.GetAttribute('Name') -cne $packageName -or
    $identity.GetAttribute('ProcessorArchitecture') -cne 'x64') {
    throw "Expected an x64 package with identity $packageName."
}
$version = $identity.GetAttribute('Version')
$publisher = $identity.GetAttribute('Publisher')
if ($version -notmatch '^[1-9][0-9]{0,4}(\.(0|[1-9][0-9]{0,4})){3}$' -or
    ($version.Split('.') | Where-Object { [int] $_ -gt 65535 })) {
    throw 'The MSIX manifest does not have a valid four-part version.'
}

$signature = Get-AuthenticodeSignature -LiteralPath $package.FullName
if (-not $signature.SignerCertificate -or $signature.SignerCertificate.Subject -cne $publisher) {
    throw 'The MSIX signature does not match the manifest publisher.'
}
if ($Test) {
    $untrustedRoot = [ComponentModel.Win32Exception]::new([int] 0x800B0109).Message
    if ($publisher -cne 'CN=Fredit PDF Uji' -or
        ($signature.Status -ne 'Valid' -and $signature.StatusMessage.Trim().TrimEnd('.') -ne $untrustedRoot.Trim().TrimEnd('.'))) {
        throw 'The MSIX does not have the expected test signature.'
    }
} elseif ($signature.Status -ne 'Valid' -or -not $signature.TimeStamperCertificate) {
    throw 'The production MSIX must have a trusted signature and a timestamp.'
} else {
    $policyPath = Join-Path $PSScriptRoot '../../deploy/vercel/public/web-release.json'
    $policy = Get-Content -Raw -Encoding UTF8 -LiteralPath $policyPath | ConvertFrom-Json
    if ($policy.publisher -isnot [string] -or [string]::IsNullOrWhiteSpace($policy.publisher) -or
        $publisher -cne $policy.publisher -or $publisher -in 'CN=Fredit PDF Uji', 'CN=Freedit PDF Web Validation') {
        throw 'The production publisher must match the approved publisher in web-release.json.'
    }
}

if (-not $OutputDirectory) { $OutputDirectory = $package.DirectoryName }
$directory = Get-Item -LiteralPath $OutputDirectory
if (-not $directory.PSIsContainer) { throw 'Select an existing output directory.' }
$destination = Join-Path $directory.FullName 'FreditPDF.appinstaller'
$stagedFile = Join-Path $directory.FullName ('.fredit-' + [guid]::NewGuid().ToString('N') + '.xml')
$settings = [Xml.XmlWriterSettings]::new()
$settings.Indent = $true
$namespace = 'http://schemas.microsoft.com/appx/appinstaller/2021'

try {
    $writer = [Xml.XmlWriter]::Create($stagedFile, $settings)
    try {
        $writer.WriteStartDocument()
        $writer.WriteStartElement('AppInstaller', $namespace)
        $writer.WriteAttributeString('Uri', $InstallerUri.AbsoluteUri)
        $writer.WriteAttributeString('Version', $version)
        $writer.WriteStartElement('MainPackage', $namespace)
        foreach ($name in 'Name', 'Publisher', 'Version', 'ProcessorArchitecture') {
            $writer.WriteAttributeString($name, $identity.GetAttribute($name))
        }
        $writer.WriteAttributeString('Uri', $PackageUri.AbsoluteUri)
        $writer.WriteEndElement()
        $writer.WriteStartElement('UpdateSettings', $namespace)
        $writer.WriteStartElement('OnLaunch', $namespace)
        $writer.WriteAttributeString('HoursBetweenUpdateChecks', [string] $HoursBetweenUpdateChecks)
        $writer.WriteAttributeString('ShowPrompt', 'true')
        $writer.WriteAttributeString('UpdateBlocksActivation', 'false')
        $writer.WriteEndDocument()
    } finally {
        $writer.Dispose()
    }
    if ([IO.File]::Exists($destination)) {
        [IO.File]::Replace($stagedFile, $destination, [NullString]::Value)
    } else {
        [IO.File]::Move($stagedFile, $destination)
    }
} finally {
    if ([IO.File]::Exists($stagedFile)) { [IO.File]::Delete($stagedFile) }
}
Write-Output $destination
