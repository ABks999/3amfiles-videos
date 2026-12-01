"""Render BIGZIP TikTok videos (1080x1920, 30fps) from product photos."""
import subprocess, sys, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = sys.argv[1]  # repo root
OUT = f"{ROOT}/docs/tiktok"
W, H, FPS = 1080, 1920, 30
F_BLACK = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
F_BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
PINK = (255, 61, 139)
IMG = {c: Image.open(f"{ROOT}/docs/img/hoodie-{c}.jpg").convert("RGB") for c in ("gray", "black")}

def font(p, s): return ImageFont.truetype(p, s)

def ease(t): return 0.5 - 0.5 * math.cos(math.pi * max(0, min(1, t)))

def bg(color=(244, 242, 239)):
    return Image.new("RGB", (W, H), color)

def place(canvas, img, cx, cy, width, zoom=1.0, focus=(0.5, 0.5)):
    """Paste img scaled to `width`*zoom, cropped to width box, centred at cx,cy."""
    w = int(width * zoom); h = int(img.height * w / img.width)
    im = img.resize((w, h), Image.LANCZOS)
    bw, bh = int(width), int(img.height * width / img.width)
    x0 = int((w - bw) * focus[0]); y0 = int((h - bh) * focus[1])
    im = im.crop((x0, y0, x0 + bw, y0 + bh))
    canvas.paste(im, (int(cx - bw / 2), int(cy - bh / 2)))

def text(d, s, y, size, fill=(17, 17, 17), f=F_BLACK, box=None, pad=24, maxw=960):
    fn = font(f, size)
    lines, cur = [], ""
    for w in s.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=fn) > maxw and cur: lines.append(cur); cur = w
        else: cur = t
    lines.append(cur)
    lh = int(size * 1.12)
    for i, ln in enumerate(lines):
        tw = d.textlength(ln, font=fn); x = (W - tw) / 2; yy = y + i * lh
        if box:
            d.rounded_rectangle((x - pad, yy - pad * 0.5, x + tw + pad, yy + lh + pad * 0.3), 18, fill=box)
        d.text((x, yy), ln, font=fn, fill=fill)
    return y + len(lines) * lh

def render(name, dur, frame_fn):
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-shortest",
                          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "medium",
                          "-c:a", "aac", "-movflags", "+faststart", f"{OUT}/{name}.mp4"], stdin=subprocess.PIPE)
    n = int(dur * FPS)
    for i in range(n):
        p.stdin.write(frame_fn(i / FPS).tobytes())
    p.stdin.close(); p.wait()
    frame_fn(min(dur - 0.1, 1.5)).save(f"{OUT}/{name}.jpg", quality=88)
    print("ok", name)

# 1. POV hook, slow push-in on zipper, then reveal both colours
def v1(t):
    c = bg(); d = ImageDraw.Draw(c)
    if t < 4:
        z = 1.0 + 0.9 * ease(t / 4)
        place(c, IMG["gray"], W / 2, H / 2 + 60, 1080, zoom=z, focus=(0.5, 0.35))
        text(d, "POV: you found the hoodie with the giant zipper", 220, 74, box=(255, 255, 255))
    else:
        k = ease((t - 4) / 0.6)
        place(c, IMG["gray"], W / 2 - 270 * k, H / 2, 1080 - 540 * k)
        if k > 0: place(c, IMG["black"], W / 2 + 270 + (1 - k) * 600, H / 2, 540)
        text(d, "2 colours. €39.", 260, 92)
        if t > 5: text(d, "Link in bio", 1520, 70, fill=(255, 255, 255), box=PINK)
    return c

# 2. Grey or black? comment
def v2(t):
    c = bg(); d = ImageDraw.Draw(c)
    place(c, IMG["gray"], W / 4 + 6, H / 2 + 40, 534)
    place(c, IMG["black"], 3 * W / 4 - 6, H / 2 + 40, 534)
    text(d, "Grey or black?", 240, 110)
    if t > 1.2:
        fn = font(F_BLACK, 120)
        for x, lab in ((W / 4, "1"), (3 * W / 4, "2")):
            pop = ease((t - 1.2) / 0.3)
            r = 80 * pop
            d.ellipse((x - r, 1250 - r, x + r, 1250 + r), fill=PINK)
            if pop > 0.6:
                tw = d.textlength(lab, font=fn); d.text((x - tw / 2, 1250 - 75), lab, font=fn, fill="white")
    if t > 3: text(d, "Comment 1 or 2", 1500, 72)
    if t > 5: text(d, "Link in bio · €39", 1640, 56, f=F_BOLD, fill=(80, 80, 80))
    return c

# 3. The zipper IS the outfit - quick cuts
def v3(t):
    c = bg((17, 17, 17)); d = ImageDraw.Draw(c)
    seg = int(t / 1.4)
    shots = [("gray", 2.4, (0.5, 0.3)), ("black", 2.4, (0.5, 0.3)), ("gray", 1.6, (0.5, 0.6)),
             ("black", 1.0, (0.5, 0.5)), ("gray", 1.0, (0.5, 0.5))]
    col, z, f = shots[min(seg, len(shots) - 1)]
    place(c, IMG[col], W / 2, H / 2, 1080, zoom=z * (1 + 0.04 * (t % 1.4)), focus=f)
    caps = ["Basic hoodie?", "No.", "The zipper is the outfit.", "Cropped. S to XL.", "€39 · link in bio"]
    text(d, caps[min(seg, 4)], 1560, 84, fill=(255, 255, 255), box=(17, 17, 17))
    return c

# 4. Fit/size info - answers the common questions
def v4(t):
    c = bg(); d = ImageDraw.Draw(c)
    col = "gray" if t < 3.5 else "black"
    place(c, IMG[col], W / 2, 900, 900, zoom=1 + 0.05 * (t % 3.5))
    text(d, "Everything you asked about the zipper hoodie", 150, 66)
    items = ["Sizes S, M, L, XL", "Fitted, cropped cut", "Ships worldwide, free", "€39"]
    for i, s in enumerate(items):
        if t > 1 + i * 1.1:
            text(d, s, 1460 + i * 100, 56, f=F_BOLD, fill=(17, 17, 17) if i < 3 else PINK)
    return c

import os; os.makedirs(OUT, exist_ok=True)
render("bigzip-1-pov", 8, v1)
render("bigzip-2-grey-or-black", 7, v2)
render("bigzip-3-zipper-outfit", 7, v3)
render("bigzip-4-faq", 7.5, v4)
