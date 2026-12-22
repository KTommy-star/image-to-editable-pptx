# 精修：贴合、对齐、放大、拆分

## 1. 色块/胶囊贴合文字

### 根因

换了字体或字号后，**文字宽度变了，但色块宽度是写死的** → 全部错位。

表现：黄色高亮比文字长一截、标题胶囊两侧大量留白、图例色块压住文字。

### 正解

在构建时用**最终字号**测量文字宽度，色块宽度由文字决定。

```python
from pptlib import text_px     # 已含 FONT_SCALE 与上下限夹取

_tw = text_px("Sample", 46, bold=True)
p.rect(43, 22, _tw + 60, 57, fill=HL, radius=28)   # 只包住文字
```

**不要**在构建后用固定数值，也不要用 PIL 直接量（会漏掉标定）。

### 常见场景

| 场景 | 做法 |
|---|---|
| 标题高亮 | `_tw = text_px(前缀, sz)`；胶囊宽 = `_tw + 2*pad` |
| 标题整组居中 | 算出「胶囊 + 间隔 + 后半句」总宽，在标题条内居中 |
| 文字垂直居中 | 用 `anchor="m"` + 与胶囊相同的 y/h，不要用基线推算 |
| 图例 | 按实测宽度依次排布，**整体右对齐**到固定右边界 |
| 装饰线 | 移到胶囊外侧；空间不足则删除 |

### 图例右对齐模板

```python
_RX, _LSW, _LGAP, _LTXT = 1873.0, 46.0, 16.0, 26.0
_items = [("Judge", YELLOW), ("Always harness", GREEN), ("Always model", GRAY)]
SZ_LEG = fit("Always harness", 232)           # 先定字号
_ws = [text_px(t, SZ_LEG, bold=True) for t, _ in _items]
_tot = sum(_LSW + _LGAP + w for w in _ws) + _LTXT * (len(_items) - 1)
_lx = _RX - _tot
for (t, c), w in zip(_items, _ws):
    p.rect(_lx, y, _LSW, 26, fill=c, line=NAVY, lw=2, radius=7)
    T(p, t, (_lx + _LSW + _LGAP, y, _lx + _LSW + _LGAP + w, y + 26), SZ_LEG)
    _lx += _LSW + _LGAP + w + _LTXT
```

> **踩过的坑**：图例宽度必须用**真实字号**测量。我一开始用 `text_px(t, 40)` 乘一个比例系数估算，结果实际渲染比估算宽，色块还是压住了文字。

## 2. 行/胶囊对齐

多行标签要统一：
- **左缘统一**（同一条竖线）
- **行距统一**（相邻行中心距相同）
- **数值胶囊/柱形对齐到行中心**

```python
# 两行各取中心 y
ROW1_CY, ROW2_CY = 229.5, 309.0
# 胶囊中心对齐到行中心
p.rect(x, ROW1_CY - h/2, w, h, ...)
```

## 3. 防溢出

`scripts/fontalign.py`：

```bash
python3 scripts/fontalign.py <content_w_pt> out.pptx
```

要点：
- PIL 度量 + **6% 安全余量**（`SAFE = 0.94`）
- 换行文本的行高系数用 **1.55**（LibreOffice 实际行高比 PIL 估的大）
- 缩到下限仍放不下时，**加宽文本框**（保持字号保证可读），不要继续缩到看不清
- 文字必须留在所属容器内（用「大部分落在图形内」判定容器，不是「完全包含」）

### 容器判定

文字原本就可能略超出胶囊，所以不能用「完全包含」判定：

```python
def mostly_inside(tb, sb, frac=0.55):
    """文本墨迹盒 tb 有多少比例落在图形盒 sb 内。"""
    ix = max(0.0, min(tb[2], sb[2]) - max(tb[0], sb[0]))
    iy = max(0.0, min(tb[3], sb[3]) - max(tb[1], sb[1]))
    area = (tb[2]-tb[0]) * (tb[3]-tb[1])
    return area > 0 and (ix*iy)/area >= frac
```

