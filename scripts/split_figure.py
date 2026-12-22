# -*- coding: utf-8 -*-
"""把一张含多个子面板的插图拆成若干独立图。

通用做法：
  1. 按 y 区间把形状归到各面板（用形状中心 y 判定，避免跨边界误判）
  2. 删除子图徽章（圆形底 + 字母），按中心坐标匹配
  3. 每个面板各自保留：标题条、所属面板、底部图例
  4. 标题改成该面板的主题，标题胶囊按实测文字宽度贴合
  5. 标题两侧装饰线移到胶囊外侧，空间不足则删除
  6. 纵向收紧：面板上移到标题正下方，图例上移到面板正下方

用法:
  python3 split_figure.py <in.pptx> <out_dir> <spec.json>

spec.json 形如：
{
  "title_shape_text_prefix": "Combined figure",
  "panels": {
    "a": {"y_range": [55, 340], "title": "…", "badge_center": [84.8, 45.6]},
    "b": {"y_range": [340, 550], "title": "…", "badge_center": [368.4, 47.3]}
  },
  "drop_ranges": [[550, 595]],
  "legend_min_y": 595,
  "title_max_y": 55,
  "gap": 26
}
"""
import sys, os, json
from pptx import Presentation
from pptx.util import Emu
from PIL import ImageFont

EMU_PT = 12700
try:
    from platform_paths import font_path as _fp
except ImportError:
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from platform_paths import font_path as _fp
TITLE_W_SAFE = 1.22      # LibreOffice 实际字宽比 PIL 度量大约 20%


def text_w(t, sz):
    f = ImageFont.truetype(_fp(True, False), max(4, int(round(sz))))
    b = f.getbbox(t)
    return b[2] - b[0]


def cy(sh):
    return (sh.top + sh.height / 2) / EMU_PT


def cx(sh):
    return (sh.left + sh.width / 2) / EMU_PT


def split(src, dst, spec, which):
    prs = Presentation(src)
    slide = prs.slides[0]
    p = spec["panels"][which]
    keep = tuple(p["y_range"])
    title_max = spec.get("title_max_y", 55.0)
    drop_ranges = [tuple(r) for r in spec.get("drop_ranges", [])]
    legend_min = spec.get("legend_min_y", 1e9)
    gap = spec.get("gap", 26.0)
    bcy, bcx = p.get("badge_center", (None, None))

    to_del = []
    title_shape = title_pill = None
    for sh in slide.shapes:
        y = cy(sh)
        txt = sh.text_frame.text.strip() if sh.has_text_frame else ""
        # 子图徽章：字母 + 紧邻圆形底（按中心坐标匹配）
        if bcy is not None and abs(y - bcy) < 4 and abs(cx(sh) - bcx) < 8:
            to_del.append(sh)
            continue
        if y < title_max:
            if txt.startswith(spec.get("title_shape_text_prefix", "")):
                title_shape = sh
            elif not txt and sh.height / EMU_PT > 30:
                title_pill = sh
            continue
        if keep[0] <= y < keep[1]:
            continue
        if any(a <= y < b for a, b in drop_ranges):
            to_del.append(sh)
            continue
        if any(o[0] <= y < o[1] for o in
               [tuple(v["y_range"]) for k, v in spec["panels"].items() if k != which]):
            to_del.append(sh)
            continue
        # 其余（图例等）保留

    for sh in to_del:
        sh._element.getparent().remove(sh._element)

    # 标题改名 + 胶囊贴合
    if title_shape is not None:
        new = p["title"]
        for para in title_shape.text_frame.paragraphs:
            rs = [r for r in para.runs if r.text.strip()]
            if rs:
                rs[0].text = new
                for r in rs[1:]:
                    r.text = ""
        sz = max((r.font.size.pt for para in title_shape.text_frame.paragraphs
                  for r in para.runs if r.font.size), default=20)
        w = text_w(new, sz) * TITLE_W_SAFE
        if title_pill is not None:
            pcx = title_pill.left + title_pill.width / 2
            title_pill.width = Emu(int((w + 2 * 28) * EMU_PT))
            title_pill.left = Emu(int(pcx - title_pill.width / 2))
            title_shape.width = Emu(int((w + 40) * EMU_PT))
            title_shape.left = Emu(int(pcx - title_shape.width / 2))
        else:
            tcx = title_shape.left + title_shape.width / 2
            title_shape.width = Emu(int((w + 40) * EMU_PT))
            title_shape.left = Emu(int(tcx - title_shape.width / 2))

    # 装饰线移到胶囊外侧，空间不足则删除
    if title_pill is not None:
        pl = title_pill.left / EMU_PT
        pr = (title_pill.left + title_pill.width) / EMU_PT
        SW = prs.slide_width / EMU_PT
        for sh in list(slide.shapes):
            if sh.height / EMU_PT < 2 and sh.width / EMU_PT > 100 and cy(sh) < title_max:
                if sh.left / EMU_PT < SW / 2:
                    end = pl - 24
                    if end - 60 < 12:
                        sh._element.getparent().remove(sh._element)
                    else:
                        sh.left = Emu(int(12 * EMU_PT))
                        sh.width = Emu(int(max(20, end - 12) * EMU_PT))
                else:
                    start = pr + 24
                    if SW - 12 - start < 60:
                        sh._element.getparent().remove(sh._element)
                    else:
                        sh.left = Emu(int(start * EMU_PT))
                        sh.width = Emu(int(max(20, SW - 12 - start) * EMU_PT))

    # 纵向收紧 1：面板上移到标题正下方
    title_shapes = [sh for sh in slide.shapes if cy(sh) < title_max]
    body = [sh for sh in slide.shapes if cy(sh) >= title_max]
    if title_shapes and body:
        t_bottom = max((sh.top + sh.height) / EMU_PT for sh in title_shapes)
        b_top = min(sh.top / EMU_PT for sh in body)
        sh1 = b_top - (t_bottom + gap)
        if sh1 > 1:
            for sh in body:
                sh.top = Emu(int(sh.top - sh1 * EMU_PT))
    # 纵向收紧 2：图例上移到面板正下方
    kept = [sh for sh in slide.shapes if keep[0] <= cy(sh) < keep[1]]
    if kept:
        bottom = max((sh.top + sh.height) / EMU_PT for sh in kept)
        below = [sh for sh in slide.shapes if cy(sh) >= keep[1]]
        if below:
            first = min(sh.top / EMU_PT for sh in below)
            sh2 = first - (bottom + gap)
            if sh2 > 1:
                for sh in below:
                    sh.top = Emu(int(sh.top - sh2 * EMU_PT))

    prs.save(dst)
    return len(to_del)


if __name__ == "__main__":
    src, outdir, specfile = sys.argv[1], sys.argv[2], sys.argv[3]
    spec = json.load(open(specfile, encoding="utf-8"))
    os.makedirs(outdir, exist_ok=True)
    for which in spec["panels"]:
        dst = os.path.join(outdir, f"split_{which}.pptx")
        n = split(src, dst, spec, which)
        print(f"{which}: 删除 {n} 个形状 -> {dst}")
