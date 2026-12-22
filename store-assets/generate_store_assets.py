#!/usr/bin/env python3
"""Generate Rishu Play Store graphics with PIL from the character art.

Source art: assets/rishu-unique-logo.webp (unique logo: cream-mint plush
alien in a pink hoodie, gold star antenna, deep navy + gold orbit) for the
icon / adaptive foreground / feature graphic / splash; character art
assets/media-generation-create-an-ultra-cute-original-0-*.webp for the
screenshot mockups. Screenshots produced here are UI *mockups*
for layout/listing preparation — replace them with real device captures
of the shipped build before submitting to Google Play (see
docs/PLAY_STORE_LISTING.md).
"""
from pathlib import Path
import textwrap

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "store-assets"
SRC = ROOT / "assets/media-generation-create-an-ultra-cute-original-0-5be160f4-36bd-4fc2-8b44-de6fc44a428c.webp"
LOGO_SRC = ROOT / "assets/rishu-unique-logo.webp"
NAVY = (19, 20, 70)

INK = (43, 36, 64)
MUTED = (107, 100, 128)
WHITE = (255, 255, 255)
CREAM = (255, 248, 240)
MINT = (143, 227, 192)
MINT_SOFT = (207, 243, 226)
LAV = (230, 223, 247)
PINK = (255, 214, 232)
PINK_DEEP = (240, 130, 175)
PURPLE = (124, 92, 255)
GOLD = (245, 190, 90)

BOLD = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
SEMI = "/usr/share/fonts/truetype/noto/NotoSans-SemiBold.ttf"
REG = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def gradient(w, h, top, bottom):
    """Vertical gradient via a 1px-wide strip resized up."""
    strip = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(h - 1, 1)
        strip.putpixel((0, y), tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return strip.resize((w, h))


def diag_gradient(w, h, c1, c2, c3):
    """Soft three-stop diagonal wash (mint -> cream -> pink)."""
    small = Image.new("RGB", (64, 64))
    px = small.load()
    for y in range(64):
        for x in range(64):
            t = (x + y) / 126
            if t < 0.5:
                a, b, u = c1, c2, t * 2
            else:
                a, b, u = c2, c3, (t - 0.5) * 2
            px[x, y] = tuple(int(a[i] + (b[i] - a[i]) * u) for i in range(3))
    return small.resize((w, h), Image.BICUBIC)


def cover(img, w, h):
    """Centre-crop img to the w:h aspect, then resize (no distortion)."""
    tw, th = img.size
    scale = max(w / tw, h / th)
    cw, ch = int(w / scale), int(h / scale)
    x0, y0 = (tw - cw) // 2, (th - ch) // 2
    return img.crop((x0, y0, x0 + cw, y0 + ch)).resize((w, h), Image.LANCZOS)


def paste_rounded(base, img, box, radius):
    x, y, w, h = box
    img = cover(img, w, h).convert("RGBA")
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius, fill=255)
    base.paste(img, (x, y), mask)


