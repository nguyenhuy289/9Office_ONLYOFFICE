#!/usr/bin/env python3
"""
Ap thuong hieu 9Office len ma nguon ONLYOFFICE (ban v9.4.x tro len).

Thu muc --work phai chua cac repo ONLYOFFICE nam canh nhau:
    <work>/build_tools  <work>/desktop-apps  <work>/web-apps  ...

Script lam 3 viec:
  1. Chep de cac file logo/icon trong branding/overlay/ len dung vi tri goc.
  2. Sua ten san pham, khoa registry, duong dan du lieu, URL... trong ma nguon
     (moi chuoi phai khop dung 1 lan, neu upstream doi thi bao loi ro rang).
  3. Them thong bao ghi cong ONLYOFFICE / ban da sua doi theo dieu khoan bo sung
     cua giay phep (AGPLv3 + Additional Terms cua Ascensio System SIA).

Chay lai nhieu lan van an toan (idempotent).

    python scripts/apply_branding.py --work ../work            # ap branding
    python scripts/apply_branding.py --work ../work --check    # chi kiem tra, khong ghi
"""
import argparse
import hashlib
import io
import json
import os
import re
import shutil
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CFG = json.load(io.open(os.path.join(ROOT, "branding", "branding.json"), encoding="utf-8"))
OVERLAY = os.path.join(ROOT, "branding", "overlay")
MARK = "9OFFICE-BRANDING"

P = CFG["product"]
CO = CFG["company"]
IDS = CFG["app_ids"]
MOD = CFG["modification"]
SRC_URL = CFG["source_url"].rstrip("/")


def c_str(s):
    """Chuoi an toan cho C/C++ (chi ASCII)."""
    s.encode("ascii")  # bao loi neu co dau tieng Viet
    return s.replace("\\", "\\\\").replace('"', '\\"')


