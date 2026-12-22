# 图片 → 对象级可编辑 PPTX

## 目标

不是「贴一张图再盖上文字」，而是**每个元素都能单独编辑**：文字是文本框、卡片是形状、箭头是连接线、素材是独立图片。

## 步骤

### 1. 建视觉清单（先清单，后动手）

对每一页先列出：

- 页面尺寸与类型
- 背景类型（纯色/渐变/纹理/素材）及是否被遮挡
- 所有可读文本 + 字号、颜色、对齐、位置
- 位图素材（机器人、图标、器官、装饰…）
- 原生元素候选（文本框、卡片、表格、坐标轴、线条、箭头）
- 每个矩形/卡片的圆角类型（直角/微圆角/明显圆角/胶囊）

清单必须覆盖页面上**每一个可见元素**，避免重建时临时决定来源。

### 2. 三步决策（顺序不可颠倒）

1. **背景识别**：纯色/渐变/卡片用原生对象重建；只有被遮挡的复杂照片背景才做图像修复
2. **素材素材分离**：所有非文字素材（图标、素材、贴纸、手绘标记）切图成独立透明底图片
3. **原生元素重建**：文本、卡片、表格、线条、简单箭头用原生对象

> 顺序颠倒的典型后果：先做文字，会把本该属于素材的文字错误地变成文本框。

### 3. 判定「图形 vs 图片」

**判断标准是「它是否为素材视觉素材」，不是「能不能画出来」。**

- 机器人、人物、器官、图标、贴纸、手绘标记、复杂箭头 → **图片**
- 卡片、边框、色块、圆、线条、分隔线、直线箭头、坐标轴、柱形 → **原生图形**

即使一个东西看起来像圆或矩形，只要它是素材的一部分（带纹理/阴影/手绘感），就该做成图片。

## 抠图

```python
from imgtool import crop_alpha

# 关键：bg= 显式指定背景色（BGR）
crop_alpha(src, out, (x1,y1,x2,y2), bg_tol=30, pad=0, scale=2,
           bg=(0xF2, 0xFB, 0xFE))
```

`crop_alpha` 的做法：从四条边 floodfill 掉与背景色相连的区域，保留图形**内部**的同色区域（所以素材里的白色填充不会被误抠掉）。

> **踩过的坑**：默认用四角中位数取背景色，但裁剪框四角常落在卡片边框上，取出来的背景色是错的，导致整张图不透明。**务必显式传 `bg=`。**

放大输出（`scale=2`）能提升素材清晰度。

## 抹掉素材内嵌文字

图里常有画在素材上的文字（招牌、托盘标签、写字板）。要求「图案与文字分开」，所以要：

1. 用 inpaint 抹掉素材里的文字
2. 在原位置补一个独立文本框

### 错误做法

直接对文字区域做矩形 inpaint：

```python
# ✗ 会把拱门轮廓线一起抹坏
mask[y0:y1, x0:x1] = 255
cv2.inpaint(im, mask, 7, cv2.INPAINT_TELEA)
```

### 正确做法

只移除**不与区域边界相连**的深色连通域：

```python
import cv2, numpy as np

def remove_text(im, region, dark=150, dilate=3, radius=9):
    """移除 region 内的文字笔画，保留与边界相连的轮廓线。"""
    x0, y0, x1, y1 = region
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    sub = (g[y0:y1, x0:x1] < dark).astype(np.uint8)
    h, w = sub.shape
    n, lab, st, _ = cv2.connectedComponentsWithStats(sub, 8)
    # 与区域四边相连的连通域 = 轮廓线，保留
    border = set(np.unique(np.concatenate([
        lab[0, :], lab[h-1, :], lab[:, 0], lab[:, w-1]])))
    border.discard(0)
    keep = np.zeros((h, w), np.uint8)
    for i in range(1, n):
        if i in border:
            continue
        keep[lab == i] = 255
    if dilate:
        keep = cv2.dilate(keep, np.ones((dilate, dilate), np.uint8))
    mask = np.zeros(im.shape[:2], np.uint8)
    mask[y0:y1, x0:x1] = keep
    return cv2.inpaint(im, mask, radius, cv2.INPAINT_TELEA), mask
```

**要点**：
- `region` 四周要留白，保证文字笔画不触碰区域边界
- 轮廓线因为跨过区域边界而被完整保留
- inpaint 后必须放大检查轮廓线是否完整

### 其他试过但失败的方法

| 方法 | 问题 |
|---|---|
| 按列找「自上而下第一段连续深色」 | 逐列判定不一致，遮罩会切掉部分文字或伤到轮廓线 |
| floodfill 扩展拱门内部区域 | 闭合操作把字母内部的空心（a、d、o）也算进去 |
| 矩形 protect 排除轮廓线 | 保护框太粗，会留下文字碎片 |

## 字号反推

不要目测。用实测墨迹宽度反推字号：

```python
from textfit import fit_size
sz = fit_size("Grouping variable", target_w=316, name="Arial Black")
```

`textfit.py` 用 PIL 加载真实字体文件，二分查找使文本宽度最接近目标值的字号。

## 构建

见 `examples/example_build.py`。要点：

```python
import pptlib
from pptlib import Deck, text_px

pptlib.FONT_SCALE = 0.7612      # 阶段 2 算出的标定常数
pptlib.FONT_K = 3.85          # 由实测算出，见下

d = Deck(13.3333, 13.3333 * SRC_H / SRC_W)
p = d.new_page(SRC_W, SRC_H)
```

`pptlib` 的 `text_px(text, sz, bold, italic)` 返回**标定后**字号下的墨迹宽度，用它来定色块宽度。

### 分层顺序

```
背景 → 卡片/容器 → 连接线与箭头 → 素材图片 → 节点图形 → 文本框
```

线条先建，避免遮挡内容。

### 文本框要点

- 单行文本用 `wrap=False`，否则 PowerPoint/LibreOffice 会自行折行（「20px」断成「20p / x」）
- 垂直居中用 `anchor="m"`
- 竖排用 `vert="vert270"`，**不要**用 `shape.rotation`
- 中文要同时设 `a:latin` / `a:ea` / `a:cs` 三个 typeface

### 圆角

```python
p.rect(x, y, w, h, fill=..., radius=r)   # radius>0 → 圆角矩形
```

内部 `adjustments[0] = min(0.5, r / min(w,h))`。

## 验收

```bash
python3 scripts/render.py out.pptx rendered/
python3 scripts/verify.py out.pptx
```

逐页并排对照源图与渲染图，检查：

- 页面尺寸与元素位置一致
- 文本完整、字号颜色接近
- 素材清晰、无残缺、无多余背景
- 箭头连接关系正确
- 无元素重叠、越界、丢失

发现偏差回到构建步骤修正，重新渲染，直到逐页通过。

## 常见失败模式

| 症状 | 原因 |
|---|---|
| 整页截图当背景 | 违反铁律 1，直接失败 |
| 文字叠在素材上（双重文字） | 没抹掉素材内嵌文字 |
| 素材带白底 | 抠图时背景色取错（被边框污染） |
| 轮廓线缺口 | inpaint 遮罩误伤轮廓线 |
| 文字折行 | 文本框开了 `wrap` |
| 竖排文字变成横排 | 用了 `rotation` 而非 `vert` |
| 线条压住节点 | 分层顺序错了 |
| 素材拉伸变形 | `w/h` 比不等于原图比 |
