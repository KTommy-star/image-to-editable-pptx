# -*- coding: utf-8 -*-
"""把 PPTX 的字体对齐到论文排版规格，并保证文字不溢出文本框。

目标（用户选定「略大、折中」）：
  成稿渲染字号 主标签 7.5pt / 小字下限 7.0pt / 标题上限 9.5pt
  （现有 7 图实测为 5.3–8.9pt，正文 10pt）

字体族统一改为 Arial（对齐现有 7 图的 Arial-BoldMT）。
"""
import sys, os, collections
from pptx import Presentation
from pptx.util import Pt, Emu
from pptx.oxml.ns import qn
from PIL import ImageFont

EMU_PT = 12700
TGT_MEDIAN = 7.5
TGT_MIN = 7.0
TGT_MAX = 9.5
# 正文行宽（pt）。这是示例默认值，**必须按你的稿件实测后覆盖**。
# 覆盖方式：环境变量 FIG_LINEWIDTH，或调用时传参。
LINEWIDTH = float(os.environ.get("FIG_LINEWIDTH", "396.4"))
INC_W = 0.99

try:
    from platform_paths import font_path as _fp
except ImportError:
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from platform_paths import font_path as _fp
_fc = {}


def _f(bold, ital, size):
    k = (bold, ital, round(size, 1))
    if k not in _fc:
        _fc[k] = ImageFont.truetype(ARIAL[(bool(bold), bool(ital))], max(4, int(round(size))))
    return _fc[k]


def text_w(t, bold, ital, size):
    f = _f(bold, ital, size)
    b = f.getbbox(t)
    return b[2] - b[0]


def set_family(run, name="Arial"):
    rPr = run.font._rPr
    for tag in ("a:latin", "a:ea", "a:cs"):
        e = rPr.find(qn(tag))
        if e is None:
            e = rPr.makeelement(qn(tag), {})
            rPr.append(e)
        e.set("typeface", name)


def shape_runs(sh):
    out = []
    if not sh.has_text_frame:
        return out
    for p in sh.text_frame.paragraphs:
        rs = [r for r in p.runs if r.text.strip()]
        if rs:
            out.append(rs)
    return out


def adjust(path, content_w_pt, dry=False):
    """只做字体族统一与防溢出收敛；字号标定已在构建脚本中完成。"""
    prs = Presentation(path)
    allruns = []
    for slide in prs.slides:
        for sh in slide.shapes:
            for para in shape_runs(sh):
                allruns.extend(para)
    if not allruns:
        return None
    k = content_w_pt / (INC_W * LINEWIDTH)
    lo = TGT_MIN * k

    shrunk = 0
    for slide in prs.slides:
        for sh in slide.shapes:
            paras = shape_runs(sh)
            if not paras:
                continue
            box_w = sh.width / EMU_PT
            box_h = sh.height / EMU_PT
            wrap = sh.text_frame.word_wrap
            tgt = [(r.font.size.pt if r.font.size else 18.0) for para in paras for r in para]
            # 不溢出：按宽度（不换行）或高度（换行）收敛
            # 留 6% 安全余量：LibreOffice/PowerPoint 实际字宽比 PIL 度量略大
            SAFE = 0.94
            FLOOR = lo * 0.78          # 渲染约 5.5pt，再小不可读
            widened = 0
            for _ in range(40):
                worst = 1.0
                if not wrap:
                    for para, ts in zip(paras, _split(tgt, paras)):
                        w = sum(text_w(r.text, r.font.bold, r.font.italic, t)
                                for r, t in zip(para, ts))
                        if box_w > 1 and w > box_w * SAFE:
                            worst = max(worst, w / (box_w * SAFE))
                else:
                    h = sum(max(t for t in ts) * 1.55 for ts in _split(tgt, paras))
                    if box_h > 1 and h > box_h * SAFE:
                        worst = max(worst, h / (box_h * SAFE))
                if worst <= 1.001:
                    break
                nxt = [max(FLOOR, t / worst * 0.995) for t in tgt]
                if nxt == tgt:
                    # 已到下限仍放不下：加宽文本框（保持字号，保证可读）
                    if not wrap and box_w > 1:
                        need = max(sum(text_w(r.text, r.font.bold, r.font.italic, t)
                                       for r, t in zip(para, ts))
                                   for para, ts in zip(paras, _split(tgt, paras)))
                        new_w = need / SAFE + 1.0
                        sh.width = Emu(int(new_w * EMU_PT))
                        box_w = new_w
                        widened += 1
                    break
                tgt = nxt
                shrunk += 1
            i = 0
            for para in paras:
                for r in para:
                    if not dry:
                        set_family(r, "Arial")
                        r.font.size = Pt(round(tgt[i], 1))
                    i += 1
    if not dry:
        prs.save(path)
    new = []
    for slide in prs.slides:
        for sh in slide.shapes:
            for para in shape_runs(sh):
                for r in para:
                    new.append(r.font.size.pt)
    new.sort()
    return {
        "file": os.path.basename(path),
        "runs": len(allruns),
        "rendered_range": (round(new[0] / k, 2), round(new[-1] / k, 2)),
        "rendered_median": round(new[len(new) // 2] / k, 2),
        "fit_iterations": shrunk,
    }


def _split(flat, paras):
    out, i = [], 0
    for para in paras:
        out.append(flat[i:i + len(para)])
        i += len(para)
    return out


if __name__ == "__main__":
    cw = float(sys.argv[1])
    for f in sys.argv[2:]:
        print(adjust(f, cw))
