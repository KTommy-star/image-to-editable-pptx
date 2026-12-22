# -*- coding: utf-8 -*-
"""把多个单页 PPTX 合并为一个统一画布的 PPTX（每页等比缩放并居中）。"""
import sys, os, glob, copy, io
from pptx import Presentation
from pptx.util import Emu
from pptx.oxml.ns import qn
from PIL import Image

EMU_IN = 914400


def scale_sp(sp, k, ox, oy):
    """缩放一个形状的 xfrm 与字号。"""
    xfrm = sp.find(qn("a:xfrm"))
    if xfrm is None:
        spPr = sp.find(qn("p:spPr"))
        if spPr is None:
            return
        xfrm = spPr.find(qn("a:xfrm"))
        if xfrm is None:
            return
    off = xfrm.find(qn("a:off"))
    ext = xfrm.find(qn("a:ext"))
    if off is not None:
        off.set("x", str(int(int(off.get("x")) * k + ox)))
        off.set("y", str(int(int(off.get("y")) * k + oy)))
    if ext is not None:
        ext.set("cx", str(int(int(ext.get("cx")) * k)))
        ext.set("cy", str(int(int(ext.get("cy")) * k)))
    # 字号
    for tag in ("a:rPr", "a:defRPr", "a:endParaRPr"):
        for e in sp.iter(qn(tag)):
            if e.get("sz"):
                e.set("sz", str(max(100, int(int(e.get("sz")) * k))))
            if e.get("spc"):
                e.set("spc", str(int(int(e.get("spc")) * k)))
    # 线宽
    for ln in sp.iter(qn("a:ln")):
        if ln.get("w"):
            ln.set("w", str(max(3175, int(int(ln.get("w")) * k))))
    # 圆角调整值不变（相对值）


def merge(files, out, slide_w_in=13.3333, slide_h_in=7.5):
    tgt = Presentation()
    tgt.slide_width = Emu(int(slide_w_in * EMU_IN))
    tgt.slide_height = Emu(int(slide_h_in * EMU_IN))
    layout = tgt.slide_layouts[6]
    TW, TH = tgt.slide_width, tgt.slide_height

    for f in files:
        src = Presentation(f)
        SW, SH = src.slide_width, src.slide_height
        k = min(TW / SW, TH / SH)
        ox = (TW - SW * k) / 2.0
        oy = (TH - SH * k) / 2.0
        for slide in src.slides:
            ns = tgt.slides.add_slide(layout)
            tree = ns.shapes._spTree
            for sh in slide.shapes:
                el = sh._element
                tag = el.tag.split("}")[1]
                if tag == "pic":
                    # 图片：重新插入，保持比例
                    blob = sh.image.blob
                    tmp = io.BytesIO(blob)
                    im = Image.open(tmp)
                    nw = int(sh.width * k)
                    nh = int(sh.height * k)
                    ns.shapes.add_picture(io.BytesIO(blob),
                                          Emu(int(sh.left * k + ox)),
                                          Emu(int(sh.top * k + oy)),
                                          Emu(nw), Emu(nh))
                else:
                    new = copy.deepcopy(el)
                    scale_sp(new, k, ox, oy)
                    tree.append(new)
    tgt.save(out)
    return out


if __name__ == "__main__":
    out = sys.argv[1]
    files = sys.argv[2:]
    print(merge(files, out))
