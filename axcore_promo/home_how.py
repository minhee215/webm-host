"""Homepage cuts how1-how4: four stretches of the film re-rendered for the homepage at 6:5 (1440 x 1200), 30 fps,
no letterbox, no subtitles, no sound. Same length and the same motion as the film's cuts the client sent
(how1-how4.mp4, 23.976 fps, matched frame by frame against the segment renders); the scene inside the old 21:9
band is laid out again for the taller frame: page elements moved apart vertically, the cameras re-aimed, panels
stacked, the live plates seen full height.
  how1   upload page: one pull-back from very close on the stepper's dot onto the page (open_page; the edit's
         close shot and cut taken out), then seg_axpoint 89-147
  how2   seg_axpoint 147-272: the work-flow graph, '진단 결과 보기', the blue AX diagnosis (the edit stays on it)
  how3   seg_wsapp 124-175, then (the edit skips 6 frames) 182-291 at x0.80: the AXCORE node and the
         '사내 시스템' / '외부 SaaS' panels
  how4   seg_axpoint 373-452 + seg_wsapp 0-95 on retime_34b's clock: the ceiling feature cards switched on, the AI
         workspace coming down into the AXCORE app
Every output frame is rendered at its own (fractional) film time - no frame blending.
Usage: python3 home_how.py <how1|how2|how3|how4> <out.mp4> [width=1440] [first last]
"""
import math
import subprocess
import sys

import numpy as np
import skia

import engine as E
import seg_axpoint as A
import trans_axp as T
import seg_wsapp as WA
import seg_wsfront as WF
import seg_connect2 as K
import retime_34b as RB
from engine import R, BLUE, INK, STEEL, STEEL_200, STEEL_400, WHITE, lerp, prog, clamp, e_io_cubic, e_io_sine, \
    e_out_cubic, paint_fill, paint_stroke, rrect, rrect_stroke, text, text_w, icon, poly, line, radial

W, H = E.W, E.H
WIN = R(312, 0, 1296, 1080)          # the 6:5 window on the 1920 x 1080 screen every scene draws to
OUT_W, OUT_H = 1440, 1200
FPS_IN = 24000 / 1001
FPS_OUT = 30


# ================================================================ pages (seg_axpoint part A), laid out for 6:5
# page coordinates as before; the nav stays at y 181, the upload box is taller, the work flow's rows move apart,
# the cameras are re-aimed for the narrower frame (same keys in time, same eases).
A.BOX = R(420, 420, 1080, 400)
ROW_Y = {290: 330, 460: 625, 630: 920}
LEG_DY = 1140 - 776
A.DIAG_BTN = R(1454, 1222, 214, 50)
CHIP_R = 1700                        # the company chip's right edge (the frame is narrower)
A.CAM_DOCS = [(31.00, 935, 560, 1.02), (34.10, 990, 585, 1.10), (35.00, 962, 735, 0.835),
              (36.90, 970, 745, 0.855)]
RC, RR = (960, 690), 236
A.CAM_DIAG = [(36.80, 960, 575, 1.00), (40.10, 948, 580, 1.085)]

_node_rect = A.node_rect


def node_rect6(j):
    r = _node_rect(j)
    cx = 965 + (r.centerX() - 965) * 0.95          # columns a little closer (the frame is narrower)
    return r.makeOffset(cx - r.centerX(), ROW_Y[int(A.NODES[j][4])] - A.NODES[j][4])


A.node_rect = node_rect6


def light_bg6(c):
    c.drawRect(R(-2000, -2000, W + 4000, H + 4000), paint_fill(WHITE))
    sh = skia.GradientShader.MakeLinear([skia.Point(0, 700), skia.Point(0, 1420)],
                                        [E.colint("#FFFFFF", 0.0), E.colint("#E8EBFF", 1.0)])
    c.drawRect(R(-2000, 700, W + 4000, 720), skia.Paint(Shader=sh))
    c.drawRect(R(-2000, 1420, W + 4000, 2000), paint_fill("#E8EBFF"))
    radial(c, 420, 1330, 760, "#E4DAFF", 0.55, blend=skia.BlendMode.kSrcOver)
    radial(c, 1520, 1300, 760, "#D8E4FF", 0.6, blend=skia.BlendMode.kSrcOver)


A.light_bg = light_bg6


def nav6(c, t, a, cur):
    """seg_axpoint.nav with the company chip brought in to the narrower frame."""
    if a <= 0.003:
        return
    if cur >= 0:
        x0, step = 960 - 2 * 128, 128
        for i, lab in enumerate(A.STEPS):
            x = x0 + i * step
            on, done = i == cur, i < cur
            colr = BLUE if on else (INK if done else STEEL_400)
            dx = x - text_w(lab, 13, "SemiBold") / 2 - 12
            c.drawCircle(dx, 181, 7.5, paint_fill(BLUE if (on or done) else "#D9DEE7", a))
            if done:
                icon(c, "check", dx, 181, 9, WHITE, a, 1.8)
            text(c, lab, x + 2, 186, 13, "SemiBold" if on else "Medium", colr, a, "center")
            if i < 4:
                text(c, "›", x + step / 2, 186, 13, "Medium", STEEL_200, a, "center")
    k = clamp((t - 30.95) / 0.4)
    if k > 0:
        tw = text_w(A.COMPANY, 14, "SemiBold")
        r = R(CHIP_R - tw - 52, 164, tw + 52, 34)
        rrect(c, r, 17, WHITE, a * k)
        rrect_stroke(c, r, 17, A.LINE, a * k, 1.2)
        c.drawCircle(r.left() + 18, r.centerY(), 8, paint_fill("#E6EEFF", a * k))
        text(c, A.COMPANY, r.left() + 34, r.centerY() + 5, 14, "SemiBold", INK, a * k)


