# -*- coding: utf-8 -*-
"""用 LibreOffice headless 把 PPTX 导出为逐页 PNG。"""
import sys, os, subprocess, glob, shutil

try:
    from platform_paths import soffice as _soffice, profile_url
except ImportError:
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from platform_paths import soffice as _soffice, profile_url


def render(pptx, outdir, dpi=150):
    pptx = os.path.abspath(pptx)
    outdir = os.path.abspath(outdir)
    if os.path.isdir(outdir):
        shutil.rmtree(outdir)
    os.makedirs(outdir, exist_ok=True)
    prof = os.path.join(outdir, "_prof")
    cmd = [_soffice(), "--headless", "--norestore", "--invisible",
           f"-env:UserInstallation={profile_url(prof)}",
           "--convert-to", f"png:impress_png_Export:PixelWidth={{$1}},PixelHeight={{$2}}",
           "--outdir", outdir, pptx]
    # 先转 PDF 再转 PNG 更稳定
    cmd = [_soffice(), "--headless", "--norestore", "--invisible",
           f"-env:UserInstallation={profile_url(prof)}",
           "--convert-to", "pdf", "--outdir", outdir, pptx]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    pdfs = glob.glob(os.path.join(outdir, "*.pdf"))
    if not pdfs:
        return [], r.stdout + r.stderr
    pdf = pdfs[0]
    # PDF -> PNG
    try:
        import fitz
    except ImportError:
        return [], "need pymupdf"
    doc = fitz.open(pdf)
    out = []
    for i, page in enumerate(doc):
        pm = page.get_pixmap(dpi=dpi)
        p = os.path.join(outdir, f"page_{i + 1:03d}.png")
        pm.save(p)
        out.append(p)
    doc.close()
    shutil.rmtree(prof, ignore_errors=True)
    return out, r.stdout + r.stderr


if __name__ == "__main__":
    files, log = render(sys.argv[1], sys.argv[2])
    print("RENDERED", len(files))
    for f in files:
        print(" ", f)
    if log.strip():
        print("LOG:", log.strip()[:400])
