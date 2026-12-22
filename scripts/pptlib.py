# -*- coding: utf-8 -*-
"""对象级可编辑 PPT 构建库。
所有坐标均以「源图像素」为单位，内部换算为 EMU。
"""
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.oxml.ns import qn
from PIL import Image, ImageFont

try:
    from platform_paths import font_path as _fp
except ImportError:
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from platform_paths import font_path as _fp

EMU_IN = 914400

# ---- 全局字号标定（对齐论文排版）----
# 成稿渲染目标：主标签 7.5pt，小字下限 7.0pt，标题上限 9.5pt
# FONT_K = 裁剪后内容宽 / (插入宽度系数 × 正文行宽 × px2pt)
#          由导出结果与稿件实测填入，不要沿用别处的数字
FONT_SCALE = 1.0
FONT_K = 1.0
TGT_MIN = 7.0
TGT_MAX = 9.5
_fcache = {}


def final_sz(sz):
    """源图像素字号 -> 标定后的源图像素字号（已含缩放与上下限夹取）。"""
    s = sz * FONT_SCALE
    lo, hi = TGT_MIN * FONT_K, TGT_MAX * FONT_K
    return max(lo, min(hi, s))


def text_px(text, sz, bold=True, italic=False):
    """文本在源图像素坐标系下的墨迹宽度（sz 为标定前的源图像素字号）。"""
    s = final_sz(sz)
    k = (bool(bold), bool(italic), int(round(s)))
    if k not in _fcache:
        _fcache[k] = ImageFont.truetype(_fp(bold, italic), max(4, int(round(s))))
    b = _fcache[k].getbbox(text)
    return b[2] - b[0]


DASH = {
    None: None,
    "dash": MSO_LINE_DASH_STYLE.DASH,
    "dot": MSO_LINE_DASH_STYLE.ROUND_DOT,
    "sqdot": MSO_LINE_DASH_STYLE.SQUARE_DOT,
    "lgdash": MSO_LINE_DASH_STYLE.LONG_DASH,
    "dashdot": MSO_LINE_DASH_STYLE.DASH_DOT,
}
ALIGN = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT, "j": PP_ALIGN.JUSTIFY}
ANCHOR = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}


def rgb(h):
    if isinstance(h, RGBColor):
        return h
    h = h.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _clean(shape):
    """去掉主题样式与阴影，保证形状为纯自定义外观。"""
    el = shape._element
    st = el.find(qn("p:style"))
    if st is not None:
        el.remove(st)
    spPr = el.spPr
    for e in spPr.findall(qn("a:effectLst")):
        spPr.remove(e)
    spPr.append(spPr.makeelement(qn("a:effectLst"), {}))


def _arrow(shape, head=None, tail=None, w="med", l="med"):
    ln = shape.line._get_or_add_ln()
    for tag, typ in (("a:headEnd", head), ("a:tailEnd", tail)):
        if typ is None:
            continue
        e = ln.find(qn(tag))
        if e is not None:
            ln.remove(e)
        e = ln.makeelement(qn(tag), {"type": typ, "w": w, "len": l})
        ln.append(e)


class Deck:
    def __init__(self, slide_w_in, slide_h_in):
        self.prs = Presentation()
        self.prs.slide_width = Emu(int(round(slide_w_in * EMU_IN)))
        self.prs.slide_height = Emu(int(round(slide_h_in * EMU_IN)))
        self.layout = self.prs.slide_layouts[6]
        self.w_in = slide_w_in
        self.h_in = slide_h_in

    def new_page(self, src_w, src_h, fit=None):
        return Page(self, src_w, src_h, fit)


