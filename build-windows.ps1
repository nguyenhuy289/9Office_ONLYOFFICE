<#
  Build bo cai 9Office cho Windows x64.

  Cach chay (PowerShell, duong dan co dau cach thi phai co & va dau ngoac kep):
    & "G:\duong dan\9Office\build-windows.ps1"
  hoac:
    cd "G:\duong dan\9Office"
    powershell -ExecutionPolicy Bypass -File .\build-windows.ps1

  Can cai truoc (mot lan):
    - Git, Python 3.11 (V8 khong chay voi Python 3.12+), Strawberry Perl
    - Node.js 18+  va  npm install -g grunt-cli
    - Visual Studio 2019 (Desktop development with C++, Windows 10 SDK 10.0.19041)
    - Qt 5.15.2 ban "MSVC 2019 64-bit"  (vd C:\Qt\5.15.2\msvc2019_64)
    - Inno Setup 6
  O dia trong >= 60 GB, RAM >= 16 GB. Lan dau build mat vai gio.

  Tham so:
    -Steps  fetch,brand,make,package (mac dinh tat ca)
    -Work   thu muc chua ma nguon ONLYOFFICE tai ve (KHONG co dau cach, KHONG nam trong Google Drive)
    -QtDir  thu muc Qt, vd C:\Qt\5.15.2
    -InnoDir  chon ban Inno Setup cu the (mac dinh: ban moi nhat tim thay)
    -CheckOnly  chi kiem tra cong cu, khong build
#>
param(
    [string]$QtDir = "",
    [string]$VsVersion = "2019",
    [string]$Steps = "fetch,brand,make,package",
    [string]$Work = "",
    [string]$InnoDir = "",
    [switch]$CheckOnly
)

$ErrorActionPreference = "Stop"
$here = $PSScriptRoot

# Nap lai PATH tu registry: vua cai cong cu xong (Perl, Python, Node...) cua so cu van giu PATH cu
$env:Path = @([Environment]::GetEnvironmentVariable("Path", "Machine"),
              [Environment]::GetEnvironmentVariable("Path", "User"),
              $env:Path) -join ";"
$bad = 0

function Ok($msg)   { Write-Host "  [OK]   $msg" -ForegroundColor Green }
function Fail($msg) { Write-Host "  [THIEU] $msg" -ForegroundColor Red; $script:bad++ }
function Warn($msg) { Write-Host "  [!]    $msg" -ForegroundColor Yellow }

Write-Host ""
Write-Host "=== 9Office - kiem tra may build ===" -ForegroundColor Cyan
Write-Host "  Repo: $here"

# --- Thu muc lam viec: tranh dau cach va Google Drive (60 GB ma nguon se bi dong bo len Drive)
if (-not $Work) {
    if ($here -match " " -or $here -match "Google Drive|My Drive|OneDrive|Dropbox") {
        $Work = "$env:SystemDrive\9office-work"
        Warn "Repo nam o duong dan co dau cach / thu muc dong bo dam may."
        Warn "Ma nguon ONLYOFFICE (~60 GB) se tai vao: $Work  (doi bang -Work D:\9office-work)"
    } else {
        $Work = Join-Path $here "work"
    }
}
if ($Work -match " ") { Fail "Thu muc -Work khong duoc co dau cach: $Work" }
if ($Work -match "Google Drive|My Drive|OneDrive|Dropbox") { Fail "Thu muc -Work khong duoc nam trong thu muc dong bo: $Work" }
$drive = (Split-Path -Qualifier $Work).TrimEnd(":")
$free = [math]::Round((Get-PSDrive $drive).Free / 1GB)
# Lan dau can ~60 GB (ma nguon + build). Da tai ma nguon roi thi chi con can cho file build (~30 GB).
$need = 60
if (Test-Path "$Work\core\.git") { $need = 30 }
if ($Steps -notmatch "fetch|make") { $need = 3 }   # chi branding/dong goi: vai GB la du
if ($free -lt $need) { Fail "O $($drive): chi con $free GB trong, can >= $need GB (doi bang -Work)" } else { Ok "O $($drive): con $free GB (can >= $need GB)" }

# --- Git, Python, Node
if (Get-Command git -ErrorAction SilentlyContinue) { Ok "Git: $((git --version) -replace 'git version ','')" } else { Fail "Git  ->  https://git-scm.com/download/win" }

