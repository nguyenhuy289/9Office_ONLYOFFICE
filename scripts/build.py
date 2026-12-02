#!/usr/bin/env python3
"""
Build 9Office tu ma nguon ONLYOFFICE Desktop Editors (tag trong branding/branding.json).

Cac buoc (mac dinh chay het):
  fetch    clone build_tools + toan bo repo ONLYOFFICE dung tag
  brand    ap logo/ten 9Office (scripts/apply_branding.py)
  make     bien dich (python make.py cua build_tools)
  package  dong goi bo cai .exe bang Inno Setup (chi tren Windows)

Vi du (Windows, PowerShell):
  python scripts\\build.py --qt-dir C:\\Qt\\5.15.2 --vs-version 2019
  python scripts\\build.py --steps brand,make,package      # build lai, khong tai lai

Vi du (Ubuntu 20.04/22.04, can sudo de cai goi):
  python3 scripts/build.py --steps fetch,brand,make
"""
import argparse
import io
import json
import os
import platform
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CFG = json.load(io.open(os.path.join(ROOT, "branding", "branding.json"), encoding="utf-8"))
TAG = CFG["upstream_tag"]                      # vd v9.4.1.22
VER = TAG.lstrip("v")                          # 9.4.1.22
PRODUCT_VERSION, BUILD_NUMBER = VER.rsplit(".", 1)
IS_WIN = platform.system() == "Windows"
PY = sys.executable


def run(cmd, cwd=None, env=None):
    print("\n>>> " + " ".join(cmd) + ("   (trong %s)" % cwd if cwd else ""), flush=True)
    r = subprocess.call(cmd, cwd=cwd, env=env)
    if r != 0:
        sys.exit("Lenh that bai (ma %d): %s" % (r, " ".join(cmd)))


def configure(bt, a, update):
    args = [PY, "configure.py",
            "--module", "desktop",
            "--update", "1" if update else "0",
            "--branch", "tags/" + TAG,
            "--clean", "0",
            "--platform", a.platform]
    if a.qt_dir:
        args += ["--qt-dir", a.qt_dir]
    if a.vs_version:
        args += ["--vs-version", a.vs_version]
    if a.vs_path:
        args += ["--vs-path", a.vs_path]
    if not IS_WIN and a.sysroot:
        args += ["--sysroot", "1"]
    run(args, cwd=bt)


def windows_prechecks(work):
    """Loi da gap khi build tren Windows - kiem tra truoc cho do mat thoi gian."""
    # V8 8.9 (build/vs_toolchain.py) dung module 'pipes'/'distutils' da bi xoa tu Python 3.12/3.13
    if sys.version_info >= (3, 12):
        sys.exit("Python %d.%d qua moi: V8 cua ONLYOFFICE can Python 3.8-3.11.\n"
                 "Cai Python 3.11.9: https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe\n"
                 "roi chay lai build-windows.ps1 (script tu chon Python 3.11 qua lenh 'py -3.11')."
                 % sys.version_info[:2])
    # OpenSSL can Perl (perl Configure VC-WIN64A ...)
    if not shutil.which("perl"):
        sys.exit("Thieu Perl (OpenSSL can 'perl Configure'). Cai Strawberry Perl: https://strawberryperl.com\n"
                 "roi mo PowerShell moi va chay lai.")
    # Lan build truoc that bai o OpenSSL van de lai thu muc build/win_64 rong -> build_tools tuong da xong, bo qua.
    ossl = os.path.join(work, "core", "Common", "3dParty", "openssl", "build", "win_64")
    if os.path.isdir(ossl) and not os.path.isfile(os.path.join(ossl, "lib", "libcrypto.lib")):
        print("Xoa ban OpenSSL build do dang: " + ossl)
        shutil.rmtree(ossl, ignore_errors=True)


def branding_env():
    """Bien moi truong cho web-apps (Gruntfile.js doc cac bien nay khi build JS)."""
    p, co = CFG["product"], CFG["company"]
    env = dict(os.environ)
    # gn/V8 goi "python" theo PATH: dat dung Python dang chay build len dau PATH
    pydir = os.path.dirname(PY)
    env["PATH"] = os.pathsep.join([pydir, os.path.join(pydir, "Scripts"), env.get("PATH", "")])
    site = co["website"].rstrip("/")
    env.update({
        "SYSTEM_ENCODING": "utf8",                     # giu nguyen tieng Viet khi build tren Windows
        "PRODUCT_VERSION": PRODUCT_VERSION,
        "BUILD_NUMBER": BUILD_NUMBER,
        "APP_TITLE_TEXT": p["name"],
        "COMPANY_NAME": p["name"],
        "PUBLISHER_NAME": co["name_vi"],
        "PUBLISHER_ADDRESS": co["address_vi"],
        "PUBLISHER_URL": site,
        "PUBLISHER_PHONE": co.get("phone") or " ",
        "SUPPORT_EMAIL": co.get("email") or " ",
        "SALES_EMAIL": co.get("email") or " ",
        "SUPPORT_URL": site,
        "SUGGEST_URL": CFG["source_url"].rstrip("/") + "/issues",
        "APP_COPYRIGHT": "Copyright (c) Ascensio System SIA 2009-2026 (ONLYOFFICE). "
                         "Modifications (c) %s (%s)" % (co["name_ascii"].rstrip("."), p["name"]),
    })
    return env


