---
name: image-to-editable-pptx
display_name: 图片 → 对象级可编辑 PPT
description: 把任意可拆解的图片（截图、导出的图表、AI 生成的示意图、扫描件）重建为对象级可编辑的 PowerPoint：文字是文本框、图形是原生形状、位图素材是独立图片，默认交付 PPTX 成片即结束。仅在用户明确要求时才继续做可选扩展——按目标文档既有图标定字号、导出无白边矢量 PDF、插入 LaTeX 稿件并推送 Overleaf。涵盖图内文字抹除、色块贴合文字、碰撞感知字号放大、复合图拆分。
description_en: Rebuild any decomposable image (screenshots, exported charts, generated diagrams, scans) into object-level editable PowerPoint: text as text boxes, geometry as native shapes, bitmaps as separate pictures. Delivery is the PPTX; everything beyond that is opt-in and only on explicit request -- calibrating typography against a document's existing figures, exporting borderless vector PDFs, inserting into a LaTeX manuscript and pushing to Overleaf. Covers inpainting text out of bitmaps, fitting containers to text, collision-aware font enlargement, and splitting composite figures.
version: 2.0.0
agent_created: true
---

# 图片 → 对象级可编辑 PPT

把一张图片重建成**每个元素都能单独编辑**的 PPT：文字是文本框、矩形/圆/线/箭头是原生形状、位图素材是独立图片。

## 默认做到哪一步

```
绝大多数情况：阶段 1 → 2 → 3，交付 PPTX 就结束。
```

**做完阶段 3（交付成片）就停。** 不要自作主张往下做。

只有用户**明确说了**以下这类话，才继续做可选扩展：

| 用户说了什么 | 才做 |
|:---|:---|
| 「要跟论文里已有的图字号一致」「要插进论文」 | 可选 A 字号标定 |
| 「导成 PDF」「要矢量图」 | 可选 B 导出 PDF |
| 「插到 Overleaf」「推到论文里」「写进 main.tex」 | 可选 C 插入并推送 |

**用户没提就问一句，不要默认执行。** 尤其是可选 C —— 它会修改用户的论文仓库并推送到远端，属于外部副作用，没有明确要求绝不能做。

## 适用范围

**适用**——任何能拆解成「文字 + 几何图形 + 位图素材」三类的图片：

- 软件截图、网页截图、仪表盘截图
- 从别的工具导出的图表、流程图、架构图
- AI 生成的示意图、信息图、素材
- 幻灯片截图、扫描件（清晰度够的话）

判断标准很简单：**图里的字能不能认出来，图形能不能看出边界。** 能，就可以重建。

**不适用**：

| 情况 | 原因 |
|:---|:---|
| 纯照片、纯纹理 | 没有可重建的结构，直接当图片用 |
| 手写稿 | 文字无法可靠识别为字体 |
| 极低分辨率 | 抠图会糊，字号也量不准 |
| 只改已有 PPT 的文字 | 直接编辑即可，不用重建 |

**不适用**：从零创作图（那是生图任务）。

## 铁律（违反任一条即失败）

1. **禁止把整页截图当背景或整页图片插入**。必须对象级拆分。
2. **所有文字必须是独立文本框**：标题、正文、标签、数字、脚注。
3. **所有几何图形必须是原生形状**：边框、卡片、色块、圆、虚线、分隔线、连接线、箭头，可单独移动、改色、改尺寸。
4. **位图素材与文字必须分开**：素材里内嵌的文字要先抹除，再补文本框。
5. **不得裁掉素材边缘、不得拉伸变形**：`w/h` 比必须等于原图比。
6. **连接线和箭头先建，再放节点、素材、文字**，避免线条遮挡内容。
7. **字号必须按实测标定**，不能目测、不能凭感觉。
8. **色块/胶囊宽度必须由文字实测宽度决定**，不能写死。
9. **交付前必须渲染验收**，逐项对照源图。

## 四阶段流程

```
阶段 1  图片 → 对象级可编辑 PPTX
阶段 2  精修（色块贴合、对齐、防溢出、放大、拆分）
阶段 3  交付成片（渲染验收 + 结构自检）   ← 默认到此为止
═══════════════════════════════════════
以下均为可选，用户明确要求才做
───────────────────────────────────────
可选 A  字号标定（要跟别的文档对齐时）
可选 B  导出无白边矢量 PDF
可选 C  插入 LaTeX 并推送 Overleaf
```