# V8 cua ONLYOFFICE can Python 3.8-3.11 (3.12+ da xoa module pipes/distutils). Uu tien 'py -3.11'.
$pyExe = $null
if (Get-Command py -ErrorAction SilentlyContinue) {
    foreach ($v in "3.11", "3.10", "3.9") {
        try { $p = (& py "-$v" -c "import sys; print(sys.executable)" 2>$null) } catch { $p = $null }
        if ($p -and (Test-Path $p)) { $pyExe = $p.Trim(); break }
    }
}
if (-not $pyExe -and (Get-Command python -ErrorAction SilentlyContinue)) {
    try { $pv = (& python -c "import sys; print('%d.%d' % sys.version_info[:2]); print(sys.executable)" 2>$null) } catch { $pv = @() }
    if ($pv.Count -ge 2 -and $pv[0] -match "^3\.(8|9|10|11)$") { $pyExe = $pv[1].Trim() }
}
if ($pyExe) {
    Ok "Python: $pyExe"
    $pyDir = Split-Path $pyExe
    $env:Path = "$pyDir;$pyDir\Scripts;$env:Path"   # gn/V8 goi 'python' theo PATH
} else {
    Fail "Python 3.11 (V8 khong chay voi Python 3.12+)  ->  https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe (giu Python ban moi cung duoc, script tu chon 3.11)"
}

if (-not (Get-Command perl -ErrorAction SilentlyContinue)) {
    # Strawberry Perl cai mac dinh vao C:\Strawberry nhung co khi chua vao PATH
    foreach ($d in "$env:SystemDrive\Strawberry\perl\bin", "${env:ProgramFiles}\Strawberry\perl\bin", "$env:SystemDrive\Perl64\bin") {
        if (Test-Path "$d\perl.exe") { $env:Path = "$d;$env:Path"; break }
    }
}
if (Get-Command perl -ErrorAction SilentlyContinue) { Ok "Perl: $((Get-Command perl).Source)" } else { Fail "Perl (OpenSSL can)  ->  https://strawberryperl.com (khong thay perl.exe trong PATH va C:\Strawberry\perl\bin)" }

if (Get-Command node -ErrorAction SilentlyContinue) {
    $nv = (node --version).Trim()
    if ([int]($nv.TrimStart("v").Split(".")[0]) -ge 18) { Ok "Node.js: $nv" } else { Fail "Node.js $nv qua cu, can 18+" }
} else { Fail "Node.js 18+  ->  https://nodejs.org" }
if (Get-Command grunt -ErrorAction SilentlyContinue) { Ok "grunt-cli" } else { Fail "grunt-cli  ->  chay: npm install -g grunt-cli" }

