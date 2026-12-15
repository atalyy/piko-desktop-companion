param(
    [string]$Flutter = 'flutter',
    [Parameter(Mandatory)][string]$InnoSetup,
    [string]$RuntimeDirectory,
    [string]$ReleaseDirectory,
    [switch]$SkipBuild
)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Push-Location $root
try {
    if (-not $SkipBuild) {
        & $Flutter build windows --release
        if ($LASTEXITCODE -ne 0) { throw "Flutter build failed ($LASTEXITCODE)" }
    }
    $release = if ($ReleaseDirectory) {
        (Resolve-Path -LiteralPath $ReleaseDirectory).Path
    } else {
        Join-Path $root 'build/windows/x64/runner/Release'
    }
    foreach ($required in @('Piko.exe', 'flutter_windows.dll', 'data/app.so', 'data/icudtl.dat', 'data/flutter_assets')) {
        if (-not (Test-Path -LiteralPath (Join-Path $release $required))) {
            throw "Release output missing $required"
        }
    }
    if (-not $RuntimeDirectory) {
        $locator = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio/Installer/vswhere.exe'
        $visualStudio = & $locator -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
        $versions = Get-ChildItem -LiteralPath (Join-Path $visualStudio 'VC/Redist/MSVC') -Directory |
            Sort-Object { try { [version]$_.Name } catch { [version]'0.0' } } -Descending
        $RuntimeDirectory = $versions | ForEach-Object {
            Get-ChildItem -Path (Join-Path $_.FullName 'x64/Microsoft.VC*.CRT') -Directory
        } | Select-Object -First 1 -ExpandProperty FullName
    }
    foreach ($required in @('msvcp140.dll', 'vcruntime140.dll', 'vcruntime140_1.dll')) {
        if (-not (Test-Path -LiteralPath (Join-Path $RuntimeDirectory $required))) {
            throw "Visual C++ redistributable directory missing $required"
        }
    }
    $package = Join-Path $root 'build/package'
    if (Test-Path -LiteralPath $package) {
        $resolved = (Resolve-Path -LiteralPath $package).Path
        if ($resolved -ne [IO.Path]::GetFullPath($package)) { throw 'Unexpected staging directory' }
        if ((Get-Item -LiteralPath $resolved).Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw 'Staging directory is a reparse point'
        }
        Remove-Item -LiteralPath $resolved -Recurse -Force
    }
    New-Item -ItemType Directory -Path $package -Force | Out-Null
    Get-ChildItem -LiteralPath $release | Where-Object Extension -ne '.pdb' |
        Copy-Item -Destination $package -Recurse
    Get-ChildItem -LiteralPath $RuntimeDirectory -Filter '*.dll' | Copy-Item -Destination $package -Force
    $dist = Join-Path $root 'dist'
    New-Item -ItemType Directory -Path $dist -Force | Out-Null
    $version = [regex]::Match((Get-Content pubspec.yaml -Raw), '(?m)^version: ([0-9]+\.[0-9]+\.[0-9]+)').Groups[1].Value
    if (-not $version) { throw 'Missing pubspec version' }
    & $InnoSetup "/DPikoVersion=$version" (Join-Path $PSScriptRoot 'Piko.iss')
    if ($LASTEXITCODE -ne 0) { throw "ISCC failed ($LASTEXITCODE)" }
    Compress-Archive -Path (Join-Path $package '*') -DestinationPath (Join-Path $dist 'Piko-Portable.zip') -Force
    $sums = foreach ($name in @('Piko-Setup.exe', 'Piko-Portable.zip')) {
        $hash = (Get-FileHash -LiteralPath (Join-Path $dist $name) -Algorithm SHA256).Hash.ToLowerInvariant()
        "$hash  $name"
    }
    $sums | Set-Content -LiteralPath (Join-Path $dist 'SHA256SUMS.txt') -Encoding Ascii
} finally {
    Pop-Location
}
