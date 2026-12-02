#!/usr/bin/env python3
"""
Tai (clone) toan bo repo ONLYOFFICE can cho module da cau hinh, dung dung tag
trong file config cua build_tools (configure.py --branch tags/vX.Y.Z.N).

Dung chinh logic cua build_tools (base.get_repositories / update_repositories)
nhung KHONG build, de co buoc chen branding 9Office vao giua.

    python fetch_sources.py <duong-dan-build_tools> [--list]
"""
import os
import sys


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    bt = os.path.abspath(sys.argv[1])
    only_list = "--list" in sys.argv
    if not os.path.isfile(os.path.join(bt, "config")):
        sys.exit("Chua co %s/config - hay chay configure.py truoc." % bt)
    os.chdir(bt)
    for sub in ("scripts", "scripts/develop", "scripts/develop/vendor",
                "scripts/core_common", "scripts/core_common/modules"):
        sys.path.insert(0, os.path.join(bt, sub))
    import config  # noqa: E402  (module cua build_tools)
    import base    # noqa: E402

    config.parse()
    config.parse_defaults()
    repos = base.get_repositories()
    print("Repo can tai (%d): %s" % (len(repos), ", ".join(sorted(repos))))
    print("Nhanh/tag: %s" % config.option("branch"))
    if only_list:
        return
    base.update_repositories(repos)
    print("Da tai xong ma nguon.")


if __name__ == "__main__":
    main()