def paste_circle(base, img, cx, cy, d, ring=None, ring_w=6):
    img = img.resize((d, d), Image.LANCZOS).convert("RGBA")
    mask = Image.new("L", (d, d), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, d - 1, d - 1], fill=255)
    base.paste(img, (cx - d // 2, cy - d // 2), mask)
    if ring:
        ImageDraw.Draw(base).ellipse(
            [cx - d // 2, cy - d // 2, cx + d // 2, cy + d // 2],
            outline=ring, width=ring_w)


def shadow_card(base, box, radius=48, fill=WHITE, blur=28, dy=14, alpha=70):
    x0, y0, x1, y1 = box
    sh = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([x0, y0 + dy, x1, y1 + dy], radius,
                                         fill=(90, 70, 140, alpha))
    base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))
    ImageDraw.Draw(base).rounded_rectangle(box, radius, fill=fill)


def wrap(draw, text, fnt, max_w):
    lines = []
    for para in text.split("\n"):
        words, cur = para.split(), ""
        for wd in words:
            trial = f"{cur} {wd}".strip()
            if draw.textlength(trial, font=fnt) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = wd
        lines.append(cur)
    return lines


def text_block(draw, xy, text, fnt, fill, max_w, leading=1.25, align="left"):
    x, y = xy
    lh = int(fnt.size * leading)
    for line in wrap(draw, text, fnt, max_w):
        lx = x
        if align == "center":
            lx = x + (max_w - draw.textlength(line, font=fnt)) / 2
        draw.text((lx, y), line, font=fnt, fill=fill)
        y += lh
    return y


def pill(draw, xy, text, fnt, bg, fg, pad_x=26, pad_y=12):
    x, y = xy
    w = draw.textlength(text, font=fnt) + pad_x * 2
    h = fnt.size + pad_y * 2
    draw.rounded_rectangle([x, y, x + w, y + h], h // 2, fill=bg)
    draw.text((x + pad_x, y + pad_y - 2), text, font=fnt, fill=fg)
    return w, h


def star(draw, cx, cy, r, fill=GOLD):
    import math
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rad = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    draw.polygon(pts, fill=fill)


# ---------------------------------------------------------------- crops
art = Image.open(SRC).convert("RGB")            # 1408 x 1760
logo = Image.open(LOGO_SRC).convert("RGB")      # 1600 x 1600 unique logo
ICON_CROP = logo                                 # full-bleed logo badge
FACE_CROP = art.crop((300, 330, 1100, 1130))    # face close-up (avatar)
FULL_CROP = art.crop((170, 40, 1290, 1580))     # near full body


def icon():
    img = ICON_CROP.resize((512, 512), Image.LANCZOS)
    img.save(OUT / "icon-512.png", optimize=True)


def adaptive_foreground():
    # Transparent canvas; character badge inside the central safe zone
    # (inner ~66% circle survives every launcher mask shape).
    img = Image.new("RGBA", (432, 432), (0, 0, 0, 0))
    paste_circle(img, ICON_CROP, 216, 216, 288, ring=WHITE, ring_w=8)
    img.save(OUT / "adaptive-icon-foreground.png")
    # Matching background layer colour is documented in PLAY_STORE_LISTING.md
    # (#131446 deep navy, the logo background) for the adaptive-icon XML.


def feature_graphic():
    img = diag_gradient(1024, 500, (196, 240, 222), CREAM, (255, 222, 235)).convert("RGBA")
    d = ImageDraw.Draw(img)
    for (cx, cy, r) in [(70, 60, 16), (520, 70, 12), (110, 430, 13), (560, 445, 17)]:
        star(d, cx, cy, r)
    # character panel, right side, kept clear of the edges
    paste_rounded(img, logo, (648, 36, 316, 428), 44)
    ImageDraw.Draw(img).rounded_rectangle([648, 36, 964, 464], 44,
                                          outline=WHITE, width=6)
    d = ImageDraw.Draw(img)
    d.text((64, 92), "Rishu", font=font(BOLD, 118), fill=INK)
    text_block(d, (68, 238), "Your cute personal AI companion",
               font(SEMI, 40), (84, 72, 110), 540, leading=1.2)
    pill(d, (68, 356), "Memory  •  Briefings  •  Permission-first",
         font(SEMI, 25), WHITE, PURPLE)
    img.convert("RGB").save(OUT / "feature-graphic-1024x500.png")


def splash():
    img = diag_gradient(1080, 1920, (196, 240, 222), CREAM, (255, 222, 235)).convert("RGBA")
    d = ImageDraw.Draw(img)
    for (cx, cy, r) in [(150, 260, 26), (920, 360, 20), (150, 1560, 20), (940, 1560, 24)]:
        star(d, cx, cy, r)
    # character centred in the safe zone, clear of top/bottom crop areas
    paste_rounded(img, logo, (240, 430, 600, 825), 72)
    ImageDraw.Draw(img).rounded_rectangle([240, 430, 840, 1255], 72,
                                          outline=WHITE, width=8)
    d = ImageDraw.Draw(img)
    f = font(BOLD, 130)
    d.text(((1080 - d.textlength("Rishu", font=f)) / 2, 1330), "Rishu", font=f, fill=INK)
    f2 = font(SEMI, 42)
    tag = "Your cute personal AI companion"
    d.text(((1080 - d.textlength(tag, font=f2)) / 2, 1495), tag, font=f2, fill=MUTED)
    img.convert("RGB").save(OUT / "splash.png")


# ---------------------------------------------------------------- screenshots
def screen_base(headline, sub):
    img = diag_gradient(1080, 1920, (196, 240, 222), CREAM, (255, 222, 235)).convert("RGBA")
    d = ImageDraw.Draw(img)
    star(d, 96, 110, 24)
    star(d, 1002, 92, 15)
    y = text_block(d, (80, 120), headline, font(BOLD, 76), INK, 920, leading=1.12)
    text_block(d, (80, y + 14), sub, font(REG, 40), MUTED, 920, leading=1.25)
    # app card
    shadow_card(img, (64, 470, 1016, 1856), radius=56)
    return img


def app_header(img, title, subtitle):
    d = ImageDraw.Draw(img)
    paste_circle(img, FACE_CROP, 168, 590, 104, ring=MINT, ring_w=5)
    d = ImageDraw.Draw(img)
    d.text((248, 540), title, font=font(BOLD, 46), fill=INK)
    d.text((248, 600), subtitle, font=font(REG, 34), fill=MUTED)
    d.line([112, 682, 968, 682], fill=(238, 232, 246), width=3)


def bubble(img, x, y, w, text, mine=False):
    d = ImageDraw.Draw(img)
    fnt = font(REG, 38)
    lines = wrap(d, text, fnt, w - 64)
    h = len(lines) * 50 + 44
    bg = LAV if mine else MINT_SOFT
    d.rounded_rectangle([x, y, x + w, y + h], 36, fill=bg)
    ty = y + 22
    for line in lines:
        d.text((x + 32, ty), line, font=fnt, fill=INK)
        ty += 50
    return y + h


def shot_chat():
    img = screen_base("Chat with Rishu", "Memory you can see, edit and delete — always.")
    app_header(img, "Rishu", "Your AI companion")
    y = bubble(img, 112, 730, 640, "Hi! I remembered you like morning briefings at 8 am. Want today's?")
    y = bubble(img, 368, y + 36, 600, "Yes please — and remind me about the design review.", mine=True)
    y = bubble(img, 112, y + 36, 680,
               "Done. Briefing is ready, and I'll ask before I change anything in your calendar.")
    d = ImageDraw.Draw(img)
    pill(d, (112, y + 44), "Permission-first: nothing sends without your OK",
         font(SEMI, 30), (255, 240, 246), (176, 74, 120))
    pill(d, (112, 1560), "Plan my day", font(SEMI, 32), WHITE, PURPLE)
    pill(d, (420, 1560), "Remember this", font(SEMI, 32), WHITE, PURPLE)
    pill(d, (780, 1560), "Brief me", font(SEMI, 32), WHITE, PURPLE)
    # input bar
    d.rounded_rectangle([112, 1680, 820, 1784], 52, fill=(246, 243, 252),
                        outline=(228, 220, 244), width=3)
    d.text((156, 1712), "Message Rishu…", font=font(REG, 38), fill=MUTED)
    d.ellipse([848, 1680, 952, 1784], fill=PURPLE)
    star(d, 900, 1732, 30, fill=WHITE)
    img.convert("RGB").save(OUT / "screenshot-1-chat-1080x1920.png")


def card_row(img, y, title, body, accent):
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([112, y, 968, y + 210], 40, fill=(250, 248, 255),
                        outline=(236, 230, 248), width=3)
    d.ellipse([148, y + 42, 148 + 54, y + 96], fill=accent)
    star(d, 175, y + 69, 17, fill=WHITE)
    d.text((232, y + 36), title, font=font(BOLD, 42), fill=INK)
    text_block(d, (232, y + 94), body, font(REG, 36), MUTED, 680, leading=1.25)
    return y + 210


def shot_feed_goals():
    img = screen_base("Your day, gently planned", "Briefings, goals and reminders in one calm feed.")
    app_header(img, "Today", "Briefing & goals")
    y = card_row(img, 730, "Morning briefing",
                 "3 tasks, 1 meeting, and your focus goal for today.", MINT)
    y = card_row(img, y + 32, "Goal: Ship Rishu v1",
                 "Progress 65% — next: closed testing", PINK_DEEP)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([232, y - 52, 880, y - 28], 12, fill=(238, 232, 246))
    d.rounded_rectangle([232, y - 52, 232 + int(648 * 0.65), y - 28], 12, fill=PINK_DEEP)
    y = card_row(img, y + 32, "Reminder",
                 "Design review at 4 pm — Rishu will nudge you at 3:45.", GOLD)
    pill(d, (112, y + 48), "Only what you scheduled. No noise.",
         font(SEMI, 32), MINT_SOFT, (24, 110, 78))
    paste_rounded(img, FULL_CROP, (112, y + 170, 856, 330), 40)
    img.convert("RGB").save(OUT / "screenshot-2-feed-goals-1080x1920.png")


def toggle(d, x, y, on):
    d.rounded_rectangle([x, y, x + 104, y + 58], 29,
                        fill=MINT if on else (222, 218, 232))
    cx = x + 104 - 32 if on else x + 32
    d.ellipse([cx - 23, y + 6, cx + 23, y + 52], fill=WHITE)


def shot_connectors():
    img = screen_base("Connect only what you choose",
                      "Every connector is opt-in and permission-gated.")
    app_header(img, "Connectors", "You approve each one")
    rows = [("Gmail", "Read & draft with approval", False),
            ("Google Calendar", "Briefings & reminders", True),
            ("Google Drive", "Find your documents", False),
            ("Spotify", "Playlists & playback", False)]
    y = 730
    d = ImageDraw.Draw(img)
    for name, desc, on in rows:
        d.rounded_rectangle([112, y, 968, y + 196], 40, fill=(250, 248, 255),
                            outline=(236, 230, 248), width=3)
        d.ellipse([148, y + 48, 248, y + 148], fill=LAV)
        letter = name[0]
        f = font(BOLD, 52)
        d.text((198 - d.textlength(letter, font=f) / 2, y + 70), letter, font=f, fill=PURPLE)
        d.text((284, y + 44), name, font=font(BOLD, 44), fill=INK)
        d.text((284, y + 108), desc, font=font(REG, 35), fill=MUTED)
        toggle(d, 820, y + 69, on)
        y += 228
    pill(d, (112, y + 20), "Demo preview — connect in the app when ready",
         font(SEMI, 30), (255, 240, 246), (176, 74, 120))
    d.rounded_rectangle([112, y + 140, 968, y + 330], 40, fill=MINT_SOFT)
    text_block(d, (164, y + 176),
               "Nothing is accessed until you connect it, and Rishu asks before sending or changing anything.",
               font(SEMI, 36), (24, 90, 66), 752, leading=1.3)
    img.convert("RGB").save(OUT / "screenshot-3-connectors-1080x1920.png")


def shot_plans():
    img = screen_base("Free to start", "Plus and Pro when you want more — cancel anytime.")
    app_header(img, "Plans", "Via Google Play Billing")
    plans = [("Free", "₹0", "30 messages/mo • 50 memories", WHITE, INK, False),
             ("Plus", "₹299/mo", "2,000 messages • 5,000 memories • voice", MINT_SOFT, INK, True),
             ("Pro", "₹699/mo", "Unlimited* • all integrations • priority", LAV, INK, False)]
    y = 730
    d = ImageDraw.Draw(img)
    for name, price, desc, bg, fg, hot in plans:
        d.rounded_rectangle([112, y, 968, y + 252], 44, fill=bg,
                            outline=PURPLE if hot else (236, 230, 248),
                            width=5 if hot else 3)
        d.text((164, y + 40), name, font=font(BOLD, 54), fill=fg)
        pf = font(BOLD, 54)
        d.text((916 - d.textlength(price, font=pf), y + 40), price, font=pf, fill=PURPLE)
        text_block(d, (164, y + 128), desc, font(REG, 37), MUTED, 740, leading=1.3)
        if hot:
            pill(d, (164, y + 186), "Most popular", font(SEMI, 28), PURPLE, WHITE,
                 pad_x=22, pad_y=8)
        y += 288
    d.text((112, y + 16), "Yearly: Plus ₹2,499 • Pro ₹5,999. *Fair use applies.",
           font=font(REG, 33), fill=MUTED)
    d.text((112, y + 70), "Cancelling never deletes your memory.",
           font=font(SEMI, 33), fill=(24, 110, 78))
    img.convert("RGB").save(OUT / "screenshot-4-plans-1080x1920.png")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    icon()
    adaptive_foreground()
    feature_graphic()
    splash()
    shot_chat()
    shot_feed_goals()
    shot_connectors()
    shot_plans()
    for p in sorted(OUT.glob("*.png")):
        with Image.open(p) as im:
            print(p.name, im.size, im.mode, p.stat().st_size)
