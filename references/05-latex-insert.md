> **本文件是可选扩展，只在用户明确要求「插进 Overleaf / 推到论文里」时才用。**
>
> 只想把图片转成 PPT 的话，本文件完全不相关，直接跳过。
> 插入并推送会修改用户的论文仓库，属于不可撤销的外部副作用——
> **没有明确要求绝不能执行，也不要用「顺手帮你推了」的名义做。**

---

# 插入 LaTeX 与推送

## Overleaf Git

### 定位仓库

仓库地址和本地路径通常在历史对话里 —— **直接问用户最快**。

也可以在文件系统里找：

```bash
find ~/Desktop ~/Documents -maxdepth 4 -name ".git" -type d 2>/dev/null | head
cd <repo> && git remote -v     # 确认是 git.overleaf.com
```

### 标准流程

```bash
R="/path/to/overleaf/repo"
cd "$R"
git fetch origin
git status -sb
git log --oneline HEAD..origin/main     # 空 = 已同步

# 编辑 main.tex、放入 PDF

git add main.tex fig-*.pdf
git commit -m "..."
git push origin main
```

**动手前必须先 fetch 确认同步**，避免覆盖远端新提交。

### 仓库里可能混有未追踪文件

```bash
git status --porcelain
```

`??` 开头的（`.DS_Store`、工作目录、zip 包）不要 `git add .`，只 add 明确改动的文件。

## 复用论文既有图宏

先看 `main.tex` 有没有图宏：

```bash
grep -n "newcommand.*fig\|includegraphics" main.tex | head
```

典型形式：

```latex
\newcommand{\rsiart}[5]{%
  \begin{figure}[!htbp]\centering
  \includegraphics[width=#1\linewidth,pagebox=cropbox,trim={#2},clip]{fig-#3.pdf}
  \caption{#4}\Description{#5}\label{fig:#3}\end{figure}}
```

**有就复用**，保持图注/Description/label 风格一致。

### 文件命名

用 ASCII slug，避免 LaTeX 处理非 ASCII 文件名出问题：

```
fig-example-threshold.pdf
fig-example-start.pdf
fig-example-attribution.pdf
```

### trim 值

`trim={左 下 右 上}`，单位 bp。必须与导出格式匹配：

| 导出方式 | trim |
|---|---|
| `export_pdf.py`（裁到内容盒） | `0bp 0bp 0bp 0bp` |
| `legacy_export.py`（A4 横向居中） | 用它返回的 `trim_bp` |

> **改了图的内容尺寸后 trim 会变**，必须同步更新 `main.tex`，否则会留白边或裁掉内容。

## 插入位置

不要随便找个空行插。原则：**图要放在论证它的那段文字旁边**。

找位置的方法：

```bash
# 找相关关键词在哪几行
grep -n "关键词" main.tex | head
# 读上下文确认
sed -n '起点,终点p' main.tex | cut -c1-160
```

判断标准：图讲的内容 = 紧邻段落讲的内容。避免「图在讲 A、文字在讲 B」。

### 插入脚本模板

```python
import io
L = io.open('main.tex', encoding='utf-8').read().split('\n')

FIG = r"\rsiart{.99}{0bp 0bp 0bp 0bp}{slug}{caption}{description}"

# 方式 1：替换已有图
i = [k for k, l in enumerate(L) if 'old-slug' in l][0]
L[i] = FIG

# 方式 2：在某段之后插入
j = [k for k in range(i, len(L)) if L[k].startswith('目标段落开头')][0]
L[j+1:j+1] = ['', FIG]

io.open('main.tex', 'w', encoding='utf-8').write('\n'.join(L))
```

> **踩过的坑**：判断 minipage 结束要用 `"\\end{minipage}" in line`，**不能** `endswith`——行尾常跟着 `\par`，`endswith` 会漏判，导致图被插到几百行之外。

## 图注写法

1–2 句话，带引用，说清图在讲什么。参考论文既有图注风格。