A.nav = nav6


def docs6(c, t, dx_head=0.0, dx_box=0.0, a_in=1.0, bg=True):
    """seg_axpoint.docs for the taller box: the drop-zone message centred in it, the send cursor and the file
    stack coming in from below right of it."""
    BOX = A.BOX
    c.save()
    A.apply_cam(c, A.CAM_DOCS, t)
    if bg:
        A.light_bg(c)
    o = e_io_cubic(prog(t, A.GRAPH0, 0.7))
    lp = skia.Paint()
    lp.setAlphaf(clamp(a_in))
    c.saveLayer(None, lp)
    c.save()
    c.translate(dx_head, 0)
    A.nav(c, t, 1.0, 0 if t < A.GRAPH0 + 0.05 else 1)
    ha = 1 - e_io_cubic(prog(t, A.GRAPH0 - 0.05, 0.4))
    if ha > 0:
        A.mixed(c, [(A.COMPANY, "g"), (" 자료를 올려 주세요", None)], 960, 318, 38, "Bold", ha, "center")
        text(c, "문서 · 엑셀 · PDF · 한글 파일을 그대로 올리면 AI가 읽고 분류해요", 960, 362, 18, "Medium", STEEL,
             ha, "center")
    c.restore()
    c.save()
    c.translate(dx_box, 0)
    ba = 1 - o
    if ba > 0.003:
        A.blur_layer(c, 10 * o, ba)
        dz = e_io_sine(prog(t, A.DRAG0 + 0.35, 0.35)) * (1 - e_io_sine(prog(t, A.DROP, 0.4)))
        if dz > 0:
            c.drawRect(R(-2000, -2000, W + 4000, H + 4000), paint_fill("#5A6A90", 0.07 * dz))
        rrect(c, BOX.makeOffset(0, 10), 26, "#3A55B8", 0.10, blur=22)
        rrect(c, BOX, 24, WHITE, 1.0)
        sh = skia.GradientShader.MakeLinear([skia.Point(BOX.left(), 0), skia.Point(BOX.right(), 0)],
                                            [E.colint(BLUE, 0.9), E.colint(A.VIOLET, 0.9)])
        c.drawRRect(skia.RRect.MakeRectXY(BOX, 24, 24),
                    skia.Paint(AntiAlias=True, Shader=sh, Style=skia.Paint.kStroke_Style, StrokeWidth=1.8))
        n = sum(len(s) for s, _ in A.PROMPT)
        k = int(clamp((t - A.PROMPT0) / A.PROMPT_D) * n) if t >= A.PROMPT0 else 0
        py = BOX.top() + 150
        x, done = BOX.left() + 28, 0
        for s, kind in A.PROMPT:
            part = s[:max(0, k - done)]
            done += len(s)
            if not part:
                break
            x += A.gtext(c, part, x, py, 21, "SemiBold", 1.0) if kind == "g" else \
                text(c, part, x, py, 21, "Medium", INK, 1.0)
        if k == 0:
            text(c, "요청할 내용을 입력해 주세요", BOX.left() + 28, py, 21, "Medium", STEEL_400, 1.0 - dz)
        elif t < A.SEND and int(t * 2.4) % 2 == 0:
            c.drawLine(x + 2, py - 17, x + 2, py + 6, paint_stroke(BLUE, 1.0, 1.8))
        text(c, "+", BOX.left() + 30, BOX.bottom() - 24, 26, "Light", STEEL, 1.0)
        if dz > 0:
            rrect(c, BOX.makeInset(6, 6), 20, "#F3F6FF", dz)
            p_ = paint_stroke(BLUE, 0.8 * dz, 1.6)
            p_.setPathEffect(skia.DashPathEffect.Make([9, 7], 0))
            c.drawRRect(skia.RRect.MakeRectXY(BOX.makeInset(6, 6), 20, 20), p_)
            cy = BOX.centerY()
            icon(c, "scan", 960, cy - 58, 34, BLUE, dz)
            text(c, "AI가 파일을 분석해 진단에 활용해요", 960, cy + 8, 22, "Bold", INK, dz, "center")
            text(c, "한 번 올리면 이후 진단과 과제 도출에 계속 쓰여요", 960, cy + 40, 15, "Medium", STEEL, dz,
                 "center")
        sk = clamp((t - (A.PROMPT0 + A.PROMPT_D)) / 0.15)
        sx, sy = BOX.right() - 44, BOX.bottom() - 38
        press = math.sin(math.pi * prog(t, A.SEND - 0.05, 0.22))
        c.drawCircle(sx, sy, 22 * (1 - 0.08 * press), paint_fill("#D9DEE7" if sk <= 0 else BLUE))
        up = paint_stroke(WHITE, 1.0, 2.3)
        c.drawLine(sx, sy + 8, sx, sy - 8, up)
        c.drawPath(poly([(sx - 6.5, sy - 1), (sx, sy - 8), (sx + 6.5, sy - 1)]), up)
        A.ripple(c, sx, sy, t, A.SEND, BLUE, 50)
        if A.SEND - 0.65 < t < A.SEND + 0.2:
            cq = e_io_cubic(prog(t, A.SEND - 0.65, 0.58))
            A.cursor(c, lerp(sx - 300, sx + 4, cq), lerp(sy + 110, sy + 4, cq), 1.0, press)
        c.restore()
    xs = A.row_xs()
    if t > A.GRAPH0:
        graph6(c, t)
    clip = o <= 0
    if clip:
        c.save()
        c.clipRRect(skia.RRect.MakeRectXY(BOX.makeInset(2, 2), 22, 22), skia.ClipOp.kIntersect, True)
    for i in range(len(A.FILES)):
        k = e_io_sine(prog(t, A.CHIP0 + i * 0.08, 0.5))
        if k <= 0:
            continue
        rx, ry = xs[i] - 24 * (1 - k), BOX.top() + 22
        inside = xs[i] + A.chip_w(i) <= BOX.right() - 24
        if o <= 0:
            A.file_chip(c, i, rx, ry, k)
            continue
        rx = min(rx, BOX.right() - 24 - A.chip_w(i))
        m = e_io_cubic(prog(t, A.GRAPH0 + i * 0.06, 0.9))
        nr = A.node_rect(A.FILE_NODE[i])
        x, y = lerp(rx, nr.left(), m), lerp(ry, nr.top(), m) - 40 * math.sin(math.pi * m)
        if m < 1:
            A.file_chip(c, i, x, y, (1.0 - m) * (1.0 if inside else o), lerp(1.0, 0.8, m))
    if clip:
        c.restore()
    drag_stack6(c, t)
    c.restore()
    k2, dy, _ = A.blur_in(t, A.GRAPH0 + 0.3, 0.6)
    A.mixed(c, [("자료 33건을 ", None), ("업무 흐름", "g"), ("으로 정리했어요", None)], 960, 254 + dy, 34, "Bold",
            k2, "center")
    c.restore()
    c.restore()


