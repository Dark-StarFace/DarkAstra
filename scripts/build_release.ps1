# Build DarkAstra release artifacts:
#   1) PyInstaller onedir  -> dist\DarkAstra\
#   2) Portable ZIP         -> release\DarkAstra-Portable-<ver>.zip
#   3) Setup EXE (Inno)     -> release\DarkAstra-Setup-<ver>.exe   (if ISCC available)
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File .\scripts\build_release.ps1
#   powershell -ExecutionPolicy Bypass -File .\scripts\build_release.ps1 -SkipInstaller

param(
    [switch]$SkipPyInstaller,
    [switch]$SkipInstaller,
    [switch]$SkipZip
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Root = Resolve-Path (Join-Path $ScriptDir "..")
Set-Location $Root

$Version = "0.1.1"
$verFile = Join-Path $Root "VERSION"
if (Test-Path -LiteralPath $verFile) {
    $Version = (Get-Content -LiteralPath $verFile -Raw).Trim()
}

$DistDir = Join-Path $Root "dist\DarkAstra"
$ExePath = Join-Path $DistDir "DarkAstra.exe"
$ReleaseDir = Join-Path $Root "release"
New-Item -ItemType Directory -Force -Path $ReleaseDir | Out-Null

Write-Host "== DarkAstra release build v$Version ==" -ForegroundColor Cyan

if (-not $SkipPyInstaller) {
    Write-Host "`n[1/3] PyInstaller onedir..." -ForegroundColor Yellow
    python -m PyInstaller --noconfirm (Join-Path $Root "DarkAstra.spec")
    if (-not (Test-Path -LiteralPath $ExePath)) {
        throw "Build failed — missing $ExePath"
    }
    foreach ($extra in @("VERSION", "LICENSE")) {
        $src = Join-Path $Root $extra
        if (Test-Path -LiteralPath $src) {
            Copy-Item -LiteralPath $src -Destination (Join-Path $DistDir $extra) -Force
        }
    }
    Write-Host "  OK: $ExePath" -ForegroundColor Green
} else {
    Write-Host "`n[1/3] Skip PyInstaller" -ForegroundColor DarkYellow
    if (-not (Test-Path -LiteralPath $ExePath)) {
        throw "dist\DarkAstra\DarkAstra.exe not found. Run without -SkipPyInstaller first."
    }
}

$ZipPath = Join-Path $ReleaseDir "DarkAstra-Portable-$Version.zip"
if (-not $SkipZip) {
    Write-Host "`n[2/3] Portable ZIP..." -ForegroundColor Yellow
    if (Test-Path -LiteralPath $ZipPath) { Remove-Item -LiteralPath $ZipPath -Force }
    Compress-Archive -Path (Join-Path $DistDir "*") -DestinationPath $ZipPath -CompressionLevel Optimal
    Write-Host "  OK: $ZipPath" -ForegroundColor Green
} else {
    Write-Host "`n[2/3] Skip ZIP" -ForegroundColor DarkYellow
}

$SetupPath = Join-Path $ReleaseDir "DarkAstra-Setup-$Version.exe"
if (-not $SkipInstaller) {
    Write-Host "`n[3/3] Inno Setup installer..." -ForegroundColor Yellow
    $isccCandidates = @(
        "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
        "${env:ProgramFiles}\Inno Setup 6\ISCC.exe",
        "${env:LocalAppData}\Programs\Inno Setup 6\ISCC.exe",
        "${env:ProgramFiles(x86)}\Inno Setup 7\ISCC.exe",
        "${env:ProgramFiles}\Inno Setup 7\ISCC.exe",
        (Get-Command iscc -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source)
    ) | Where-Object { $_ -and (Test-Path -LiteralPath $_) }

    $iscc = $isccCandidates | Select-Object -First 1
    if (-not $iscc) {
        Write-Host "  ISCC.exe not found — skip Setup.exe" -ForegroundColor DarkYellow
        Write-Host "  Install: winget install --id JRSoftware.InnoSetup -e" -ForegroundColor White
    } else {
        Write-Host "  Using: $iscc"
        $iss = Join-Path $Root "installer\DarkAstra.iss"
        & $iscc "/DMyAppVersion=$Version" $iss
        if (-not (Test-Path -LiteralPath $SetupPath)) {
            $found = Get-ChildItem -Path $ReleaseDir -Filter "DarkAstra-Setup-*.exe" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
            if ($found) { $SetupPath = $found.FullName }
        }
        if (Test-Path -LiteralPath $SetupPath) {
            Write-Host "  OK: $SetupPath" -ForegroundColor Green
        } else {
            throw "Installer build finished but Setup exe not found in release\"
        }
    }
} else {
    Write-Host "`n[3/3] Skip installer" -ForegroundColor DarkYellow
}

Write-Host "`n== Done ==" -ForegroundColor Cyan
Write-Host "Artifacts in: $ReleaseDir"
Get-ChildItem $ReleaseDir | Format-Table Name, Length, LastWriteTime -AutoSize
Write-Host @"

Publish tip:
  gh release create v$Version ``
    `"$ZipPath`" ``
    --title `"DarkAstra v$Version`" ``
    --notes-file docs/release_notes_v0.1.1.md

"@