每阶段完成后**必须渲染成图逐项对照**，不能靠「看起来不错」。

---

## 阶段 1：图片 → 对象级可编辑 PPTX

### 1.1 环境

先读 `references/01-environment.md`。最关键的三条：

- **跨平台差异全部收拢在 `scripts/platform_paths.py`**：字体与 LibreOffice 路径由它解析，支持 macOS / Windows / Linux，其余脚本不写死任何路径。找不到时抛带排查提示的异常，不静默回退。
- **在受限沙箱里跑 LibreOffice 可能只枚举得到 Arial**，其余字体全部退化成衬线体——不报错，但结果全错。此时要放开沙箱（WorkBuddy 上是给 Bash 加 `dangerouslyDisableSandbox=true`；其他 Agent 查它的沙箱开关）。直接在本机终端跑没有这个问题。
- **PowerPoint 的 AppleScript 自动化在 macOS 上通常被权限拦截**（`-10004`），别在这上面浪费时间，直接用 LibreOffice。

### 1.2 建视觉清单（先清单，后动手）

对每一页先列出：

- 页面尺寸与类型
- 背景类型（纯色/渐变/纹理/位图）及是否被遮挡
- **所有可读文本** + 字号、颜色、对齐、位置
- **几何图形**（矩形、圆、线、箭头、坐标轴、柱形）+ 圆角类型
- **位图素材**（图标、照片、素材、贴纸、手绘标记、复杂箭头）
- 表格 / 公式（如有）

清单必须覆盖页面上**每一个可见元素**，避免重建时临时决定来源。

### 1.3 三步决策（顺序不可颠倒）

1. **背景识别**：纯色/渐变/卡片用原生对象重建；只有被遮挡的复杂照片背景才做图像修复
2. **位图素材分离**：所有非文字、非几何的素材切图成独立透明底图片
3. **原生元素重建**：文本、卡片、表格、线条、简单箭头用原生对象

> 顺序颠倒的典型后果：先做文字，会把本该属于位图素材的文字错误地变成文本框。

### 1.4 判定「图形 vs 图片」

**判断标准是「它是否为位图素材」，不是「能不能画出来」。**

| 类型 | 处理 |
|:---|:---|
| 矩形、圆、线、箭头、坐标轴、柱形、卡片、边框 | **原生形状** |
| 图标、照片、素材、贴纸、手绘标记、复杂箭头、带纹理/阴影的物体 | **图片** |

即使一个东西看起来像圆或矩形，只要它是位图的一部分（带纹理、阴影、手绘感），就该做成图片。

### 1.5 测量

```bash
python3 scripts/measure.py grid  <源图> <输出> 50                # 坐标网格
python3 scripts/measure.py zoom  <源图> "x1,y1,x2,y2" <输出> 4   # 放大局部读坐标
python3 scripts/measure.py bbox  <源图> "x1,y1,x2,y2"           # 区域内内容包围盒
python3 scripts/measure.py col   <源图> x,y x,y ...              # 取色
python3 scripts/palette.py <源图> 20                            # 整图色板
```

**先测量，后绘制。** 任何元素落笔前先量出坐标、尺寸、颜色、字号。

### 1.6 抠位图素材

```python
from imgtool import crop_alpha
# bg= 显式指定背景色（BGR）。四角取色常被边框污染，务必显式传。
crop_alpha(src, out, (x1,y1,x2,y2), bg_tol=30, scale=2, bg=(0xF2,0xFB,0xFE))
```

做法：从四条边 floodfill 掉与背景色相连的区域，保留图形**内部**的同色区域（所以素材里的白色填充不会被误抠掉）。

> **踩过的坑**：默认用四角中位数取背景色，但裁剪框四角常落在卡片边框上，取出来的背景色是错的，导致整张图不透明。**务必显式传 `bg=`。**

### 1.7 抹掉素材内嵌文字

素材里常有画上去的文字（招牌、托盘标签、写字板、图标里的字）。要求「素材与文字分开」，所以要：抹掉 → 在原位置补独立文本框。

**不能用矩形框直接 inpaint**——会连轮廓线一起抹坏。

正确做法：只移除**不与区域边界相连**的深色连通域（文字笔画），保留与边界相连的轮廓线。完整代码见 `references/02-image-to-pptx.md`。

