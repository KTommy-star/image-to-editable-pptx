# -*- coding: utf-8 -*-
"""一键流程：字体对齐 -> 导出无白边矢量 PDF -> 校验渲染字号。

用法: python3 scripts/figpipe.py <输出PDF目录>
"""
import sys, os, subprocess, glob
sys.path.insert(0, os.path.dirname(__file__))
from fontalign import adjust
from export_pdf import export
import pymupdf

PY = sys.executable

# 图表清单：默认扫 scripts/pNN_build.py，可用环境变量 FIGS 指定
#   FIGS="01:threshold,02:summary" python3 scripts/figpipe.py out/
def _discover():
    env = os.environ.get("FIGS")
    if env:
        return [tuple(x.split(":", 1)) for x in env.split(",") if ":" in x]
    out = []
    for f in sorted(glob.glob(os.path.join("scripts", "p*_build.py"))):
        num = os.path.basename(f)[1:3]
        out.append((num, f"fig{num}"))
    return out


FIGS = _discover()
WORK = "figwork"
# 插入宽度系数与正文行宽（pt）。LINEWIDTH 是示例默认，**必须实测后覆盖**。
INC_W = 0.99
LINEWIDTH = float(os.environ.get("FIG_LINEWIDTH", "396.4"))


def rendered_sizes(pdf):
    """PDF 内实际字号（pt）换算到成稿渲染字号。"""
    d = pymupdf.open(pdf)
    p = d[0]
    cw = p.rect.width
    out = []
    for b in p.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                if s["text"].strip():
                    out.append((round(s["size"] * INC_W * LINEWIDTH / cw, 2),
                                s["font"], s["text"][:18]))
    d.close()
    return out, cw


def main(outdir):
    os.makedirs(outdir, exist_ok=True)
    os.makedirs(WORK, exist_ok=True)
    report = []
    for num, base in FIGS:
        script = os.path.join("scripts", f"p{num}_build.py")
        if not os.path.exists(script):
            print(f"[跳过] 无构建脚本 p{num}_build.py"); continue
        if not os.path.exists(script):
            print("[缺失脚本]", script)
            continue
        work = os.path.join(WORK, base + ".pptx")
        if os.path.exists(work):
            os.remove(work)
        r = subprocess.run([PY, script, work], capture_output=True, text=True)
        if not os.path.exists(work):
            print(f"[构建失败] {num}\n{r.stdout[-800:]}\n{r.stderr[-800:]}")
            continue
        # 第 1 轮：导出量内容宽
        tmp_pdf = os.path.join(WORK, base + "_probe.pdf")
        info = export(work, tmp_pdf)
        cw = info[0]["page_w"]
        # 字体对齐（就地改 work 副本）
        adjust(work, cw)          # 仅防溢出；字号标定已在构建脚本完成
        # 第 2 轮：正式导出
        out_pdf = os.path.join(outdir, f"fig{num}-{base.split('-',1)[1].replace('-候选','').replace('-修正版','')}.pdf")
        info2 = export(work, out_pdf)
        sizes, cw2 = rendered_sizes(out_pdf)
        vals = sorted(s for s, _, _ in sizes)
        fonts = sorted(set(f for _, f, _ in sizes))
        report.append({
            "fig": num, "out": os.path.basename(out_pdf),
            "content_w_pt": round(cw2, 1),
            "rendered_min": vals[0] if vals else None,
            "rendered_med": vals[len(vals) // 2] if vals else None,
            "rendered_max": vals[-1] if vals else None,
            "fonts": fonts,
        })
        print(f"[OK] {num}  内容宽 {cw2:.1f}pt  渲染字号 "
              f"{vals[0]}–{vals[-1]}pt (中位 {vals[len(vals)//2]})  字体 {fonts}")
    return report


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "figpdf")
