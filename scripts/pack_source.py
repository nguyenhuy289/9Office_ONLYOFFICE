#!/usr/bin/env python3
"""
Dong goi ma nguon day du (da ap branding) cua mot ban 9Office de luu kem moi lan phat hanh.

AGPLv3 yeu cau: ai nhan ban cai 9Office deu phai lay duoc "ma nguon tuong ung day du".
Repo nay chi chua script + logo, con ma nguon ONLYOFFICE nam o work/. Chay script nay sau
khi build, roi dua file .tar.gz len GitHub Releases (cung ban .exe) hoac may chu cong ty.

    python scripts/pack_source.py                 # dung ./work
    python scripts/pack_source.py --work D:\\9office-work
"""
import argparse
import io
import json
import os
import tarfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CFG = json.load(io.open(os.path.join(ROOT, "branding", "branding.json"), encoding="utf-8"))
SKIP_ANY = {".git", "node_modules", "__pycache__"}
# thu muc sinh ra khi build (tinh tu goc moi repo)
SKIP_PREFIX = ("build_tools/out", "build_tools/tools/linux/qt_build", "build_tools/tools/linux/python3",
               "build_tools/tools/linux/sysroot", "web-apps/deploy", "sdkjs/deploy",
               "9Office/work", "9Office/dist")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default=os.path.join(ROOT, "work"))
    ap.add_argument("--out", default=os.path.join(ROOT, "dist"))
    a = ap.parse_args()
    work = os.path.abspath(a.work)
    os.makedirs(a.out, exist_ok=True)
    name = "9Office-source-%s" % CFG["upstream_tag"].lstrip("v")
    dst = os.path.join(a.out, name + ".tar.gz")

    def filt(ti):
        rel = ti.name.replace("\\", "/").split("/", 1)[-1]  # bo tien to <name>/
        parts = rel.split("/")
        if any(p in SKIP_ANY for p in parts):
            return None
        if any(rel == pre or rel.startswith(pre + "/") for pre in SKIP_PREFIX):
            return None
        return ti

    with tarfile.open(dst, "w:gz") as tar:
        tar.add(ROOT, arcname=name + "/9Office", filter=filt)
        for repo in sorted(os.listdir(work)):
            p = os.path.join(work, repo)
            if os.path.isdir(p) and repo not in SKIP_ANY:
                print("  + " + repo)
                tar.add(p, arcname=name + "/" + repo, filter=filt)
    print("Da tao: %s (%.0f MB)" % (dst, os.path.getsize(dst) / 1e6))


if __name__ == "__main__":
    main()