```python
sub = gray[y0:y1, x0:x1] < dark
n, lab, st, _ = connectedComponentsWithStats(sub)
border_labels = 与区域四边相连的连通域   # 轮廓线，保留
mask = 其余连通域（文字笔画）            # 抹除
cv2.inpaint(im, mask, radius, cv2.INPAINT_TELEA)
```

### 1.8 字号反推

不要目测。用实测墨迹宽度反推字号：

```python
from textfit import fit_size
sz = fit_size("Grouping variable", target_w=316, name="Arial Black")
```

### 1.9 构建

用 `scripts/pptlib.py`。所有坐标用**源图像素**，内部自动换算 EMU。

```python
import pptlib
from pptlib import Deck, text_px

d = Deck(SLIDE_W, SLIDE_H)          # SLIDE_H = SLIDE_W * SRC_H / SRC_W
p = d.new_page(SRC_W, SRC_H)

p.rect(x, y, w, h, fill=, line=, lw=, radius=)     # 圆角矩形
p.circle(cx, cy, r, fill=, line=, lw=)
p.line(x1, y1, x2, y2, color=, lw=, dash=, tail="triangle")
p.image(path, x, y, w, h)                          # 独立图片对象
p.text(x, y, w, h, {"runs":[{"t","sz","b","c","f"}], "align":"c"}, anchor="m")
p.freeform(pts, fill=, line=, lw=)                 # 任意多边形

d.prs.save(out)
```

**分层写入顺序**（不可颠倒）：

```
1. 背景 → 2. 卡片/容器 → 3. 连接线与箭头 → 4. 位图素材 → 5. 节点图形 → 6. 文本框
```

竖排文字用 `vert="vert270"`，**不要**用 `shape.rotation`。

完整范例见 `examples/example_build.py`。

---

## 阶段 2：精修

### 2.1 色块/胶囊贴合文字

**根因**：换了字体或字号后，文字宽度变了，但色块宽度是写死的 → 全部错位。

**正解**：在构建时用**最终字号**测量文字宽度，色块宽度由文字决定。

```python
from pptlib import text_px          # 已含 FONT_SCALE 与上下限夹取

_tw = text_px("Sample", 46, bold=True)
p.rect(43, 22, _tw + 60, 57, fill=HL, radius=28)   # 只包住文字
```

同理：

- 标题整组居中：算「胶囊 + 间隔 + 后半句」总宽，在标题条内居中
- 文字垂直居中：用 `anchor="m"` + 与胶囊相同 y/h，不要用基线推算
- 图例：按实测宽度依次排布，**整体右对齐**到固定右边界
- 装饰线：移到胶囊外侧，空间不足则删除

> **踩过的坑**：图例宽度必须用**真实字号**测量。用比例系数估算会导致色块仍压住文字。

### 2.2 行/胶囊对齐

多行标签要统一左缘、统一行距，数值胶囊/柱形对齐到行中心。

### 2.3 防溢出

`scripts/fontalign.py` 做：字体族统一 + 防溢出收敛 + 容器约束。

- PIL 度量 + **6% 安全余量**（LibreOffice 实际字宽比 PIL 略大）
- 换行文本行高系数用 **1.55**
- 缩到下限仍放不下时，**加宽文本框**（保持字号保证可读）
- 文字必须留在所属容器内（用「大部分落在图形内」判定，不是「完全包含」）

### 2.4 放大既有 PPT 的字号

**关键认知**：在插入宽度固定的情况下，**单纯放大字号必然导致重叠，纯缩放没有任何收益**。

`scripts/legacy_enlarge.py` 做碰撞感知放大：

```bash
python3 scripts/legacy_enlarge.py in.pptx out.pptx --kmax 1.40
```

约束（按优先级）：

1. 文字墨迹必须留在所属容器内
2. 不得与**原本不相邻**的元素发生新碰撞
3. 压在位图素材上的文字上限 `PIC_CAP = 1.12`
4. 只放大字号，**不移动文本框**（对齐方式决定生长方向）
5. 按固定顺序逐个处理，后处理的避开已放大的邻居

要真正让字变大，只能**减少内容**：压缩间距、缩小素材占比、缩短标签文字。

> **踩过的坑**：既有 PPT 的文本框宽度**并不约束文字**（文字本就溢出框外），所以真正的约束是「与相邻元素是否碰撞」，不是「是否超出文本框」。

### 2.5 拆分复合图

```bash
python3 scripts/split_figure.py in.pptx out_dir/ spec.json
```

