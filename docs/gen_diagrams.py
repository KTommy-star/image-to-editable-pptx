# -*- coding: utf-8 -*-
"""生成 README 用的五组示意图，每组都出浅色 / 深色两个版本。

双主题适配方式：不用 SVG 内部的 prefers-color-scheme（移动端 / App 内
渲染不可靠），而是导出两份独立文件，README 里用 <picture> 按主题切换。
这样由 GitHub 自己的主题状态决定，跟客户端无关。

用法: python3 docs/gen_diagrams.py
"""
import os

OUT = os.path.dirname(os.path.abspath(__file__))

LIGHT = dict(
    bg1="#fafaf9", bg2="#f1f0ee",
    surface1="#ffffff", surface2="#fbfbfa",
    border="#e7e5e4", border2="#f5f5f4",
    plot="#f8fafc",
    ink="#0c0a09", ink2="#292524", mut="#78716c", faint="#a8a29e",
    shadow="#1c1917",
    barA1="#fcd34d", barA2="#f59e0b",
    barB1="#6ee7b7", barB2="#10b981",
    barC1="#cbd5e1", barC2="#94a3b8",
    pillA="#fde047", pillB="#86efac",
    iconBg="#ddd6fe", iconFg="#7c3aed",
    tagFlat="#a8a29e", tagEdit="#10b981",
    c1="#3b82f6", c1s="#dbeafe",
    c2="#10b981", c2s="#d1fae5",
    c3="#f59e0b", c3s="#fef3c7",
    blob1="#6366f1", blob2="#10b981",
    handle="#ffffff",
    thumbGreen="#ecfdf5", thumbViolet="#f5f3ff",
    vio1="#a78bfa", vio2="#8b5cf6",
    # no drop shadows: README assets are clipped hard at the SVG viewBox, so a shadow
    # would either get cut off at the boundary or visually detach from the page.
    shadow_alpha=0,
)

DARK = dict(
    bg1="#0d1117", bg2="#161b22",
    surface1="#1c2128", surface2="#161b22",
    border="#30363d", border2="#21262d",
    plot="#0d1117",
    ink="#e6edf3", ink2="#c9d1d9", mut="#9aa4b2", faint="#6e7681",
    shadow="#000000",
    barA1="#fbbf24", barA2="#b45309",
    barB1="#34d399", barB2="#047857",
    barC1="#64748b", barC2="#334155",
    pillA="#facc15", pillB="#4ade80",
    iconBg="#3b1d7a", iconFg="#c4b5fd",
    tagFlat="#6e7681", tagEdit="#059669",
    c1="#60a5fa", c1s="#1e3a5f",
    c2="#34d399", c2s="#064e3b",
    c3="#fbbf24", c3s="#4a3508",
    blob1="#6366f1", blob2="#10b981",
    handle="#0d1117",
    thumbGreen="#064e3b", thumbViolet="#2e1a5e",
    vio1="#a78bfa", vio2="#c4b5fd",
    shadow_alpha=0,  # same reason as light: no shadow may be clipped at the SVG boundary
)

FONT = ('-apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", '
        '"Hiragino Sans GB", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif')
FONT_ATTR = FONT.replace('"', '&quot;')


def css(P):
    return f"""
    .ink  {{ fill: {P['ink']}; }}
    .ink2 {{ fill: {P['ink2']}; }}
    .mut  {{ fill: {P['mut']}; }}
    .faint{{ fill: {P['faint']}; }}
    .h1 {{ font: 700 19px {FONT}; }}
    .h2 {{ font: 600 16px {FONT}; }}
    .b1 {{ font: 400 13.5px {FONT}; }}
    .b2 {{ font: 400 12.5px {FONT}; }}
    .n  {{ font: 700 13px {FONT}; }}
    .tg {{ font: 700 11.5px {FONT}; letter-spacing: .06em; }}
    """