```latex
\caption{Example threshold across one, three and five qualifying groups~
\cite[Secs.~3.1--3.3]{examplekey}. Raising the requirement from one to three
groups lifts the reported outcome from X to Y\% and cuts registrations from A
to B.}
\Description{A line chart shows the outcome by qualifying groups, with an
image and registration counts below.}
```

要点：
- `\Description{}` 是无障碍描述，简短即可
- 数字用 `\%` 转义
- 引用用 `~\cite[定位]{key}`

## 静态校验（本地无 TeX 时）

```python
import io, re, pymupdf

L = io.open('main.tex', encoding='utf-8').read().split('\n')
new = [l for l in L if '新图slug' in l]

# 1. 括号平衡
for l in new:
    d = l.count('{') - l.count('}')
    assert d == 0, f"括号不平衡 {d}: {l[:60]}"

# 2. 引用键存在
keys = set()
for l in new:
    for m in re.findall(r'\\cite(?:\[[^\]]*\])?\{([^}]*)\}', l):
        for k in m.split(','):
            if k.strip():
                keys.add(k.strip())

# 注意：引用键可能不在主 bib 里！要按 \bibliography{} 实际加载的文件查
bib = ''
for f in re.findall(r'\\bibliography\{([^}]*)\}', '\n'.join(L)):
    for name in f.split(','):
        bib += io.open(name.strip() + '.bib', encoding='utf-8').read()
missing = [k for k in keys if k not in bib]
print('缺失引用键:', missing or '无')

# 3. PDF 有效性
for f in pdfs:
    d = pymupdf.open(f)
    assert len(d) == 1
    print(f, d[0].rect)
```

> **踩过的坑**：只查了 `literature.bib` 和 `references.bib`，报出一批引用键「缺失」。实际 `main.tex` 加载的是另外三个 bib 文件，键都在里面。**必须按 `\bibliography{}` 实际加载的文件查。**

## 浮动体扎堆诊断

```bash
python3 scripts/diagnose_floats.py main.tex --pdf-dir .
```

### 两种情况

**A. 内容本身就这么密**（多数情况）

判据：某 section 内浮动体总高 > 正文容量。

```
§6  Designing the Missing Comparison
    浮动体 8 个  合计约 1500pt（2.8 页）  正文约 2.5 页
```

这是正常的，**不要动正文**。硬调排版参数只会把问题挪到别处。

**B. 排版参数导致**

- `\clearpage` 卡在浮动体密集区中间 → 强制吐队列，产生「整页只有图表」的浮动页
- float specifier 含 `p`（如 `[!htbp]`）→ 允许浮动页，放不下的图表会集中搬过去

### 可选调整（仅在用户要求时）

| 方案 | 做法 | 代价 |
|---|---|---|
| 删掉卡点的 `\clearpage` | 让浮动体自然流动 | 改动最小，密度问题仍在 |
| `[!htbp]` → `[!ht]` | 禁止浮动页 | 页面可能出现留白 |
| `placeins` + `\FloatBarrier` | 图表不漂到别的 subsection | 仍可能局部密集 |
| 把部分图表挪到附录 | 显著缓解密度 | 需判断内容归属 |
| 压缩高图 | 直接减少占用 | 图变矮 |

**先诊断，把结论告诉用户，再问要不要动。** 用户常以为这是 bug，实际往往是内容分布。

## 提交信息

写清做了什么、为什么、影响哪些文件。英文，动词开头。

```
Add figures with matched typography and captions

Each figure is exported as a vector PDF cropped to its content box, so the
figure macro inserts it at .99\linewidth with no trim. Typography is matched
to the existing figures: Arial Bold, rendered at 7.0-9.5pt in the typeset page
against 10pt body text.

Placements follow the argument of each subsection:
  example-threshold   after the threshold paragraph (Sec. 5.1)
  example-start       after the start-condition paragraph (Sec. 6.2)
```

## 交付说明

**本地没装 TeX 就无法编译验证**，必须如实告知：

> 我这边没法本地编译（机器上没装 TeX），所以只做了静态校验：括号平衡、引用键存在、PDF 均有效单页。请你到 Overleaf 上看一眼编译结果。

不要声称「已验证通过」。