# ----------------------------------------------------------------------------- patches
# Moi patch: (file, old, new)  -- old phai xuat hien dung 1 lan (hoac new da co san).
def cpp_patches():
    name = c_str(P["name"])
    co = c_str(CO["name_ascii"])
    site = c_str(CO["website"])
    first = c_str(MOD["first_modified"])
    src = c_str(SRC_URL)
    about = (
        "\\u00a9 Ascensio System SIA 2009-\" TO_STR(COPYRIGHT_YEAR) \" (ONLYOFFICE Desktop Editors). "
        "&lt;br&gt;" + name + " is a modified version (since " + first + ") by " + co.rstrip(".") + ". "
        "ONLYOFFICE is a trademark of Ascensio System SIA."
        "&lt;br&gt;Source code: &lt;a class=\\\"link\\\" onclick=\\\"window.open('" + src + "')\\\" "
        "draggable=\\\"false\\\" href=\\\"#\\\"&gt;" + src.replace("https://", "") + "&lt;/a&gt;"
    )
    d = "desktop-apps/win-linux/src/defines.h"
    v = "desktop-apps/win-linux/src/version.h"
    pv = "desktop-apps/win-linux/extras/projicons/src/version.h"
    return [
        (d, '#define APP_TITLE "ONLYOFFICE"',
            '#define APP_TITLE "%s"\n#define ABOUT_PAGE_APP_NAME "%s" /* %s */' % (name, name, MARK)),
        (d, '# define APP_DATA_PATH "/onlyoffice/desktopeditors"',
            '# define APP_DATA_PATH "/%s"' % c_str(IDS["data_dir_linux"])),
        (d, '# define REG_GROUP_KEY "onlyoffice"', '# define REG_GROUP_KEY "%s"' % c_str(IDS["registry_group"].lower())),
        (d, '# define APP_MUTEX_NAME "asc:editors"', '# define APP_MUTEX_NAME "nmk:%s"' % c_str(IDS["mutex"].lower())),
        (d, '# define APP_DATA_PATH "/ONLYOFFICE/DesktopEditors"',
            '# define APP_DATA_PATH "/%s"' % c_str(IDS["data_dir_windows"])),
        (d, '# define APP_REG_NAME  "ONLYOFFICE"', '# define APP_REG_NAME  "%s"' % name),
        (d, '# define REG_GROUP_KEY "ONLYOFFICE"', '# define REG_GROUP_KEY "%s"' % c_str(IDS["registry_group"])),
        (d, '# define REG_UNINST_KEY "ONLYOFFICE Desktop Editors"',
            '# define REG_UNINST_KEY "%s"' % c_str(IDS["uninstall_key"])),
        (d, '# define APP_MUTEX_NAME "TEAMLAB"', '# define APP_MUTEX_NAME "%s"' % c_str(IDS["mutex"])),
        (d, '#define WINDOW_NAME "ONLYOFFICE"', '#define WINDOW_NAME "%s"' % name),
        (d, '#define APP_USER_MODEL_ID "ASC.Documents.5"', '#define APP_USER_MODEL_ID "%s"' % c_str(IDS["app_user_model_id"])),
        (d, '#define APP_SIMPLE_WINDOW_TITLE "ONLYOFFICE Editor"', '#define APP_SIMPLE_WINDOW_TITLE "%s Editor"' % name),
        (d, '#define URL_SITE                "http://www.onlyoffice.com"', '#define URL_SITE                "%s"' % site),
        (d, '#define DOWNLOAD_PAGE "https://www.onlyoffice.com/en/download-desktop.aspx"',
            '#define DOWNLOAD_PAGE "%s/releases"' % src),
        (d, '#define RELEASE_NOTES "https://github.com/ONLYOFFICE/DesktopEditors/blob/master/CHANGELOG.md"',
            '#define RELEASE_NOTES "%s/blob/main/CHANGELOG.md"' % src),

        (v, '#define VER_COMPANYNAME_STR         "Ascensio System SIA\\0"',
            '#define VER_COMPANYNAME_STR         "%s\\0"' % co),
        (v, '#define VER_LEGALCOPYRIGHT_STR      "© Ascensio System SIA " TO_STR(COPYRIGHT_YEAR) ". All rights reserved.\\0"',
            '#define VER_LEGALCOPYRIGHT_STR      "© Ascensio System SIA 2009-" TO_STR(COPYRIGHT_YEAR) ". Modifications © %s\\0"' % co),
        (v, '#define VER_COMPANYDOMAIN_STR       "www.onlyoffice.com\\0"',
            '#define VER_COMPANYDOMAIN_STR       "%s\\0"' % site.replace("https://", "").replace("http://", "")),
        (v, '#define ABOUT_COPYRIGHT_STR         VER_LEGALCOPYRIGHT_STR',
            '#define ABOUT_COPYRIGHT_STR         "%s" /* %s */' % (about.replace("\\u00a9", "©"), MARK)),
        (v, '#define VER_FILEDESCRIPTION_STR     "ONLYOFFICE Desktop Editors\\0"',
            '#define VER_FILEDESCRIPTION_STR     "%s\\0"' % c_str(P["name_long"])),
        (v, '#define VER_LEGALTRADEMARKS1_STR    "All Rights Reserved\\0"',
            '#define VER_LEGALTRADEMARKS1_STR    "ONLYOFFICE is a trademark of Ascensio System SIA\\0"'),
        (v, '#define VER_PRODUCTNAME_STR         "ONLYOFFICE\\0"', '#define VER_PRODUCTNAME_STR         "%s\\0"' % name),

        (pv, '#define VER_FILEDESCRIPTION_STR     "ONLYOFFICE Editors\\0"', '#define VER_FILEDESCRIPTION_STR     "%s Editors\\0"' % name),
        (pv, '#define VER_PRODUCTNAME_STR         "ONLYOFFICE Editors\\0"', '#define VER_PRODUCTNAME_STR         "%s Editors\\0"' % name),
        (pv, '#define VER_COMPANYNAME_STR         "Ascensio System SIA\\0"', '#define VER_COMPANYNAME_STR         "%s\\0"' % co),
        (pv, '#define VER_LEGALCOPYRIGHT_STR      "© Ascensio System SIA " TO_STR(COPYRIGHT_YEAR) ". All rights reserved.\\0"',
             '#define VER_LEGALCOPYRIGHT_STR      "© Ascensio System SIA 2009-" TO_STR(COPYRIGHT_YEAR) ". Modifications © %s\\0"' % co),
        (pv, '#define VER_COMPANYDOMAIN_STR       "www.onlyoffice.com\\0"',
             '#define VER_COMPANYDOMAIN_STR       "%s\\0"' % site.replace("https://", "").replace("http://", "")),
        ("desktop-apps/win-linux/extras/projicons/ProjIcons.pro",
         'DEFINES += APP_USER_MODEL_ID=\\\\\\"ASC.Documents.5\\\\\\"',
         'DEFINES += APP_USER_MODEL_ID=\\\\\\"%s\\\\\\"' % c_str(IDS["app_user_model_id"])),

        ("desktop-apps/win-linux/src/prop/cmainwindowimpl.cpp",
         '    _json_obj["appname"]    = "ONLYOFFICE Desktop Editors";',
         '    _json_obj["appname"]    = "%s";' % name),
        ("desktop-apps/win-linux/src/prop/cmainpanelimpl.cpp",
         '    _json_obj["rights"]     = "© " ABOUT_COPYRIGHT_STR;',
         '    _json_obj["rights"]     = ABOUT_COPYRIGHT_STR;'),
        ("desktop-apps/win-linux/src/prop/cmainpanelimpl.cpp",
         '    _json_obj["changelog"]  = "https://github.com/ONLYOFFICE/DesktopEditors/blob/master/CHANGELOG.md";',
         '    _json_obj["changelog"]  = "%s/blob/main/CHANGELOG.md";' % src),
    ]


