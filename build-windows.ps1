<#
  Build bo cai 9Office cho Windows x64.

  Can cai truoc (mot lan):
    - Git, Python 3.10+ (tick "Add to PATH")
    - Node.js 18+  va  npm install -g grunt-cli
    - Visual Studio 2019 (Desktop development with C++, Windows 10 SDK 10.0.19041)
    - Qt 5.15.2 ban "MSVC 2019 64-bit"  (vd C:\Qt\5.15.2\msvc2019_64)
    - Inno Setup 6
  O dia trong: >= 60 GB, RAM >= 16 GB. Lan dau build mat vai gio.

  Chay (PowerShell):
    .\build-windows.ps1                       # tai ma nguon + branding + build + dong goi
    .\build-windows.ps1 -Steps brand,make,package
    .\build-windows.ps1 -QtDir D:\Qt\5.15.2
#>
param(
    [string]$QtDir = "C:\Qt\5.15.2",
    [string]$VsVersion = "2019",
    [string]$Steps = "fetch,brand,make,package",
    [string]$Work = "$PSScriptRoot\work"
)

$ErrorActionPreference = "Stop"
$missing = @()

function Need($cmd, $hint) {
    if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) { $script:missing += "$cmd  ->  $hint" }
}

Need git    "https://git-scm.com/download/win"
Need python "https://www.python.org/downloads/windows/"
Need node   "https://nodejs.org (ban 18 tro len)"
Need npm    "di kem Node.js"
if (-not (Test-Path "$QtDir\msvc2019_64\bin\qmake.exe")) {
    $missing += "Qt  ->  khong thay $QtDir\msvc2019_64\bin\qmake.exe (cai Qt 5.15.2 MSVC 2019 64-bit hoac truyen -QtDir)"
}
$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
if (-not (Test-Path $vswhere) -or -not (& $vswhere -version "[16.0,17.0)" -property installationPath)) {
    $missing += "Visual Studio 2019  ->  cai workload 'Desktop development with C++'"
}
if ($Steps -like "*package*") {
    $inno = Get-ItemProperty "HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\Inno Setup 6_is1" -ErrorAction SilentlyContinue
    if (-not $inno) { $missing += "Inno Setup 6  ->  https://jrsoftware.org/isdl.php" }
}
if ((Get-Command npm -ErrorAction SilentlyContinue) -and -not ((npm list -g --depth=0) -match "grunt-cli")) {
    $missing += "grunt-cli  ->  npm install -g grunt-cli"
}

if ($missing.Count) {
    Write-Host "`nThieu cong cu:" -ForegroundColor Red
    $missing | ForEach-Object { Write-Host "  - $_" }
    exit 1
}

python "$PSScriptRoot\scripts\build.py" --work $Work --steps $Steps --qt-dir $QtDir --vs-version $VsVersion
if ($LastExitCode -ne 0) { exit $LastExitCode }
Write-Host "`nXong. Bo cai nam trong thu muc dist\" -ForegroundColor Green