def defs(P, W, H):
    return f"""
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{P['bg1']}"/>
      <stop offset="1" stop-color="{P['bg2']}"/>
    </linearGradient>
    <radialGradient id="blobA" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0" stop-color="{P['blob1']}" stop-opacity="0.16"/>
      <stop offset="1" stop-color="{P['blob1']}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="blobB" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0" stop-color="{P['blob2']}" stop-opacity="0.14"/>
      <stop offset="1" stop-color="{P['blob2']}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="surf" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{P['surface1']}"/>
      <stop offset="1" stop-color="{P['surface2']}"/>
    </linearGradient>
    <linearGradient id="barA" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{P['barA1']}"/><stop offset="1" stop-color="{P['barA2']}"/>
    </linearGradient>
    <linearGradient id="barB" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{P['barB1']}"/><stop offset="1" stop-color="{P['barB2']}"/>
    </linearGradient>
    <linearGradient id="barC" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{P['barC1']}"/><stop offset="1" stop-color="{P['barC2']}"/>
    </linearGradient>
    <linearGradient id="pill" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{P['pillA']}"/><stop offset="0.36" stop-color="{P['pillA']}"/>
      <stop offset="0.36" stop-color="{P['pillB']}"/><stop offset="1" stop-color="{P['pillB']}"/>
    </linearGradient>
    <linearGradient id="gloss" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#ffffff" stop-opacity="0.55"/>
      <stop offset="0.5" stop-color="#ffffff" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="swoosh" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{P['c1']}"/><stop offset="1" stop-color="{P['c2']}"/>
    </linearGradient>
    <filter id="lift" x="-20%" y="-20%" width="140%" height="150%">
      <feDropShadow dx="0" dy="7" stdDeviation="7" flood-color="{P['shadow']}" flood-opacity="{0.22 * P['shadow_alpha']:.2f}"/>
    </filter>
    <filter id="sh" x="-12%" y="-12%" width="124%" height="132%">
      <feDropShadow dx="0" dy="20" stdDeviation="18" flood-color="{P['shadow']}" flood-opacity="{0.14 * P['shadow_alpha']:.2f}"/>
      <feDropShadow dx="0" dy="4"  stdDeviation="5"  flood-color="{P['shadow']}" flood-opacity="{0.10 * P['shadow_alpha']:.2f}"/>
    </filter>
    <filter id="chip" x="-25%" y="-25%" width="150%" height="150%">
      <feDropShadow dx="0" dy="3" stdDeviation="3" flood-color="{P['shadow']}" flood-opacity="{0.22 * P['shadow_alpha']:.2f}"/>
    </filter>
    <pattern id="dots" width="7" height="7" patternUnits="userSpaceOnUse">
      <circle cx="1.5" cy="1.5" r="1" fill="{P['faint']}" opacity="0.22"/>
    </pattern>
  </defs>
"""


def spark(x, y, r, fill, op=1.0):
    """四芒星装饰。"""
    k = r * 0.22
    return (f'<path d="M{x},{y-r} Q{x+k},{y-k} {x+r},{y} Q{x+k},{y+k} {x},{y+r} '
            f'Q{x-k},{y+k} {x-r},{y} Q{x-k},{y-k} {x},{y-r} Z" fill="{fill}" opacity="{op}"/>')


def card(P, x, y, w, h, label, tag, tagfill):
    """一张卡片：双层投影 + 渐变表面 + 顶部高光。"""
    return f"""
  <g transform="translate({x},{y})">
    <rect width="{w}" height="{h}" rx="20" fill="url(#surf)" stroke="{P['border']}" stroke-width="1.5" filter="url(#sh)"/>
    <rect x="1" y="1" width="{w-2}" height="{h*0.42:.0f}" rx="19" fill="url(#gloss)" opacity="0.35"/>
    <g transform="translate({w-74},-13)" filter="url(#chip)">
      <rect width="66" height="26" rx="13" fill="{tagfill}"/>
      <text x="33" y="17.5" text-anchor="middle" class="tg" fill="#ffffff">{tag}</text>
    </g>
  </g>"""


def slide_content(P, x, y):
    """卡片里的幻灯片内容（左右两侧完全相同）。"""
    bars = [(52, 38, "barA"), (94, 58, "barB"), (136, 48, "barC"),
            (178, 72, "barA"), (220, 42, "barB")]
    b = "".join(f'<rect x="{bx}" y="{150-bh}" width="26" height="{bh}" rx="5" fill="url(#{g})"/>'
                for bx, bh, g in bars)
    return f"""
  <g transform="translate({x},{y})">
    <rect x="22" y="24" width="176" height="26" rx="13" fill="url(#pill)"/>
    <rect x="22" y="66" width="256" height="96" rx="11" fill="{P['plot']}" stroke="{P['border']}" stroke-width="1.5"/>
    <line x1="38" y1="150" x2="262" y2="150" stroke="{P['border']}" stroke-width="1.6" stroke-linecap="round"/>
    {b}
    <g transform="translate(22,178)">
      <rect width="46" height="42" rx="12" fill="{P['iconBg']}"/>
      <circle cx="15.5" cy="17.5" r="3.6" fill="{P['iconFg']}"/>
      <circle cx="30.5" cy="17.5" r="3.6" fill="{P['iconFg']}"/>
      <path d="M14 28.5 q8.5 6.5 18 0" stroke="{P['iconFg']}" stroke-width="2.6" fill="none" stroke-linecap="round"/>
    </g>
    <rect x="80"  y="186" width="86"  height="16" rx="8" fill="{P['c1s']}"/>
    <rect x="174" y="186" width="104" height="16" rx="8" fill="{P['c1s']}"/>
  </g>"""


def selection(P, x, y, w, h, color, rx=7):
    """选中框 + 四角控制点。"""
    hs = 8
    o = hs / 2
    handles = "".join(
        f'<rect x="{cx-o}" y="{cy-o}" width="{hs}" height="{hs}" rx="2" '
        f'fill="{P["handle"]}" stroke="{color}" stroke-width="2.2"/>'
        for cx, cy in [(x, y), (x + w, y), (x, y + h), (x + w, y + h)])
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="none" '
            f'stroke="{color}" stroke-width="2.2" stroke-dasharray="6 4"/>{handles}')


def badge(x, y, n, color):
    return (f'<g transform="translate({x},{y})" filter="url(#chip)">'
            f'<circle cx="13" cy="13" r="13" fill="{color}"/>'
            f'<text x="13" y="17.8" text-anchor="middle" class="n" fill="#ffffff">{n}</text></g>')