V8_DLL_FIX = (
    '    # 9OFFICE-BRANDING: cho phep thieu api-ms-win-*.dll trong Debuggers (SDK moi khong con)\n'
    '    base.replaceInFileRE("v8/build/vs_toolchain.py", r"(api-ms-win-[\\w.-]+\\.dll[\'\\"]\\s*,\\s*)False", r"\\1True")\n'
)


def build_tools_patches():
    # Tat module tu cap nhat: neu khong, ban 9Office se tu tai ban ONLYOFFICE chinh hang de len.
    return [
        ("build_tools/make.py",
         '    config.extend_option("config", "updmodule")\n',
         '    pass  # %s: tat updmodule, khong tu cap nhat tu may chu ONLYOFFICE\n' % MARK),
        # V8 8.9 (build/vs_toolchain.py copy_dlls) doi api-ms-win-*.dll trong Windows Kits\10\Debuggers.
        # Debugging Tools ban moi (SDK 22621/26100, di kem VS 2022) khong con 2 file nay -> gn bao loi
        # "You must install Windows 10 SDK version 10.0.19041.0 including Debugging Tools".
        # 2 dll chi dung de chay test cua V8, nen cho phep thieu.
        ("build_tools/scripts/core_common/modules/v8_89.py",
         '    base.replaceInFile("v8/build/vs_toolchain.py", replace_src, replace_dst)\n',
         '    base.replaceInFile("v8/build/vs_toolchain.py", replace_src, replace_dst)\n'
         + V8_DLL_FIX),
        # Chi build thu vien v8_monolith (ONLYOFFICE chi can file nay + v8_wrappers).
        # Build ca cay V8 thi keo theo d8, test va buoc chep cdb.exe tu Debugging Tools -> loi tren may
        # khong cai Debugging Tools, va ton them thoi gian.
        # build_tools goi thang "./make.py" -> Windows mo file theo lien ket .py (VS Code, Notepad...)
        # thay vi chay Python, tra ve 0 nen bo qua im lang: brotli/harfbuzz khong duoc tai ve,
        # den luc build freetype moi loi "Cannot open include file: 'brotli/decode.h'".
        ("build_tools/scripts/core_common/modules/oo_brotli.py",
         '  base.cmd_in_dir(base.get_script_dir() + "/../../core/Common/3dParty/brotli", "./make.py")\n',
         '  base.cmd_in_dir(base.get_script_dir() + "/../../core/Common/3dParty/brotli", sys.executable, ["./make.py"])  # 9OFFICE-BRANDING\n'),
        ("build_tools/scripts/core_common/modules/harfbuzz.py",
         '  base.cmd_in_dir(base.get_script_dir() + "/../../core/Common/3dParty/harfbuzz", "./make.py")\n',
         '  base.cmd_in_dir(base.get_script_dir() + "/../../core/Common/3dParty/harfbuzz", sys.executable, ["./make.py"])  # 9OFFICE-BRANDING\n'),
        ("build_tools/scripts/core_common/modules/v8_89.py",
         '  base.cmd("ninja", ["-C", directory_out])\n',
         '  base.cmd("ninja", ["-C", directory_out, "v8_monolith"])  # 9OFFICE-BRANDING: chi build lib can dung\n'),
    ]