# --- Visual Studio 2019
$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$vs = $null
if (Test-Path $vswhere) { $vs = & $vswhere -version "[16.0,17.0)" -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath | Select-Object -First 1 }
if ($vs) { Ok "Visual Studio 2019: $vs" } else {
    $vs22 = $null
    if (Test-Path $vswhere) { $vs22 = & $vswhere -version "[17.0,18.0)" -property installationPath | Select-Object -First 1 }
    if ($vs22) { Warn "Co Visual Studio 2022 ($vs22) nhung build_tools cua ONLYOFFICE 9.4 chi chay voi VS 2019 (V8, ICU, Boost, CMake deu co dinh 2019). Cai VS 2019 song song, khong anh huong VS 2022." }
    Fail "Visual Studio 2019 Community + workload 'Desktop development with C++'  ->  winget install --id Microsoft.VisualStudio.2019.Community -e --override `"--add Microsoft.VisualStudio.Workload.NativeDesktop --add Microsoft.VisualStudio.Component.Windows10SDK.19041 --includeRecommended --passive --norestart`""
}

# --- CMake (libheif build bang cmake ngoai moi truong VS). Khong co trong PATH thi muon ban di kem VS 2019.
if (-not (Get-Command cmake -ErrorAction SilentlyContinue) -and $vs) {
    $vsCmake = "$vs\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin"
    if (Test-Path "$vsCmake\cmake.exe") { $env:Path = "$vsCmake;$env:Path" }
}
if (Get-Command cmake -ErrorAction SilentlyContinue) { Ok "CMake: $((Get-Command cmake).Source)" } else { Fail "CMake  ->  https://cmake.org/download/ (ban Windows x64 Installer, chon 'Add CMake to the system PATH')" }

# --- Qt 5.15.x msvc2019_64
if (-not $QtDir) {
    $cand = Get-ChildItem "$env:SystemDrive\Qt" -Directory -Filter "5.15*" -ErrorAction SilentlyContinue |
            Where-Object { Test-Path "$($_.FullName)\msvc2019_64\bin\qmake.exe" } | Sort-Object Name -Descending | Select-Object -First 1
    if ($cand) { $QtDir = $cand.FullName } else { $QtDir = "C:\Qt\5.15.2" }
}
if (Test-Path "$QtDir\msvc2019_64\bin\qmake.exe") { Ok "Qt: $QtDir\msvc2019_64" } else { Fail "Qt 5.15.2 'MSVC 2019 64-bit'  ->  khong thay $QtDir\msvc2019_64\bin\qmake.exe (cai qua Qt Online Installer, hoac truyen -QtDir)" }

# --- Inno Setup 6.6+ hoac 7 (chi can khi dong goi). Co the cai nhieu ban song song -> chon ban moi nhat.
if ($Steps -like "*package*") {
    $cands = @()
    foreach ($n in "Inno Setup 7_is1", "Inno Setup 6_is1") {
        foreach ($root in "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
                          "HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall",
                          "HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall") {
            $r = Get-ItemProperty "$root\$n" -ErrorAction SilentlyContinue
            if ($r) {
                $p = "$($r.'Inno Setup: App Path')".TrimEnd('\')
                if ($p -and (Test-Path "$p\ISCC.exe")) { $cands += [pscustomobject]@{ Path = $p; Ver = "$($r.DisplayVersion)" } }
            }
        }
    }
    foreach ($p in "$env:ProgramFiles\Inno Setup 7", "${env:ProgramFiles(x86)}\Inno Setup 7", "$env:LOCALAPPDATA\Programs\Inno Setup 7",
                   "${env:ProgramFiles(x86)}\Inno Setup 6", "$env:ProgramFiles\Inno Setup 6", "$env:LOCALAPPDATA\Programs\Inno Setup 6") {
        if ((Test-Path "$p\ISCC.exe") -and -not ($cands | Where-Object { $_.Path -eq $p })) {
            $guess = "6.0"
            if ($p -like "*Inno Setup 7*") { $guess = "7.0" }
            $cands += [pscustomobject]@{ Path = $p; Ver = $guess }
        }
    }
    function InnoVer($v) { try { [version](("$v" -replace '[^0-9.].*$', '').Trim('.')) } catch { [version]"0.0" } }
    $best = $cands | Sort-Object { InnoVer $_.Ver } -Descending | Select-Object -First 1
    if ($InnoDir) {   # chi dinh ban Inno cu the, vd -InnoDir "C:\Program Files (x86)\Inno Setup 6"
        $best = $cands | Where-Object { $_.Path -eq $InnoDir.TrimEnd('\') } | Select-Object -First 1
        if (-not $best -and (Test-Path "$InnoDir\ISCC.exe")) { $best = [pscustomobject]@{ Path = $InnoDir.TrimEnd('\'); Ver = "6.6" } }
    }
    if (-not $best) {
        Fail "Inno Setup 6.6+ hoac 7  ->  https://jrsoftware.org/isdl.php"
    } elseif ((InnoVer $best.Ver) -lt [version]"6.6") {
        # common.iss dung WizardStyle "dynamic" + WizardImageFileDynamicDark -> can Inno Setup 6.6 tro len
        Fail "Inno Setup $($best.Ver) tai $($best.Path) qua cu, can 6.6 tro len  ->  https://jrsoftware.org/isdl.php"
    } else {
        Ok "Inno Setup $($best.Ver): $($best.Path)"
        $env:INNOPATH = $best.Path
    }
}

Write-Host ""
if ($bad) {
    Write-Host "Thieu $bad muc o tren. Cai xong roi chay lai script nay." -ForegroundColor Red
    exit 1
}
Write-Host "May build du cong cu." -ForegroundColor Green
if ($CheckOnly) { exit 0 }

Write-Host "Bat dau build: steps=$Steps  work=$Work" -ForegroundColor Cyan
Write-Host "(lan dau: tai ~10 GB ma nguon + bien dich, mat vai gio)`n"
& $pyExe "$here\scripts\build.py" --work "$Work" --steps $Steps --qt-dir "$QtDir" --vs-version $VsVersion
if ($LastExitCode -ne 0) { Write-Host "`nBuild loi (ma $LastExitCode). Gui anh/log dong loi cuoi cho Claude." -ForegroundColor Red; exit $LastExitCode }
Write-Host "`nXong. Bo cai nam trong: $here\dist" -ForegroundColor Green