# ══════════════════════════════════════════════ hero
def deco(P):
    """散落的装饰小元素：圆点、圆环、波浪、加号。"""
    return f"""
  <g opacity="0.5">
    <circle cx="66"  cy="96"  r="7"   fill="{P['c3']}" opacity="0.55"/>
    <circle cx="978" cy="128" r="5"   fill="{P['c1']}" opacity="0.6"/>
    <circle cx="512" cy="64"  r="4"   fill="{P['c2']}" opacity="0.6"/>
    <circle cx="96"  cy="398" r="4.5" fill="{P['c2']}" opacity="0.5"/>
    <circle cx="968" cy="356" r="6"   fill="{P['c3']}" opacity="0.45"/>
    <circle cx="486" cy="404" r="3.5" fill="{P['c1']}" opacity="0.5"/>
    <circle cx="556" cy="404" r="2.5" fill="{P['c3']}" opacity="0.5"/>
    <circle cx="520" cy="404" r="2"   fill="{P['c2']}" opacity="0.5"/>
    <circle cx="904" cy="52"  r="11"  fill="none" stroke="{P['c1']}" stroke-width="2.4" opacity="0.4"/>
    <circle cx="30"  cy="250" r="9"   fill="none" stroke="{P['c3']}" stroke-width="2.2" opacity="0.4"/>
    <path d="M846 44 q7 -8 14 0 t14 0 t14 0" stroke="{P['c2']}" stroke-width="2.6"
          fill="none" stroke-linecap="round" opacity="0.5"/>
    <path d="M158 418 q6 -7 12 0 t12 0 t12 0" stroke="{P['c3']}" stroke-width="2.4"
          fill="none" stroke-linecap="round" opacity="0.45"/>
    <path d="M26 148 h12 M32 142 v12" stroke="{P['c1']}" stroke-width="2.6" stroke-linecap="round" opacity="0.5"/>
    <path d="M1004 268 h11 M1009.5 262.5 v11" stroke="{P['c2']}" stroke-width="2.6" stroke-linecap="round" opacity="0.5"/>
    <path d="M448 30 h10 M453 25 v10" stroke="{P['c3']}" stroke-width="2.4" stroke-linecap="round" opacity="0.45"/>
  </g>"""


def slide_content(P, lifted=False):
    """卡片里的幻灯片内容。lifted=True 时被标注的三个元素带投影浮起。"""
    bars = [(52, 38, "barA"), (94, 58, "barB"), (136, 48, "barC"),
            (178, 72, "barA"), (220, 42, "barB")]
    b = "".join(f'<rect x="{bx}" y="{150-bh}" width="26" height="{bh}" rx="6" fill="url(#{g})"/>'
                for bx, bh, g in bars)
    return f"""
    <rect x="22" y="24" width="176" height="26" rx="13" fill="url(#pill)"/>
    <rect x="22" y="66" width="256" height="96" rx="12" fill="{P['plot']}" stroke="{P['border']}" stroke-width="1.5"/>
    <line x1="38" y1="150" x2="262" y2="150" stroke="{P['border']}" stroke-width="1.8" stroke-linecap="round"/>
    {b}
    <g transform="translate(22,178)">
      <rect width="46" height="42" rx="13" fill="{P['iconBg']}"/>
      <circle cx="15.5" cy="17.5" r="3.8" fill="{P['iconFg']}"/>
      <circle cx="30.5" cy="17.5" r="3.8" fill="{P['iconFg']}"/>
      <path d="M14 28.5 q8.5 7 18 0" stroke="{P['iconFg']}" stroke-width="2.8" fill="none" stroke-linecap="round"/>
    </g>
    <rect x="80"  y="186" width="86"  height="16" rx="8" fill="{P['c1s']}"/>
    <rect x="174" y="186" width="104" height="16" rx="8" fill="{P['c1s']}"/>"""


def lift(P, x, y, w, h, rx=12):
    """把一块区域重新画一遍并加投影，看起来像被拎起来。"""
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
            f'fill="{P["surface1"]}" filter="url(#lift)"/>')