def inno_patches():
    f = "desktop-apps/package/inno/defines.iss"
    pub = CO["name_vi"].replace('"', "'")
    return [
        (f, '#define sCompanyName                    "ONLYOFFICE"', '#define sCompanyName                    "%s"' % P["name"]),
        (f, '#define sProductName                    "Desktop Editors"', '#define sProductName                    "Desktop"'),
        (f, '#define sAppPublisher                   "Ascensio System SIA"', '#define sAppPublisher                   "%s"' % pub),
        (f, '#define sAppPublisherURL                "https://www.onlyoffice.com/"', '#define sAppPublisherURL                "%s/"' % CO["website"].rstrip("/")),
        (f, '#define sAppSupportURL                  "https://www.onlyoffice.com/support.aspx"', '#define sAppSupportURL                  "%s"' % SRC_URL),
        (f, '#define sAppCopyright                   str("© " + sAppPublisher + " " + GetDateTimeString("yyyy",,) + ". All rights reserved.")',
            '#define sAppCopyright                   str("© Ascensio System SIA (ONLYOFFICE); © " + sAppPublisher + " " + GetDateTimeString("yyyy",,) + " (9Office)")'),
        (f, '#define sAppIconName                    "ONLYOFFICE"', '#define sAppIconName                    "%s"' % P["name"]),
        (f, '#define sOldAppIconName                 "ONLYOFFICE Editors"', '#define sOldAppIconName                 "%s Editors"' % P["name"]),
        (f, '#define APP_USER_MODEL_ID               "ASC.Documents.5"', '#define APP_USER_MODEL_ID               "%s"' % IDS["app_user_model_id"]),
        (f, '#define APP_MUTEX_NAME                  "TEAMLAB"', '#define APP_MUTEX_NAME                  "%s"' % IDS["mutex"]),
        (f, '#define ASSC_APP_NAME                   "ONLYOFFICE"', '#define ASSC_APP_NAME                   "%s"' % P["name"]),
        (f, '#define ASCC_REG_PREFIX                 "ASC"', '#define ASCC_REG_PREFIX                 "%s"' % IDS["assoc_prefix"]),
        (f, '#define ASCC_REG_REGISTERED_APP_NAME    "ONLYOFFICE Editors"', '#define ASCC_REG_REGISTERED_APP_NAME    "%s Editors"' % P["name"]),
        (f, '#define ASSOC_PROG_ID                   "ASC.Editors"', '#define ASSOC_PROG_ID                   "%s"' % IDS["assoc_prog_id"]),
        (f, '#define ASSOC_APP_FRIENDLY_NAME         "ONLYOFFICE Editors"', '#define ASSOC_APP_FRIENDLY_NAME         "%s Editors"' % P["name"]),
        # "x64compatible" chi co tu Inno Setup 6.3; upstream lai kiem tra >= 6.0 -> Inno 6.0-6.2 bao loi
        # "Value of [Setup] section directive ArchitecturesAllowed is invalid".
        ("desktop-apps/package/inno/common.iss",
         '#if Ver < EncodeVer(6,0,0) & ARCH == "x64"', '#if Ver < EncodeVer(6,3,0) & ARCH == "x64"'),
        ("desktop-apps/package/inno/common.iss",
         '#elif Ver >= EncodeVer(6,0,0) & ARCH == "x64"', '#elif Ver >= EncodeVer(6,3,0) & ARCH == "x64"'),
        # Inno Setup 7 da co san kieu WPARAM/LPARAM/LRESULT -> "Duplicate identifier 'WPARAM'".
        # Chi khai bao khi build bang Inno 6.x.
        ("desktop-apps/package/inno/_code.iss",
         "type\n  WPARAM = UINT_PTR;\n  LPARAM = INT_PTR;\n  LRESULT = INT_PTR;\n",
         "#if Ver < EncodeVer(7,0,0)\ntype\n  WPARAM = UINT_PTR;\n  LPARAM = INT_PTR;\n  LRESULT = INT_PTR;\n#endif\n"),
        # Ham dung cho {code:...} phai co dang function X(Param: string): string. Inno 6 bo qua, Inno 7 bao
        # "Invalid prototype for 'getPosixTime'".
        ("desktop-apps/package/inno/_code.iss",
         "function getPosixTime: string;\n", "function getPosixTime(Param: string): string;\n"),
        # Bat day du tinh nang nhu ban ONLYOFFICE (tieng Anh mac dinh, lien ket DOCXF, giao thuc oo-office)
        ("desktop-apps/package/make_inno.ps1",
         'if ($CompanyName -eq "onlyoffice") {',
         'if ($CompanyName -eq "onlyoffice" -or $CompanyName -eq "%s") { # %s' % (P["name"], MARK)),
        # Cai them file ghi cong / thong bao sua doi vao thu muc ung dung
        ("desktop-apps/package/inno/common.iss",
         'Source: "{#BRANDING_DIR}\\..\\common\\license\\3dparty\\3DPARTYLICENSE"; DestDir: {app}; DestName: "3DPARTYLICENSE.txt";',
         'Source: "{#BRANDING_DIR}\\..\\common\\license\\3dparty\\3DPARTYLICENSE"; DestDir: {app}; DestName: "3DPARTYLICENSE.txt";\n'
         '; %s: thong bao ghi cong ONLYOFFICE va ban sua doi\n'
         'Source: "{#BRANDING_DIR}\\..\\common\\license\\opensource\\9OFFICE-NOTICE.txt"; DestDir: {app};' % MARK),
    ]