A.docs = docs6


def drag_stack6(c, t):
    q = e_io_cubic(prog(t, A.DRAG0, A.DROP - A.DRAG0))
    out = e_io_sine(prog(t, A.DROP, 0.35))
    a = clamp((t - A.DRAG0) / 0.12) * (1 - out)
    if a <= 0.003:
        return
    x = lerp(1640, 1205, q) - 200 * out
    y = lerp(860, 404, q) - 10 * out
    s_ = lerp(1.0, 0.92, q) * (1 - 0.25 * out)
    c.save()
    c.translate(x, y)
    c.scale(s_, s_)
    c.rotate(lerp(4, 0, q))
    rows = [0, 1, 2, 3, 4, 6]
    for j, i in enumerate(rows):
        letter, colr, name, meta = A.FILES[i]
        r = R(j * 3, j * 34, 250, 32)
        rrect(c, r.makeOffset(0, 3), 8, "#3A55B8", 0.10 * a, blur=6)
        rrect(c, r, 8, WHITE, 0.96 * a)
        rrect(c, R(r.left() + 8, r.top() + 6, 20, 20), 5, colr, a)
        text(c, letter, r.left() + 18, r.top() + 21, 11, "Bold", WHITE, a, "center")
        text(c, name, r.left() + 36, r.top() + 21, 13, "SemiBold", INK, a)
    bx, by = 262, len(rows) * 34 + 6
    c.drawCircle(bx, by, 17, paint_fill("#E5484D", a))
    text(c, "33", bx, by + 6, 15, "Bold", WHITE, a, "center")
    c.restore()
    A.cursor(c, x + 196 * s_, y + (len(rows) * 34 - 26) * s_,
             clamp((t - A.DRAG0) / 0.12) * (1 - clamp((t - A.DROP - 0.1) / 0.2)))


