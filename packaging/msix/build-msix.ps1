[CmdletBinding(DefaultParameterSetName = 'Signed')]
param(
    [Parameter(Mandatory, ParameterSetName = 'Signed')]
    [ValidatePattern('^[A-Fa-f0-9]{40}$')]
    [string] $CertificateThumbprint,

    [Parameter(ParameterSetName = 'Signed')]
    [switch] $Test,

    [Parameter(ParameterSetName = 'Signed')]
    [uri] $TimestampUrl,

    [Parameter(Mandatory, ParameterSetName = 'Store')]
    [switch] $Store,

    [Parameter(Mandatory, ParameterSetName = 'UnsignedWeb')]
    [ValidateNotNullOrEmpty()]
    [string] $UnsignedWebPublisher,

    [string] $SdkBin
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$requiresSigning = $PSCmdlet.ParameterSetName -eq 'Signed'

function Invoke-BuildTool {
    param([string] $Tool, [string[]] $Arguments)

    & $Tool @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "$([System.IO.Path]::GetFileName($Tool)) exited with code $LASTEXITCODE."
    }
}

$project = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$versionText = (Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot 'version.txt')).Trim()
if ($versionText -notmatch '^[1-9][0-9]{0,4}(\.(0|[1-9][0-9]{0,4})){3}$' -or
    ($versionText.Split('.') | Where-Object { [int] $_ -gt 65535 })) {
    throw 'version.txt must contain four numeric components, each at most 65535, with a nonzero major version.'
}

if (-not $SdkBin) {
    $sdkRoot = Join-Path ${env:ProgramFiles(x86)} 'Windows Kits/10/bin'
    $sdk = Get-ChildItem -LiteralPath $sdkRoot -Directory |
        Where-Object {
            $_.Name -match '^\d+\.\d+\.\d+\.\d+$' -and
            (Test-Path -LiteralPath (Join-Path $_.FullName 'x64/MakeAppx.exe')) -and
            (-not $requiresSigning -or (Test-Path -LiteralPath (Join-Path $_.FullName 'x64/SignTool.exe')))
        } |
        Sort-Object { [version] $_.Name } -Descending |
        Select-Object -First 1
    if (-not $sdk) { throw 'Install the Windows SDK or pass its x64 binary directory with -SdkBin.' }
    $SdkBin = Join-Path $sdk.FullName 'x64'
}
$makeAppx = (Resolve-Path -LiteralPath (Join-Path $SdkBin 'MakeAppx.exe')).Path
Write-Output "MSIX SDK: $SdkBin"
$python = (Resolve-Path -LiteralPath (Join-Path $project '.venv/Scripts/python.exe')).Path

if ($Store) {
    $channel = 'store'
    $storeIdentity = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $PSScriptRoot 'store-identity.json') | ConvertFrom-Json
} elseif (-not $requiresSigning) {
    $channel = 'unsigned-web'
    $publisherName = [Security.Cryptography.X509Certificates.X500DistinguishedName]::new($UnsignedWebPublisher)
    if ([string]::IsNullOrWhiteSpace($publisherName.Name)) {
        throw 'Provide the signing certificate subject for the unsigned web package.'
    }
} else {
    $testPublisher = 'CN=Fredit PDF Uji'
    $signTool = (Resolve-Path -LiteralPath (Join-Path $SdkBin 'SignTool.exe')).Path
    $certificate = Get-Item -LiteralPath "Cert:\CurrentUser\My\$CertificateThumbprint"
    if (-not $certificate.HasPrivateKey -or $certificate.NotAfter -le (Get-Date)) {
        throw 'The signing certificate must have an accessible private key and be unexpired.'
    }
    if ($Test) {
        if ($certificate.Subject -cne $testPublisher -or $certificate.Issuer -cne $testPublisher) {
            throw "The test signing certificate must be self-signed with subject $testPublisher."
        }
        $channel = 'test'
    } else {
        if ($certificate.Subject -eq $certificate.Issuer -or $certificate.Subject -eq $testPublisher) {
            throw 'A production package requires a certificate from a trusted issuer.'
        }
        if (-not $TimestampUrl) {
            throw 'A production package requires an RFC 3161 timestamp URL.'
        }
        $channel = 'release'
    }
    if ($TimestampUrl -and $TimestampUrl.Scheme -notin 'http', 'https') {
        throw 'The timestamp URL must use HTTP or HTTPS.'
    }
}

