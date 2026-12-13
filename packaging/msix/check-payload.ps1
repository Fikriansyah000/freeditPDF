[CmdletBinding()]
param([Parameter(Mandatory)][string] $Desktop)

$ErrorActionPreference = 'Stop'
$internal = Join-Path $Desktop '_internal'
$required = @(
    'assets/pdf_tools_logo.png', 'assets/fredit_icon.ico', 'licenses/Freedit-PDF/LICENSE',
    'licenses/THIRD_PARTY_NOTICES.md', 'licenses/Python/LICENSE.txt', '_tk_data/license.terms',
    'licenses/Roboto/LICENSE.APACHE', 'customtkinter/assets/fonts/Roboto/Roboto-Regular.ttf',
    'customtkinter/assets/fonts/Roboto/Roboto-Medium.ttf', 'customtkinter/assets/fonts/CustomTkinter_shapes_font.otf',
    'pypdfium2_raw/pdfium.dll', 'licenses/pypdfium2/licenses/BUILD_LICENSES/pdfium.txt',
    'licenses/pypdfium2/licenses/BUILD_LICENSES/pdfium-binaries.txt'
)
foreach ($name in $required) {
    $path = Join-Path $internal $name
    if (-not (Test-Path -LiteralPath $path -PathType Leaf) -or (Get-Item -LiteralPath $path).Length -eq 0) {
        throw "Missing or empty payload file: $name"
    }
}
foreach ($module in 'cffi', 'cryptography', 'customtkinter', 'darkdetect', 'packaging', 'Pillow', 'pycparser', 'pypdf', 'pyinstaller') {
    $files = Get-ChildItem -LiteralPath (Join-Path $internal "licenses/$module") -Recurse -File
    if (-not ($files | Where-Object { $_.Length -gt 0 -and $_.Name -match '^(LICENSE|COPYING)' })) {
        throw "Missing license: $module"
    }
}
$unexpected = Get-ChildItem -LiteralPath $Desktop -File -Recurse -Force |
    Where-Object { $_.Name -match '^(\.DS_Store|\.env(?:\..*)?)$|\.(pdf|pfx|p12|key|pem)$' }
if ($unexpected) { throw "Unexpected payload files: $($unexpected.Name -join ', ')" }
Write-Output 'Desktop payload and notices checked.'