def graph6(c, t):
    """seg_axpoint.graph with the rows apart (node_rect6) and the legend / finding / button under them."""
    GRAPH0 = A.GRAPH0
    for e in A.EDGES:
        a, b = e[0], e[1]
        kind = e[2] if len(e) > 2 else ""
        g = e_io_sine(prog(t, max(A.node_time(a), A.node_time(b)) + 0.2, 0.6))
        if g <= 0:
            continue
        pth = A.edge_path(a, b)
        colr = "#E5484D" if kind == "r" else "#4D7BEA"
        p = paint_stroke(colr, 0.9, 1.6)
        if kind in ("d", "r"):
            p.setPathEffect(skia.DashPathEffect.Make([7, 6], 0))
        meas = skia.PathMeasure(pth, False)
        seg = skia.Path()
        meas.getSegment(0, meas.getLength() * g, seg, True)
        c.drawPath(seg, p)
        if g >= 1:
            pos, tan_ = meas.getPosTan(meas.getLength())
            ang = math.atan2(tan_.fY, tan_.fX)
            ex, ey = pos.fX, pos.fY
            c.drawPath(poly([(ex - 8 * math.cos(ang) - 4 * math.sin(ang), ey - 8 * math.sin(ang) + 4 * math.cos(ang)),
                             (ex, ey),
                             (ex - 8 * math.cos(ang) + 4 * math.sin(ang), ey - 8 * math.sin(ang) - 4 * math.cos(ang))]),
                       paint_stroke(colr, 0.9, 1.6))
        if kind != "r":
            E.pulse(c, pth, ((t - GRAPH0 - 0.5) * 0.7 + a * 0.17) % 1.0 if t > GRAPH0 + 0.5 else 0, BLUE, 0.8, 6,
                    0.18)
    for j, (title, cat, docs_, x, y) in enumerate(A.NODES):
        k, dy, bl = A.blur_in(t, A.node_time(j), 0.6)
        if k <= 0:
            continue
        r = A.node_rect(j).makeOffset(0, dy)
        broken = j in A.BROKEN
        flag = e_io_sine(prog(t, GRAPH0 + 1.4, 0.6)) if broken else 0.0
        A.blur_layer(c, bl, k)
        rrect(c, r.makeOffset(0, 4), 12, "#3A55B8", 0.06, blur=8)
        rrect(c, r, 12, A.colint_mix(WHITE, "#FDECEE", flag), 1.0)
        rrect_stroke(c, r, 12, A.colint_mix(A.CAT_COL[cat], "#E5484D", flag), 1.0, 1.6)
        text(c, title, r.left() + 14, r.top() + 27, 15, "Bold", INK, 1.0)
        x_ = r.left() + 14
        for d in docs_:
            x_ += A.chip(c, d, x_, r.top() + 40, 10, STEEL, "#F0F2F6", 1.0, w="Medium", h=20, pad=7) + 5
        if broken:
            text(c, "기록 끊김", r.right() - 12, r.top() + 27, 12, "Bold", "#E5484D", flag, "right")
            text(c, "문서 없음", r.left() + 14, r.top() + 55, 11, "Medium", "#E5484D", flag)
            q = prog(t, GRAPH0 + 1.4, 0.9)
            if 0 < q < 1:
                rrect_stroke(c, r.makeOutset(14 * q, 14 * q), 14, "#E5484D", 0.6 * (1 - q), 2.0)
        c.restore()
    k, dy, _ = A.blur_in(t, GRAPH0 + 1.35, 0.6)
    if k > 0:
        items = list(A.CAT_COL.items()) + [("기록 끊김 2곳", "#E5484D")]
        tw = sum(text_w(n, 13, "Medium") + 34 for n, _ in items)
        x = 960 - tw / 2
        for n, colr in items:
            rrect_stroke(c, R(x, 776 + LEG_DY + dy, 16, 10), 4, colr, k, 1.6)
            x += 22 + text(c, n, x + 22, 786 + LEG_DY + dy, 13, "SemiBold" if colr == "#E5484D" else "Medium",
                           "#E5484D" if colr == "#E5484D" else STEEL, k) + 12
        text(c, "표준 대비 기록 미확인 업무 26건  ·  설비 점검 · 견적 산출 기록이 끊겨 있어요", 960, 816 + LEG_DY + dy,
             14, "Medium", STEEL, k, "center")
    kb = e_io_sine(prog(t, GRAPH0 + 1.6, 0.5))
    if kb > 0:
        press = math.sin(math.pi * prog(t, A.CLICK_DIAG - 0.05, 0.22))
        b = A.DIAG_BTN
        c.save()
        c.translate(b.centerX(), b.centerY())
        c.scale(1 - 0.05 * press, 1 - 0.05 * press)
        c.translate(-b.centerX(), -b.centerY())
        rrect(c, b.makeOffset(0, 6), 14, BLUE, 0.25 * kb, blur=12)
        rrect(c, b, 14, BLUE, kb)
        text(c, "진단 결과 보기  →", b.centerX(), b.centerY() + 6, 17, "Bold", WHITE, kb, "center")
        c.restore()
        A.ripple(c, b.centerX(), b.centerY(), t, A.CLICK_DIAG, WHITE, 80)
        cq = e_io_cubic(prog(t, A.CLICK_DIAG - 0.38, 0.34))
        ca = clamp((t - (A.CLICK_DIAG - 0.4)) / 0.1)
        A.cursor(c, lerp(1690, b.centerX() + 30, cq), lerp(1070, b.centerY() + 6, cq), ca, press)


A.graph = graph6


def axis_pt(i, r):
    a = math.radians(-90 + 72 * i)
    return RC[0] + r * math.cos(a), RC[1] + r * math.sin(a)


