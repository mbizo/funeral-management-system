from __future__ import annotations

import math
import os
import subprocess
import sys
import wave
from dataclasses import dataclass
from pathlib import Path

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import imageio_ffmpeg


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"
OUT.mkdir(exist_ok=True)

WIDTH = 1280
HEIGHT = 720
FPS = 30
DURATION = 48
TOTAL_FRAMES = FPS * DURATION

VIDEO_NO_AUDIO = OUT / "funeral_system_promo_silent.mp4"
AUDIO_FILE = OUT / "funeral_system_promo_music.wav"
VOICEOVER_SCRIPT = ROOT / "voiceover_script.txt"
VOICEOVER_FILE = OUT / "funeral_system_promo_voiceover.wav"
TTS_CLI = Path.home() / ".codex" / "skills" / "speech" / "scripts" / "text_to_speech.py"
FINAL_VIDEO = OUT / "funeral_system_promo.mp4"
THUMBNAIL = OUT / "funeral_system_promo_thumbnail.jpg"

VOICEOVER_INSTRUCTIONS = "\n".join(
    [
        "Voice Affect: Warm, polished, and composed.",
        "Tone: Confident, helpful, and professional.",
        "Pacing: Natural and steady, with short pauses between ideas.",
        "Emotion: Reassuring and capable, never robotic or overly dramatic.",
        "Pronunciation: Enunciate ZIG clearly as Z-I-G.",
        "Emphasis: Stress operational benefits and clarity for management.",
        "Delivery: Smooth product-demo narration with a human conversational cadence.",
    ]
)


PALETTE = {
    "ink": (28, 35, 43),
    "paper": (246, 248, 244),
    "mist": (224, 232, 229),
    "sage": (88, 124, 111),
    "teal": (29, 112, 119),
    "gold": (205, 154, 64),
    "coral": (209, 91, 79),
    "blue": (57, 91, 138),
    "white": (255, 255, 255),
}

CURRENCY = "ZIG"


@dataclass(frozen=True)
class Scene:
    start: float
    end: float
    kicker: str
    title: str
    body: str
    feature: str
    kind: str


SCENES = [
    Scene(
        0,
        5,
        "Funeral assurance management",
        "Everything in one calm system",
        "Clients, payments, stop orders, commissions, claims, reports and backups.",
        "Know who is covered, who paid, and what needs attention.",
        "opening",
    ),
    Scene(
        5,
        10,
        "Management dashboard",
        "See the business clearly",
        "Key totals, recent payments, commissions payable and case activity at a glance.",
        "Real-time visibility for owners and managers.",
        "dashboard",
    ),
    Scene(
        10,
        16,
        "Client records",
        "Serve policyholders faster",
        "Search clients, open profiles, and keep policy details, dependents and documents together.",
        "One complete customer record.",
        "clients",
    ),
    Scene(
        16,
        22,
        "Premiums and receipts",
        "Track every payment",
        "Capture premiums, keep a full history, and open receipts for printing or filing.",
        "Better proof of payment and cleaner records.",
        "payments",
    ),
    Scene(
        22,
        28,
        "Groups and stop orders",
        "Reconcile bulk payments",
        "Organize workplaces, churches and associations, then allocate group payments accurately.",
        "Shortfalls and overpayments are easy to spot.",
        "groups",
    ),
    Scene(
        28,
        34,
        "Agent commissions",
        "Control commission payouts",
        "Calculate month one, month two, months three to six, and paid commission status.",
        "Clear figures before agents are paid.",
        "commissions",
    ),
    Scene(
        34,
        40,
        "Claims and funeral cases",
        "Manage service with confidence",
        "Track served and scheduled cases with eligibility checks for active, lapsed or waiting policies.",
        "Fewer mistakes when families need help most.",
        "claims",
    ),
    Scene(
        40,
        45,
        "Reports and backups",
        "Export what management needs",
        "Filter payment, client, commission and case reports, then export CSV backups.",
        "Useful figures outside the system too.",
        "reports",
    ),
    Scene(
        45,
        48,
        "Ready for daily operations",
        "Faster service. Clearer records. Stronger decisions.",
        "A practical system for funeral assurance teams.",
        "Funeral Assurance Management System",
        "closing",
    ),
]


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        "C:/Windows/Fonts/seguisb.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for candidate in candidates:
        if os.path.exists(candidate):
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default(size=size)


