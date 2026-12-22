# -*- coding: utf-8 -*-
"""放大既有 PPTX 的字号（碰撞感知）。

约束（按优先级）：
  1. 文字墨迹必须留在它所属的容器形状（胶囊/色块）内部
  2. 不得与原本不相邻的元素发生新碰撞
  3. 只放大字号，不移动文本框位置（对齐方式决定生长方向）

按固定顺序逐个处理，后处理的文本框要避开已放大的邻居。

用法:
  python3 scripts/legacy_enlarge.py <in.pptx> <out.pptx> [--kmax 1.45]
"""
import sys, os
from pptx import Presentation
from pptx.util import Pt
from PIL import ImageFont

EMU_PT = 12700
# LibreOffice 实际字宽比 PIL 度量略大，留 10% 余量
W_SAFE = 1.10
try:
    from platform_paths import font_path as _fp
except ImportError:
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from platform_paths import font_path as _fp
_fc = {}


def _font(b, i, sz):
    k = (bool(b), bool(i), int(round(sz)))
    if k not in _fc:
        _fc[k] = ImageFont.truetype(ARIAL[(bool(b), bool(i))], max(4, int(round(sz))))
    return _fc[k]


def para_info(p):
    rs = [r for r in p.runs if r.text.strip()]
    if not rs:
        return None
    return ("".join(r.text for r in rs),
            max((r.font.size.pt for r in rs if r.font.size), default=18.0),
            any(r.font.bold for r in rs), any(r.font.italic for r in rs))


def ink_box(sh, k=1.0):
    """文本框在放大 k 倍后的墨迹包围盒 (x0,y0,x1,y1) pt。"""
    tf = sh.text_frame
    bx, by = sh.left / EMU_PT, sh.top / EMU_PT
    bw, bh = sh.width / EMU_PT, sh.height / EMU_PT
    paras = [para_info(p) for p in tf.paragraphs]
    paras = [p for p in paras if p]
    if not paras:
        return None
    lines = []
    if tf.word_wrap:
        for (t, sz, b, i) in paras:
            f = _font(b, i, sz * k)
            cur = ""
            for w in t.split(" "):
                trial = (cur + " " + w).strip()
                if f.getlength(trial) <= bw or not cur:
                    cur = trial
                else:
                    lines.append((cur, sz * k, b, i))
                    cur = w
            if cur:
                lines.append((cur, sz * k, b, i))
    else:
        lines = [(t, sz * k, b, i) for (t, sz, b, i) in paras]
    maxw, toth = 0.0, 0.0
    for (t, sz, b, i) in lines:
        f = _font(b, i, sz)
        bb = f.getbbox(t)
        maxw = max(maxw, bb[2] - bb[0])
        a, d = f.getmetrics()
        toth += (a + d)
    maxw *= W_SAFE
    toth *= W_SAFE
    al = str(tf.paragraphs[0].alignment)
    if "CENTER" in al:
        x0 = bx + bw / 2 - maxw / 2
    elif "RIGHT" in al:
        x0 = bx + bw - maxw
    else:
        x0 = bx
    anc = str(tf.vertical_anchor)
    if "MIDDLE" in anc:
        y0 = by + bh / 2 - toth / 2
    elif "BOTTOM" in anc:
        y0 = by + bh - toth
    else:
        y0 = by
    return (x0, y0, x0 + maxw, y0 + toth)


def rect_of(sh):
    return (sh.left / EMU_PT, sh.top / EMU_PT,
            (sh.left + sh.width) / EMU_PT, (sh.top + sh.height) / EMU_PT)


def inter(a, b, pad=0.0):
    return not (a[2] <= b[0] + pad or b[2] <= a[0] + pad or
                a[3] <= b[1] + pad or b[3] <= a[1] + pad)


def mostly_inside(tb, sb, frac=0.55):
    """文本墨迹盒 tb 有多少比例落在图形盒 sb 内。"""
    ix = max(0.0, min(tb[2], sb[2]) - max(tb[0], sb[0]))
    iy = max(0.0, min(tb[3], sb[3]) - max(tb[1], sb[1]))
    area = (tb[2] - tb[0]) * (tb[3] - tb[1])
    return area > 0 and (ix * iy) / area >= frac


def contains(outer, inner, tol=1.0):
    return (outer[0] - tol <= inner[0] and outer[1] - tol <= inner[1] and
            outer[2] + tol >= inner[2] and outer[3] + tol >= inner[3])


def is_text(sh):
    return sh.has_text_frame and sh.text_frame.text.strip() != ""


def main(src, dst, kmax=1.45, verbose=True):
    prs = Presentation(src)
    slide = prs.slides[0]
    shapes = list(slide.shapes)
    texts = [sh for sh in shapes if is_text(sh)]
    others = [sh for sh in shapes if not is_text(sh)]
    other_boxes = [rect_of(sh) for sh in others]
    pic_boxes = [rect_of(sh) for sh in others
                 if sh.shape_type == 13 or sh.__class__.__name__ == "Picture"]
    PIC_CAP = 1.12     # 压在位图素材上的文字放大上限，避免盖住素材主体

    base = {id(sh): ink_box(sh, 1.0) for sh in texts}
    # 当前墨迹盒（随放大逐步更新）
    cur = dict(base)

    order = sorted(texts, key=lambda s: (s.top, s.left))
    chosen = {}
    for sh in order:
        b0 = base[id(sh)]
        if b0 is None:
            chosen[id(sh)] = 1.0
            continue
        # 容器：原本完整包住该文字的图形
        # 容器：文本墨迹大部分落在其中的图形（胶囊/色块/表头）
        containers = [o for o in other_boxes if mostly_inside(b0, o)]
        # 障碍：原本与该文字不相交的其它元素
        cand = other_boxes + [cur[id(o)] for o in texts if o is not sh and cur[id(o)]]
        obstacles = [o for o in cand if not inter(b0, o, pad=0.5)]
        on_pic = any(inter(b0, pb, pad=0.0) for pb in pic_boxes)
        hi = min(kmax, PIC_CAP) if on_pic else kmax
        lo, best = 1.0, 1.0
        for _ in range(18):
            mid = (lo + hi) / 2
            b = ink_box(sh, mid)
            if b is None:
                hi = mid
                continue
            bad = any(inter(b, o, pad=0.0) for o in obstacles)
            if not bad:
                bad = any(not contains(c, b, tol=2.0) for c in containers)
            if bad:
                hi = mid
            else:
                best = mid
                lo = mid
        chosen[id(sh)] = best
        if best > 1.001:
            for p in sh.text_frame.paragraphs:
                for r in p.runs:
                    if r.font.size:
                        r.font.size = Pt(round(r.font.size.pt * best, 1))
            cur[id(sh)] = ink_box(sh, best)

    prs.save(dst)
    ks = sorted(chosen.values())
    if verbose:
        n_up = sum(1 for k in ks if k > 1.01)
        print(f"{os.path.basename(src)}: 文本框 {len(texts)}（放大 {n_up} 个）"
              f"  倍数 最小 {ks[0]:.2f} / 中位 {ks[len(ks)//2]:.2f} / 最大 {ks[-1]:.2f}")
    return chosen


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    kmax = 1.45
    if "--kmax" in sys.argv:
        kmax = float(sys.argv[sys.argv.index("--kmax") + 1])
    main(src, dst, kmax)