def out_dir(bt, a):
    plat = a.platform
    if plat == "native":
        plat = "win_64" if IS_WIN else "linux_64"
    sub = "DesktopEditors" if IS_WIN else "desktopeditors"
    return os.path.join(bt, "out", plat, "onlyoffice", sub)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--work", default=os.path.join(ROOT, "work"), help="thu muc chua ma nguon ONLYOFFICE (mac dinh ./work)")
    ap.add_argument("--steps", default="fetch,brand,make,package")
    ap.add_argument("--platform", default="native", help="native | win_64 | linux_64 ...")
    ap.add_argument("--qt-dir", default=os.environ.get("QT_DIR", ""), help=r"vd C:\Qt\5.15.2 (thu muc chua msvc2019_64)")
    ap.add_argument("--vs-version", default="2019" if IS_WIN else "")
    ap.add_argument("--vs-path", default="", help="duong dan vcvarsall.bat neu khong tu tim duoc")
    ap.add_argument("--sysroot", action="store_true", help="Linux: dung sysroot Ubuntu 16.04 cua build_tools")
    a = ap.parse_args()
    steps = [s.strip() for s in a.steps.split(",") if s.strip()]
    work = os.path.abspath(a.work)
    bt = os.path.join(work, "build_tools")
    os.makedirs(work, exist_ok=True)

    print("9Office build | upstream %s | work=%s | steps=%s" % (TAG, work, ",".join(steps)))

    if "fetch" in steps:
        if not os.path.isdir(os.path.join(bt, ".git")):
            run(["git", "clone", "--branch", TAG, "https://github.com/ONLYOFFICE/build_tools.git", bt])
        else:
            run(["git", "fetch", "--tags", "origin"], cwd=bt)
            run(["git", "checkout", "-f", TAG], cwd=bt)
        configure(bt, a, update=True)
        run([PY, os.path.join(ROOT, "scripts", "fetch_sources.py"), bt])

    if "brand" in steps:
        run([PY, os.path.join(ROOT, "scripts", "apply_branding.py"), "--work", work])

    if "make" in steps:
        if not IS_WIN and not a.qt_dir:
            # Linux: dung automate.py cua ONLYOFFICE (tu cai goi apt, Qt 5.9.9, sysroot) nhung khong tai lai ma nguon
            run([PY, "automate.py", "desktop", "--branch=tags/" + TAG, "--update=0", "--clean=0"],
                cwd=os.path.join(bt, "tools", "linux"), env=branding_env())
        else:
            if IS_WIN:
                windows_prechecks(work)
            configure(bt, a, update=False)
            run([PY, "make.py"], cwd=bt, env=branding_env())
        print("\nBan build: %s" % out_dir(bt, a))

    if "package" in steps:
        if not IS_WIN:
            print("\n[package] Bo qua: bo cai Inno Setup chi dong goi tren Windows.")
        else:
            pkg = os.path.join(work, "desktop-apps", "package")
            ps = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File"]
            common = ["-Version", VER, "-Arch", "x64", "-CompanyName", CFG["product"]["name"], "-ProductName", "DesktopEditors"]
            run(ps + [os.path.join(pkg, "make.ps1")] + common + ["-SourceDir", out_dir(bt, a)], cwd=pkg)
            run(ps + [os.path.join(pkg, "make_inno.ps1")] + common, cwd=pkg)
            dist = os.path.join(ROOT, "dist")
            os.makedirs(dist, exist_ok=True)
            # Inno ghi bo cai vao package/inno voi ten 9Office-DesktopEditors-<phien ban>-x64.exe
            found = []
            for d in (os.path.join(pkg, "inno"), pkg):
                for f in os.listdir(d):
                    if f.lower().endswith(".exe") and f.startswith(CFG["product"]["name"]):
                        found.append(os.path.join(d, f))
            if not found:
                print("Canh bao: khong thay file .exe trong %s" % pkg)
            else:
                newest = max(found, key=os.path.getmtime)
                dst = os.path.join(dist, CFG["product"].get("installer_name", "9Office_Setup.exe"))
                shutil.copy2(newest, dst)
                print("\nBo cai: %s  (phien ban %s)" % (dst, VER))

if __name__ == "__main__":
    main()