def diag6(c, t):
    """seg_axpoint.diag stacked for 6:5: the AX index (left) and the area bars (right) along the top, the radar
    under them, larger."""
    c.save()
    A.apply_cam(c, A.CAM_DIAG, t)
    c.drawRect(R(-2000, -2000, W + 4000, H + 4000), paint_fill(BLUE))
    radial(c, RC[0], RC[1], 900, "#2C72FF", 0.55, blend=skia.BlendMode.kSrcOver)
    m = e_io_cubic(prog(t, A.MORPH0, 0.7))
    g = e_io_sine(prog(t, A.T_DIAG + 0.1, 0.8))
    for ring, al in ((1 / 3, 0.32), (2 / 3, 0.40), (1.0, 0.6)):
        c.drawPath(A.ring_path(RC[0], RC[1], RR * ring, m), paint_stroke(WHITE, al * g, 1.3))
    sp = e_io_sine(prog(t, A.MORPH0 + 0.3, 0.6))
    for i in range(5):
        line(c, poly([RC, axis_pt(i, RR)]), WHITE, 0.30, 1.0, (0, sp))
    lx = lerp(-200, 2200, e_io_sine(prog(t, A.T_DIAG + 0.3, 1.2)))
    c.drawLine(-200, RC[1], lx, RC[1], paint_stroke(WHITE, 0.85, 1.6))
    if t > A.POLY0 - 0.01:
        vals = []
        for i, (_, v) in enumerate(A.AXES):
            k = e_io_cubic(prog(t, A.POLY0 + i * 0.08, 0.8))
            vals.append(axis_pt(i, RR * v / 70.0 * k))
        pg = poly(vals, True)
        c.drawPath(pg, paint_fill(WHITE, 0.22))
        c.drawPath(pg, paint_stroke(WHITE, 1.0, 3.0))
        for i, (x, y) in enumerate(vals):
            k = e_io_sine(prog(t, A.POLY0 + 0.45 + i * 0.08, 0.5))
            A.diamond(c, x, y, 7 * k, WHITE, 1.0)
    A.diamond(c, RC[0], RC[1], 22, WHITE, 1.0)
    for i, (name, v) in enumerate(A.AXES):
        k = e_io_sine(prog(t, A.T_DIAG + 0.4 + i * 0.1, 0.7))
        x, y = axis_pt(i, RR + 34)
        al = "center" if i == 0 else ("left" if i in (1, 2) else "right")
        y += {0: -8, 1: 6, 2: 22, 3: 22, 4: 6}[i]
        num = v * clamp(prog(t, A.POLY0 + i * 0.08, 0.8))
        text(c, name if t < A.POLY0 else "%s  %.1f" % (name, num), x, y, 18, "Bold", WHITE, k, al)
    LX, TY = 440, 190
    k, dy, bl = A.blur_in(t, A.T_DIAG + 0.6, 0.7)
    text(c, "AX 진단 결과", LX, TY + dy, 17, "SemiBold", WHITE, 0.75 * k)
    text(c, "%.1f" % max(0.0, 43.1 * e_io_sine(prog(t, A.POLY0, 1.1))), LX - 2, TY + 66 + dy, 62, "Bold", WHITE, k)
    text(c, "AX 지수  ·  2단계 데이터화", LX, TY + 100 + dy, 16, "SemiBold", WHITE, 0.85 * k)
    lo = min(range(5), key=lambda i: A.AXES[i][1])
    k, dy, _ = A.blur_in(t, A.POLY0 + 0.2, 0.7)
    BX = 1000
    text(c, "영역별 진단", BX, TY + dy, 17, "SemiBold", WHITE, 0.75 * k)
    for i, (name, v) in enumerate(A.AXES):
        yy = TY + 42 + i * 38 + dy
        text(c, name, BX, yy + 6, 16, "SemiBold", WHITE, k)
        bb = R(BX + 132, yy - 4, 230, 7)
        rrect(c, bb, 3.5, WHITE, 0.22 * k)
        gg = e_io_cubic(prog(t, A.POLY0 + 0.3 + i * 0.08, 0.9))
        rrect(c, R(bb.left(), bb.top(), bb.width() * v / 70 * gg, 7), 3.5, A.ORANGE if i == lo else WHITE, k)
        text(c, "%.1f" % (v * gg), BX + 462, yy + 6, 16, "Bold", A.ORANGE if i == lo else WHITE, k, "right")
    c.restore()


A.diag = diag6


def pages(c, t):
    """Part A from the upload page on: docs, the cross-blur into the diagnosis, which the edit stays on."""
    if t < A.T_DIAG:
        A.docs(c, t)
    elif t < A.T_DIAG + A.XB:
        A.xblur(c, t, A.T_DIAG, A.XB, A.docs, A.diag)
    else:
        A.diag(c, t)


def stepper_close(c, z):
    """how1's first five frames (the edit's own shot): the white upload page very close on the stepper's dot."""
    tp = T.page_t(0)
    dsx, dsy, _ = T.dot_screen(tp)
    c.save()
    c.translate(T.MID[0], T.MID[1])
    c.scale(z, z)
    c.translate(-dsx, -dsy)
    A.docs(c, tp)
    c.restore()