$outputRoot = (New-Item -ItemType Directory -Force -Path (Join-Path $project "dist/msix/$channel")).FullName
$destination = Join-Path $outputRoot $versionText
if (Test-Path -LiteralPath $destination) {
    throw "Version already built at $destination. Keep published releases immutable."
}

$workRoot = (New-Item -ItemType Directory -Force -Path (Join-Path $project 'build/msix')).FullName
$stage = (New-Item -ItemType Directory -Path (Join-Path $workRoot ([guid]::NewGuid().ToString('N')))).FullName
$output = New-Item -ItemType Directory -Path (Join-Path $stage 'output')
$savedGuiTests = $env:FREDIT_GUI_TESTS
$savedUserBase = $env:PYTHONUSERBASE
$savedPyInstallerConfig = $env:PYINSTALLER_CONFIG_DIR
Push-Location -LiteralPath $project
try {
    $env:FREDIT_GUI_TESTS = '1'
    $env:PYTHONUSERBASE = Join-Path $stage 'python-userbase'
    $env:PYINSTALLER_CONFIG_DIR = Join-Path $stage 'pyinstaller-cache'
    Invoke-BuildTool $python @('-c', "import sysconfig; assert sysconfig.get_platform() == 'win-amd64'")
    Invoke-BuildTool $python @('-m', 'unittest', 'discover', '-s', 'tests', '-v')
    Invoke-BuildTool $python @(
        '-m', 'PyInstaller', '--noconfirm', '--workpath', (Join-Path $stage 'work'),
        '--distpath', $output.FullName, (Join-Path $PSScriptRoot 'Fredit PDF Desktop.spec')
    )

    $desktop = Join-Path $output.FullName 'Fredit PDF'
    & (Join-Path $PSScriptRoot 'check-payload.ps1') -Desktop $desktop
    $exe = Get-Item -LiteralPath (Join-Path $desktop 'Fredit PDF.exe')
    if ($exe.VersionInfo.FileVersion -ne $versionText -or $exe.VersionInfo.ProductVersion -ne $versionText -or
        $exe.VersionInfo.ProductName -cne 'Freedit PDF') {
        throw 'Desktop product name or version does not match Freedit PDF and version.txt.'
    }

    $payload = Join-Path $stage 'payload'
    Copy-Item -LiteralPath $desktop -Destination $payload -Recurse
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'PackageAssets') -Destination $payload -Recurse
    $manifest = [xml] (Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $PSScriptRoot 'AppxManifest.xml'))
    $manifest.Package.Identity.Version = $versionText
    if ($Store) {
        $manifest.Package.Identity.Name = $storeIdentity.packageName
        $manifest.Package.Identity.Publisher = $storeIdentity.publisher
        $manifest.Package.Properties.PublisherDisplayName = $storeIdentity.publisherDisplayName
        $manifest.Package.Properties.DisplayName = $storeIdentity.displayName
        $manifest.Package.Applications.Application.VisualElements.DisplayName = $storeIdentity.displayName
    } elseif (-not $requiresSigning) {
        $manifest.Package.Identity.Publisher = $UnsignedWebPublisher
        $manifest.Package.Properties.PublisherDisplayName = $publisherName.Name
        $manifest.Package.Properties.DisplayName = 'Freedit PDF'
        $manifest.Package.Applications.Application.VisualElements.DisplayName = 'Freedit PDF'
    } else {
        $manifest.Package.Identity.Publisher = $certificate.Subject
        $manifest.Package.Properties.PublisherDisplayName = $certificate.GetNameInfo('SimpleName', $false)
        if ($Test) {
            $manifest.Package.Identity.Name = 'FreditPDF.Desktop.Test'
            $manifest.Package.Properties.DisplayName = 'Freedit PDF (Uji)'
            $manifest.Package.Applications.Application.VisualElements.DisplayName = 'Freedit PDF (Uji)'
        }
    }
    $manifest.Save((Join-Path $payload 'AppxManifest.xml'))

    $packageName = "FreditPDF-$channel-$versionText-x64.msix"
    $package = Join-Path $output.FullName $packageName
    $packMessages = & $makeAppx pack /d $payload /p $package
    if ($LASTEXITCODE -ne 0) {
        $packMessages | Select-Object -Last 20 | Write-Output
        throw "MakeAppx.exe exited with code $LASTEXITCODE."
    }
    Write-Output "MakeAppx validated and created $packageName"
    if ($requiresSigning) {
        $timestamp = @()
        if ($TimestampUrl) { $timestamp = @('/tr', $TimestampUrl.AbsoluteUri, '/td', 'SHA256') }
        Invoke-BuildTool $signTool (
            @('sign', '/s', 'My', '/sha1', $certificate.Thumbprint, '/fd', 'SHA256') + $timestamp + @($package)
        )

        $signature = Get-AuthenticodeSignature -LiteralPath $package
        if (-not $signature.SignerCertificate -or $signature.SignerCertificate.Thumbprint -ne $certificate.Thumbprint) {
            throw "Windows could not confirm the expected signer ($($signature.Status)): $($signature.StatusMessage)"
        }
        # Windows PowerShell can report CERT_E_UNTRUSTEDROOT as UnknownError.
        $untrustedRootMessage = [ComponentModel.Win32Exception]::new([int] 0x800B0109).Message
        if ($signature.Status -eq 'Valid') {
            Invoke-BuildTool $signTool @('verify', '/pa', '/v', $package)
        } elseif ($Test -and $signature.StatusMessage.Trim().TrimEnd('.') -eq $untrustedRootMessage.Trim().TrimEnd('.')) {
            Write-Warning 'Windows does not trust this test certificate. Install on a dedicated test device after approving that certificate.'
        } else {
            throw "Windows signature verification failed ($($signature.Status)): $($signature.StatusMessage)"
        }
        if ($TimestampUrl -and -not $signature.TimeStamperCertificate) {
            throw 'The signed package does not have a verifiable timestamp.'
        }
        if ($Test) {
            [System.IO.File]::WriteAllBytes(
                (Join-Path $output.FullName 'Fredit PDF Uji.cer'),
                $certificate.Export('Cert')
            )
        }
    }
    $hash = (Get-FileHash -LiteralPath $package -Algorithm SHA256).Hash
    Set-Content -LiteralPath (Join-Path $output.FullName "$packageName.sha256") -Value "$hash  $packageName" -Encoding Ascii
    [System.IO.Directory]::Move($output.FullName, $destination)
    Write-Output "Build available at $destination"
} finally {
    Pop-Location
    $env:FREDIT_GUI_TESTS = $savedGuiTests
    $env:PYTHONUSERBASE = $savedUserBase
    $env:PYINSTALLER_CONFIG_DIR = $savedPyInstallerConfig
    $resolvedStage = Get-Item -LiteralPath $stage
    if ($resolvedStage.Parent.FullName -eq $workRoot -and $resolvedStage.Name -match '^[a-f0-9]{32}$' -and
        -not ($resolvedStage.Attributes -band [System.IO.FileAttributes]::ReparsePoint)) {
        Remove-Item -LiteralPath $resolvedStage.FullName -Recurse
    }
}