FONT = {
    "tiny": font(18),
    "small": font(24),
    "body": font(30),
    "body_bold": font(30, True),
    "kicker": font(26, True),
    "title": font(58, True),
    "hero": font(72, True),
    "metric": font(42, True),
}


def ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def ease_in_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def mix(a: int, b: int, t: float) -> int:
    return int(a + (b - a) * t)


def blend(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return tuple(mix(a, b, t) for a, b in zip(c1, c2))


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont, width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        test = word if not current else f"{current} {word}"
        if draw.textbbox((0, 0), test, font=fnt)[2] <= width:
            current = test
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def rounded(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], radius: int, fill, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def shadowed_panel(base: Image.Image, box: tuple[int, int, int, int], radius: int = 20):
    shadow = Image.new("RGBA", base.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    shifted = (box[0] + 10, box[1] + 14, box[2] + 10, box[3] + 14)
    sd.rounded_rectangle(shifted, radius=radius, fill=(0, 0, 0, 34))
    shadow = shadow.filter(ImageFilter.GaussianBlur(16))
    base.alpha_composite(shadow)
    d = ImageDraw.Draw(base)
    rounded(d, box, radius, PALETTE["white"], (208, 218, 215), 1)


def draw_text_block(
    d: ImageDraw.ImageDraw,
    scene: Scene,
    x: int,
    y: int,
    width: int,
    progress: float,
):
    enter = ease(progress / 0.28)
    offset = int((1 - enter) * 26)
    alpha = int(255 * enter)
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)

    def fill(color, a=alpha):
        return (*color, a)

    od.text((x, y + offset), scene.kicker.upper(), font=FONT["kicker"], fill=fill(PALETTE["teal"]))
    title_lines = wrap(od, scene.title, FONT["title"], width)
    title_y = y + 48 + offset
    for line in title_lines[:2]:
        od.text((x, title_y), line, font=FONT["title"], fill=fill(PALETTE["ink"]))
        title_y += 66
    body_lines = wrap(od, scene.body, FONT["body"], width)
    yy = title_y + 18
    for line in body_lines[:3]:
        od.text((x, yy), line, font=FONT["body"], fill=fill((77, 86, 93), min(alpha, 225)))
        yy += 42

    feature_lines = wrap(od, scene.feature, FONT["small"], width - 52)
    feature_box = (x, yy + 22, x + width, yy + 54 + 30 * len(feature_lines[:2]))
    od.rounded_rectangle(feature_box, radius=16, fill=(*PALETTE["sage"], int(238 * enter)))
    fy = feature_box[1] + 16
    for line in feature_lines[:2]:
        od.text((feature_box[0] + 26, fy), line, font=FONT["small"], fill=(255, 255, 255, alpha))
        fy += 30
    d._image.alpha_composite(overlay)


def draw_window(base: Image.Image, box: tuple[int, int, int, int], title: str):
    d = ImageDraw.Draw(base)
    shadowed_panel(base, box, 22)
    x1, y1, x2, y2 = box
    d.rounded_rectangle((x1, y1, x2, y1 + 54), radius=22, fill=(238, 242, 239))
    d.rectangle((x1, y1 + 32, x2, y1 + 54), fill=(238, 242, 239))
    for i, col in enumerate([PALETTE["coral"], PALETTE["gold"], PALETTE["sage"]]):
        d.ellipse((x1 + 22 + i * 24, y1 + 20, x1 + 34 + i * 24, y1 + 32), fill=col)
    d.text((x1 + 116, y1 + 17), title, font=FONT["tiny"], fill=(92, 102, 108))


def draw_logo(base: Image.Image, x: int, y: int, size: int):
    d = ImageDraw.Draw(base)
    d.rounded_rectangle((x, y, x + size, y + size), radius=max(8, size // 5), fill=PALETTE["paper"])
    cx = x + size // 2
    cy = y + size // 2
    for ratio, color, width in [
        (0.39, PALETTE["sage"], max(3, size // 20)),
        (0.30, PALETTE["teal"], max(3, size // 24)),
        (0.22, PALETTE["gold"], max(2, size // 28)),
    ]:
        r = int(size * ratio)
        d.arc((cx - r, cy - r, cx + r, cy + r), 215, 500, fill=color, width=width)
    center_w = int(size * 0.34)
    center_h = int(size * 0.29)
    d.rounded_rectangle(
        (cx - center_w, cy - center_h, cx + center_w, cy + center_h),
        radius=max(6, size // 12),
        fill=PALETTE["ink"],
    )
    d.text((cx, cy - int(size * 0.13)), "FS", font=font(max(12, size // 4), True), fill=PALETTE["white"], anchor="ma")


def draw_metric_card(d: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, label: str, value: str, color, t: float):
    rounded(d, (x, y, x + w, y + h), 14, (247, 250, 248), (217, 225, 222), 1)
    d.rounded_rectangle((x, y, x + 8, y + h), radius=8, fill=color)
    d.text((x + 24, y + 20), label, font=FONT["small"], fill=(82, 91, 98))
    d.text((x + 24, y + 54), value, font=FONT["metric"], fill=PALETTE["ink"])
    bar_w = int((w - 48) * t)
    d.rounded_rectangle((x + 24, y + h - 24, x + 24 + bar_w, y + h - 15), radius=5, fill=color)


def draw_dashboard(base: Image.Image, scene_t: float):
    d = ImageDraw.Draw(base)
    draw_window(base, (690, 100, 1195, 615), "Dashboard overview")
    x, y = 722, 178
    vals = [("Active clients", "428", PALETTE["teal"]), ("Premiums this month", f"{CURRENCY} 86k", PALETTE["gold"]), ("Commissions payable", f"{CURRENCY} 12k", PALETTE["blue"]), ("Open cases", "7", PALETTE["coral"])]
    for i, (label, value, color) in enumerate(vals):
        px = x + (i % 2) * 224
        py = y + (i // 2) * 142
        draw_metric_card(d, px, py, 198, 112, label, value, color, ease(scene_t - i * 0.08))
    d.line((742, 500, 1158, 500), fill=(216, 225, 221), width=2)
    points = []
    for i in range(9):
        xx = 750 + i * 49
        amp = math.sin(i * 0.9 + scene_t * 2.5) * 22
        yy = 472 - i * 5 + amp
        points.append((xx, yy))
    d.line(points, fill=PALETTE["teal"], width=5, joint="curve")
    for p in points:
        d.ellipse((p[0] - 5, p[1] - 5, p[0] + 5, p[1] + 5), fill=PALETTE["white"], outline=PALETTE["teal"], width=3)


def draw_clients(base: Image.Image, scene_t: float):
    d = ImageDraw.Draw(base)
    draw_window(base, (675, 94, 1190, 620), "Client profile")
    d.rounded_rectangle((715, 154, 1150, 206), radius=14, fill=(244, 247, 246), outline=(216, 225, 222))
    d.text((740, 166), "Search policyholders", font=FONT["small"], fill=(104, 112, 118))
    rows = [
        ("Rudo M.", "Active", PALETTE["sage"]),
        ("Tafadzwa K.", "Lapsed", PALETTE["gold"]),
        ("Nyasha H.", "Active", PALETTE["sage"]),
        ("Kudakwashe T.", "Waiting", PALETTE["blue"]),
    ]
    for i, (name, status, color) in enumerate(rows):
        yy = 230 + i * 70
        selected = i == int((scene_t * 4) % 4)
        fill = (232, 240, 237) if selected else (249, 251, 250)
        rounded(d, (715, yy, 1150, yy + 54), 12, fill, (218, 226, 223), 1)
        d.ellipse((735, yy + 14, 763, yy + 42), fill=blend(color, PALETTE["white"], 0.15))
        d.text((780, yy + 13), name, font=FONT["small"], fill=PALETTE["ink"])
        d.rounded_rectangle((1038, yy + 15, 1128, yy + 40), radius=12, fill=color)
        d.text((1050, yy + 17), status, font=FONT["tiny"], fill=PALETTE["white"])
    d.text((730, 535), "Policy details  |  Dependents  |  Documents  |  Eligibility", font=FONT["tiny"], fill=(89, 98, 104))


def draw_payments(base: Image.Image, scene_t: float):
    d = ImageDraw.Draw(base)
    draw_window(base, (680, 92, 1195, 620), "Premium payments")
    d.text((725, 152), "Payment history", font=FONT["body_bold"], fill=PALETTE["ink"])
    months = ["Feb", "Mar", "Apr", "May", "Jun"]
    for i, month in enumerate(months):
        yy = 214 + i * 60
        rounded(d, (725, yy, 1148, yy + 44), 12, (248, 250, 249), (219, 227, 224), 1)
        d.text((748, yy + 9), month, font=FONT["small"], fill=(91, 100, 106))
        d.text((875, yy + 9), f"{CURRENCY} 250.00", font=FONT["small"], fill=PALETTE["ink"])
        d.rounded_rectangle((1040, yy + 9, 1122, yy + 35), radius=13, fill=PALETTE["teal"])
        d.text((1055, yy + 11), "Receipt", font=FONT["tiny"], fill=PALETTE["white"])
    slip_x = int(975 + math.sin(scene_t * math.pi) * 14)
    d.rounded_rectangle((slip_x, 488, slip_x + 150, 590), radius=12, fill=(255, 255, 255), outline=(206, 216, 213))
    d.text((slip_x + 24, 510), "RECEIPT", font=FONT["small"], fill=PALETTE["teal"])
    d.line((slip_x + 24, 548, slip_x + 126, 548), fill=(215, 223, 220), width=2)
    d.line((slip_x + 24, 568, slip_x + 110, 568), fill=(215, 223, 220), width=2)


def draw_groups(base: Image.Image, scene_t: float):
    d = ImageDraw.Draw(base)
    draw_window(base, (665, 92, 1198, 620), "Stop-order reconciliation")
    d.text((712, 152), "Workplace group batch", font=FONT["body_bold"], fill=PALETTE["ink"])
    labels = [("Received", f"{CURRENCY} 18,000", PALETTE["teal"]), ("Allocated", f"{CURRENCY} 17,750", PALETTE["blue"]), ("Variance", f"{CURRENCY} 250", PALETTE["gold"])]
    for i, (label, value, color) in enumerate(labels):
        draw_metric_card(d, 712, 210 + i * 112, 420, 82, label, value, color, ease(scene_t - i * 0.1))
    for i in range(8):
        xx = 726 + i * 50
        h = int(22 + 70 * ease_in_out((scene_t + i * 0.08) % 1))
        d.rounded_rectangle((xx, 540 - h, xx + 26, 540), radius=8, fill=blend(PALETTE["sage"], PALETTE["gold"], i / 8))


def draw_commissions(base: Image.Image, scene_t: float):
    d = ImageDraw.Draw(base)
    draw_window(base, (665, 92, 1198, 620), "Agent commissions")
    d.text((710, 152), "Commission schedule", font=FONT["body_bold"], fill=PALETTE["ink"])
    rows = [("Month 1", "50%", PALETTE["teal"]), ("Month 2", "50%", PALETTE["teal"]), ("Months 3-6", "25%", PALETTE["gold"]), ("After month 6", "0%", (142, 152, 158))]
    for i, (period, pct, color) in enumerate(rows):
        yy = 224 + i * 72
        rounded(d, (710, yy, 1145, yy + 52), 13, (248, 250, 249), (218, 226, 223), 1)
        d.text((735, yy + 12), period, font=FONT["small"], fill=PALETTE["ink"])
        d.rounded_rectangle((990, yy + 10, 1115, yy + 42), radius=16, fill=color)
        d.text((1032, yy + 13), pct, font=FONT["small"], fill=PALETTE["white"], anchor="ma")
    sweep = 710 + int(435 * ease(scene_t))
    d.line((710, 540, sweep, 540), fill=PALETTE["coral"], width=8)
    d.text((710, 565), "Paid / unpaid status is visible before payout.", font=FONT["tiny"], fill=(91, 100, 106))


def draw_claims(base: Image.Image, scene_t: float):
    d = ImageDraw.Draw(base)
    draw_window(base, (672, 90, 1196, 620), "Funeral cases")
    center = (930, 340)
    radius = 138
    colors = [PALETTE["sage"], PALETTE["teal"], PALETTE["gold"], PALETTE["coral"]]
    labels = ["Active", "Waiting", "Lapsed", "Served"]
    for i in range(4):
        angle = -90 + i * 90 + scene_t * 18
        x = center[0] + int(math.cos(math.radians(angle)) * radius)
        y = center[1] + int(math.sin(math.radians(angle)) * radius)
        d.line((center[0], center[1], x, y), fill=(215, 224, 221), width=3)
        d.ellipse((x - 48, y - 48, x + 48, y + 48), fill=colors[i], outline=PALETTE["white"], width=5)
        d.text((x, y - 12), labels[i], font=FONT["tiny"], fill=PALETTE["white"], anchor="ma")
    d.ellipse((center[0] - 76, center[1] - 76, center[0] + 76, center[1] + 76), fill=PALETTE["white"], outline=(207, 218, 214), width=2)
    d.text((center[0], center[1] - 18), "Eligibility", font=FONT["small"], fill=PALETTE["ink"], anchor="ma")
    d.text((center[0], center[1] + 16), "check", font=FONT["small"], fill=PALETTE["teal"], anchor="ma")


def draw_reports(base: Image.Image, scene_t: float):
    d = ImageDraw.Draw(base)
    draw_window(base, (672, 92, 1196, 620), "Reports and backups")
    d.text((720, 152), "CSV exports", font=FONT["body_bold"], fill=PALETTE["ink"])
    files = ["Clients", "Policy members", "Premium payments", "Funeral cases", "Commissions", "Bulk batches"]
    for i, name in enumerate(files):
        xx = 720 + (i % 2) * 218
        yy = 220 + (i // 2) * 92
        rounded(d, (xx, yy, xx + 190, yy + 62), 13, (248, 250, 249), (218, 226, 223), 1)
        d.rectangle((xx + 18, yy + 17, xx + 42, yy + 45), fill=PALETTE["teal"])
        d.rectangle((xx + 42, yy + 17, xx + 52, yy + 27), fill=PALETTE["gold"])
        d.text((xx + 68, yy + 18), name, font=FONT["tiny"], fill=PALETTE["ink"])
    d.rounded_rectangle((720, 535, 1132, 568), radius=16, fill=(229, 237, 234))
    d.rounded_rectangle((720, 535, 720 + int(412 * ease(scene_t)), 568), radius=16, fill=PALETTE["sage"])


def draw_opening_or_closing(base: Image.Image, scene: Scene, scene_t: float):
    d = ImageDraw.Draw(base)
    cx = 890
    cy = 340
    ring = int(190 + 18 * math.sin(scene_t * math.pi * 2))
    for i, color in enumerate([PALETTE["sage"], PALETTE["teal"], PALETTE["gold"]]):
        r = ring - i * 46
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(*color, 130), width=16)
    labels = ["Clients", "Payments", "Claims", "Reports"]
    for i, label in enumerate(labels):
        angle = scene_t * 34 + i * 90
        x = cx + int(math.cos(math.radians(angle)) * 205)
        y = cy + int(math.sin(math.radians(angle)) * 148)
        d.rounded_rectangle((x - 70, y - 24, x + 70, y + 24), radius=18, fill=PALETTE["white"], outline=(212, 221, 217))
        d.text((x, y - 11), label, font=FONT["tiny"], fill=PALETTE["ink"], anchor="ma")
    draw_logo(base, cx - 64, cy - 64, 128)


def draw_background(t: float) -> Image.Image:
    img = Image.new("RGBA", (WIDTH, HEIGHT), PALETTE["paper"])
    d = ImageDraw.Draw(img)
    for y in range(HEIGHT):
        k = y / HEIGHT
        col = blend(PALETTE["paper"], (230, 238, 235), k)
        d.line((0, y, WIDTH, y), fill=col)
    for i in range(12):
        x = int((i * 131 + t * 18) % (WIDTH + 180) - 90)
        y = 48 + (i * 57) % 620
        color = blend(PALETTE["mist"], PALETTE["white"], 0.35)
        d.rounded_rectangle((x, y, x + 210, y + 24), radius=12, fill=(*color, 74))
    d.rectangle((0, HEIGHT - 58, WIDTH, HEIGHT), fill=(237, 243, 240, 205))
    return img


def active_scene(t: float) -> tuple[Scene, float]:
    for scene in SCENES:
        if scene.start <= t < scene.end:
            return scene, (t - scene.start) / (scene.end - scene.start)
    scene = SCENES[-1]
    return scene, 1.0


def draw_progress(d: ImageDraw.ImageDraw, t: float):
    d.rounded_rectangle((64, 672, WIDTH - 64, 684), radius=6, fill=(218, 227, 223))
    d.rounded_rectangle((64, 672, 64 + int((WIDTH - 128) * (t / DURATION)), 684), radius=6, fill=PALETTE["teal"])


def render_frame(frame: int) -> Image.Image:
    t = frame / FPS
    scene, scene_t = active_scene(t)
    img = draw_background(t)
    d = ImageDraw.Draw(img)

    draw_text_block(d, scene, 72, 118, 575, scene_t)

    if scene.kind == "dashboard":
        draw_dashboard(img, scene_t)
    elif scene.kind == "clients":
        draw_clients(img, scene_t)
    elif scene.kind == "payments":
        draw_payments(img, scene_t)
    elif scene.kind == "groups":
        draw_groups(img, scene_t)
    elif scene.kind == "commissions":
        draw_commissions(img, scene_t)
    elif scene.kind == "claims":
        draw_claims(img, scene_t)
    elif scene.kind == "reports":
        draw_reports(img, scene_t)
    else:
        draw_opening_or_closing(img, scene, scene_t)

    d = ImageDraw.Draw(img)
    draw_logo(img, 62, 42, 44)
    d.text((116, 50), "Funeral Assurance Management System", font=FONT["small"], fill=(67, 77, 83))
    d.rounded_rectangle((1058, 48, 1198, 84), radius=18, fill=PALETTE["ink"])
    d.text((1128, 56), "PROMO", font=FONT["small"], fill=PALETTE["white"], anchor="ma")
    draw_progress(d, t)

    fade_in = min(1, frame / 18)
    fade_out = min(1, (TOTAL_FRAMES - 1 - frame) / 24)
    fade = min(fade_in, fade_out)
    if fade < 1:
        overlay = Image.new("RGBA", img.size, (255, 255, 255, int(255 * (1 - fade))))
        img.alpha_composite(overlay)
    return img.convert("RGB")


def write_music():
    sample_rate = 44100
    total_samples = DURATION * sample_rate
    notes = [196.0, 246.94, 293.66, 329.63]
    melody = [392.0, 369.99, 329.63, 293.66, 329.63, 392.0, 440.0, 392.0]
    audio = np.zeros(total_samples, dtype=np.float32)
    for i in range(total_samples):
        sec = i / sample_rate
        beat = int(sec * 2) % len(notes)
        bar = int(sec / 1.5) % len(melody)
        env = min(1.0, sec / 2.0, (DURATION - sec) / 2.0)
        pad = math.sin(2 * math.pi * notes[beat] * sec) * 0.055
        high = math.sin(2 * math.pi * melody[bar] * sec) * 0.022
        pulse = math.sin(2 * math.pi * 1.0 * sec) * 0.012
        audio[i] = (pad + high + pulse) * env
    audio = np.clip(audio, -0.18, 0.18)
    pcm = (audio * 32767).astype(np.int16)
    with wave.open(str(AUDIO_FILE), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(pcm.tobytes())


def write_voiceover():
    if not VOICEOVER_SCRIPT.exists():
        raise FileNotFoundError(f"Missing voiceover script: {VOICEOVER_SCRIPT}")
    if not TTS_CLI.exists():
        raise FileNotFoundError(
            "Missing speech skill CLI. Install the Codex speech skill first: "
            f"{TTS_CLI}"
        )

    cmd = [
        sys.executable,
        str(TTS_CLI),
        "speak",
        "--input-file",
        str(VOICEOVER_SCRIPT),
        "--voice",
        "cedar",
        "--instructions",
        VOICEOVER_INSTRUCTIONS,
        "--response-format",
        "wav",
        "--out",
        str(VOICEOVER_FILE),
        "--force",
    ]
    subprocess.run(cmd, check=True)


def render_video():
    with imageio.get_writer(
        VIDEO_NO_AUDIO,
        fps=FPS,
        codec="libx264",
        quality=8,
        macro_block_size=1,
        output_params=["-pix_fmt", "yuv420p", "-movflags", "+faststart"],
    ) as writer:
        for frame in range(TOTAL_FRAMES):
            writer.append_data(np.asarray(render_frame(frame)))
            if frame == FPS * 3:
                render_frame(frame).save(THUMBNAIL, quality=92)
            if frame % 120 == 0:
                print(f"Rendered {frame}/{TOTAL_FRAMES}")


def mux_audio():
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg,
        "-y",
        "-i",
        str(VIDEO_NO_AUDIO),
        "-i",
        str(AUDIO_FILE),
        "-i",
        str(VOICEOVER_FILE),
        "-filter_complex",
        "[1:a]volume=0.08[music];[2:a]adelay=400|400,volume=1.0[voice];[music][voice]amix=inputs=2:duration=longest:normalize=0[a]",
        "-map",
        "0:v:0",
        "-map",
        "[a]",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-shortest",
        str(FINAL_VIDEO),
    ]
    subprocess.run(cmd, check=True)


def main():
    print("Rendering promo video...")
    render_video()
    print("Writing music bed...")
    write_music()
    print("Writing voiceover...")
    write_voiceover()
    print("Muxing final MP4...")
    mux_audio()
    print(f"Done: {FINAL_VIDEO}")
    print(f"Thumbnail: {THUMBNAIL}")


if __name__ == "__main__":
    main()