class Page:
    """一页。src_w/src_h 为源图像素；fit=(x_in,y_in,w_in,h_in) 为内容在幻灯片中的落位框，
    缺省时整页铺满。内容按源图比例等比缩放。"""

    def __init__(self, deck, src_w, src_h, fit=None):
        self.deck = deck
        self.src_w, self.src_h = float(src_w), float(src_h)
        self.slide = deck.prs.slides.add_slide(deck.layout)
        if fit is None:
            fit = (0, 0, deck.w_in, deck.h_in)
        fx, fy, fw, fh = fit
        s = min(fw / src_w, fh / src_h)
        self.k = s                                  # 英寸 / 源像素
        self.ox = fx + (fw - src_w * s) / 2.0
        self.oy = fy + (fh - src_h * s) / 2.0
        self.emu = s * EMU_IN
        self.px2pt = s * 72.0
        self.counts = {"text": 0, "shape": 0, "pic": 0, "line": 0}
        self._id = 100

    # ---- 坐标换算 ----
    def X(self, px):
        return Emu(int(round(self.ox * EMU_IN + px * self.emu)))

    def Y(self, px):
        return Emu(int(round(self.oy * EMU_IN + px * self.emu)))

    def W(self, px):
        return Emu(int(round(px * self.emu)))

    def _rect(self, x, y, w, h):
        return self.X(x), self.Y(y), self.W(w), self.W(h)

    # ---- 基础图形 ----
    def _finish(self, sh, fill, line, lw, dash=None, alpha=None):
        if fill is None:
            sh.fill.background()
        else:
            sh.fill.solid()
            sh.fill.fore_color.rgb = rgb(fill)
            if alpha is not None:
                sf = sh.fill._xPr.find(qn("a:solidFill"))
                clr = sf.find(qn("a:srgbClr"))
                a = clr.makeelement(qn("a:alpha"), {"val": str(int(alpha * 1000))})
                clr.append(a)
        if line is None:
            sh.line.fill.background()
        else:
            sh.line.color.rgb = rgb(line)
            sh.line.width = Pt(max(0.25, lw * self.px2pt))
            if dash:
                sh.line.dash_style = DASH[dash]
        _clean(sh)
        return sh

    def rect(self, x, y, w, h, fill=None, line=None, lw=2, radius=None, dash=None, alpha=None):
        if radius is None or radius <= 0:
            shp = MSO_SHAPE.RECTANGLE
        else:
            shp = MSO_SHAPE.ROUNDED_RECTANGLE
        X, Y, W, H = self._rect(x, y, w, h)
        sh = self.slide.shapes.add_shape(shp, X, Y, W, H)
        if shp == MSO_SHAPE.ROUNDED_RECTANGLE:
            r = min(radius, min(w, h) / 2.0)
            sh.adjustments[0] = max(0.0, min(0.5, r / min(w, h)))
        sh.text_frame.word_wrap = False
        self._finish(sh, fill, line, lw, dash, alpha)
        self.counts["shape"] += 1
        return sh

    def ellipse(self, x, y, w, h, fill=None, line=None, lw=2, dash=None):
        X, Y, W, H = self._rect(x, y, w, h)
        sh = self.slide.shapes.add_shape(MSO_SHAPE.OVAL, X, Y, W, H)
        self._finish(sh, fill, line, lw, dash)
        self.counts["shape"] += 1
        return sh

    def circle(self, cx, cy, r, **kw):
        return self.ellipse(cx - r, cy - r, 2 * r, 2 * r, **kw)

    def line(self, x1, y1, x2, y2, color="#000000", lw=2, dash=None,
             head=None, tail=None, cap="rnd"):
        X1, Y1 = self.X(x1), self.Y(y1)
        X2, Y2 = self.X(x2), self.Y(y2)
        sh = self.slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, X1, Y1, X2, Y2)
        sh.line.color.rgb = rgb(color)
        sh.line.width = Pt(max(0.25, lw * self.px2pt))
        if dash:
            sh.line.dash_style = DASH[dash]
        if head or tail:
            _arrow(sh, head, tail)
        ln = sh.line._get_or_add_ln()
        ln.set("cap", cap)
        _clean(sh)
        self.counts["line"] += 1
        return sh

    def arrow(self, x1, y1, x2, y2, color="#000000", lw=3, dash=None, both=False):
        return self.line(x1, y1, x2, y2, color, lw, dash,
                         head="triangle" if both else None, tail="triangle")

    def elbow(self, x1, y1, x2, y2, color="#000000", lw=2, dash=None):
        X1, Y1 = self.X(x1), self.Y(y1)
        X2, Y2 = self.X(x2), self.Y(y2)
        sh = self.slide.shapes.add_connector(MSO_CONNECTOR.ELBOW, X1, Y1, X2, Y2)
        sh.line.color.rgb = rgb(color)
        sh.line.width = Pt(max(0.25, lw * self.px2pt))
        if dash:
            sh.line.dash_style = DASH[dash]
        _clean(sh)
        self.counts["line"] += 1
        return sh

    def polyline(self, pts, color="#000000", lw=2, dash=None):
        return [self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                          color, lw, dash) for i in range(len(pts) - 1)]

    def freeform(self, pts, fill=None, line=None, lw=2, close=True):
        """任意多边形（源图像素坐标点列表）。"""
        b = self.slide.shapes.build_freeform(self.X(pts[0][0]), self.Y(pts[0][1]))
        b.add_line_segments([(self.X(x), self.Y(y)) for (x, y) in pts[1:]], close=close)
        sh = b.convert_to_shape()
        self._finish(sh, fill, line, lw)
        self.counts["shape"] += 1
        return sh

    # ---- 图片 ----
    def image(self, path, x, y, w=None, h=None):
        im = Image.open(path)
        iw, ih = im.size
        if w is None and h is None:
            w, h = iw, ih
        elif w is None:
            w = h * iw / ih
        elif h is None:
            h = w * ih / iw
        X, Y, W, H = self._rect(x, y, w, h)
        sh = self.slide.shapes.add_picture(path, X, Y, W, H)
        self.counts["pic"] += 1
        return sh

    # ---- 文本 ----
    def text(self, x, y, w, h, paras, anchor="t", wrap=False, margin=0, shrink=False,
             vert=None, rotate=None):
        """paras: list of dict {runs:[{t,b,i,u,c,sz,f,spc}], align, line, before, after}
        sz 为源图像素字号。vert: 'vert270' 等竖排方式；rotate: 形状旋转角度。"""
        X, Y, W, H = self._rect(x, y, w, h)
        tb = self.slide.shapes.add_textbox(X, Y, W, H)
        tf = tb.text_frame
        tf.word_wrap = wrap
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Emu(0)
        tf.vertical_anchor = ANCHOR[anchor]
        if vert:
            tf._txBody.bodyPr.set("vert", vert)
        if rotate is not None:
            tb.rotation = rotate
        if isinstance(paras, dict):
            paras = [paras]
        for i, p in enumerate(paras):
            para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            para.alignment = ALIGN[p.get("align", "l")]
            if p.get("line"):
                para.line_spacing = p["line"]
            if p.get("before"):
                para.space_before = Pt(p["before"] * self.px2pt)
            if p.get("after"):
                para.space_after = Pt(p["after"] * self.px2pt)
            for r in p["runs"]:
                run = para.add_run()
                run.text = r["t"]
                f = run.font
                f.name = r.get("f", "Arial")
                f.size = Pt(max(1.0, final_sz(r.get("sz", 20)) * self.px2pt))
                f.bold = bool(r.get("b", False))
                f.italic = bool(r.get("i", False))
                f.underline = bool(r.get("u", False))
                f.color.rgb = rgb(r.get("c", "#000000"))
                if r.get("spc"):
                    run.font._rPr.set("spc", str(int(r["spc"] * self.px2pt * 100)))
                # 中文字体同步
                rPr = run.font._rPr
                for tag in ("a:latin", "a:ea", "a:cs"):
                    e = rPr.find(qn(tag))
                    if e is None:
                        e = rPr.makeelement(qn(tag), {})
                        rPr.append(e)
                    e.set("typeface", r.get("f", "Arial"))
        self.counts["text"] += 1
        return tb

    def save(self, path):
        self.deck.prs.save(path)
