# Render the path-only source in Windows PowerShell with WPF. No network required.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationCore, WindowsBase
$root = Split-Path -Parent $PSScriptRoot
$web = Join-Path $root 'deploy/vercel/public'
$logos = Join-Path $root 'packaging/msix/PackageAssets'
$source = [xml](Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot 'freedit.svg'))

function New-BrandPng([int] $Size, [switch] $Social) {
    $visual = [Windows.Media.DrawingVisual]::new()
    $canvas = $visual.RenderOpen()
    $width = $height = $Size
    if ($Social) {
        $width = 1200
        $height = 630
        $canvas.DrawRectangle('#EDF4FF', $null, [Windows.Rect]::new(0, 0, $width, $height))
        $canvas.DrawRectangle('#2563EB', $null, [Windows.Rect]::new(0, 0, $width, 12))
        foreach ($line in @(
            @('Freedit PDF', 112, 188, '#12264A', 'Segoe UI Bold'),
            @('Pisah, gabung, dan kompres PDF', 42, 348, '#213D69', 'Segoe UI'),
            @('Windows 11 x64   /   Lokal dan offline', 28, 430, '#2753A1', 'Segoe UI')
        )) {
            $label = [Windows.Media.FormattedText]::new($line[0], [Globalization.CultureInfo]::InvariantCulture,
                [Windows.FlowDirection]::LeftToRight, [Windows.Media.Typeface]::new($line[4]), $line[1], $line[3], 1.0)
            $canvas.DrawText($label, [Windows.Point]::new(416, $line[2]))
        }
        $canvas.PushTransform([Windows.Media.TranslateTransform]::new(80, 183))
    }
    $canvas.PushTransform([Windows.Media.ScaleTransform]::new($Size / 64, $Size / 64))
    foreach ($part in $source.svg.path) {
        $canvas.DrawGeometry($part.fill, $null, [Windows.Media.Geometry]::Parse($part.d))
    }
    $canvas.Close()
    $bitmap = [Windows.Media.Imaging.RenderTargetBitmap]::new($width, $height, 96, 96, [Windows.Media.PixelFormats]::Pbgra32)
    $bitmap.Render($visual)
    $encoder = [Windows.Media.Imaging.PngBitmapEncoder]::new()
    $encoder.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($bitmap))
    $stream = [IO.MemoryStream]::new()
    try { $encoder.Save($stream); return ,$stream.ToArray() } finally { $stream.Dispose() }
}

[IO.File]::WriteAllBytes((Join-Path $PSScriptRoot 'pdf_tools_logo.png'), (New-BrandPng 512))
[IO.File]::WriteAllBytes((Join-Path $web 'freedit.png'), (New-BrandPng 128))
[IO.File]::WriteAllBytes((Join-Path $web 'preview.png'), (New-BrandPng 264 -Social))
foreach ($size in 44, 150, 50) {
    $name = if ($size -eq 50) { 'StoreLogo.png' } else { "Square${size}x${size}Logo.png" }
    [IO.File]::WriteAllBytes((Join-Path $logos $name), (New-BrandPng $size))
}

# ICO directory followed by one 32-bit PNG per resolution. Zero encodes 256.
$sizes = 16, 24, 32, 48, 64, 128, 256
$offset = 6 + 16 * $sizes.Count
$writer = [IO.BinaryWriter]::new([IO.File]::Create((Join-Path $PSScriptRoot 'fredit_icon.ico')))
try {
    $writer.Write([uint16]0)
    $writer.Write([uint16]1)
    $writer.Write([uint16]$sizes.Count)
    $frames = foreach ($size in $sizes) {
        $bytes = New-BrandPng $size
        $writer.Write([byte]($size % 256))
        $writer.Write([byte]($size % 256))
        $writer.Write([uint16]0)
        $writer.Write([uint16]1)
        $writer.Write([uint16]32)
        $writer.Write([int]$bytes.Length)
        $writer.Write([int]$offset)
        $offset += $bytes.Length
        ,$bytes
    }
    foreach ($frame in $frames) { $writer.Write([byte[]]$frame) }
} finally { $writer.Dispose() }
