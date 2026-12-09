param(
    [string]$Python = ".\.venv\Scripts\python.exe",
    [Parameter(Mandatory = $true)] [string]$InnoSetup
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$pythonPath = (Get-Command $Python -ErrorAction Stop).Source
$innoPath = (Resolve-Path -LiteralPath $InnoSetup).Path

Push-Location $root
try {
    $version = (Get-Content -Raw VERSION).Trim()
    if ($version -notmatch '^\d+\.\d+\.\d+$') { throw "Invalid VERSION: $version" }
    & $pythonPath -c "import platform, sys; sys.exit(platform.system() != 'Windows' or platform.machine().lower() not in {'amd64', 'x86_64'} or sys.maxsize <= 2**32)"
    if ($LASTEXITCODE -ne 0) { throw "The build requires an x64 Windows Python interpreter." }

    & $pythonPath packaging/make_icon.py
    if ($LASTEXITCODE -ne 0) { throw "Icon rendering failed." }
    & $pythonPath -m PyInstaller --noconfirm --clean --distpath build/frozen --workpath build/pyinstaller packaging/Piko.spec
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed." }
    & $innoPath "/DPikoVersion=$version" packaging/Piko.iss
    if ($LASTEXITCODE -ne 0) { throw "Inno Setup build failed." }

    Copy-Item -LiteralPath build/frozen/Piko-Portable.exe -Destination dist/Piko-Portable.exe
    $assets = @("Piko-Portable.exe", "Piko-Setup.exe")
    $hashes = foreach ($name in $assets) {
        $digest = (Get-FileHash -LiteralPath "dist/$name" -Algorithm SHA256).Hash.ToLowerInvariant()
        "$digest  $name"
    }
    $hashes | Set-Content -LiteralPath dist/SHA256SUMS.txt -Encoding ascii
    Get-Item -LiteralPath ($assets | ForEach-Object { "dist/$_" }) | Select-Object Name, Length
}
finally {
    Pop-Location
}