做法：按 y 区间归类 → 删子图徽章 → 各面板保留标题+面板+图例 → 标题改各自主题并贴合胶囊 → 装饰线移到胶囊外 → 纵向收紧空隙。

> **踩过的坑**：
> - 徽章要按**中心坐标**匹配，用左上角会漏
> - 删掉共享的总结胶囊，结论改由图注承载
> - 只收紧面板之间的空隙，不要移走面板内元素

---

## 阶段 3：交付成片

### 3.1 渲染验收

```bash
python3 scripts/render.py out.pptx rendered/     # 沙箱内可能需放开沙箱限制
python3 scripts/verify.py out.pptx               # 结构自检
```

**逐页并排对照源图与渲染图**，逐项确认：

- [ ] 页面尺寸与元素位置一致
- [ ] 所有文本完整、无遗漏、无篡改
- [ ] 字号、颜色、对齐接近源图
- [ ] 位图素材清晰、无残缺、无多余背景残留
- [ ] 卡片/表格/流程节点是原生可编辑对象
- [ ] 箭头连接关系正确、端点对齐
- [ ] 无元素重叠、越界、丢失
- [ ] 色块与文字对齐、胶囊贴合
- [ ] 图例完整显示、间距均匀
- [ ] 素材未被文字盖住

发现偏差回到阶段 2 修正，重新渲染，直到逐页通过。

### 3.2 结构自检

`verify.py` 报告文本框/原生图形/图片/连接线数量，并检查是否存在覆盖整页的源截图（>55% 页面即报警）。

### 3.3 交付说明

必须如实报告：

- 文本框 / 原生图形 / 独立图片 / 连接线 的数量
- **明确说明是否使用了整页截图**（应为「未使用」）
- 渲染验收结论：通过了哪些项、还有哪些已知偏差
- 字体与源图的差异（AI 生成的图通常没有完全匹配的系统字体）

**不要声称「已验证通过」除非真的逐页看过渲染图。**

交付时如果用户没提 LaTeX，可以问一句「要不要我导成 PDF 或插进 Overleaf」，但**不要默认去做**。

---

## 可选 A：字号标定（跟别的文档对齐时）

> **仅在用户明确要求时执行。** 只想把图转成 PPT 的话，跳过本节。
> 跳过时用通用规格：`pptlib.FONT_K = 1.0`、`pptlib.FONT_SCALE = 1.0`。

要插进论文、跟既有图风格统一时做这一步。详见 `references/03-typography-fit.md`。

### A.1 实测既有图

**必须实测，不要猜、不要沿用别处的数字。**

```python
import pymupdf, collections
d = pymupdf.open('既有图.pdf'); p = d[0]
sizes = collections.Counter(); fonts = set()
for b in p.get_text('dict')['blocks']:
    for l in b.get('lines', []):
        for s in l['spans']:
            if s['text'].strip():
                sizes[round(s['size'],1)] += len(s['text'].strip())
                fonts.add(s['font'])
print('页面', p.rect, '字号', sizes.most_common(6), '字体', fonts)
```

再量正文行宽与字号。

### A.2 换算（单位最容易搞错）

设正文行宽 `LW`（pt，**实测**），插入宽度系数 `wfrac`（通常 `.99`），裁剪后内容宽 `CW`（pt），`px2pt = (SLIDE_W / SRC_W) × 72`：

```python
K = CW / (wfrac * LW * px2pt)        # 源图像素 / 渲染磅
pptlib.FONT_K = K
pptlib.FONT_SCALE = (目标中位渲染字号 * K) / 标定前中位字号
```

`pptlib.final_sz()` 会按 `FONT_SCALE` 缩放并夹到 `[TGT_MIN, TGT_MAX]` 区间；
`pptlib.text_px()` 用**标定后**的字号量宽度，所以色块宽度始终与最终渲染一致。

> **踩过的坑**：`FONT_K` 的单位是「源图像素 / 渲染磅」，不是「幻灯片磅」。漏掉 `px2pt` 会让字号整体偏大 1.6 倍。
>
> **自检**：拿一个已知字号跑 `final_sz()`，换算回渲染字号，确认等于目标值。

### A.3 目标字号怎么选

| 方案 | 适用 |
|:---|:---|
| 严格对齐既有图 | 追求完全统一，小字可能偏小 |
| 略大折中 | 多数情况的推荐值 |
| 与正文同大 | 图内文字最清晰，但比既有图明显大一圈 |

