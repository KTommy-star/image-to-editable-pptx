# 字号标定与导出规格

## 目标

新图插进论文后，图内文字的大小必须与论文**既有图**一致，不能过大或过小。

## 第一步：实测既有图

**不要猜，必须量。** 拿一张已插入论文的图：

```python
import pymupdf, collections
d = pymupdf.open('既有图.pdf'); p = d[0]
print('页面', p.rect)
sizes = collections.Counter(); fonts = set()
for b in p.get_text('dict')['blocks']:
    for l in b.get('lines', []):
        for s in l['spans']:
            if s['text'].strip():
                sizes[round(s['size'],1)] += len(s['text'].strip())
                fonts.add(s['font'])
print('字号分布', sizes.most_common(8))
print('字体', fonts)
```

### 典型结果长什么样

一份素材风综述图（`acmart` 单栏、`acmsmall`）实测到的规格，可作参考——
**但必须自己量，不要沿用**：

| 项 | 示例值 |
|---|---|
| 页面 | A4 横向 842×595 pt |
| 字体 | Arial-BoldMT（全部加粗） |
| 字号 | 标题 17 / 主标签 12 / 次级 11 / 小字 10 |
| trim | 约 45–48bp 四边 |
| 插入 | `width=.99\linewidth` |
| 内容宽 | 约 748 pt |
| **成稿渲染** | **8.9 / 6.3 / 5.8 / 5.3 pt** |

> 换一篇稿件、换一个文档类，这些数字都会变。**照抄会导致字号错位。**

再量正文：

```python
d = pymupdf.open('稿件.pdf'); p = d[5]
sizes = collections.Counter(); xmin=1e9; xmax=-1e9
for b in p.get_text('dict')['blocks']:
    for l in b.get('lines', []):
        for s in l['spans']:
            if s['text'].strip(): sizes[round(s['size'],2)] += len(s['text'])
            xmin=min(xmin,s['bbox'][0]); xmax=max(xmax,s['bbox'][2])
print('正文字号', sizes.most_common(3))     # 例如 9.96 / 8.97
print('行宽 %.1f pt' % (xmax-xmin))          # 记下这个数
```

## 第二步：换算（单位最容易搞错）

设：
- `LW` = 正文行宽（pt），**必须实测**（上一步量出来的那个数）
- `wfrac` = 插入宽度系数，通常 `.99`
- `CW` = 裁剪后内容宽（pt）

```
成稿渲染字号 = PDF内字号 × (wfrac × LW) / CW
```

要让渲染字号为 `R`（pt），PDF 内字号应为：

```
PDF内字号 = R × CW / (wfrac × LW)
```

### 换到构建脚本的源图像素

构建脚本用源图像素，`px2pt = (SLIDE_W / SRC_W) × 72`：

```
源图像素 = PDF内字号 / px2pt
         = R × CW / (wfrac × LW × px2pt)
```

定义：

```python
K = CW / (wfrac * LW * px2pt)        # 源图像素 / 渲染磅
FONT_K = K
FONT_SCALE = (目标中位渲染字号 * K) / 标定前中位字号
```

### 代入数字走一遍

下面用一组**虚构的**数字演示算法（源图 1536px 宽、幻灯片 13.3333in、
导出内容宽 945.6pt、正文行宽 396.4pt）——换算时换成你自己量到的值：

```
px2pt = (13.3333 / 1536) × 72 = 0.625
K     = 945.6 / (0.99 × 396.4 × 0.625) = 3.86
目标中位渲染 7.5pt → 源图像素 7.5 × 3.86 = 28.9
标定前中位 37.9px → FONT_SCALE = 28.9 / 37.9 = 0.76
```

> 这些数字只演示算法。**你的项目要用自己量出来的 `CW` 和 `LW`。**

> **踩过的坑**：我第一次把 `FONT_K` 算成 `CW / (wfrac × LW)` = 2.41（漏了 `px2pt`），结果字号整体偏大 1.6 倍，渲染出来 9.8pt 而非目标的 7.5pt。
>
> **自检方法**：拿一个已知字号跑一遍 `final_sz()`，换算回渲染字号，确认等于目标值。

## 第三步：目标字号怎么选

现有图渲染 5.3–8.9pt、正文 10pt 时，常见三种取向：

| 方案 | 渲染目标 | 适用 |
|---|---|---|
| 严格对齐现有图 | 5.3–8.9 pt | 追求全文完全统一，但小字可能偏小 |
| 略大折中 | 7.0–9.5 pt | 多数情况下的推荐值 |
| 与正文同大 | 9–11 pt | 图内文字最清晰，但会比现有图明显大一圈 |

**先问用户**，这是有取舍的判断题，不要替他决定。

## 第四步：导出无白边矢量 PDF

```python
from export_pdf import export
info = export('in.pptx', 'out.pdf')
print(info)   # {'page_w': ..., 'page_h': ...}
```

做法：LibreOffice 转 PDF → PyMuPDF 找**墨迹包围盒**（排除纯白背景）→ 裁到内容盒 → 页面尺寸 = 内容尺寸。

这样导出的 PDF：
- 矢量（文字可选中、可搜索）
- 无白边
- LaTeX 里用 `trim={0bp 0bp 0bp 0bp}`

### 另一种规格（复用论文既有图格式）

如果论文既有图是「A4 横向 + 内容居中 + trim 裁边」格式，用 `legacy_export.py`：

```python
from legacy_export import export
info = export('in.pptx', 'out.pdf')
# {'content_w': 748.0, 'content_h': 377.9, 'x0': 47.0, 'y0': 108.6,
#  'trim_bp': '47bp 109bp 47bp 109bp'}
```

它会把内容缩放到固定宽度（748pt）、居中放在 A4 横向页面上，并**返回对应的 trim 值**——直接填进 LaTeX 宏即可。

> **注意**：改了图的内容尺寸后，trim 值会变，必须同步更新 `main.tex` 里的 trim，否则会留白边或裁掉内容。

## 第五步：一键流程

```bash
python3 scripts/figpipe.py figpdf/
```

内部流程：
1. 跑构建脚本生成 PPTX
2. 探针导出，量出内容宽
3. `fontalign.adjust()` 做防溢出收敛
4. 正式导出
5. 报告渲染字号区间

> **踩过的坑（重要）**：`figpipe` 必须**从构建脚本生成 PPTX**。我第一版是「复制桌面上已交付的 PPTX 再处理」，结果构建脚本的所有修改都不生效，跑出来的结果和上一轮一模一样，白白浪费一轮。

## 第六步：校验渲染字号

```python
import pymupdf
d = pymupdf.open(pdf); p = d[0]
cw = p.rect.width
WFRAC, LW = 0.99, 396.4        # ← 换成你实测的值
sizes = []
for b in p.get_text('dict')['blocks']:
    for l in b.get('lines', []):
        for s in l['spans']:
            if s['text'].strip():
                sizes.append(s['size'] * WFRAC * LW / cw)
sizes.sort()
print(f"渲染字号 {sizes[0]:.2f}–{sizes[-1]:.2f}pt  中位 {sizes[len(sizes)//2]:.2f}pt")
```

确认落在目标区间，且字体族正确（不是回退的衬线体）。
