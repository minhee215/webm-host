"""Clean TCPS position card (English only, normal letter spacing) with live-counting values.

Track(...) integrates a speed profile into travelled distance; card(img, track, t, reveal) draws the
card at the top-right. Values roll over to the next track-circuit segment when the offset passes the
segment length, KP and WGS84 follow the same distance.
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
FI = "/usr/share/fonts/opentype/inter/"
FM = "/usr/share/fonts/truetype/jetbrains-mono/"
f_lab = ImageFont.truetype(FI + "Inter-Medium.otf", 17)
f_big = ImageFont.truetype(FM + "JetBrainsMono-Regular.ttf", 38)
f_mid = ImageFont.truetype(FM + "JetBrainsMono-Regular.ttf", 31)
f_sml = ImageFont.truetype(FM + "JetBrainsMono-Regular.ttf", 24)
f_st = ImageFont.truetype(FI + "Inter-Medium.otf", 16)

CYAN = (110, 215, 245)
WHITE = (238, 246, 252)
GRAY = (160, 185, 205)


class Track:
    def __init__(self, seg, offset, seg_len, kp_m, lat, lon, heading_deg, speed, tunnel=False):
        """speed: callable t -> m/s, or a number"""
        self.seg, self.off0, self.seg_len = seg, offset, seg_len
        self.kp0, self.lat0, self.lon0 = kp_m, lat, lon
        self.h = math.radians(heading_deg)
        self.speed = speed if callable(speed) else (lambda t, v=speed: v)
        self.tunnel = tunnel

    def dist(self, t, n=60):
        if t <= 0: return 0.0
        ts = np.linspace(0, t, n)
        return float(np.trapezoid([self.speed(x) for x in ts], ts))

    def values(self, t):
        d = self.dist(t)
        off = self.off0 + d
        seg = self.seg + int(off // self.seg_len)
        off = off % self.seg_len
        kp = self.kp0 + d
        lat = self.lat0 + d * math.cos(self.h) / 111320.0
        lon = self.lon0 + d * math.sin(self.h) / (111320.0 * math.cos(math.radians(self.lat0)))
        return seg, off, kp, lat, lon


def _corner(d, x, y, dx, dy, L, col):
    d.line([(x, y), (x + dx * L, y)], fill=col, width=3)
    d.line([(x, y), (x, y + dy * L)], fill=col, width=3)


def card(img, track, t, reveal=1.0):
    """img: PIL RGB 1920x1080. reveal 0..1 = left-to-right wipe-in (no fade)."""
    if reveal <= 0: return img
    seg, off, kp, lat, lon = track.values(t)
    cw, chh = 470, 300 + (40 if track.tunnel else 0)
    x0, y0 = W - cw - 64, 60
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rectangle([x0, y0, x0 + cw, y0 + chh], fill=(8, 22, 48, 150), outline=CYAN + (70,), width=1)
    _corner(d, x0, y0, 1, 1, 34, CYAN + (230,))
    _corner(d, x0 + cw, y0 + chh, -1, -1, 34, CYAN + (230,))
    x, y = x0 + 28, y0 + 22
    if track.tunnel:
        d.ellipse([x, y + 5, x + 9, y + 14], fill=(255, 176, 64, 255))
        d.text((x + 16, y), "GNSS  NO SIGNAL", font=f_st, fill=GRAY + (255,))
        d.ellipse([x + 190, y + 5, x + 199, y + 14], fill=CYAN + (255,))
        d.text((x + 206, y), "TCPS  ACTIVE", font=f_st, fill=CYAN + (255,))
        y += 40
    d.text((x, y), "TCPS / NATIVE POSITION", font=f_lab, fill=CYAN + (255,)); y += 28
    d.text((x, y), f"TC-{seg:04d} + {off:6.2f} m", font=f_big, fill=WHITE + (255,)); y += 58
    d.line([(x, y), (x0 + cw - 28, y)], fill=CYAN + (90,), width=1); y += 14
    d.text((x, y), "KILOMETER POST", font=f_lab, fill=GRAY + (255,)); y += 25
    km, m = int(kp // 1000), kp % 1000
    d.text((x, y), f"KP {km}+{m:06.2f}", font=f_mid, fill=WHITE + (255,)); y += 48
    d.text((x, y), "WGS84 / LAT, LON", font=f_lab, fill=GRAY + (255,)); y += 25
    d.text((x, y), f"{lat:.6f}° N   {lon:.6f}° E", font=f_sml, fill=WHITE + (235,))
    if reveal < 1:
        cut = int(x0 - 2 + (cw + 4) * reveal)
        m_ = Image.new("L", (W, H), 0); ImageDraw.Draw(m_).rectangle([0, 0, cut, H], fill=255)
        a = Image.composite(lay.split()[3], Image.new("L", (W, H), 0), m_); lay.putalpha(a)
        if cut < x0 + cw:   # thin bright scan edge on the wipe
            ImageDraw.Draw(lay).line([(cut, y0), (cut, y0 + chh)], fill=CYAN + (255,), width=2)
    out = img.convert("RGBA"); out.alpha_composite(lay)
    return out.convert("RGB")