**这是有取舍的判断题，先问用户**，不要替他决定。

没有目标文档就用通用规格：`FONT_K = 1.0`、`FONT_SCALE = 1.0`。

---

## 可选 B：导出无白边矢量 PDF

> **仅在用户明确要求时执行。** 交付 PPTX 才是默认终点。

```bash
python3 scripts/export_pdf.py in.pptx out.pdf
```

用 PyMuPDF 找**墨迹包围盒**（排除纯白背景），裁到内容盒，页面尺寸 = 内容尺寸。导出后文字可选中、无白边。

若要复用既有图的「A4 横向 + 内容居中 + trim 裁边」格式：

```bash
python3 scripts/legacy_export.py in.pptx out.pdf
# 返回对应的 trim 值
```

一键流程（构建 → 标定 → 导出 → 校验）：

```bash
python3 scripts/figpipe.py figpdf/                           # 自动发现 scripts/pNN_build.py
FIGS="01:alpha,02:beta" python3 scripts/figpipe.py figpdf/   # 或显式指定
```

> **踩过的坑**：`figpipe` 必须**从构建脚本生成 PPTX**，不能复制已交付的旧 PPTX。否则构建脚本的修改永远不生效。

---

## 可选 C：插入 LaTeX 并推送 Overleaf

> **仅在用户明确要求时执行。**
>
> 这一步会**修改用户的论文仓库并推送到远端**，属于不可撤销的外部副作用。
> 用户没明说「插到 Overleaf / 推到论文里」就**绝对不要做**，也不要用「顺手帮你推了」的名义执行。
>
> 拿不准就问：「要我把图插进 Overleaf 并推送吗？还是先给 PPT 就行？」

详见 `references/05-latex-insert.md`。要点：

```bash
cd "$R"; git fetch origin && git status -sb
# 编辑 main.tex、放入 PDF
git add main.tex fig-*.pdf && git commit -m "..." && git push origin main
```

- 优先复用既有图宏（保持图注/Description/label 风格一致）
- PDF 用 ASCII slug 命名
- trim 值必须与导出格式匹配；改了内容尺寸要同步更新 trim
- 图要放在**论证它的那段文字旁边**
- 本地无 TeX 时无法编译验证，必须如实告知用户

浮动体扎堆诊断：

```bash
python3 scripts/diagnose_floats.py main.tex --pdf-dir . --linewidth <实测行宽>
```

区分「内容本身就这么密」（正常，别动正文）与「排版参数导致」（`\clearpage` 卡点、specifier 允许浮动页）。**先诊断再动手。**

---

## 资源

### references/

| 文件 | 内容 |
|:---|:---|
| `01-environment.md` | 三平台工具链、LibreOffice / PowerPoint 坑、字体安装 |
| `02-image-to-pptx.md` | 对象级重建、inpaint 去文字、抠图 |
| `03-typography-fit.md` | 字号标定换算、导出规格、防溢出 |
| `04-refine-and-split.md` | 色块贴合、碰撞感知放大、拆分 |
| `05-latex-insert.md` | 插入宏、图注、浮动体诊断、Overleaf Git |

### scripts/

| 脚本 | 用途 |
|:---|:---|
| `pptlib.py` | 构建库（按源图像素坐标） |
| `platform_paths.py` | 跨平台字体与 LibreOffice 定位 |
| `imgtool.py` | 抠透明底、inpaint 去文字 |
| `measure.py` | 网格/放大/包围盒/取色 |
| `textfit.py` | 按实测宽度反推字号 |
| `palette.py` | 整图色板 |
| `render.py` | LibreOffice 渲染 PPTX → PNG |
| `verify.py` | 结构自检（对象计数 + 整页截图检测） |
| `merge.py` | 合并不同比例的单页 PPTX |
| `fontalign.py` | 字体族统一 + 防溢出收敛 |
| `export_pdf.py` | 导出无白边矢量 PDF |
| `figpipe.py` | 一键：构建 → 标定 → 导出 → 校验 |
| `legacy_enlarge.py` | 碰撞感知放大既有 PPT 字号 |
| `legacy_export.py` | 按既有图规格（A4 横向）导出 |
| `split_figure.py` | 拆分复合图 |
| `diagnose_floats.py` | 浮动体扎堆诊断 |

### examples/

`example_build.py` 是完整的单页构建范例（图表 + 素材 + 文本），照它的结构和分层顺序写。
