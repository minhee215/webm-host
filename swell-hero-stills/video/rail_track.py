"""Rail geometry + camera-forward estimate for a forward-dolly shot, so ground graphics stick to the track.

model: rails are straight lines through a vanishing point VP. A ground point at depth Z sits on a rail
line at image distance r = K / Z from VP. With the camera dollying forward, Z(t) = Z0 - u*t, so
w = 1/r is linear in time:  w(t) = w0 - s*t.  We estimate s from tracked ground features.
"""
import cv2
import numpy as np

W, H = 1920, 1080


def read_frames(path, ss, ln, fps=24, pts="T"):
    """decode a segment exactly like the build does (same setpts/fps) -> list of BGR 1920x1080 frames"""
    import subprocess
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(ss), "-t", str(ln), "-i", path, "-vf",
                          f"setpts='({pts})/TB',scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={fps}",
                          "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    out = []
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        out.append(np.frombuffer(b, np.uint8).reshape(H, W, 3))
    return out


def cyan_mask(f, y0):
    b, g, r = [f[..., i].astype(int) for i in range(3)]
    m = ((b > 170) & (g > 150) & (r < 140) & (b - r > 70)).astype(np.uint8) * 255
    m[:y0] = 0
    return m


def rail_lines(f, y0=700, min_len=200):
    """Hough lines on cyan rail glow -> list of (x1,y1,x2,y2) with y2 > y1"""
    m = cyan_mask(f, y0)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    ls = cv2.HoughLinesP(m, 1, np.pi / 360, 120, minLineLength=min_len, maxLineGap=40)
    out = []
    if ls is None: return out
    for x1, y1, x2, y2 in ls.reshape(-1, 4).tolist():
        if y1 > y2: x1, y1, x2, y2 = x2, y2, x1, y1
        if abs(y2 - y1) < 30: continue
        out.append((x1, y1, x2, y2))
    return out


def intersect(l1, l2):
    x1, y1, x2, y2 = l1; x3, y3, x4, y4 = l2
    d = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(d) < 1e-6: return None
    px = ((x1 * y2 - y1 * x2) * (x3 - x4) - (x1 - x2) * (x3 * y4 - y3 * x4)) / d
    py = ((x1 * y2 - y1 * x2) * (y3 - y4) - (y1 - y2) * (x3 * y4 - y3 * x4)) / d
    return px, py


def forward_rate(frames, vp, region, step=1):
    """median d(1/r)/dt (per frame) of ground features in region=(x0,y0,x1,y1), r = dist to vp"""
    x0, y0, x1, y1 = region
    g0 = cv2.cvtColor(frames[0], cv2.COLOR_BGR2GRAY)
    mask = np.zeros_like(g0); mask[y0:y1, x0:x1] = 255
    pts = cv2.goodFeaturesToTrack(g0, 400, 0.01, 12, mask=mask)
    if pts is None: return 0.0
    tracks = [pts.reshape(-1, 2)]
    prev = g0; cur = pts
    alive = np.ones(len(pts), bool)
    for f in frames[1::step]:
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        nxt, st, _ = cv2.calcOpticalFlowPyrLK(prev, g, cur, None, winSize=(31, 31), maxLevel=4)
        alive &= st.reshape(-1).astype(bool)
        tracks.append(nxt.reshape(-1, 2)); prev = g; cur = nxt
    T = np.array(tracks)                       # frames x pts x 2
    r = np.hypot(T[..., 0] - vp[0], T[..., 1] - vp[1])
    w = 1.0 / np.maximum(r, 1)
    n = len(T)
    slopes = []
    for j in np.where(alive)[0]:
        # only use the first half of each track (before features leave the frame)
        k = n // 2
        a = np.polyfit(np.arange(k), w[:k, j], 1)[0]
        slopes.append(a)
    return float(np.median(slopes)) / step if slopes else 0.0
