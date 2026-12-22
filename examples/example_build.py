# -*- coding: utf-8 -*-
"""单页构建范例：图表卡片 + 素材 + 文本框。

照这个结构和分层顺序写自己的 pNN_build.py。
所有坐标用源图像素，内部自动换算 EMU。

用法:
  python3 example_build.py [输出路径]
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import pptlib
from pptlib import Deck, text_px

# ---- 源图尺寸与画布 ----
SRC_W, SRC_H = 1536, 1024
SLIDE_W = 13.3333
SLIDE_H = SLIDE_W * SRC_H / SRC_W

# ---- 字号标定（阶段 2 算出，见 references/03-typography-fit.md）----
# K = 内容宽 / (wfrac * 正文行宽 * px2pt)   —— 单位：源图像素 / 渲染磅
# FONT_SCALE = (目标中位渲染字号 * K) / 标定前中位字号
pptlib.FONT_K = 3.85          # 由实测算出，见下
pptlib.FONT_SCALE = 0.76

# ---- 配色（从源图取样）----
BG = "#FFFFFF"
INK = "#0B0F14"
BAR = "#D8E9D4"      # 标题条浅绿
HL = "#F7D977"       # 标题黄色高亮
CARD = "#FFFFFF"
GRID = "#B6D3C2"
AXIS = "#0F1317"
LINE = "#1E8446"
DOT = "#FCCD36"
CALL = "#FAE8B1"
CALL_ST = "#E2BE62"
PILL = "#D7EBD2"
GREEN_TXT = "#1F6B3A"

F = "Arial"
FB = "Arial"         # 全部加粗，与论文既有图一致


def build(out_path):
    d = Deck(SLIDE_W, SLIDE_H)
    p = d.new_page(SRC_W, SRC_H)

    # ============ 1. 背景 ============
    p.rect(0, 0, SRC_W, SRC_H, fill=BG, line=None)

    # ============ 2. 卡片 / 容器 ============
    p.rect(13, 17, 1509, 71, fill=BAR, line=None, radius=35)          # 标题条
    # 黄色高亮：宽度由文字实测决定，不写死
    _tw = text_px("Sample", 46, bold=True)
    p.rect(73 - 30, 22, _tw + 60, 57, fill=HL, line=None, radius=28)

    p.rect(443, 110, 1082, 631, fill=CARD, line=AXIS, lw=3, radius=30)  # 图表卡片
    p.rect(846, 616, 422, 46, fill=PILL, line=None, radius=23)          # X 轴标题胶囊
    p.rect(465, 677, 1039, 45, fill=PILL, line=None, radius=22)         # 脚注胶囊

    # ============ 3. 连接线 / 箭头（先建，避免遮挡内容）============
    for y in (150.5, 254, 354.5, 455.5):
        p.line(649, y, 1497, y, color=GRID, lw=3)                      # 网格线
    p.line(648.5, 145, 648.5, 556, color=AXIS, lw=4)                   # Y 轴
    p.line(648, 555, 1497, 555, color=AXIS, lw=4)                      # X 轴
    p.line(732.5, 462.5, 1039.5, 266, color=LINE, lw=6)                # 折线
    p.line(1039.5, 266, 1370, 269.5, color=LINE, lw=6)

    # ============ 4. 素材（独立图片对象）============
    # p.image("assets/robot.png", x, y, w, h)   # w/h 比必须等于原图比

    # ============ 5. 节点图形 ============
    for (x, y, w, h, px_) in [(672, 376, 147, 69, 732.5),
                              (967, 180, 148, 67, 1039.5),
                              (1307, 183, 147, 67, 1370)]:
        tri = p.slide.shapes.add_shape(
            pptlib.MSO_SHAPE.ISOSCELES_TRIANGLE,
            p.X(px_ - 11), p.Y(y + h - 4), p.W(22), p.W(18))
        tri.rotation = 180
        p._finish(tri, CALL, CALL_ST, 2)
        p.counts["shape"] += 1
        p.rect(x, y, w, h, fill=CALL, line=CALL_ST, lw=2, radius=16)   # 标注气泡

    for (cx, cy) in [(732.5, 462.5), (1039.5, 266), (1370, 269.5)]:
        p.circle(cx, cy, 12, fill=DOT, line=AXIS, lw=3)                # 数据点

    # ============ 6. 文本框（最后建，最上层）============
    p.text(73, 24, 1450, 50, {"runs": [
        {"t": "Sample", "sz": 46, "b": True, "c": INK, "f": FB},
        {"t": " tool: a longer descriptive tail (source table; five seeds)",
         "sz": 46, "b": True, "c": INK, "f": FB},
    ], "align": "l"}, anchor="m")

    for txt, y in [("100", 150.5), ("95", 254), ("90", 354.5),
                   ("85", 455.5), ("80", 555)]:
        p.text(545, y - 20, 95, 40,
               {"runs": [{"t": txt, "sz": 38, "b": True, "c": INK, "f": FB}],
                "align": "r"}, anchor="m")

    # 竖排 Y 轴标题：用 vert，不要用 rotation
    p.text(455, 195, 90, 545, [
        {"runs": [{"t": "Outcome metric", "sz": 31, "b": True, "c": "#2B3440", "f": F}],
         "align": "c"},
        {"runs": [{"t": "value (%)", "sz": 31, "b": True, "c": "#2B3440", "f": F}],
         "align": "c"},
    ], anchor="m", vert="vert270")

    for txt, cx in [("1", 738.5), ("3", 1041), ("5", 1373)]:
        p.text(cx - 40, 572, 80, 40,
               {"runs": [{"t": txt, "sz": 38, "b": True, "c": INK, "f": FB}],
                "align": "c"}, anchor="m")

    for txt, cx, cy in [("84.7%", 745.5, 408), ("94.4%", 1041, 212), ("94.3%", 1380.5, 215)]:
        p.text(cx - 80, cy - 28, 160, 56,
               {"runs": [{"t": txt, "sz": 40, "b": True, "c": INK, "f": FB}],
                "align": "c"}, anchor="m")

    # 胶囊内文字：anchor="m" 垂直居中，框与胶囊同 y/h
    p.text(846, 616, 422, 46,
           {"runs": [{"t": "Grouping variable", "sz": 38, "b": True, "c": INK, "f": FB}],
            "align": "c"}, anchor="m")
    p.text(465, 677, 1039, 45,
           {"runs": [{"t": "Five seeds; one contrast interval not reported",
                      "sz": 32, "i": True, "b": True, "c": GREEN_TXT, "f": F}],
            "align": "c"}, anchor="m")

    d.prs.save(out_path)
    return p.counts


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "example.pptx"
    print(build(out), "->", out)
