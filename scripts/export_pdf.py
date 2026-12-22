# -*- coding: utf-8 -*-
"""PPTX -> 矢量 PDF（裁掉白边），并测量内容宽度。

流程：
  1. LibreOffice 把 PPTX 转 PDF
  2. PyMuPDF 找墨迹包围盒（去掉白色页边）
  3. 裁剪到内容盒，输出新 PDF（页面 = 内容，无白边）
  4. 返回裁剪后的内容宽度（pt），供字号对齐使用
"""
import sys, os, subprocess, glob, shutil, tempfile
import pymupdf

try:
    from platform_paths import soffice as _soffice, profile_url
except ImportError:
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from platform_paths import soffice as _soffice, profile_url


def to_pdf(pptx, outdir):
    os.makedirs(outdir, exist_ok=True)
    prof = os.path.join(outdir, "_prof")
    subprocess.run([_soffice(), "--headless", "--norestore", "--invisible",
                    f"-env:UserInstallation={profile_url(prof)}",
                    "--convert-to", "pdf", "--outdir", outdir, pptx],
                   capture_output=True, text=True, timeout=900)
    pdfs = glob.glob(os.path.join(outdir, "*.pdf"))
    shutil.rmtree(prof, ignore_errors=True)
    return pdfs[0] if pdfs else None


def ink_bbox(page, white=250):
    """页面内容的包围盒（排除纯白背景）。"""
    pm = page.get_pixmap(dpi=150)
    import numpy as np
    a = np.frombuffer(pm.samples, dtype=np.uint8).reshape(pm.height, pm.width, pm.n)
    rgb = a[:, :, :3]
    nonwhite = (rgb.min(axis=2) < white)
    ys, xs = np.where(nonwhite)
    if len(xs) == 0:
        return page.rect
    sx = page.rect.width / pm.width
    sy = page.rect.height / pm.height
    return pymupdf.Rect(xs.min() * sx, ys.min() * sy,
                        (xs.max() + 1) * sx, (ys.max() + 1) * sy)


def export(pptx, out_pdf, margin=0.0):
    tmp = tempfile.mkdtemp()
    src = to_pdf(pptx, tmp)
    if not src:
        shutil.rmtree(tmp, ignore_errors=True)
        return None
    doc = pymupdf.open(src)
    out = pymupdf.open()
    info = []
    for page in doc:
        bb = ink_bbox(page)
        bb = pymupdf.Rect(bb.x0 - margin, bb.y0 - margin,
                          bb.x1 + margin, bb.y1 + margin)
        bb = bb & page.rect
        np_ = out.new_page(width=bb.width, height=bb.height)
        np_.show_pdf_page(np_.rect, doc, page.number, clip=bb)
        info.append({"page_w": round(bb.width, 2), "page_h": round(bb.height, 2)})
    os.makedirs(os.path.dirname(os.path.abspath(out_pdf)), exist_ok=True)
    out.save(out_pdf, garbage=4, deflate=True)
    out.close()
    doc.close()
    shutil.rmtree(tmp, ignore_errors=True)
    return info


if __name__ == "__main__":
    pptx, out = sys.argv[1], sys.argv[2]
    print(export(pptx, out))