def web_patches():
    about = "web-apps/apps/common/main/lib/view/About.js"
    notice = (P["name"] + " dựa trên ONLYOFFICE của Ascensio System SIA (đã sửa đổi). "
              "ONLYOFFICE là nhãn hiệu của Ascensio System SIA.")
    row = (
        "                    '<tr>',\n"
        "                        '<td colspan=\"3\" align=\"center\" class=\"padding-small\">',\n"
        "                        '<label class=\"asc-about-desc\">%s</label><br>',\n"
        "                        '<a href=\"%s\" target=\"_blank\">%s</a>',\n"
        "                        '</td>',\n"
        "                    '</tr>', // %s\n"
    ) % (notice.replace("'", "\\'"), SRC_URL, SRC_URL.replace("https://", ""), MARK)
    out = [
        (about,
         "                '</table>',\n                '<table id=\"id-about-licensee-info\"",
         row + "                '</table>',\n                '<table id=\"id-about-licensee-info\""),
    ]
    mail_row = (
        "                    '<tr>',\n"
        "                        '<td colspan=\"3\" align=\"center\" class=\"padding-small\">',\n"
        "                        '<label class=\"asc-about-desc-name\">' + this.txtMail + '</label>',\n"
        "                        '<a href=\"mailto:<%= supportemail %>\"><%= supportemail %></a>',\n"
        "                        '</td>',\n"
        "                    '</tr>',\n"
    )
    tel_row = (
        "                    '<tr>',\n"
        "                        '<td colspan=\"3\" align=\"center\" class=\"padding-small\">',\n"
        "                        '<label class=\"asc-about-desc-name\">' + this.txtTel + '</label>',\n"
        "                        '<label class=\"asc-about-desc\" dir=\"ltr\"><%= phonenum %></label>',\n"
        "                        '</td>',\n"
        "                    '</tr>',\n"
    )
    if not CO.get("email"):
        out.append((about, mail_row, "                    // %s: an dong email (chua khai bao)\n" % MARK))
    if not CO.get("phone"):
        out.append((about, tel_row, "                    // %s: an dong dien thoai (chua khai bao)\n" % MARK))
    return out


