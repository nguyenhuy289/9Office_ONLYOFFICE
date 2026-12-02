#!/usr/bin/env python3
"""
Chia file lon thanh nhieu phan < 2 GB de tai len GitHub Releases (GitHub gioi han 2 GB moi file).

    python scripts\\split_file.py dist\\9Office-source-9.4.1.22.tar.gz
    -> dist\\9Office-source-9.4.1.22.tar.gz.001, .002, .003 ...

Ghep lai:
    Windows:  copy /b 9Office-source-9.4.1.22.tar.gz.001+9Office-source-9.4.1.22.tar.gz.002+9Office-source-9.4.1.22.tar.gz.003 9Office-source-9.4.1.22.tar.gz
    Linux:    cat 9Office-source-9.4.1.22.tar.gz.* > 9Office-source-9.4.1.22.tar.gz
"""
import argparse
import os

ap = argparse.ArgumentParser()
ap.add_argument("file")
ap.add_argument("--size-mb", type=int, default=1900, help="kich thuoc moi phan (mac dinh 1900 MB)")
a = ap.parse_args()

chunk = a.size_mb * 1024 * 1024
buf = 16 * 1024 * 1024
n = 0
with open(a.file, "rb") as src:
    while True:
        n += 1
        part = "%s.%03d" % (a.file, n)
        written = 0
        with open(part, "wb") as dst:
            while written < chunk:
                data = src.read(min(buf, chunk - written))
                if not data:
                    break
                dst.write(data)
                written += len(data)
        if written == 0:
            os.remove(part)
            n -= 1
            break
        print("  %s  (%.0f MB)" % (part, written / 1048576.0))
print("Da chia thanh %d phan. Tai cac file .001, .002 ... len GitHub Releases." % n)
