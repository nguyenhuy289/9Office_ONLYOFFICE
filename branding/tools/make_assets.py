#!/usr/bin/env python3
"""
Sinh toan bo logo/icon 9Office tu branding.json.

Ket qua ghi vao branding/overlay/<repo>/<duong-dan-goc>, dung y het vi tri file
trong ma nguon ONLYOFFICE, de scripts/apply_branding.py chi viec chep de len.

Can: python3, fonttools, Pillow, rsvg-convert (goi librsvg2-bin tren Ubuntu).
Chu duoc doi thanh duong path (khong phu thuoc font tren may build).

Chay:  python3 branding/tools/make_assets.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CFG = json.load(open(os.path.join(ROOT, "branding", "branding.json"), encoding="utf-8"))
OVL = os.path.join(ROOT, "branding", "overlay")
SRC = os.path.join(ROOT, "branding", "source")
C = CFG["colors"]
PRODUCT = CFG["product"]["name"]

_fonts = {}


def font(key):
    path = CFG["fonts"][key]
    if path not in _fonts:
        _fonts[path] = TTFont(path)
    return _fonts[path]


# ---------------------------------------------------------------- text -> path
def text_path(text, key, size, x=0.0, y=0.0, anchor="start", letter_spacing=0.0):
    """Tra ve (svg_path_d, width). y la duong baseline."""
    f = font(key)
    gs = f.getGlyphSet()
    cmap = f.getBestCmap()
    upm = f["head"].unitsPerEm
    s = size / upm
    names = []
    for ch in text:
        g = cmap.get(ord(ch))
        if g is None:
            raise SystemExit("Font %s thieu ky tu %r" % (CFG["fonts"][key], ch))
        names.append(g)
    width = sum(gs[n].width for n in names) * s + letter_spacing * max(len(names) - 1, 0)
    if anchor == "middle":
        x -= width / 2
    elif anchor == "end":
        x -= width
    pen = SVGPathPen(gs)
    cx = x
    for n in names:
        tp = TransformPen(pen, (s, 0, 0, -s, cx, y))
        gs[n].draw(tp)
        cx += gs[n].width * s + letter_spacing
    return pen.getCommands(), width


def glyph_bounds(ch, key, size):
    f = font(key)
    gs = f.getGlyphSet()
    n = f.getBestCmap()[ord(ch)]
    bp = BoundsPen(gs)
    gs[n].draw(bp)
    s = size / f["head"].unitsPerEm
    xmin, ymin, xmax, ymax = bp.bounds
    return xmin * s, ymin * s, xmax * s, ymax * s, gs[n].width * s


# ---------------------------------------------------------------- building blocks
_uid = [0]


def mark(x, y, size):
    """O vuong bo goc tim chuyen sac + so 9 trang (logo 9pos)."""
    _uid[0] += 1
    gid = "g9o%d" % _uid[0]
    r = size * 0.23
    # so "9" can giua theo bounding box
    fs = size * 0.86
    xmin, ymin, xmax, ymax, _ = glyph_bounds("9", "mark", fs)
    gw, gh = xmax - xmin, ymax - ymin
    gx = x + (size - gw) / 2 - xmin
    gy = y + (size + gh) / 2 + ymin * 0 - (gh - ymax) * 0  # baseline
    # baseline sao cho tam glyph = tam o vuong
    gy = y + size / 2 + (ymin + ymax) / 2
    d, _ = text_path("9", "mark", fs, gx, gy)
    return (
        '<defs><linearGradient id="%s" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/>'
        "</linearGradient></defs>"
        '<rect x="%.3f" y="%.3f" width="%.3f" height="%.3f" rx="%.3f" fill="url(#%s)"/>'
        '<path d="%s" fill="#FFFFFF"/>'
        % (gid, C["gradient_start"], C["gradient_end"], x, y, size, size, r, gid, d)
    )


def wordmark(x, y_center, height, text_color, word="Office"):
    """[o vuong 9] + chu 'Office'  => doc thanh 9Office. Tra ve (svg, width)."""
    m = mark(x, y_center - height / 2, height)
    fs = height * 0.95
    # can chu theo chieu cao chu hoa
    xmin, ymin, xmax, ymax, _ = glyph_bounds("O", "wordmark", fs)
    baseline = y_center + (ymax - ymin) / 2 - ymin * 0
    baseline = y_center + (ymin + ymax) / 2
    tx = x + height * 1.18
    d, w = text_path(word, "wordmark", fs, tx, baseline)
    return m + '<path d="%s" fill="%s"/>' % (d, text_color), (tx - x) + w


def svg(w, h, body, extra=""):
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="%g" height="%g" viewBox="0 0 %g %g" fill="none"%s>\n%s\n</svg>\n'
        % (w, h, w, h, extra, body)
    )


# ---------------------------------------------------------------- output helpers
def out(rel):
    p = os.path.join(OVL, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p


def write(rel, content):
    with open(out(rel), "w", encoding="utf-8") as fh:
        fh.write(content)
    return out(rel)


def png(svg_text, w, h, rel, bg=None):
    with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False, encoding="utf-8") as t:
        t.write(svg_text)
        tmp = t.name
    args = ["rsvg-convert", "-w", str(w), "-h", str(h), tmp, "-o", out(rel)]
    if bg:
        args[1:1] = ["-b", bg]
    subprocess.check_call(args)
    os.unlink(tmp)
    return out(rel)


def ico(svg_text, sizes, rel):
    tmpdir = tempfile.mkdtemp()
    imgs = []
    for s in sizes:
        p = os.path.join(tmpdir, "%d.png" % s)
        with open(os.path.join(tmpdir, "a.svg"), "w", encoding="utf-8") as fh:
            fh.write(svg_text)
        subprocess.check_call(["rsvg-convert", "-w", str(s), "-h", str(s), os.path.join(tmpdir, "a.svg"), "-o", p])
        imgs.append(Image.open(p).convert("RGBA"))
    big = imgs[-1]
    big.save(out(rel), format="ICO", sizes=[(s, s) for s in sizes], append_images=imgs[:-1])
    shutil.rmtree(tmpdir)
    return out(rel)


# ---------------------------------------------------------------- assets
def build():
    if os.path.isdir(OVL):
        shutil.rmtree(OVL)
    os.makedirs(SRC, exist_ok=True)

    # 1) Icon goc (vuong 256)
    icon = svg(256, 256, mark(8, 8, 240))
    open(os.path.join(SRC, "9office-icon.svg"), "w", encoding="utf-8").write(icon)
    ico_sizes = [16, 20, 24, 28, 30, 32, 36, 40, 48, 56, 60, 64, 72, 80, 96, 256]
    ico(icon, ico_sizes, "desktop-apps/win-linux/res/icons/desktopeditors.ico")
    ico(icon, ico_sizes, "desktop-apps/win-linux/extras/projicons/res/icons/desktopeditors.ico")
    png(icon, 64, 64, "desktop-apps/win-linux/res/icons/app-icon_64.png")
    png(icon, 32, 32, "desktop-apps/win-linux/res/icons/dock.png")
    png(icon, 48, 48, "desktop-apps/win-linux/res/icons/dock@1.5x.png")
    png(icon, 64, 64, "desktop-apps/win-linux/res/icons/dock@2x.png")
    for s in (16, 24, 32, 48, 64, 128, 256):
        png(icon, s, s, "desktop-apps/package/common/linux/icons/%dx%d.png" % (s, s))

    # 2) Wordmark 85x20 (thanh tieu de cua so chinh + header editor)
    def wm85(color):
        body, w = wordmark(1, 10, 17, color)
        return svg(85, 20, body), w

    light, w = wm85(C["text_on_light"])  # chu toi, dung tren nen sang
    dark, _ = wm85(C["text_on_dark"])  # chu trang, dung tren nen toi
    if w > 84:
        raise SystemExit("Wordmark qua rong (%.1f px > 85)" % w)
    write("desktop-apps/win-linux/res/icons/logo.svg", light)
    write("desktop-apps/win-linux/res/icons/logo_light.svg", light)
    write("desktop-apps/win-linux/res/icons/logo_dark.svg", dark)
    for suffix, scale in (("", 1), ("@1.25x", 1.25), ("@1.5x", 1.5), ("@1.75x", 1.75)):
        W, H = int(round(85 * scale)), int(round(20 * scale))
        if suffix == "@1.25x":
            W = 106
        if suffix == "@1.75x":
            W = 149
        png(light, W, H, "desktop-apps/win-linux/res/icons/logo_light%s.png" % suffix)
        png(dark, W, H, "desktop-apps/win-linux/res/icons/logo_dark%s.png" % suffix)
    # header trong editor: header-logo_s = chu trang, dark-logo_s = chu toi
    write("web-apps/apps/common/main/resources/img/header/header-logo_s.svg", dark)
    write("web-apps/apps/common/main/resources/img/header/dark-logo_s.svg", light)

    # 3) Logo trang About cua editor 245x45
    def about(color):
        body, w = wordmark(0, 22.5, 38, color)
        off = (245 - w) / 2
        return svg(245, 45, '<g transform="translate(%.2f 0)">%s</g>' % (off, body))

    write("web-apps/apps/common/main/resources/img/about/logo_s.svg", about(C["text_on_light"]))
    write("web-apps/apps/common/main/resources/img/about/logo-white_s.svg", about(C["text_on_dark"]))

    # 4) Logo trang About cua man hinh bat dau (52x45, chi icon)
    sq = svg(52, 45, mark(3.5, 0, 45))
    write("desktop-apps/common/loginpage/res/img/idx-logo-light.svg", sq)
    write("desktop-apps/common/loginpage/res/img/idx-logo-dark.svg", sq)

    # 5) Splash 500x250 (co ghi cong ONLYOFFICE bang chu, khong dung logo ONLYOFFICE)
    parts = ['<rect width="500" height="250" fill="#FFFFFF"/>',
             '<rect x="0.5" y="0.5" width="499" height="249" stroke="#D9D2EA"/>',
             '<circle cx="40" cy="250" r="150" fill="%s"/>' % C["accent_soft"],
             '<circle cx="470" cy="0" r="90" fill="%s" opacity="0.6"/>' % C["accent_soft"],
             mark(56, 70, 96)]
    d, _ = text_path(PRODUCT, "wordmark", 46, 182, 122)
    parts.append('<path d="%s" fill="%s"/>' % (d, C["text_on_light"]))
    d, _ = text_path(CFG["product"]["tagline_vi"], "text", 12.2, 184, 148)
    parts.append('<path d="%s" fill="%s"/>' % (d, C["muted_on_light"]))
    d, _ = text_path("Dựa trên ONLYOFFICE của Ascensio System SIA", "text_regular", 11.5, 476, 206, "end")
    parts.append('<path d="%s" fill="%s"/>' % (d, C["muted_on_light"]))
    site = CFG["company"]["website"].replace("https://", "").replace("http://", "").rstrip("/")
    d, _ = text_path(site, "text", 11.5, 476, 226, "end")
    parts.append('<path d="%s" fill="%s"/>' % (d, C["muted_on_light"]))
    write("desktop-apps/win-linux/res/icons/splash.svg", svg(500, 250, "\n".join(parts)))

    # 6) Anh trinh cai dat Inno Setup
    wiz_sizes = [(164, 314), (202, 386), (240, 459), (290, 556), (315, 604), (366, 700), (416, 797)]
    small_sizes = [58, 71, 85, 103, 112, 129, 147]

    def wiz(dark_mode):
        W, H = 164, 314
        txt = C["text_on_dark"] if dark_mode else C["text_on_light"]
        sub = "#CFC6E6" if dark_mode else C["muted_on_light"]
        p = []
        if not dark_mode:
            p.append('<rect width="%d" height="%d" fill="#FFFFFF"/>' % (W, H))
        p.append('<circle cx="10" cy="20" r="95" fill="%s" opacity="%s"/>' % (C["gradient_start"], "0.18" if dark_mode else "0.14"))
        p.append('<circle cx="160" cy="305" r="110" fill="%s" opacity="%s"/>' % (C["gradient_end"], "0.18" if dark_mode else "0.10"))
        p.append(mark(W / 2 - 22, 112, 44))
        d, _ = text_path(PRODUCT, "wordmark", 25, W / 2, 190, "middle")
        p.append('<path d="%s" fill="%s"/>' % (d, txt))
        d, _ = text_path("Desktop", "text", 12, W / 2, 210, "middle")
        p.append('<path d="%s" fill="%s"/>' % (d, sub))
        return svg(W, H, "\n".join(p))

    for mode, dm in (("Light", False), ("Dark", True)):
        s = wiz(dm)
        for (w, h) in wiz_sizes:
            png(s, w, h, "desktop-apps/package/inno/res/WizImage-%s-%dx%d.png" % (mode, w, h))
        small = svg(58, 58, ('' if dm else '<rect width="58" height="58" fill="#FFFFFF"/>') + mark(9, 9, 40))
        for n in small_sizes:
            png(small, n, n, "desktop-apps/package/inno/res/WizSmallImage-%s-%dx%d.png" % (mode, n, n))

    # 7) Anh xem truoc cho README
    prev = os.path.join(ROOT, "docs", "img")
    os.makedirs(prev, exist_ok=True)
    for name, rel, w, h, bg in (
        ("splash.png", "desktop-apps/win-linux/res/icons/splash.svg", 1000, 500, None),
        ("about-light.png", "web-apps/apps/common/main/resources/img/about/logo_s.svg", 490, 90, "#FFFFFF"),
        ("about-dark.png", "web-apps/apps/common/main/resources/img/about/logo-white_s.svg", 490, 90, "#2A2A2A"),
        ("titlebar-light.png", "desktop-apps/win-linux/res/icons/logo_light.svg", 340, 80, "#F7F7F7"),
        ("titlebar-dark.png", "desktop-apps/win-linux/res/icons/logo_dark.svg", 340, 80, "#333333"),
    ):
        args = ["rsvg-convert", "-w", str(w), "-h", str(h), os.path.join(OVL, rel), "-o", os.path.join(prev, name)]
        if bg:
            args[1:1] = ["-b", bg]
        subprocess.check_call(args)
    subprocess.check_call(["rsvg-convert", "-w", "256", "-h", "256", os.path.join(SRC, "9office-icon.svg"),
                           "-o", os.path.join(prev, "icon.png")])
    for mode in ("Light", "Dark"):
        shutil.copy(os.path.join(OVL, "desktop-apps/package/inno/res/WizImage-%s-416x797.png" % mode),
                    os.path.join(prev, "installer-%s.png" % mode.lower()))

    n = sum(len(f) for _, _, f in os.walk(OVL))
    print("Da sinh %d file vao %s" % (n, os.path.relpath(OVL, ROOT)))


if __name__ == "__main__":
    build()