# ----------------------------------------------------------------------------- regex patches
def regex_patches(work, check, report):
    """Cac thay the theo mau tren nhieu file ngon ngu."""
    # Loi chao man hinh bat dau: 'Welcome to ONLYOFFICE Desktop Editors!' -> 'Welcome to 9Office!'
    loc_dir = os.path.join(work, "desktop-apps/common/loginpage/locale")
    pat = re.compile(r"^(\s*welWelcome:\s*['\"].*?)ONLYOFFICE(?:\s+Desktop)?(?:\s+Editors)?(.*)$", re.M)
    changed = 0
    for fn in sorted(os.listdir(loc_dir)):
        if not fn.endswith(".js"):
            continue
        p = os.path.join(loc_dir, fn)
        txt = io.open(p, encoding="utf-8").read()
        new = pat.sub(lambda m: m.group(1) + P["name"] + m.group(2), txt)
        if new != txt:
            changed += 1
            if not check:
                io.open(p, "w", encoding="utf-8", newline="").write(new)
    src_en = io.open(os.path.join(work, "desktop-apps/common/loginpage/src/locale.js"), encoding="utf-8").read()
    new_en = pat.sub(lambda m: m.group(1) + P["name"] + m.group(2), src_en)
    if new_en != src_en:
        changed += 1
        if not check:
            io.open(os.path.join(work, "desktop-apps/common/loginpage/src/locale.js"), "w", encoding="utf-8", newline="").write(new_en)
    report.append(("loginpage welWelcome (%d file)" % changed, True))

    # Tieu de "phien ban ma nguon mo ONLYOFFICE" trong editor -> dung %1 (= COMPANY_NAME luc build)
    n = 0
    for app in ("documenteditor", "spreadsheeteditor", "presentationeditor", "pdfeditor", "visioeditor"):
        d = os.path.join(work, "web-apps/apps", app, "main/locale")
        if not os.path.isdir(d):
            continue
        for fn in os.listdir(d):
            p = os.path.join(d, fn)
            txt = io.open(p, encoding="utf-8").read()
            new = re.sub(r'("[A-Z]+\.Controllers\.Main\.textNoLicenseTitle":\s*"[^"]*?)ONLYOFFICE', r"\1%1", txt)
            if new != txt:
                n += 1
                if not check:
                    io.open(p, "w", encoding="utf-8", newline="").write(new)
    report.append(("web-apps textNoLicenseTitle (%d file)" % n, True))


# ----------------------------------------------------------------------------- engine
def apply_patch(work, rel, old, new, check):
    p = os.path.join(work, rel)
    if not os.path.isfile(p):
        return "THIEU FILE"
    raw = io.open(p, "rb").read()
    bom = raw.startswith(b"\xef\xbb\xbf")
    txt = raw.decode("utf-8-sig")
    crlf = "\r\n" in txt
    t = txt.replace("\r\n", "\n")
    if new in t:
        return "DA CO"
    cnt = t.count(old)
    if cnt != 1:
        return "KHONG KHOP (%d)" % cnt
    if not check:
        t = t.replace(old, new)
        if crlf:
            t = t.replace("\n", "\r\n")
        io.open(p, "wb").write((b"\xef\xbb\xbf" if bom else b"") + t.encode("utf-8"))
    return "OK"


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def copy_overlay(work, check, report):
    bad = 0
    total = 0
    for base, _, files in os.walk(OVERLAY):
        for fn in files:
            src = os.path.join(base, fn)
            rel = os.path.relpath(src, OVERLAY)
            dst = os.path.join(work, rel)
            total += 1
            if not os.path.exists(dst):
                report.append(("overlay " + rel.replace("\\", "/"), "KHONG CO FILE GOC"))
                bad += 1
                continue
            if sha(src) == sha(dst):
                continue
            if not check:
                shutil.copyfile(src, dst)
    report.append(("overlay: %d file logo/icon" % total, True))
    return bad