def hero(P):
    W, H = 1040, 540
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'role="img" aria-label="左边是扁平源图，右边是重建后的同一张图，标题、柱形和图标都被标注为可单独编辑的元素">']
    s.append(f"<style>{css(P)}</style>")
    s.append(defs(P, W, H))
    s.append(deco(P))

    # ── 左：源图（微微左倾）
    s.append(f'<text x="70" y="60" class="h1 ink">源图</text>')
    s.append(f'<g transform="translate(232,232) rotate(-3.5) translate(-150,-120)">')
    s.append(f'<rect width="300" height="240" rx="22" fill="url(#surf)" stroke="{P["border"]}" '
             f'stroke-width="1.6" filter="url(#sh)"/>')
    s.append(f'<rect x="1" y="1" width="298" height="100" rx="21" fill="url(#gloss)" opacity="0.35"/>')
    s.append(slide_content(P))
    s.append(f'<rect width="300" height="240" rx="22" fill="url(#dots)"/>')
    s.append(f'<g transform="translate(222,-14)" filter="url(#chip)">'
             f'<rect width="66" height="28" rx="14" fill="{P["tagFlat"]}"/>'
             f'<text x="33" y="19" text-anchor="middle" class="tg" fill="#ffffff">PNG</text></g>')
    s.append('</g>')
    s.append(f'<text x="70" y="392" class="b1 mut">一张扁平的图 —— 改一个字要回原工具重新导出</text>')

    # ── 中：流动曲线箭头
    s.append(f"""
  <g>
    <path d="M392 246 C 448 168, 566 168, 624 232" stroke="url(#swoosh)" stroke-width="7"
          fill="none" stroke-linecap="round"/>
    <path d="M0 0 L-24 -11 L-24 11 Z" transform="translate(627,235) rotate(47.8)" fill="{P['c2']}"/>
    <path d="M404 276 C 456 214, 556 214, 606 262" stroke="{P['faint']}" stroke-width="2.4"
          fill="none" stroke-linecap="round" stroke-dasharray="2 8" opacity="0.7"/>
    <g filter="url(#chip)">
      <rect x="458" y="112" width="96" height="34" rx="17" fill="url(#swoosh)"/>
      <text x="506" y="135" text-anchor="middle" class="h2" fill="#ffffff">重建</text>
    </g>
  </g>""")
    s.append(spark(430, 196, 10, P["c3"], 0.9))
    s.append(spark(596, 178, 13, P["c2"], 0.9))
    s.append(spark(566, 296, 7, P["c1"], 0.8))
    s.append(spark(452, 302, 5, P["c3"], 0.7))

    # ── 右：同一张图，可编辑（微微右倾）
    s.append(f'<text x="660" y="60" class="h1 ink">可编辑 PPTX</text>')
    s.append(f'<g transform="translate(808,232) rotate(3.5) translate(-150,-120)">')
    s.append(f'<rect width="300" height="240" rx="22" fill="url(#surf)" stroke="{P["border"]}" '
             f'stroke-width="1.6" filter="url(#sh)"/>')
    s.append(f'<rect x="1" y="1" width="298" height="100" rx="21" fill="url(#gloss)" opacity="0.35"/>')
    s.append(slide_content(P))
    # ① 标题被拎起
    s.append(lift(P, 14, 16, 192, 42, 16))
    s.append(f'<rect x="22" y="24" width="176" height="26" rx="13" fill="url(#pill)"/>')
    s.append(selection(P, 16, 18, 188, 38, P["c1"], 16))
    s.append(f'<line x1="152" y1="28" x2="152" y2="46" stroke="{P["c1"]}" stroke-width="2.2" stroke-linecap="round"/>')
    s.append(badge(208, 8, "1", P["c1"]))
    # ② 柱形被拎起
    s.append(lift(P, 86, 80, 42, 74, 12))
    s.append(f'<rect x="94" y="92" width="26" height="58" rx="6" fill="url(#barB)"/>')
    s.append(selection(P, 88, 82, 38, 70, P["c2"], 12))
    s.append(badge(128, 66, "2", P["c2"]))
    # ③ 图标被拎起
    s.append(lift(P, 14, 170, 62, 58, 16))
    s.append(f'<g transform="translate(22,178)">'
             f'<rect width="46" height="42" rx="13" fill="{P["iconBg"]}"/>'
             f'<circle cx="15.5" cy="17.5" r="3.8" fill="{P["iconFg"]}"/>'
             f'<circle cx="30.5" cy="17.5" r="3.8" fill="{P["iconFg"]}"/>'
             f'<path d="M14 28.5 q8.5 7 18 0" stroke="{P["iconFg"]}" stroke-width="2.8" fill="none" stroke-linecap="round"/></g>')
    s.append(selection(P, 16, 172, 58, 54, P["c3"], 16))
    s.append(badge(76, 156, "3", P["c3"]))
    s.append(f'<g transform="translate(212,-14)" filter="url(#chip)">'
             f'<rect width="76" height="28" rx="14" fill="{P["tagEdit"]}"/>'
             f'<text x="38" y="19" text-anchor="middle" class="tg" fill="#ffffff">PPTX</text></g>')
    s.append('</g>')
    s.append(f'<text x="660" y="392" class="b1 mut">同一张图 —— 但每个元素都能单独选中</text>')

    # ── 底部：横向图例
    rows = [("1", P["c1"], "文本框", "标题、标签、数字、脚注"),
            ("2", P["c2"], "原生形状", "卡片、边框、柱形、箭头"),
            ("3", P["c3"], "独立图片", "图标、插画、照片")]
    for i, (n, c, t1, t2) in enumerate(rows):
        x = 70 + i * 308
        s.append(f'<g transform="translate({x},440)">'
                 f'<rect width="292" height="72" rx="18" fill="url(#surf)" stroke="{P["border"]}" '
                 f'stroke-width="1.4" filter="url(#sh)"/>'
                 f'{badge(20, 18, n, c)}'
                 f'<text x="58" y="34" class="h2 ink">{t1}</text>'
                 f'<text x="58" y="55" class="b2 mut">{t2}</text></g>')

    s.append("</svg>")
    return "\n".join(s)