# ================================================================ ceiling cards, workspace, app (how4) for 6:5
# The ceiling UI stays flush with the plate's ceiling (same vanishing point and lens) but is smaller and starts
# nearer the top of the now full-height frame, so the five cards that switch on are all inside the narrower frame;
# the workspace they turn into is two columns by three rows (it was three by two).
import seg_maiworks as M

WS_UW, WS_UH = 1510.0, 940.0
A.UW, A.UH = WS_UW, WS_UH
A.WS_RECTS = {2: R(0, 190, 740, 230), 4: R(770, 190, 740, 230), 3: R(0, 450, 740, 230),
              1: R(770, 450, 740, 230), 5: R(0, 710, 740, 230), "chat": R(770, 710, 740, 230)}
GRID_U0 = (WS_UW - (4 * A.MW + 3 * A.MG)) / 2            # the 4 x 2 card grid, centred over the workspace
SLOT = {0: (0, 0), 1: (1, 0), 2: (2, 0), 7: (3, 0), 5: (0, 1), 3: (1, 1), 4: (2, 1), 6: (3, 1)}
PX_PER_U = 0.84 * 2520.0 / 2280.0                          # plane units -> px along the near edge
NEAR_L = (960.0 - (4 * A.MW + 3 * A.MG) / 2 * PX_PER_U, 40.0)   # where the grid's near-left corner sits on screen


def mod_rect6(i):
    col, row = SLOT[i]
    return R(GRID_U0 + col * (A.MW + A.MG), row * (A.MH + A.MG), A.MW, A.MH)


A.mod_rect = mod_rect6


def plane_h6():
    pp = np.array([W / 2, H / 2])
    f = A.F_LENS
    Kc = np.array([[f, 0, pp[0]], [0, f, pp[1]], [0, 0, 1.0]])
    Ki = np.linalg.inv(Kc)
    e1 = np.array([1.0, 0.0, 0.0])
    rd = Ki @ np.array([*A.VP_D, 1.0])
    rd -= e1 * np.dot(rd, e1)
    e2 = rd / np.linalg.norm(rd)
    P0 = Ki @ np.array([*NEAR_L, 1.0])
    sc = PX_PER_U / f
    Hm = Kc @ np.column_stack([sc * e1, sc * e2, P0])
    return Hm @ np.array([[1.0, 0, -GRID_U0], [0, 1.0, 0], [0, 0, 1.0]])   # u = 0 is the workspace's left edge


A._plane_h = plane_h6
A._PM.clear()

_caption = A.caption
CAP_DX, CAP_DY = WIN.left() + 76 - 96, 88


def caption6(c, t):
    c.save()
    c.translate(CAP_DX, CAP_DY)
    _caption(c, t)
    c.restore()


A.caption = caption6

# the UI facing the lens (seg_wsfront) and its place in the app page
FQ_W = 1120.0
FQ_H = FQ_W * WS_UH / WS_UW
WF.UI_W, WF.UI_H = FQ_W, FQ_H
WF.UI_L, WF.UI_B = 960.0 - FQ_W / 2, 540.0 + FQ_H / 2 - 10
SIDE_X = WIN.left()
MAIN_X = SIDE_X + M.SIDE_W + 34
WA.WS_RECT = R(MAIN_X, 252, WIN.right() - 34 - MAIN_X, (WIN.right() - 34 - MAIN_X) * WS_UH / WS_UW)


def sidebar6(c):
    c.drawRect(R(SIDE_X - 400, 0, M.SIDE_W + 400, H), paint_fill("#F6F7FA"))
    c.save()
    c.translate(SIDE_X, -70)
    WA.sidebar(c)
    c.restore()
    c.drawRect(R(SIDE_X + M.SIDE_W - 0.6, 0, 1.2, H), paint_fill("#E6E8EE"))


def app6(c):
    c.drawRect(R(0, 0, W, H), paint_fill("#F7F9FC"))
    sidebar6(c)
    x0 = MAIN_X + 10
    text(c, "주요 정보", x0, 166, 28, "Bold", INK, 1.0)
    text(c, "10월 29일 목요일", x0 + E.text_w("주요 정보", 28, "Bold") + 14, 165, 16, "Medium", STEEL_400, 1.0)
    br = R(MAIN_X, 186, WA.WS_RECT.width(), 50)
    rrect(c, br, 14, "#EAF0FD", 1.0)
    rrect_stroke(c, br, 14, "#DCE5FB", 1.0, 1.0)
    icon(c, "db", br.left() + 28, br.centerY(), 18, BLUE, 1.0, 1.6)
    t1 = "홍길동 님, 좋은 오후예요"
    text(c, t1, br.left() + 54, br.centerY() + 6, 17, "Bold", INK, 1.0)
    text(c, "10:29 브리핑 · 2가지", br.left() + 70 + E.text_w(t1, 17, "Bold"), br.centerY() + 6, 15, "Medium",
         STEEL, 1.0)
    text(c, "펼치기  ⌄", br.right() - 24, br.centerY() + 6, 15, "Medium", "#2B3342", 1.0, "right")
    icon(c, "gear", br.right() - 118, br.centerY(), 16, STEEL, 1.0, 1.5)


