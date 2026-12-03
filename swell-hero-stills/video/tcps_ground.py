"""Tunnel + station on-track TCPS graphics (ground-locked via per-frame homography)."""
import numpy as np
import cv2
from PIL import Image, ImageDraw
import ground_overlay as G
from rail_track import read_frames

W, H = 1920, 1080


def win(t, a, b):
    x = min(1.0, max(0.0, (t - a) / (b - a))); return x * x * (3 - 2 * x)


class Tunnel:
    """reference = last frame. left rail (450,690)-(1000,1080), right rail (616,690)-(1919,838)"""
    def __init__(self, path, ss, ln, pts):
        self.fr = read_frames(path, ss, ln, pts=pts)
        yy, xx = np.mgrid[0:H, 0:W]
        m = (yy > 720) & (xx > 380) & (yy > 690 + (xx - 616) * 0.1136 + 18)
        self.Hs = G.ground_homographies(self.fr, (m * 255).astype(np.uint8))
        self.L = ((450, 690), (1000, 1080)); self.R = ((616, 690), (1919, 838))
        # choose the anchor so it reaches the bottom of frame ~0.15 s before the segment ends
        k = max(0, len(self.fr) - 1 - 4)
        best, by = None, 1e9
        for y in np.linspace(900, 2400, 600):
            p = self.on_rail(self.L, y)
            q = G.proj(self.Hs[k], [p])[0]
            if abs(q[1] - 1060) < by: by, best = abs(q[1] - 1060), p
        self.anchor = best

    @staticmethod
    def on_rail(line, y):
        (x1, y1), (x2, y2) = line
        return (x1 + (y - y1) * (x2 - x1) / (y2 - y1), y)

    def draw(self, img, f, t, seg_next):
        Hm = self.Hs[min(f, len(self.Hs) - 1)]
        a = self.anchor
        r = self.on_rail(self.R, a[1])
        pa, pr = G.proj(Hm, [a, r])
        Lt = Image.new("L", (W, H), 0); d = ImageDraw.Draw(Lt)
        box = Image.new("RGBA", (W, H), (0, 0, 0, 0)); db = ImageDraw.Draw(box)
        on = win(t, 0.2, 0.5)
        if on > 0 and -50 < pa[1] < H - 6:
            d.line([pa, G.lerp(pa, pr, on)], fill=int(150 * on), width=2)          # segment boundary across the track
            sz = max(10, min(60, (pa[1] - 660) * 0.14))
            G.ring(d, pa, sz, int(255 * on))
            up = 70 + (pa[1] - 690) * 0.25
            G.pin_label(db, db, pa, [("TC ANCHOR", G.f_lab_s), (f"TC-{seg_next:04d}", G.f_lab)],
                        up=up, dx=-60, alpha=on)
        out = G.add_light(img, Lt, 0.9)
        o = out.convert("RGBA"); o.alpha_composite(box)
        return o.convert("RGB")


class Station:
    """reference = last frame (train stopped). train-track rails: L (765,800)-(1008,950), R (1300,800)-(1862,950)"""
    def __init__(self, path, ss, ln, pts="T"):
        self.fr = read_frames(path, ss, ln, pts=pts)
        yy, xx = np.mgrid[0:H, 0:W]
        m = (yy > 830) & (xx > 380) & (yy > 800 + (xx - 1300) / 3.75 + 12)
        self.Hs = G.ground_homographies(self.fr, (m * 255).astype(np.uint8))
        self.L0, self.L1 = (765, 800), (1008, 950)
        self.R0, self.R1 = (1300, 800), (1862, 950)

    def draw(self, img, f, t, d_m):
        Hm = self.Hs[min(f, len(self.Hs) - 1)]
        L0, L1, R0, R1 = G.proj(Hm, [self.L0, self.L1, self.R0, self.R1])
        Lt = Image.new("L", (W, H), 0); d = ImageDraw.Draw(Lt)
        box = Image.new("RGBA", (W, H), (0, 0, 0, 0)); db = ImageDraw.Draw(box)
        g = win(t, 0.3, 1.0)                       # rails draw on from the near boundary
        if g > 0:
            fill = Image.new("L", (W, H), 0)
            ImageDraw.Draw(fill).polygon([L1, R1, G.lerp(R1, R0, g), G.lerp(L1, L0, g)], fill=int(22 * g))
            Lt = Image.fromarray(np.maximum(np.asarray(Lt), np.asarray(fill))); d = ImageDraw.Draw(Lt)
            G.dashed(d, L1, G.lerp(L1, L0, g), 230, 3, n=16)
            G.dashed(d, R1, G.lerp(R1, R0, g), 230, 3, n=16)
            d.line([L1, R1], fill=200, width=3)
            if g >= 1: d.line([L0, R0], fill=200, width=3)
            # a few faint cross ties (grid) inside the segment
            for k in range(1, 6):
                u = k / 6
                if u < g:
                    d.line([G.lerp(L1, L0, u), G.lerp(R1, R0, u)], fill=55, width=1)
        p = win(t, 0.9, 1.3)
        if p > 0:
            G.ring(d, L1, 34, int(255 * p)); G.ring(d, R0, 22, int(255 * p))
            G.pin_label(db, db, L1, [("TC ANCHOR", G.f_lab_s), ("TC-0837", G.f_lab)], up=150, dx=-40, alpha=p)
            G.pin_label(db, db, R0, [("TC ANCHOR", G.f_lab_s), ("TC-0838", G.f_lab)], up=95, dx=30, alpha=p)
        q = win(t, 1.2, 1.6)
        if q > 0:
            cx = (L0[0] + L1[0] + R0[0] + R1[0]) / 4; cy = (L0[1] + L1[1] + R0[1] + R1[1]) / 4
            a = int(255 * q)
            s1 = f"d = {d_m:6.2f} m"; s2 = "SEGMENT  TC-0837"
            w1 = db.textlength(s1, font=G.f_num); w2 = db.textlength(s2, font=G.f_seg)
            db.text((cx - w1 / 2, cy - 30), s1, font=G.f_num, fill=(238, 246, 252, a))
            db.text((cx - w2 / 2, cy + 10), s2, font=G.f_seg, fill=(150, 225, 250, a))
        out = G.add_light(img, Lt, 0.85)
        o = out.convert("RGBA"); o.alpha_composite(box)
        return o.convert("RGB")