# ══════════════════════════════════════════════ scope
def scope(P):
    W, H = 1040, 320
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'role="img" aria-label="适用范围：截图、导出的图表、生成的示意图、幻灯片截图适用；纯照片、手写稿不适用">']
    s.append(f"<style>{css(P)}</style>")
    s.append(defs(P, W, H))

    s.append(f'<circle cx="50" cy="38" r="13" fill="{P["c2"]}"/>'
             f'<path d="M44 38.5 l4.4 4.4 L56.5 34" stroke="#ffffff" stroke-width="2.6" '
             f'fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
             f'<text x="74" y="44" class="h1 ink">适用</text>'
             f'<text x="128" y="44" class="b1 mut">能拆成「文字 + 几何 + 位图」的图</text>')

    cards = [
        ("截图", P["c1s"], P["c1"],
         f'<rect x="10" y="9" width="56" height="7" rx="3.5" fill="{P["c1"]}" opacity=".85"/>'
         f'<rect x="10" y="23" width="80" height="5" rx="2.5" fill="{P["c1"]}" opacity=".45"/>'
         f'<rect x="10" y="33" width="62" height="5" rx="2.5" fill="{P["c1"]}" opacity=".45"/>'
         f'<rect x="10" y="45" width="30" height="7" rx="3.5" fill="{P["c1"]}"/>'),
        ("导出的图表", P["thumbGreen"], P["c2"],
         "".join(f'<rect x="{14+i*18}" y="{52-h}" width="12" height="{h}" rx="3" fill="url(#barB)"/>'
                 for i, h in enumerate([18, 30, 24, 38]))),
        ("生成的示意图", P["thumbViolet"], P["vio2"],
         f'<rect x="10" y="16" width="26" height="19" rx="5" fill="{P["vio1"]}"/>'
         f'<rect x="64" y="16" width="26" height="19" rx="5" fill="{P["vio1"]}"/>'
         f'<line x1="36" y1="25.5" x2="62" y2="25.5" stroke="{P["vio2"]}" stroke-width="2.2"/>'
         f'<path d="M62 25.5 l-8 -4.5 v9 z" fill="{P["vio2"]}"/>'
         f'<circle cx="23" cy="44" r="5.5" fill="{P["vio1"]}"/>'
         f'<circle cx="77" cy="44" r="5.5" fill="{P["vio1"]}"/>'),
        ("幻灯片截图", P["c3s"], P["c3"],
         f'<rect x="10" y="9" width="46" height="9" rx="4.5" fill="{P["c3"]}"/>'
         f'<rect x="10" y="26" width="80" height="4.5" rx="2.2" fill="{P["c3"]}" opacity=".45"/>'
         f'<rect x="10" y="36" width="64" height="4.5" rx="2.2" fill="{P["c3"]}" opacity=".45"/>'
         f'<rect x="10" y="47" width="28" height="7" rx="3.5" fill="{P["c3"]}"/>'),
    ]
    tilts = [-2.5, 1.8, -1.6, 2.4]
    for i, (name, bgc, _, inner) in enumerate(cards):
        x = 38 + i * 164
        s.append(f'<g transform="translate({x+75},138) rotate({tilts[i]}) translate(-75,-66)">'
                 f'<rect width="150" height="132" rx="18" fill="url(#surf)" stroke="{P["border"]}" '
                 f'stroke-width="1.5" filter="url(#sh)"/>'
                 f'<rect x="25" y="22" width="100" height="62" rx="10" fill="{bgc}"/>'
                 f'<g transform="translate(25,22)">{inner}</g>'
                 f'<text x="75" y="110" text-anchor="middle" class="h2 ink">{name}</text></g>')

    s.append(f'<circle cx="722" cy="38" r="13" fill="{P["faint"]}"/>'
             f'<path d="M717 33 L727 43 M727 33 L717 43" stroke="#ffffff" stroke-width="2.6" stroke-linecap="round"/>'
             f'<text x="746" y="44" class="h1 ink">不适用</text>')

    tilts2 = [1.8, -2.2]
    for i, (name, inner) in enumerate([
        ("纯照片", f'<circle cx="26" cy="22" r="8" fill="{P["barC1"]}"/>'
                   f'<path d="M4 56 L28 32 L46 46 L60 36 L78 56 Z" fill="{P["barC1"]}"/>'),
        ("手写稿", f'<path d="M10 18 q7 -7 14 0 t14 0 t14 0" stroke="{P["barC1"]}" stroke-width="2.6" '
                   f'fill="none" stroke-linecap="round"/>'
                   f'<path d="M10 33 q7 -7 14 0 t14 0 t14 0" stroke="{P["barC1"]}" stroke-width="2.6" '
                   f'fill="none" stroke-linecap="round"/>'
                   f'<path d="M10 48 q7 -7 14 0 t14 0" stroke="{P["barC1"]}" stroke-width="2.6" '
                   f'fill="none" stroke-linecap="round"/>'),
    ]):
        x = 712 + i * 164
        s.append(f'<g transform="translate({x+75},138) rotate({tilts2[i]}) translate(-75,-66)">'
                 f'<rect width="150" height="132" rx="18" fill="{P["surface2"]}" stroke="{P["border"]}" '
                 f'stroke-width="1.5" stroke-dasharray="5 4"/>'
                 f'<rect x="25" y="22" width="100" height="62" rx="10" fill="{P["plot"]}"/>'
                 f'<g transform="translate(25,22)">{inner}</g>'
                 f'<text x="75" y="110" text-anchor="middle" class="h2 mut">{name}</text></g>')

    s.append(f'<text x="712" y="250" class="b1 mut">没有可重建的结构 · 文字认不出 · 抠图会糊</text>')
    s.append('<circle cx="20" cy="180" r="6" fill="' + P['c3'] + '" opacity=".45"/>')
    s.append('<circle cx="692" cy="96" r="9" fill="none" stroke="' + P['c1'] + '" stroke-width="2.2" opacity=".35"/>')
    s.append('<path d="M8 40 q6 -7 12 0 t12 0" stroke="' + P['c2'] + '" stroke-width="2.4" fill="none" stroke-linecap="round" opacity=".45"/>')
    s.append('<path d="M1010 220 h11 M1015.5 214.5 v11" stroke="' + P['c3'] + '" stroke-width="2.4" stroke-linecap="round" opacity=".45"/>')
    s.append("</svg>")
    return "\n".join(s)