WA.app = app6
TITLE_Y = WA.WS_RECT.bottom() + 74


def scene6(c, t):
    """seg_wsapp.scene with the app laid out for 6:5 (the title under the workspace, right-aligned)."""
    u = e_io_cubic(prog(t, WF.DOWN0, WF.DOWN_D))
    x = e_io_sine(prog(t, WA.APP0, WA.APP_D))
    q0 = K.ui_quad_ceiling()
    qf = [(lerp(a[0], b[0], u), lerp(a[1], b[1], u)) for a, b in zip(q0, WF.front_quad())]
    q = [(lerp(a[0], b[0], x), lerp(a[1], b[1], x)) for a, b in zip(qf, WA.rect_quad(WA.WS_RECT))]
    if x < 1:
        img = A.plate("ceiling", t)
        if img is not None:
            fx, fy = sum(p[0] for p in q0) / 4, sum(p[1] for p in q0) / 4
            z = 1.0 + 0.10 * u
            p = skia.Paint(AntiAlias=True)
            bl = 14 * u
            if bl > 0.05:
                p.setImageFilter(skia.ImageFilters.Blur(bl, bl, skia.TileMode.kClamp))
            c.save()
            c.translate(fx, fy)
            c.scale(z, z)
            c.translate(-fx, -fy)
            c.drawImageRect(img, R(0, 0, W, H), E.SAMP, p)
            c.restore()
            c.drawRect(R(0, 0, W, H), paint_fill("#EAF2FF", 0.22 * u))
    if x > 0:
        lp = skia.Paint()
        lp.setAlphaf(x)
        c.saveLayer(None, lp)
        WA.app(c)
        c.restore()
    WA.workspace(c, t, q, lerp(0.92, 1.0, x))
    k = 1 - x
    if k > 0:
        lp = skia.Paint()
        lp.setAlphaf(k)
        c.saveLayer(None, lp)
        A.caption(c, t)
        c.restore()
    kr = x
    if kr > 0.003:
        dy = 10 * (1 - x)
        text(c, "우리 회사에 맞게 구성된", WA.WS_RECT.right(), TITLE_Y + dy, 24, "SemiBold", "#1B2333", kr, "right")
        text(c, "AI 워크스페이스", WA.WS_RECT.right(), TITLE_Y + 56 + dy, 46, "Bold", "#0B0F19", kr, "right")


WA.scene = scene6

# ================================================================ the connect scene (how3) for 6:5
# the AXCORE node on the left, the '사내 시스템' panel above the '외부 SaaS' panel on the right, a line from the
# node to each.
PANEL_X = WIN.right() - 62 - WF.SP_W
PANEL_GAP = 34
_top = (H - (WF.SP_H + PANEL_GAP + WF.SAAS_H)) / 2
K.HUB = ((WIN.left() + PANEL_X) / 2 - 8, H / 2)
WF.SP = R(PANEL_X, _top, WF.SP_W, WF.SP_H)
SAAS6 = R(PANEL_X, _top + WF.SP_H + PANEL_GAP, WF.SP_W, WF.SAAS_H)
WF.saas_panel = lambda: SAAS6
K.saas_panel = WF.saas_panel
_connector = WF.connector


def connector6(c, t, p0, p1, t0, rev=False):
    """Both panels are right of the node now: the systems panel's port moves to its left edge."""
    if p0[0] < K.HUB[0] + 1 or p0[0] >= WF.SP.right() - 60:
        p0 = (p0[0] - WF.SP_W, p0[1])
    _connector(c, t, p0, (K.HUB[0] + 40, K.HUB[1]), t0, rev)


WF.connector = connector6


def page_bg6(c, t):
    c.drawRect(R(0, 0, W, H), paint_fill("#FFFFFF"))
    k = e_io_sine(prog(t, WA.EXIT0 + 0.3, 1.2))
    if k > 0:
        E.radial(c, WIN.right() + 60, H * 0.40, 820, "#9CC3FF", 0.55 * k, blend=skia.BlendMode.kSrcOver)
        E.radial(c, WIN.left() - 120, H * 0.80, 700, "#C9DCFF", 0.45 * k, blend=skia.BlendMode.kSrcOver)


WA.page_bg = page_bg6
BASE = {"inv": skia.Matrix()}


def diamond_hook6(c, x, y, r, col, a, rot=0.0):
    """seg_wsapp.diamond_hook through this script's window transform."""
    if r == 24 and col == BLUE:
        m = skia.Matrix.Concat(BASE["inv"], c.getTotalMatrix())
        p = m.mapXY(x, y)
        q = m.mapXY(x + r, y)
        WA.SYM["xy"] = (p.x(), p.y())
        WA.SYM["r"] = math.hypot(q.x() - p.x(), q.y() - p.y())
        if WA.SYM["skip"]:
            return
    WA._diamond(c, x, y, r, col, a, rot)


