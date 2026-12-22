#!/usr/bin/env python3
"""Build the self-contained image-to-editable-pptx project page.

    python3 site/src/build_site.py            # write site/index.html
    python3 site/src/build_site.py --check    # verify site/index.html matches a rebuild

Inputs
    site/src/style.css   page CSS (stone / blue / emerald tokens from docs/gen_diagrams.py)
    site/src/body.html   page markup with {{IMG:name}} placeholders
    site/src/app.js      theme toggle, motion pause, copy buttons, tabs
    docs/*-{light,dark}.svg   README illustration pairs, embedded as data-URI images

Everything is inlined: the built page makes no external requests except links.
The docs SVGs keep their own <style> blocks and gradient ids, so they are embedded
as base64 <img> data URIs instead of inline SVG (no selector or id collisions).
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = HERE.parent
ROOT = SITE.parent

SITE_URL = "https://ktommy-star.github.io/image-to-editable-pptx/"
OG_IMAGE = SITE_URL + "og-cover.png"
TITLE = "image-to-editable-pptx — 把图片重建成每个元素都能单独编辑的 PowerPoint"
DESCRIPTION = ("把任意可拆解的图片（截图、导出的图表、AI 生成的示意图、清晰扫描件）重建为对象级可编辑的 PowerPoint："
               "文字是文本框、几何图形是原生形状、位图素材是独立图片。默认交付 PPTX 成片即结束，"
               "字号标定、导出 PDF、插入 LaTeX 都是明确要求才做的可选扩展。")

# placeholder -> (light svg, dark svg, alt, width, height) relative to repo root
IMG = {
    "hero": ("docs/hero-light.svg", "docs/hero-dark.svg",
             "左边是扁平源图，右边是重建后的同一张图，标题、柱形和图标都被标注为可单独编辑的元素", 1040, 540),
    "scope": ("docs/scope-light.svg", "docs/scope-dark.svg",
              "适用范围：截图、导出的图表、生成的示意图、幻灯片截图适用；纯照片、手写稿不适用", 1040, 320),
    "output": ("docs/output-light.svg", "docs/output-dark.svg",
               "一个 PPTX 文件里的对象统计：文本框 24、原生形状 27、独立图片 4、连接线/箭头 8；结构自检通过，无整页截图", 1040, 256),
    "pipeline": ("docs/pipeline-light.svg", "docs/pipeline-dark.svg",
                 "三阶段流程：对象级重建、精修、交付成片", 1040, 240),
    "extras": ("docs/extras-light.svg", "docs/extras-dark.svg",
               "默认交付到 PPTX 成片就结束；字号标定、导出 PDF、一键流程、拆分复合图、插入 LaTeX 属于可选扩展，只有明确要求才执行", 1040, 270),
}

# inline brand / footer mark (original geometry for this page, not from docs/)
MARK_SVG = (
    '<svg viewBox="0 0 48 48" aria-hidden="true">'
    '<defs><linearGradient id="mk" x1="0" y1="0" x2="1" y2="1">'
    '<stop offset="0" stop-color="#3b82f6"/><stop offset="1" stop-color="#10b981"/>'
    '</linearGradient></defs>'
    '<rect x="9" y="12" width="30" height="24" rx="5" fill="none" stroke="url(#mk)" stroke-width="2.6"/>'
    '<path d="M18 20 H30 M24 20 V29" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"/>'
    '<rect x="6.5" y="9.5" width="5" height="5" rx="1" fill="var(--panel)" stroke="#2563eb" stroke-width="1.8"/>'
    '<rect x="36.5" y="9.5" width="5" height="5" rx="1" fill="var(--panel)" stroke="#2563eb" stroke-width="1.8"/>'
    '<rect x="6.5" y="33.5" width="5" height="5" rx="1" fill="var(--panel)" stroke="#10b981" stroke-width="1.8"/>'
    '<rect x="36.5" y="33.5" width="5" height="5" rx="1" fill="var(--panel)" stroke="#10b981" stroke-width="1.8"/>'
    '</svg>'
)


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def data_uri(svg: str) -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


def img_block(name: str) -> str:
    light, dark, alt, w, h = IMG[name]
    l_svg = read(ROOT / light)
    d_svg = read(ROOT / dark)
    return (
        f'<span class="img-pair only-light"><img src="{data_uri(l_svg)}" alt="{alt}" width="{w}" height="{h}" decoding="async"></span>'
        f'<span class="img-pair only-dark"><img src="{data_uri(d_svg)}" alt="{alt}" width="{w}" height="{h}" decoding="async"></span>'
    )


def build() -> str:
    body = read(HERE / "body.html")
    css = read(HERE / "style.css")
    js = read(HERE / "app.js")

    def repl(m: re.Match) -> str:
        name = m.group(1)
        if name not in IMG:
            raise SystemExit(f"unknown image placeholder: {name}")
        return img_block(name)

    body = re.sub(r"\{\{IMG:([a-z]+)\}\}", repl, body)
    if "{{IMG:" in body:
        raise SystemExit("unresolved image placeholder")
    body = body.replace("{{MARK}}", MARK_SVG)

    favicon_svg = MARK_SVG.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ')
    favicon = base64.b64encode(favicon_svg.encode("utf-8")).decode("ascii")
    head = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{TITLE}</title>
<meta name="description" content="{DESCRIPTION}">
<link rel="canonical" href="{SITE_URL}">
<meta name="theme-color" content="#fafaf9" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0d1117" media="(prefers-color-scheme: dark)">
<link rel="icon" type="image/svg+xml" href="data:image/svg+xml;base64,{favicon}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="image-to-editable-pptx">
<meta property="og:title" content="{TITLE}">
<meta property="og:description" content="{DESCRIPTION}">
<meta property="og:url" content="{SITE_URL}">
<meta property="og:image" content="{OG_IMAGE}">
<meta property="og:image:width" content="1280">
<meta property="og:image:height" content="640">
<meta property="og:locale" content="zh_CN">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{TITLE}">
<meta name="twitter:description" content="{DESCRIPTION}">
<meta name="twitter:image" content="{OG_IMAGE}">
<meta name="citation_title" content="image-to-editable-pptx: reconstruct flat images as object-level editable PowerPoint">
<meta name="citation_author" content="KTommy-star">
<meta name="citation_publication_date" content="2026/12/21">
<meta name="citation_abstract_html_url" content="{SITE_URL}">
<meta name="citation_keywords" content="PowerPoint; PPTX; object-level reconstruction; editable slides; python-pptx; LibreOffice; agent skill">
<script type="application/ld+json">
{{"@context":"https://schema.org","@type":"SoftwareApplication","name":"image-to-editable-pptx","applicationCategory":"DeveloperApplication","operatingSystem":"macOS, Linux, Windows","softwareVersion":"2.0.0","license":"https://opensource.org/licenses/MIT","codeRepository":"https://github.com/KTommy-star/image-to-editable-pptx","url":"{SITE_URL}","description":"{DESCRIPTION}","author":{{"@type":"Person","name":"KTommy-star","url":"https://github.com/KTommy-star"}}}}
</script>
<script>(function(){{try{{var t=localStorage.getItem('i2e-theme');if(t==='light'||t==='dark')document.documentElement.setAttribute('data-theme',t);}}catch(e){{}}}})();document.documentElement.classList.add('js');</script>
<style>
{css}
</style>
</head>
<body>
{body}
<script>
{js}
</script>
</body>
</html>
"""
    return head


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="verify site/index.html matches a rebuild")
    args = ap.parse_args()
    out = build()
    target = SITE / "index.html"
    size_kb = len(out.encode("utf-8")) / 1024
    digest = hashlib.md5(out.encode("utf-8")).hexdigest()[:10]
    if args.check:
        if not target.exists() or target.read_text(encoding="utf-8") != out:
            print("DRIFT  site/index.html")
            return 1
        print(f"site/index.html  {size_kb:.1f} KB  md5 {digest}  SITE CHECK OK")
        return 0
    target.write_text(out, encoding="utf-8")
    print(f"site/index.html  {size_kb:.1f} KB  md5 {digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