# ══════════════════════════════════════════════ pipeline
def pipeline(P):
    W, H = 1040, 240
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'role="img" aria-label="三阶段流程：对象级重建、精修、交付成片">']
    s.append(f"<style>{css(P)}</style>")
    s.append(defs(P, W, H))

    steps = [
        ("1", P["c1"], "对象级重建", ["测量 · 抠素材 · 抹内嵌文字", "分层构建"]),
        ("2", P["c2"], "精修", ["色块贴合文字 · 行对齐", "防溢出 · 放大 · 拆分"]),
        ("3", P["c3"], "交付成片", ["渲染验收 · 结构自检", "如实报告数量与偏差"]),
    ]
    CW = 280
    GAP = 66
    tilts = [-2.2, 1.6, -1.8]
    for i, (n, c, title, lines) in enumerate(steps):
        x = 40 + i * (CW + GAP)
        s.append(f'<g transform="translate({x+CW/2},96) rotate({tilts[i]}) translate({-CW/2},-62)">'
                 f'<rect width="{CW}" height="124" rx="20" fill="url(#surf)" stroke="{P["border"]}" '
                 f'stroke-width="1.5" filter="url(#sh)"/>'
                 f'<rect x="1" y="1" width="{CW-2}" height="50" rx="19" fill="url(#gloss)" opacity="0.3"/>'
                 f'{badge(22, 20, n, c)}'
                 f'<text x="62" y="39" class="h2 ink">{title}</text>'
                 f'<text x="24" y="76" class="b1 mut">{lines[0]}</text>'
                 f'<text x="24" y="97" class="b1 mut">{lines[1]}</text></g>')
        if i < 2:
            ax = x + CW + 18
            _c1, _c2 = P["c1"], P["c2"]
            s.append(f'<path d="M{ax} 96 h24" stroke="{_c1}" stroke-width="5.5" '
                     f'stroke-linecap="round" opacity="0.55"/>'
                     f'<path d="M0 0 L-17 -9 L-17 9 Z" '
                     f'transform="translate({ax+34},96)" fill="{_c2}"/>')

    s.append('<circle cx="20" cy="60" r="6" fill="' + P["c3"] + '" opacity=".45"/>')
    s.append('<circle cx="1018" cy="150" r="8" fill="none" stroke="' + P["c1"] + '" stroke-width="2.2" opacity=".35"/>')
    s.append('<path d="M500 14 q6 -7 12 0 t12 0" stroke="' + P["c2"] + '" stroke-width="2.4" fill="none" stroke-linecap="round" opacity=".45"/>')
    s.append(f'<text x="{W/2}" y="196" text-anchor="middle" class="b1 faint">'
             f'每阶段做完都要渲染出来看，不能靠「看起来不错」</text>')
    s.append("</svg>")
    return "\n".join(s)


# ══════════════════════════════════════════════ output
def compact_slide(P):
    """Compact 252×188 slide thumbnail used by the output / extras diagrams."""
    bars = [(44, 22, "barA"), (80, 34, "barB"), (116, 28, "barC"), (152, 42, "barA"), (188, 26, "barB")]
    b = "".join(f'<rect x="{bx}" y="{108-bh}" width="22" height="{bh}" rx="4.5" fill="url(#{g})"/>'
                for bx, bh, g in bars)
    return f"""
    <rect x="16" y="16" width="128" height="20" rx="10" fill="url(#pill)"/>
    <rect x="16" y="46" width="220" height="72" rx="10" fill="{P['plot']}" stroke="{P['border']}" stroke-width="1.4"/>
    <line x1="28" y1="108" x2="224" y2="108" stroke="{P['border']}" stroke-width="1.5" stroke-linecap="round"/>
    {b}
    <g transform="translate(16,132)">
      <rect width="36" height="32" rx="9" fill="{P['iconBg']}"/>
      <circle cx="12.5" cy="13" r="2.8" fill="{P['iconFg']}"/>
      <circle cx="23.5" cy="13" r="2.8" fill="{P['iconFg']}"/>
      <path d="M11 22 q7 5.5 14 0" stroke="{P['iconFg']}" stroke-width="2.2" fill="none" stroke-linecap="round"/>
    </g>
    <rect x="62" y="137" width="70" height="12" rx="6" fill="{P['c1s']}"/>
    <rect x="142" y="137" width="94" height="12" rx="6" fill="{P['c1s']}"/>"""


