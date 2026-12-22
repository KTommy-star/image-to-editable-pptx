# -*- coding: utf-8 -*-
"""结构自检：确认对象级拆分，且不存在覆盖整页的源截图。"""
import sys, os, glob
from pptx import Presentation
from pptx.util import Emu
from PIL import Image

EMU_IN = 914400


def check(path):
    prs = Presentation(path)
    SW, SH = prs.slide_width, prs.slide_height
    rep = {"file": os.path.basename(path), "slides": len(prs.slides),
           "size_in": (round(SW / EMU_IN, 3), round(SH / EMU_IN, 3)),
           "text": 0, "shape": 0, "pic": 0, "line": 0, "fullpage_pic": [],
           "pics": [], "empty_text": []}
    for si, slide in enumerate(prs.slides, 1):
        for sh in slide.shapes:
            if sh.shape_type == 13 or sh.__class__.__name__ == "Picture":
                rep["pic"] += 1
                frac = (sh.width * sh.height) / (SW * SH)
                if frac > 0.55:
                    rep["fullpage_pic"].append((si, round(frac, 3)))
                rep["pics"].append((si, round(frac, 3)))
            elif sh.has_text_frame and sh.text_frame.text.strip():
                rep["text"] += 1
                if sh.text_frame.text.strip() == "":
                    rep["empty_text"].append(si)
            elif sh.__class__.__name__ == "Connector":
                rep["line"] += 1
            else:
                rep["shape"] += 1
                if sh.has_text_frame and sh.text_frame.text.strip():
                    rep["text"] += 1
    return rep


def main():
    files = sys.argv[1:] or sorted(glob.glob("output/p*.pptx"))
    for f in files:
        r = check(f)
        print(f"=== {r['file']} ===")
        print(f"  画布 {r['size_in'][0]} x {r['size_in'][1]} in, 页数 {r['slides']}")
        print(f"  文本框 {r['text']} | 原生图形 {r['shape']} | 图片 {r['pic']} | 连接线/箭头 {r['line']}")
        if r["fullpage_pic"]:
            print(f"  [警告] 存在疑似整页图片: {r['fullpage_pic']}")
        else:
            mx = max([p[1] for p in r["pics"]], default=0)
            print(f"  [OK] 无整页截图（最大图片占页面 {mx:.1%}）")


if __name__ == "__main__":
    main()