def inno_languages(work, check, report):
    """Ngon ngu Inno Setup khong chinh thuc: chep vao package/inno/languages va tro MessagesFile toi do."""
    src_dir = os.path.join(ROOT, "branding", "inno-languages")
    names = sorted(f for f in os.listdir(src_dir) if f.endswith((".isl", ".islu")))
    inno = os.path.join(work, "desktop-apps", "package", "inno")
    dst_dir = os.path.join(inno, "languages")
    if not check:
        os.makedirs(dst_dir, exist_ok=True)
        for n in names:
            shutil.copyfile(os.path.join(src_dir, n), os.path.join(dst_dir, n))
    changed = 0
    for fn in os.listdir(inno):
        if not fn.endswith(".iss"):
            continue
        p = os.path.join(inno, fn)
        raw = io.open(p, "rb").read()
        bom = raw.startswith(b"\xef\xbb\xbf")
        txt = raw.decode("utf-8-sig")
        new = txt
        for n in names:
            new = new.replace("compiler:Languages\\" + n + ";", "languages\\" + n + ";")
        if new != txt:
            changed += 1
            if not check:
                io.open(p, "wb").write((b"\xef\xbb\xbf" if bom else b"") + new.encode("utf-8"))
    report.append(("inno: %d file ngon ngu khong chinh thuc (%d file .iss sua)" % (len(names), changed), True))


def write_notice(work, check):
    p = os.path.join(work, "desktop-apps/package/common/license/opensource/9OFFICE-NOTICE.txt")
    txt = (
        "{name}\r\n"
        "==========\r\n\r\n"
        "{en}\r\n\r\n"
        "{vi}\r\n\r\n"
        "Upstream: ONLYOFFICE Desktop Editors {tag} - https://github.com/ONLYOFFICE/DesktopEditors\r\n"
        "Copyright (C) Ascensio System SIA 2009-2026. Licensed under GNU AGPL v3 with the additional\r\n"
        "terms in LICENSE.txt. Non-code elements of ONLYOFFICE are licensed under CC BY-SA 4.0.\r\n\r\n"
        "Modifications: product name, logos, icons, installer branding, application identifiers,\r\n"
        "disabled auto-update from ONLYOFFICE servers, attribution notices.\r\n"
        "Modified by: {co} ({co_vi}), {site}\r\n"
        "First modified: {first}. Change history: {src}/blob/main/CHANGELOG.md\r\n\r\n"
        "Complete corresponding source code: {src}\r\n"
        "ONLYOFFICE is a trademark of Ascensio System SIA. No trademark rights are granted.\r\n"
    ).format(name=P["name"], en=MOD["notice_en"], vi=MOD["notice_vi"], tag=CFG["upstream_tag"],
             co=CO["name_ascii"], co_vi=CO["name_vi"], site=CO["website"], first=MOD["first_modified"], src=SRC_URL)
    if not check:
        io.open(p, "w", encoding="utf-8-sig", newline="").write(txt)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--work", required=True, help="thu muc chua build_tools, desktop-apps, web-apps...")
    ap.add_argument("--check", action="store_true", help="chi kiem tra, khong sua file")
    a = ap.parse_args()
    work = os.path.abspath(a.work)
    for r in ("build_tools", "desktop-apps", "web-apps"):
        if not os.path.isdir(os.path.join(work, r)):
            sys.exit("Khong thay %s trong %s" % (r, work))

    report = []
    errors = copy_overlay(work, a.check, report)
    for rel, old, new in cpp_patches() + build_tools_patches() + inno_patches() + web_patches():
        st = apply_patch(work, rel, old, new, a.check)
        report.append(("%s :: %s" % (rel, old.strip().splitlines()[0][:70]), st))
        if st not in ("OK", "DA CO"):
            errors += 1
    regex_patches(work, a.check, report)
    inno_languages(work, a.check, report)
    write_notice(work, a.check)

    for name, st in report:
        flag = "OK" if st is True else st
        if flag not in ("OK", "DA CO"):
            print("  [LOI] %-12s %s" % (flag, name))
        else:
            print("  [%s] %s" % (flag, name))
    mode = "KIEM TRA" if a.check else "AP DUNG"
    if errors:
        print("\n%s: %d loi. Upstream co the da doi - xem lai scripts/apply_branding.py." % (mode, errors))
        sys.exit(1)
    print("\n%s xong: %d muc, khong loi." % (mode, len(report)))


if __name__ == "__main__":
    main()
