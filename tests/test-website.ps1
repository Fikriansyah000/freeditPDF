$ErrorActionPreference = 'Stop'
$browser = @(
    "$env:ProgramFiles/Google/Chrome/Application/chrome.exe"
    "${env:ProgramFiles(x86)}/Microsoft/Edge/Application/msedge.exe"
) | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
if (-not $browser) { throw 'Chrome or Edge required for download tests.' }
$fixture = [uri](Resolve-Path -LiteralPath "$PSScriptRoot/test_download.html").Path
$profile = Join-Path ([IO.Path]::GetTempPath()) ("freedit-browser-" + [guid]::NewGuid().ToString('N'))
try {
    $html = & $browser --headless --virtual-time-budget=3500 --disable-background-networking --no-first-run "--user-data-dir=$profile" --dump-dom $fixture.AbsoluteUri | Out-String
    if ($LASTEXITCODE -or $html -notmatch '<pre id="result">PASS (\d+)</pre>') {
        throw "Download tests failed. $([regex]::Match($html, '<pre id=.result.>.*?</pre>').Value)"
    }
    Write-Output "$($Matches[1]) browser download checks passed."
} finally {
    if (Test-Path -LiteralPath $profile) {
        $tmp = Get-Item -LiteralPath $profile
        if ($tmp.Parent.FullName -eq [IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd('\') -and
            $tmp.Name -match '^freedit-browser-[0-9a-f]{32}$' -and -not ($tmp.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            Remove-Item -LiteralPath $tmp.FullName -Recurse -Force -ErrorAction SilentlyContinue
        }
    }
}
