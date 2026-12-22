# -*- coding: utf-8 -*-
"""把 PPTX 按目标文档既有图的版式规格导出：内容裁边后缩放到固定宽度，
居中放在 A4 横向 842x595pt 页面上（与项目现有的 fig-*.pdf 一致）。

用法: python3 scripts/legacy_export.py <in.pptx> <out.pdf>
"""
import sys, os, subprocess, tempfile, shutil, glob
import numpy as np
import pymupdf

try:
    from platform_paths import soffice as _soffice, profile_url
except ImportError:
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from platform_paths import soffice as _soffice, profile_url
# 目标版式规格：页面尺寸、内容宽、内容高上限。
# 这些是「A4 横向 + 内容居中」这类既有图格式的示例值，
# 用环境变量覆盖成你目标文档实测到的规格。
PAGE_W = float(os.environ.get("FIG_PAGE_W", "842.0"))
PAGE_H = float(os.environ.get("FIG_PAGE_H", "595.0"))
CONTENT_W = float(os.environ.get("FIG_CONTENT_W", "748.0"))
CONTENT_MAX_H = float(os.environ.get("FIG_CONTENT_H", "380.0"))


def to_pdf(pptx, outdir):
    prof = os.path.join(outdir, "_prof")
    subprocess.run([_soffice(), "--headless", "--norestore", "--invisible",
                    f"-env:UserInstallation={profile_url(prof)}",
                    "--convert-to", "pdf", "--outdir", outdir, pptx],
                   capture_output=True, text=True, timeout=900)
    pdfs = glob.glob(os.path.join(outdir, "*.pdf"))
    shutil.rmtree(prof, ignore_errors=True)
    return pdfs[0] if pdfs else None


def ink_bbox(page, white=250):
    pm = page.get_pixmap(dpi=150)
    a = np.frombuffer(pm.samples, dtype=np.uint8).reshape(pm.height, pm.width, pm.n)
    rgb = a[:, :, :3]
    ys, xs = np.where(rgb.min(axis=2) < white)
    if len(xs) == 0:
        return page.rect
    sx = page.rect.width / pm.width
    sy = page.rect.height / pm.height
    return pymupdf.Rect(xs.min() * sx, ys.min() * sy,
                        (xs.max() + 1) * sx, (ys.max() + 1) * sy)


def export(pptx, out_pdf):
    tmp = tempfile.mkdtemp()
    src = to_pdf(pptx, tmp)
    if not src:
        shutil.rmtree(tmp, ignore_errors=True)
        raise RuntimeError("LibreOffice 转换失败")
    doc = pymupdf.open(src)
    page = doc[0]
    bb = ink_bbox(page)
    # 缩放：宽度取 CONTENT_W，高度不超过 CONTENT_MAX_H
    k = min(CONTENT_W / bb.width, CONTENT_MAX_H / bb.height)
    w, h = bb.width * k, bb.height * k
    x0 = (PAGE_W - w) / 2.0
    y0 = (PAGE_H - h) / 2.0
    out = pymupdf.open()
    np_ = out.new_page(width=PAGE_W, height=PAGE_H)
    np_.show_pdf_page(pymupdf.Rect(x0, y0, x0 + w, y0 + h), doc, 0, clip=bb)
    os.makedirs(os.path.dirname(os.path.abspath(out_pdf)), exist_ok=True)
    out.save(out_pdf, garbage=4, deflate=True)
    out.close()
    doc.close()
    shutil.rmtree(tmp, ignore_errors=True)
    return {"content_w": round(w, 1), "content_h": round(h, 1),
            "x0": round(x0, 1), "y0": round(y0, 1),
            "trim_bp": f"{x0:.0f}bp {PAGE_H - (y0 + h):.0f}bp "
                       f"{PAGE_W - (x0 + w):.0f}bp {y0:.0f}bp"}


if __name__ == "__main__":
    print(export(sys.argv[1], sys.argv[2]))