def deck_card(P, x, y, label, back=False):
    """Tilted deck thumbnail (front card with content, optional back card)."""
    if back:
        return (f'<g transform="translate({x+22},{y+10}) rotate(4 126 94)">'
                f'<rect width="252" height="188" rx="20" fill="url(#surf)" stroke="{P["border"]}" '
                f'stroke-width="1.5" filter="url(#sh)"/></g>')
    return f"""
  <g transform="translate({x},{y}) rotate(-3 126 94)">
    <rect width="252" height="188" rx="20" fill="url(#surf)" stroke="{P['border']}" stroke-width="1.5" filter="url(#sh)"/>
    <rect x="1" y="1" width="250" height="80" rx="19" fill="url(#gloss)" opacity="0.35"/>
    {compact_slide(P)}
    <g transform="translate(176,-14)" filter="url(#chip)">
      <rect width="68" height="26" rx="13" fill="{P['tagEdit']}"/>
      <text x="34" y="17.5" text-anchor="middle" class="tg" fill="#ffffff">{label}</text>
    </g>
  </g>"""


def output(P):
    W, H = 1040, 256
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'role="img" aria-label="一个 PPTX 文件里的对象统计：文本框 24、原生形状 27、独立图片 4、连接线/箭头 8；结构自检通过，无整页截图">']
    s.append(f"<style>{css(P)}</style>")
    s.append(defs(P, W, H))
    s.append(deco(P))

    # left: one deck file
    s.append('<text x="58" y="36" class="h1 ink">一个 .pptx 文件</text>')
    s.append(deck_card(P, 74, 64, "01.pptx", back=True))
    s.append(deck_card(P, 58, 54, "PPTX", back=False))

    # right: four counters
    s.append('<text x="372" y="36" class="h1 ink">四类对象，都能单独选中</text>')
    stats = [
        ("24", "文本框", "标题、标签、数字", P["c1"], P["c1s"],
         f'<text x="33" y="39" text-anchor="middle" class="h2" fill="{P["c1"]}">T</text>'),
        ("27", "原生形状", "卡片、柱形、边框", P["c2"], P["c2s"],
         f'<rect x="24" y="22" width="9" height="9" rx="2" fill="{P["c2"]}"/>'
         f'<circle cx="41" cy="34" r="5" fill="{P["c2"]}" opacity=".7"/>'),
        ("4", "独立图片", "图标、素材、照片", P["c3"], P["c3s"],
         f'<circle cx="26" cy="25" r="3" fill="{P["c3"]}"/>'
         f'<path d="M22 42 L32 31 L38 36 L44 29 L47 42 Z" fill="{P["c3"]}" opacity=".8"/>'),
        ("8", "连接线 / 箭头", "指向与流程", P["vio2"], P["thumbViolet"],
         f'<path d="M24 40 L42 24 M35 24 H42 V31" stroke="{P["vio2"]}" stroke-width="2.4" '
         f'fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
         f'<circle cx="23" cy="41" r="2.8" fill="{P["vio2"]}"/>'),
    ]
    for i, (num, label, role, fg, bgc, glyph) in enumerate(stats):
        x = 372 + i * 158
        s.append(f"""
  <g transform="translate({x},52)">
    <rect width="144" height="112" rx="18" fill="url(#surf)" stroke="{P['border']}" stroke-width="1.5" filter="url(#sh)"/>
    <rect x="16" y="14" width="34" height="34" rx="10" fill="{bgc}"/>
    {glyph}
    <text x="60" y="40" font-family="{FONT_ATTR}" font-weight="700" font-size="26" fill="{P['ink']}">{num}</text>
    <text x="16" y="78" class="b1 ink">{label}</text>
    <text x="16" y="97" class="b2 mut">{role}</text>
  </g>""")

    # verification line
    s.append(f'<circle cx="382" cy="198" r="11" fill="{P["c2"]}"/>'
             f'<path d="M376 198.5 l4 4 l8.5 -9" stroke="#ffffff" stroke-width="2.4" fill="none" '
             f'stroke-linecap="round" stroke-linejoin="round"/>'
             f'<text x="402" y="203" class="b1 ink2">无整页截图 · 最大图片占页面 7.7%</text>'
             f'<text x="640" y="203" class="b2 faint">示例 01.pptx · verify.py 实测输出</text>')

    s.append(spark(352, 66, 9, P["c3"], 0.85))
    s.append(spark(930, 204, 6, P["c1"], 0.5))
    s.append(f'<circle cx="1010" cy="184" r="7" fill="none" stroke="{P["c1"]}" stroke-width="2.2" opacity=".35"/>')
    s.append(f'<path d="M338 232 q6 -7 12 0 t12 0" stroke="{P["c2"]}" stroke-width="2.4" fill="none" stroke-linecap="round" opacity=".45"/>')
    s.append("</svg>")
    return "\n".join(s)


