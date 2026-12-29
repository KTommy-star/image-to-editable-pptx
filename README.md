<div align="center">

# image-to-editable-pptx

**把图片重建成每个元素都能单独编辑的 PowerPoint**

文字是文本框 · 几何图形是原生形状 · 位图素材是独立图片

[![Website](https://img.shields.io/badge/website-image--to--editable--pptx-2563eb?style=flat-square&labelColor=111827)](https://ktommy-star.github.io/image-to-editable-pptx/) [![License](https://img.shields.io/badge/license-MIT-2563eb?style=flat-square)](LICENSE) [![Python](https://img.shields.io/badge/python-3.10+-2563eb?style=flat-square)](#环境要求) [![Platform](https://img.shields.io/badge/platform-macOS_%7C_Windows_%7C_Linux-6b7280?style=flat-square)](#环境要求) [![Issues Welcome](https://img.shields.io/badge/issues-welcome-10b981?style=flat-square)](#参与)

[**项目主页**](https://ktommy-star.github.io/image-to-editable-pptx/) · [安装](#安装) · [快速开始](#快速开始) · [常见问题](#常见问题) · [可选扩展](#可选扩展) · [参与](#参与)

</div>

<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/hero-dark.svg?v=2">
  <source media="(prefers-color-scheme: light)" srcset="docs/hero-light.svg?v=2">
  <img src="docs/hero-light.svg?v=2" alt="左边是扁平源图，右边是重建后的同一张图，标题、柱形和图标都被标注为可单独编辑的元素" width="100%">
</picture>
</div>

> 欢迎直接拿去用，也欢迎拍砖、提想法 —— 见 [参与](#参与)。

---

**[在浏览器中在线重建 PPT →](https://ktommy-star.github.io/image-to-editable-pptx/tool/)**　浅底方法图可选「科研图精拆」，将标签、模块、连线和照片分层后导出 PowerPoint。复杂线条与识别不确定的字形保留为自由曲线，可框选分离或转成文本框。照片只能整张编辑。文件由当前设备处理，无需登录。

## 它解决什么问题

图片好看，但改不动——改一个字要回到原工具重新导出，甚至重新生成。

这个 Skill 把图片**拆回结构**：字变成文本框、矩形/圆/线/箭头变成原生形状、图标和素材变成独立透明底图片。交付的 PPTX 里每个元素都能单独移动、改色、调尺寸。

| 痛点 | 做法 |
|:---|:---|
| 图里全是像素，改不动 | 重建成对象级 PPTX，文字直接改 |
| 图内字号跟目标文档不搭 | 按既有图**实测**标定，不靠目测 |
| 图带白边、跟版面不贴合 | 按墨迹包围盒裁掉白边 |

**默认交付 PPTX 就结束。** 字号标定、导出 PDF、插入 LaTeX / Overleaf 都是可选扩展，只有明确要求才做。

还处理几种常见后续需求：

- **素材里画着的文字**（招牌、标签、图标里的字）→ 抹掉后换成可编辑文本框
- **一张图塞了多个子面板太密** → 拆成几张独立图
- **字太小** → 碰撞感知放大，不重叠、不溢出容器

---

## 适用范围

<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/scope-dark.svg?v=2">
  <source media="(prefers-color-scheme: light)" srcset="docs/scope-light.svg?v=2">
  <img src="docs/scope-light.svg?v=2" alt="适用范围：截图、导出的图表、生成的示意图、幻灯片截图适用；纯照片、手写稿不适用" width="100%">
</picture>
</div>

判断标准很简单：**图里的字能不能认出来，图形能不能看出边界。** 能，就可以重建。

| 情况 | 原因 |
|:---|:---|
| 纯照片、纯纹理 | 没有可重建的结构，直接当图片用 |
| 手写稿 | 文字无法可靠识别为字体 |
| 极低分辨率 | 抠图会糊，字号也量不准 |
| 只改已有 PPT 的文字 | 直接编辑即可，不用重建 |

---

## 安装

这个 Skill **不绑定任何 Agent**。它就是一份 `SKILL.md` 加一组脚本，
任何能读文件、能跑命令的 Agent 都能用。

**装依赖**

```bash
git clone git@github.com:KTommy-star/image-to-editable-pptx.git
cd image-to-editable-pptx
pip install python-pptx opencv-python-headless Pillow pymupdf
```

**用法一：让 Agent 读 —— 任何 Agent 都行**

克隆下来，直接跟 Agent 说：

> 读一下 `image-to-editable-pptx/SKILL.md`，按里面的流程把这批图做成可编辑 PPT

不依赖任何 Agent 的技能机制，最通用。

**用法二：装进技能目录 —— 支持技能的 Agent**

把整个目录放进该 Agent 的技能目录：

| Agent | 目录 |
|:---|:---|
| WorkBuddy | `~/.workbuddy/skills/` |
| Claude Code | `~/.claude/skills/` 或项目内 `.claude/skills/` |
| 其他 | 查该 Agent 的技能 / 规则目录文档 |

装完通常说「把这张图做成可编辑 PPT」就能触发。

**用法三：当脚本库用 —— 不用 Agent**

`scripts/` 里的工具本身就能独立跑，参考 `examples/example_build.py` 写构建脚本即可。


## 快速开始

### ① 建视觉清单

对每一页先列出所有可见元素，**先清单、后动手**：

- 背景类型
- 所有可读文本 + 字号、颜色、对齐、位置
- 几何图形（矩形、圆、线、箭头、坐标轴、柱形）+ 圆角类型
- 位图素材（图标、照片、素材、贴纸、手绘标记）

判定「图形 vs 图片」的标准是**它是否为位图素材**，不是「能不能画出来」。带纹理、阴影、手绘感的即使像矩形也该做成图片。

### ② 测量

```bash
python3 scripts/measure.py grid pages/01.png qa/grid.png 50             # 坐标网格
python3 scripts/measure.py zoom pages/01.png "x1,y1,x2,y2" qa/z.png 4    # 放大局部
python3 scripts/measure.py bbox pages/01.png "x1,y1,x2,y2"              # 内容包围盒
python3 scripts/palette.py pages/01.png 20                              # 色板
```

### ③ 抠素材、抹掉内嵌文字

```python
from imgtool import crop_alpha

# bg= 必须显式传：四角取色常被边框污染
crop_alpha(src, "assets/icon.png", (x1, y1, x2, y2),
           bg_tol=30, scale=2, bg=(0xF2, 0xFB, 0xFE))
```

素材里画着的文字要抹掉再补文本框。**不能用矩形框直接 inpaint**（会抹坏轮廓线）——只移除**不与区域边界相连**的深色连通域，详见 `references/02-image-to-pptx.md`。

### ④ 写构建脚本

照 `examples/example_build.py` 的结构写。所有坐标用**源图像素**，不用换算：

```python
import pptlib
from pptlib import Deck, text_px

SRC_W, SRC_H = 1536, 1024
d = Deck(13.3333, 13.3333 * SRC_H / SRC_W)
p = d.new_page(SRC_W, SRC_H)

# 分层顺序：背景 → 容器 → 线条 → 素材 → 节点 → 文本
p.rect(13, 17, 1509, 71, fill="#D8E9D4", radius=35)

# 色块宽度由文字实测决定，不写死
_tw = text_px("Sample", 46, bold=True)
p.rect(43, 22, _tw + 60, 57, fill="#F7D977", radius=28)

p.text(73, 24, 1450, 50,
       {"runs": [{"t": "Sample title with a longer tail", "sz": 46, "b": True}]},
       anchor="m")

d.prs.save("output/01.pptx")
```

### ⑤ 渲染验收

```bash
python3 scripts/render.py output/01.pptx rendered/
python3 scripts/verify.py output/01.pptx
```

打开 `rendered/page_001.png` 和源图并排对照，逐项核对。

> **沙箱环境注意**：如果 Agent 在受限沙箱里跑命令，LibreOffice 可能只枚举得到 Arial，
> 其余字体全退化成衬线体且**不报错**。此时需要放开沙箱（WorkBuddy 上是给 Bash 加
> `dangerouslyDisableSandbox=true`）。直接在本机终端跑没有这个问题。

---

## 你会得到什么

一个 `.pptx` 文件，里面：

- **所有文字**是独立文本框 —— 标题、标签、数字、脚注都能直接改
- **所有几何图形**是原生形状 —— 卡片、边框、线条、箭头能移动、改色、调尺寸
- **每个位图素材**是独立透明底图片 —— 等比无变形
- 色块贴合文字，无白边

<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/output-dark.svg?v=2">
  <source media="(prefers-color-scheme: light)" srcset="docs/output-light.svg?v=2">
  <img src="docs/output-light.svg?v=2" alt="一个 PPTX 文件里的对象统计：文本框 24、原生形状 27、独立图片 4、连接线/箭头 8；结构自检通过，无整页截图" width="100%">
</picture>
</div>

`verify.py` 会确认对象数量并检查**没有整页截图**：

```
=== 01.pptx ===
  画布 13.333 x 8.889 in, 页数 1
  文本框 24 | 原生图形 27 | 图片 4 | 连接线/箭头 8
  [OK] 无整页截图（最大图片占页面 7.7%）
```

---

## 完整流程

<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pipeline-dark.svg?v=2">
  <source media="(prefers-color-scheme: light)" srcset="docs/pipeline-light.svg?v=2">
  <img src="docs/pipeline-light.svg?v=2" alt="三阶段流程：对象级重建、精修、交付成片" width="100%">
</picture>
</div>

每阶段做完都要**渲染出来看**，不能靠「看起来不错」。

---

## 环境要求

| 项 | 说明 |
|:---|:---|
| Python | 3.10+ |
| 依赖包 | `python-pptx` · `opencv-python-headless` · `Pillow` · `pymupdf` |
| 渲染 | LibreOffice（headless） |
| 字体 | 装到系统字体目录，详见下 |

**LibreOffice 安装**

```bash
brew install --cask libreoffice                  # macOS
winget install TheDocumentFoundation.LibreOffice # Windows
sudo apt install libreoffice                     # Linux
```

**字体安装**

```bash
# macOS —— 必须装两处，只装第一处 LibreOffice 识别不到
cp Font.ttf ~/Library/Fonts/
cp Font.ttf /Applications/LibreOffice.app/Contents/Resources/fonts/truetype/
```

```powershell
# Windows
copy Font.ttf C:\Windows\Fonts\
```

```bash
# Linux
mkdir -p ~/.local/share/fonts && cp Font.ttf ~/.local/share/fonts/ && fc-cache -fv
```

非标准环境可用环境变量或代码指定：

```bash
export SOFFICE=/path/to/soffice
```

```python
from platform_paths import font_path_override
font_path_override(bold=True, italic=False, path="/my/font.ttf")
```

---

## 常见问题

<details>
<summary><b>渲染出来全是衬线体</b></summary>

受限沙箱里 LibreOffice 可能只枚举得到 Arial，其余字体退化成衬线体且不报错。放开沙箱即可（WorkBuddy 上是给 Bash 加 `dangerouslyDisableSandbox=true`）。

</details>

<details>
<summary><b>换了字体后色块全错位</b></summary>

文字宽度变了但色块宽度是写死的。用 `text_px()` 在构建时按**最终字号**量宽度，不要写死数值。

</details>

<details>
<summary><b>抹掉素材文字时把轮廓线也抹坏了</b></summary>

不能用矩形框直接 inpaint。只移除**不与区域边界相连**的深色连通域，保留跨边界相连的轮廓线。

</details>

<details>
<summary><b>抠出来的素材带白底</b></summary>

裁剪框四角常落在卡片边框上，取出来的背景色是错的。显式传 `bg=` 指定背景色。

</details>

<details>
<summary><b>放大字号后文字互相挤压</b></summary>

插入宽度固定时，**单纯放大字号没有任何收益**。只能靠减少内容：压缩间距、缩小素材占比、缩短标签文字。

</details>

<details>
<summary><b>字号标定后整体偏大 1.6 倍</b></summary>

`FONT_K` 漏了 `px2pt`。公式是 `内容宽 / (wfrac × 正文行宽 × px2pt)`，不是 `内容宽 / (wfrac × 正文行宽)`。

自检：拿一个已知字号跑 `final_sz()`，换算回渲染字号，确认等于目标值。

</details>

<details>
<summary><b>PowerPoint 自动化报 -10004</b></summary>

macOS 权限拦截，别在这上面浪费时间，直接用 LibreOffice。

</details>

<details>
<summary><b>Linux 上找不到 Arial</b></summary>

会自动回退到度量兼容的 Liberation Sans 或 DejaVu Sans，字宽一致，不影响排版。

</details>

---

## 可选扩展

> 以下都**不是**默认流程。只想把图转成 PPT 的话，做到「交付成片」就够了。
> 插入 LaTeX 并推送会改动你的论文仓库，只有明确要求时才执行。

<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/extras-dark.svg?v=2">
  <source media="(prefers-color-scheme: light)" srcset="docs/extras-light.svg?v=2">
  <img src="docs/extras-light.svg?v=2" alt="默认交付到 PPTX 成片就结束；字号标定、导出 PDF、一键流程、拆分复合图、插入 LaTeX 属于可选扩展，只有明确要求才执行" width="100%">
</picture>
</div>

**字号标定**（要跟别的文档对齐时）

先实测既有图的字号、字体、页面尺寸与正文行宽，再按公式换算：

```python
# K = 内容宽 / (插入宽度系数 × 正文行宽 × px2pt)
#   px2pt = (幻灯片宽英寸 / 源图宽像素) × 72
K = content_width / (0.99 * line_width * px2pt)
pptlib.FONT_K = K
pptlib.FONT_SCALE = (目标中位渲染字号 * K) / 标定前中位字号
```

**必须实测，不要沿用别处的数字。** 换一篇稿件、换一个文档类，数值都会变。详见 [`references/03-typography-fit.md`](references/03-typography-fit.md)。

**导出无白边矢量 PDF**

```bash
python3 scripts/export_pdf.py in.pptx out.pdf
```

按墨迹包围盒裁到内容盒，文字可选中、无白边。

**一键流程**（构建 → 标定 → 导出 → 校验）

```bash
python3 scripts/figpipe.py figpdf/                           # 自动发现 scripts/pNN_build.py
FIGS="01:alpha,02:beta" python3 scripts/figpipe.py figpdf/   # 或显式指定
```

**拆分复合图**

```bash
python3 scripts/split_figure.py in.pptx out_dir/ spec.json
```

**诊断图表扎堆**

```bash
python3 scripts/diagnose_floats.py main.tex --pdf-dir . --linewidth <实测行宽>
```

区分「内容本身就这么密」（正常，别动正文）与「排版参数导致」（`\clearpage` 卡点、specifier 允许浮动页）。

**插入 LaTeX 并推送 Overleaf** —— 详见 [`references/05-latex-insert.md`](references/05-latex-insert.md)
（会修改并推送你的论文仓库，只在明确要求时做）

---

## 目录结构

| 路径 | 内容 |
|:---|:---|
| **`SKILL.md`** | 主入口：9 条铁律 + 三阶段流程 |
| **`README.md`** | 本文件 |
| `references/01-environment.md` | 三平台工具链、LibreOffice / PowerPoint 坑、字体安装 |
| `references/02-image-to-pptx.md` | 对象级重建、inpaint 去文字、抠图 |
| `references/03-typography-fit.md` | 字号标定换算、导出规格、防溢出 |
| `references/04-refine-and-split.md` | 色块贴合、碰撞感知放大、拆分复合图 |
| `references/05-latex-insert.md` | 插入宏、图注、Overleaf Git、浮动体诊断 |
| `scripts/pptlib.py` | 构建库（按源图像素坐标） |
| `scripts/platform_paths.py` | 跨平台字体与 LibreOffice 定位 |
| `scripts/imgtool.py` | 抠透明底、inpaint 去文字 |
| `scripts/measure.py` | 网格 / 放大 / 包围盒 / 取色 |
| `scripts/textfit.py` | 按实测宽度反推字号 |
| `scripts/palette.py` | 整图色板 |
| `scripts/render.py` | LibreOffice 渲染 PPTX → PNG |
| `scripts/verify.py` | 结构自检（对象计数 + 整页截图检测） |
| `scripts/merge.py` | 合并不同比例的单页 PPTX |
| `scripts/fontalign.py` | 字体族统一 + 防溢出收敛 |
| `scripts/export_pdf.py` | 导出无白边矢量 PDF |
| `scripts/figpipe.py` | 一键：构建 → 标定 → 导出 → 校验 |
| `scripts/legacy_enlarge.py` | 碰撞感知放大既有 PPT 字号 |
| `scripts/legacy_export.py` | 按既有图规格（A4 横向）导出 |
| `scripts/split_figure.py` | 拆分复合图 |
| `scripts/diagnose_floats.py` | 浮动体扎堆诊断 |
| `examples/example_build.py` | 单页构建范例 |

---

## 参与

这个 Skill 欢迎你来用，也欢迎你来说。

**用起来就好。** 装上、跑通、拿去做你自己的图，这本身就是最好的反馈。如果它帮你省了时间，或者哪里让你卡住了，都欢迎来说一声。

**意见和评论随时欢迎。** 打开 [Issues](https://github.com/KTommy-star/image-to-editable-pptx/issues) 就行，不用讲究格式：

- 哪一步没看明白、哪个坑没写进去
- 哪种图拆出来的效果不好
- 文档里说得不对、脚本在某个环境下跑不起来
- 只是想聊聊这个思路怎么改更好

**有想法直接说，不用自己动手改。** 这个仓库不开放直接修改权限 —— 提一个 Issue 描述你的想法就够了，我来评估和实现。改动比较大或者你拿不准该怎么做，也是一样，开个 Issue 先聊。

如果 Issue 不方便，也可以直接联系我。

**几个我一直想改进的方向**（欢迎就这些提想法）：

| 方向 | 现状 |
|:---|:---|
| 文字抹除 | 现在只按「不与边界相连的连通域」判断，复杂底纹上会失效 |
| 特殊结构 | 表格、公式、流程图还没有专门的判定规则 |
| 字体匹配 | 靠 PIL 度量加形状相关性打分，还比较粗糙 |
| 渲染后端 | Windows 上或许有比 LibreOffice 更稳的路径 |
| 验收自动化 | 现在靠人眼逐页对照，能自动化的部分还不少 |

---

## License

MIT (see [LICENSE](LICENSE)). The **Tomphie name and brand assets** are the author's personal brand property, all rights reserved, and not covered by MIT. Third-party runtime dependencies and their licenses are listed in [NOTICE.md](NOTICE.md).