## 4. 放大既有图的字号

### 关键认知

**在插入宽度固定的情况下，单纯放大字号必然导致重叠，纯缩放没有任何收益。**

因为：图总是按 `.99\linewidth` 插入，渲染字号 ∝ `图内字号 / 内容宽`。放大字号同时内容变宽，比值不变。

要真正让字变大，只能**减少内容**：
- 压缩间距和留白
- 缩小素材占比
- 缩短标签文字
- 减少元素数量

### 碰撞感知放大

```bash
python3 scripts/legacy_enlarge.py in.pptx out.pptx --kmax 1.40
```

约束（按优先级）：
1. 文字墨迹必须留在所属容器内
2. 不得与**原本不相邻**的元素发生新碰撞
3. 压在素材上的文字上限 `PIC_CAP = 1.12`
4. 只放大字号，**不移动文本框**（对齐方式决定生长方向）
5. 按固定顺序逐个处理，后处理的避开已放大的邻居

### 障碍判定

```python
# 容器：文本墨迹大部分落在其中的图形
containers = [o for o in other_boxes if mostly_inside(b0, o)]

# 障碍：原本与该文字不相交的其它元素（容器/底板不算障碍）
cand = other_boxes + [cur[id(o)] for o in texts if o is not sh and cur[id(o)]]
obstacles = [o for o in cand if base and not inter(b0, o, pad=0.5)]
```

> **踩过的坑**：一开始把容器也算成障碍，结果所有文字放大倍数都是 1.00。必须排除「原本就相交」的元素。

> **另一个坑**：既有图的文本框宽度**并不约束文字**（文字本就溢出框外）。真正的约束是「与相邻元素是否碰撞」，不是「是否超出文本框」。

### 安全余量

PIL 度量比 LibreOffice 实际渲染小约 10%，必须留余量：

```python
W_SAFE = 1.10
maxw *= W_SAFE
toth *= W_SAFE
```

不加余量会出现「计算上刚好放得下，实际渲染却折行」。

## 5. 拆分复合图

```bash
python3 scripts/split_figure.py in.pptx out_dir/ spec.json
```

### spec.json

```json
{
  "title_shape_text_prefix": "Combined figure",
  "title_max_y": 55,
  "gap": 26,
  "drop_ranges": [[550, 595]],
  "panels": {
    "a": {"y_range": [55, 340], "title": "Panel A topic", "badge_center": [84.8, 45.6]},
    "b": {"y_range": [340, 550], "title": "Panel B topic", "badge_center": [368.4, 47.3]}
  }
}
```

### 做法

1. 按 y 区间归类（用**形状中心 y**，避免跨边界误判）
2. 删子图徽章（圆形底 + 字母）
3. 各面板保留：标题条 + 所属面板 + 底部图例
4. 标题改成各自主题，胶囊按实测宽度贴合
5. 装饰线移到胶囊外侧，空间不足则删除
6. 纵向收紧：面板上移到标题正下方，图例上移到面板正下方

### 踩过的坑

- **徽章要按中心坐标匹配**，用左上角会漏（徽章字母和圆形底是两个形状，中心只差 1pt）
- **删掉共享的总结胶囊**：它是对整张图的总结，拆开后不属任何一张，结论改由图注承载
- **不要移走面板内元素**：只收紧面板之间的空隙

## 6. 目视验收

每改一轮都要渲染出来看：

```bash
python3 scripts/render.py out.pptx rendered/
python3 scripts/measure.py zoom rendered/page_001.png "x1,y1,x2,y2" qa/z.png 4
```

重点看：
- 文字是否溢出容器
- 色块与文字是否对齐
- 图例是否完整显示、间距均匀
- 是否有新产生的重叠
- 素材是否被文字盖住