# ══════════════════════════════════════════════ extras
def extras(P):
    W, H = 1040, 270
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'role="img" aria-label="默认交付到 PPTX 成片就结束；字号标定、导出 PDF、一键流程、拆分复合图、插入 LaTeX 属于可选扩展，只有明确要求才做">']
    s.append(f"<style>{css(P)}</style>")
    s.append(defs(P, W, H))
    s.append(deco(P))

    # left: default deliverable
    s.append('<text x="58" y="36" class="h1 ink">默认交付</text>')
    s.append(deck_card(P, 78, 74, "01.pptx", back=True))
    s.append(deck_card(P, 58, 60, "PPTX", back=False))
    # arrow to the optional tray
    s.append(f'<path d="M304 152 C 318 136, 326 136, 336 146" stroke="{P["faint"]}" stroke-width="2.2" '
             f'fill="none" stroke-linecap="round" stroke-dasharray="2 7" opacity="0.9"/>')
    s.append(f'<path d="M0 0 L-12 -6.5 L-12 6.5 Z" transform="translate(340,149) rotate(36)" fill="{P["faint"]}" opacity=".85"/>')

    # right: optional tray
    s.append(f'<rect x="350" y="46" width="654" height="190" rx="22" fill="{P["surface2"]}" '
             f'stroke="{P["border"]}" stroke-width="1.5" stroke-dasharray="6 5"/>')
    s.append(f'<g transform="translate(372,62)" filter="url(#chip)">'
             f'<rect width="48" height="24" rx="12" fill="{P["c3"]}"/>'
             f'<text x="24" y="16.5" text-anchor="middle" class="tg" fill="#ffffff">可选</text></g>')
    s.append(f'<text x="432" y="81" class="h1 ink">可选扩展</text>'
             f'<text x="534" y="81" class="b1 mut">默认不做 · 只有明确要求才执行</text>')

    items = [
        ("字号标定", P["c1"], P["c1s"],
         f'<text x="57" y="32" text-anchor="middle" font-family="{FONT_ATTR}" font-weight="700" font-size="13" fill="{P["c1"]}">Aa</text>'),
        ("导出 PDF", P["c2"], P["c2s"],
         f'<path d="M57 17 V32 M51 26 L57 32 L63 26 M50 36 H64" stroke="{P["c2"]}" stroke-width="2.4" '
         f'fill="none" stroke-linecap="round" stroke-linejoin="round"/>'),
        ("一键流程", P["c3"], P["c3s"],
         f'<path d="M52 18 L65 27 L52 36 Z" fill="{P["c3"]}"/>'),
        ("拆分复合图", P["vio2"], P["thumbViolet"],
         f'<rect x="46" y="19" width="8" height="16" rx="2" fill="{P["vio2"]}"/>'
         f'<rect x="60" y="19" width="8" height="16" rx="2" fill="{P["vio2"]}" opacity=".55"/>'
         f'<path d="M57 16 V38" stroke="{P["vio2"]}" stroke-width="1.8" stroke-linecap="round" opacity=".6"/>'),
        ("插入 LaTeX", P["c1"], P["c1s"],
         f'<text x="57" y="31" text-anchor="middle" font-family="{FONT_ATTR}" font-weight="700" font-size="11.5" fill="{P["c1"]}">TeX</text>'),
    ]
    for i, (label, fg, bgc, glyph) in enumerate(items):
        x = 372 + i * 124
        s.append(f"""
  <g transform="translate({x},116)">
    <rect width="114" height="88" rx="16" fill="url(#surf)" stroke="{P['border']}" stroke-width="1.3" filter="url(#chip)"/>
    <rect x="42" y="12" width="30" height="30" rx="10" fill="{bgc}"/>
    {glyph}
    <text x="57" y="74" text-anchor="middle" class="b2 ink">{label}</text>
  </g>""")

    s.append(f'<text x="{W/2}" y="262" text-anchor="middle" class="b1 faint">'
             f'默认做到「交付成片」就够了 · 右侧只在明确要求时才做</text>')
    s.append(f'<circle cx="20" cy="74" r="6" fill="{P["c3"]}" opacity=".45"/>')
    s.append(f'<circle cx="1018" cy="122" r="8" fill="none" stroke="{P["c1"]}" stroke-width="2.2" opacity=".35"/>')
    s.append(f'<path d="M492 28 q6 -7 12 0 t12 0" stroke="{P["c2"]}" stroke-width="2.4" fill="none" stroke-linecap="round" opacity=".45"/>')
    s.append(spark(332, 84, 9, P["c3"], 0.8))
    s.append(spark(984, 210, 7, P["c2"], 0.75))
    s.append("</svg>")
    return "\n".join(s)


def main():
    for name, fn in [("hero", hero), ("scope", scope), ("pipeline", pipeline), ("output", output), ("extras", extras)]:
        for theme, P in [("light", LIGHT), ("dark", DARK)]:
            path = os.path.join(OUT, f"{name}-{theme}.svg")
            with open(path, "w", encoding="utf-8") as f:
                f.write(fn(P))
            print("写入", os.path.relpath(path, os.path.dirname(OUT)))


if __name__ == "__main__":
    main()