A.diamond = diamond_hook6


# ================================================================ clocks: output frame -> what to draw
def film_axp(f):            # seg_axpoint frame -> film time
    return (A.F_TL + f) / 24.0


OPEN_N, OPEN_Z0 = 23.0, 6.5          # how1's opening: frames, zoom on the stepper's dot at its first frame
OPEN_MID = (960.0, 520.0)


def open_page(c, r):
    """how1's opening as one move (the edit had a close shot of the stepper, then a cut into the pull-back): the
    camera starts very close on the '파일 업로드' dot and pulls back without a break onto the upload page, landing
    on seg_axpoint frame 88 exactly with no speed left (log-zoom eased out, the dot gliding to its place)."""
    u = clamp(r / OPEN_N)
    e = math.sin(u * math.pi / 2) * 0.35 + e_io_sine(u) * 0.65     # moving from the first frame, settling at the end
    tp = film_axp(88.0 - (OPEN_N - r))
    dsx, dsy, _ = T.dot_screen(tp)
    z = math.exp(math.log(OPEN_Z0) * (1 - e))
    ax, ay = lerp(OPEN_MID[0], dsx, e), lerp(OPEN_MID[1], dsy, e)
    c.save()
    c.translate(ax, ay)
    c.scale(z, z)
    c.translate(-dsx, -dsy)
    A.docs(c, tp)
    c.restore()


def how1(r):
    """r: the cut's frame (fractional). (kind, value)"""
    if r < OPEN_N:
        return "open", r
    if r < 4.5:
        return "close", 2.31 * float(np.interp(r, [0, 1, 2, 3, 4], [135, 125, 118, 110, 104])) / 48.0
    if r < 23.0:
        return "trans", min(47.0, r + 25.0)
    return "page", film_axp(r + 65.0)


def how2(r):
    return "page", film_axp(147.0 + r)


def how3(r):
    if r < 51.5:
        w = 124.0 + r
    else:
        w = 182.0 + (min(r, 188.0) - 52.0) * (291.0 - 182.0) / (188.0 - 52.0)
    return "ws", (WF.TL0 + w) / 24.0


_PMAP = []


def how4(r):
    if not _PMAP:
        _PMAP.extend(RB.build_map()[0])
    if r <= 40:
        p = 1117.0 - (40.0 - r) * 1.5
    else:
        p = float(np.interp(r - 40.0, np.arange(len(_PMAP)), _PMAP))
    return ("axp" if p <= RB.AX_END else "ws"), p / 24.0


CUTS = {"how1": (83, how1), "how2": (126, how2), "how3": (190, how3), "how4": (90, how4)}


def draw(c, kind, v):
    if kind == "open":
        open_page(c, v)
    elif kind == "close":
        stepper_close(c, v)
    elif kind == "trans":
        T.render(c, v)
    elif kind == "page":
        pages(c, v)
    elif kind == "axp":
        A.render(c, v)
    elif kind == "ws":
        WA.render(c, v)


def setup(out_w):
    E.configure(E.SEED, E.CHAOS)
    sc = out_w / WIN.width()
    A.SCV = sc
    A.POOL.clear()
    ow, oh = out_w, int(round(out_w * 5 / 6))
    info = skia.ImageInfo.Make(ow, oh, skia.ColorType.kRGBA_8888_ColorType, skia.AlphaType.kPremul_AlphaType)
    return skia.Surface.MakeRaster(info), E.Finish(size=(ow, oh)), ow, oh, sc


def render_frame(surf, finish, sc, kind, v, grain_idx):
    c = surf.getCanvas()
    c.clear(skia.Color4f(1, 1, 1, 1))
    c.save()
    c.scale(sc, sc)
    c.translate(-WIN.left(), -WIN.top())
    inv = skia.Matrix()
    c.getTotalMatrix().invert(inv)
    BASE["inv"] = inv
    draw(c, kind, v)
    c.restore()
    return np.ascontiguousarray(finish.apply(surf, int(grain_idx)))


if __name__ == "__main__":
    name, out = sys.argv[1], sys.argv[2]
    out_w = int(sys.argv[3]) if len(sys.argv) > 3 else OUT_W
    n_in, clock = CUTS[name]
    n_out = int(round(n_in / FPS_IN * FPS_OUT))
    F0, F1 = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (0, n_out)
    surf, finish, ow, oh, sc = setup(out_w)
    enc = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", "%dx%d" % (ow, oh), "-r", str(FPS_OUT), "-i", "-",
                            "-c:v", "libx264", "-preset", "slow", "-b:v", "4M", "-maxrate", "5M", "-bufsize", "8M",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", out], stdin=subprocess.PIPE)
    for j in range(F0, F1):
        r = min(j * FPS_IN / FPS_OUT, n_in - 1)
        kind, v = clock(r)
        gi = A.F_TL + 89 + j if kind in ("open", "close", "trans", "page") else v * 24
        enc.stdin.write(render_frame(surf, finish, sc, kind, v, gi)[..., :3].tobytes())
    enc.stdin.close()
    enc.wait()
    print(out, F1 - F0)
