# -*- coding: utf-8 -*-
"""诊断 LaTeX 稿件里浮动体（图表）扎堆的原因。

区分两种情况：
  A. 内容本身就这么密 —— 浮动体总高超过所在章节正文容量，属正常现象
  B. 排版参数导致 —— \\clearpage 卡点、float specifier 允许浮动页等

输出：每个 float 的行号/标签/成稿高度、相邻 float 之间的正文字数、
      章节内浮动体总高与正文容量之比、\\clearpage 位置、float specifier 统计。

用法:
  python3 diagnose_floats.py <main.tex> [--pdf-dir .] [--page-h 540]
                              [--linewidth 396.4]
"""
import sys, os, re, io, collections

EMU_PT = 12700
# 正文行宽（pt）。示例默认值，**用 --linewidth 传入你稿件的实测值**。
LINEWIDTH = 396.4


def parse(tex):
    L = io.open(tex, encoding="utf-8").read().split("\n")
    floats = []
    for i, l in enumerate(L):
        m = re.search(r"\\rsiart\{([0-9.]+)\}\{([^}]*)\}\{([^}]*)\}", l)
        if m:
            floats.append({"line": i + 1, "kind": "figure", "slug": m.group(3),
                           "wfrac": float(m.group(1)), "trim": m.group(2)})
            continue
        if l.strip().startswith(r"\begin{table}"):
            spec = re.search(r"\\begin\{table\}\[([^\]]*)\]", l)
            floats.append({"line": i + 1, "kind": "table", "slug": "",
                           "spec": spec.group(1) if spec else ""})
    return L, floats


def prose_chars(L, a, b):
    n = 0
    for k in range(a, b):
        t = L[k].strip()
        if not t or t.startswith("%"):
            continue
        if t.startswith((r"\rsiart", r"\begin{table}", r"\end{table}", r"\centering",
                         r"\begin{tabular}", r"\bottomrule", r"\addlinespace",
                         r"\toprule", r"\midrule")):
            continue
        n += len(t)
    return n


def fig_height_pt(f, pdf_dir):
    """图在成稿中的实际高度（pt）。"""
    try:
        import pymupdf
    except ImportError:
        return None
    p = os.path.join(pdf_dir, f"fig-{f['slug']}.pdf")
    if not os.path.exists(p):
        return None
    d = pymupdf.open(p)
    pg = d[0]
    t = [float(x.replace("bp", "")) for x in f["trim"].split()]
    cw = pg.rect.width - t[0] - t[2]
    ch = pg.rect.height - t[1] - t[3]
    return ch * (f["wfrac"] * LINEWIDTH) / cw


def main(tex, pdf_dir=".", page_h=540.0, linewidth=None):
    global LINEWIDTH
    if linewidth:
        LINEWIDTH = linewidth
    L, floats = parse(tex)
    print(f"共 {len(floats)} 个浮动体\n")

    print("=== 浮动体清单 ===")
    print(f"{'行号':>6} {'类型':<8} {'标签':<30} {'成稿高pt':>9} {'占页高':>7}")
    for f in floats:
        h = fig_height_pt(f, pdf_dir) if f["kind"] == "figure" else None
        hs = f"{h:.0f}" if h else "-"
        pct = f"{h/page_h*100:.0f}%" if h else "-"
        print(f"{f['line']:>6} {f['kind']:<8} {f['slug']:<30} {hs:>9} {pct:>7}")

    print("\n=== 相邻浮动体之间的正文字数（少于 1500 字即偏密）===")
    for a, b in zip(floats, floats[1:]):
        n = prose_chars(L, a["line"], b["line"] - 1)
        flag = "  <-- 偏密" if n < 1500 else ""
        print(f"  行{a['line']:>5} -> 行{b['line']:>5}  间隔 {b['line']-a['line']:>3} 行  "
              f"正文 {n:>6} 字{flag}")

    print("\n=== 章节内浮动体密度 ===")
    secs = [(i + 1, l) for i, l in enumerate(L)
            if l.startswith(r"\section{") or l.startswith(r"\subsection{")]
    for (la, name), (lb, _) in zip(secs, secs[1:] + [(len(L), "")]):
        fl = [f for f in floats if la <= f["line"] < lb]
        if len(fl) >= 3:
            tot = sum(fig_height_pt(f, pdf_dir) or 120 for f in fl)
            pr = prose_chars(L, la, lb)
            print(f"  行{la:>5} {name[:52]:<52} 浮动体 {len(fl)} 个  "
                  f"合计约 {tot:.0f}pt（{tot/page_h:.1f} 页）  正文 {pr} 字")

    print("\n=== 排版参数 ===")
    specs = collections.Counter()
    for l in L:
        m = re.search(r"\\begin\{(figure|table)\}\[([^\]]*)\]", l)
        if m:
            specs[f"{m.group(1)}[{m.group(2)}]"] += 1
    for k, v in specs.most_common():
        print(f"  {k:<20} {v} 处")
    print("\n  \\clearpage 位置：")
    for i, l in enumerate(L):
        if "clearpage" in l:
            print(f"    行{i+1}")
    print("\n  自定义 float 参数：")
    found = False
    for i, l in enumerate(L):
        if re.search(r"(top|bottom|text|floatpage)fraction", l):
            print(f"    行{i+1}: {l.strip()[:70]}")
            found = True
    if not found:
        print("    无（使用类默认值）")


if __name__ == "__main__":
    args = sys.argv[1:]
    pdf_dir = "."
    page_h = 540.0
    if "--pdf-dir" in args:
        pdf_dir = args[args.index("--pdf-dir") + 1]
    if "--page-h" in args:
        page_h = float(args[args.index("--page-h") + 1])
    lw = LINEWIDTH
    if "--linewidth" in args:
        lw = float(args[args.index("--linewidth") + 1])
    main(args[0], pdf_dir, page_h, lw)
