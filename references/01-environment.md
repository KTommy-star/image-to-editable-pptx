# 环境与工具链

支持 **macOS / Windows / Linux**。跨平台差异都收拢在 `scripts/platform_paths.py`，
其余脚本不写死任何路径。

## Python

```bash
pip install python-pptx opencv-python-headless Pillow pymupdf
```

需要 Python 3.10+。

机器上有多个环境时，先查哪个装了依赖：

```bash
# macOS / Linux
for p in ~/miniconda3/envs/*/bin/python3; do
  echo "== $p"; $p -c "import pptx,cv2,PIL,pymupdf;print('OK')" 2>&1 | tail -1
done
```

```powershell
# Windows PowerShell
Get-ChildItem $env:USERPROFILE\miniconda3\envs\*\python.exe | ForEach-Object {
  $_.FullName; & $_.FullName -c "import pptx,cv2,PIL,pymupdf;print('OK')"
}
```

## 渲染

### LibreOffice（唯一渲染路径）

`render.py`、`export_pdf.py`、`legacy_export.py` 都通过
`platform_paths.soffice()` 定位可执行文件，查找顺序：

1. 环境变量 `SOFFICE`
2. 平台默认安装路径
3. `PATH` 中的 `soffice` / `libreoffice`

| 平台 | 默认路径 |
|---|---|
| macOS | `/Applications/LibreOffice.app/Contents/MacOS/soffice` |
| Windows | `C:\Program Files\LibreOffice\program\soffice.exe` |
| Linux | `/usr/bin/soffice`、`/usr/bin/libreoffice` |

找不到时抛异常并给出安装提示，不会静默失败。

**手动指定**（非标准安装位置）：

```bash
export SOFFICE=/path/to/soffice          # macOS / Linux
```

```powershell
$env:SOFFICE = "D:\Tools\soffice.exe"    # Windows PowerShell
```

### 安装

```bash
# macOS
brew install --cask libreoffice
```

`brew cask` 常因沙箱失败，此时手动装 DMG：

```bash
curl -sL -o /tmp/lo.dmg \
  "https://download.documentfoundation.org/libreoffice/stable/<版本>/mac/aarch64/LibreOffice_<版本>_MacOS_aarch64.dmg"
hdiutil attach -nobrowse -readonly /tmp/lo.dmg
cp -R "/Volumes/LibreOffice/LibreOffice.app" /Applications/
```

```powershell
# Windows
winget install TheDocumentFoundation.LibreOffice
```

```bash
# Linux
sudo apt install libreoffice      # Debian / Ubuntu
sudo dnf install libreoffice      # Fedora
```

查可用版本号（写错会 404）：

```bash
curl -s https://download.documentfoundation.org/libreoffice/stable/ \
  | grep -oE '[0-9]+\.[0-9]+\.[0-9]+/' | sort -u | tail -5
```

### 沙箱环境

如果 Agent 在受限沙箱里执行命令，LibreOffice 可能只枚举得到 Arial。
此时**必须放开沙箱**（WorkBuddy 上是给 Bash 加 `dangerouslyDisableSandbox=true`，
其他 Agent 查它的沙箱开关），否则：

- LibreOffice 只能枚举到 Arial
- 其余字体全部退化成衬线体
- **不报错**，但渲染结果完全错误

直接在本机终端跑没有这个问题。

### PowerPoint 自动化不可用

macOS 上 AppleScript 自动化常被权限拦截：

```
execution error: "Microsoft PowerPoint" 遇到一个错误：发生权限违例。(-10004)
```

`get version` 能通，但 `open` / `save` / `count of presentations` 都失败。
**别在这上面浪费时间**，直接用 LibreOffice。

## 字体

`platform_paths.font_path(bold, italic)` 解析字体文件，跨平台候选：

| 平台 | Arial 文件名 | 找不到时回退 |
|---|---|---|
| macOS | `Arial.ttf` / `Arial Bold.ttf` / `Arial Italic.ttf` / `Arial Bold Italic.ttf` | — |
| Windows | `arial.ttf` / `arialbd.ttf` / `ariali.ttf` / `arialbi.ttf` | — |
| Linux | 通常无 Arial | `LiberationSans-*.ttf` → `DejaVuSans*.ttf` |

> Liberation Sans 与 Arial **度量兼容**（字宽完全一致），视觉几乎一样。
> 嵌入 PDF 后 LaTeX 直接用嵌入字体，不影响排版。

### 安装自定义字体

```bash
# macOS —— 必须装两处，只装第一处 LibreOffice 识别不到
cp Font.ttf ~/Library/Fonts/
cp Font.ttf /Applications/LibreOffice.app/Contents/Resources/fonts/truetype/
```

```powershell
# Windows —— 装系统字体目录（需管理员），LibreOffice 会自动扫描
copy Font.ttf C:\Windows\Fonts\
# 或双击字体文件选「为所有用户安装」
```

```bash
# Linux
mkdir -p ~/.local/share/fonts && cp Font.ttf ~/.local/share/fonts/
fc-cache -fv
```

装完清 LibreOffice 缓存再渲染：

```bash
rm -rf ~/Library/Application\ Support/LibreOffice/4/user/psprint   # macOS
rm -rf ~/.config/libreoffice/4/user/psprint                        # Linux
```

```powershell
Remove-Item -Recurse -Force "$env:APPDATA\LibreOffice\4\user\psprint"  # Windows
```

### 非标准环境手动指定字体

```python
from platform_paths import font_path_override
font_path_override(bold=True, italic=False, path="/my/font.ttf")
```

### 验证字体真的生效

```python
import pymupdf
d = pymupdf.open('out.pdf')
print(set(s['font'] for b in d[0].get_text('dict')['blocks']
          for l in b.get('lines', []) for s in l['spans']))
```

出现 `LiberationSans-*` 是正常的（Arial 的度量兼容替代）。

## 字体匹配

AI 生成的图，文字是渲染出来的，**通常不存在完全匹配的系统字体**。

```python
# 把候选字体渲染成同一字符串，与源图文字做归一化互相关
# 先裁到内容包围盒、缩放到统一尺寸再比
score = (a*b).sum() / (sqrt((a*a).sum()) * sqrt((b*b).sum()))
```

实测 40+ 字体后，可拆解的图片最接近的常是 **Lato Black / Lato Bold**（圆头、几何感）。
分数普遍只有 0.5 左右——说明源图不是任何真实字体。

**结论**：不要追求完全匹配，选视觉最接近的即可，在报告里如实说明偏差。

## 目录约定

```
work/
├── pages/        源图
├── assets/       抠出的素材 PNG（透明底）
├── scripts/      构建脚本
├── output/       PPTX 产物
├── rendered/     渲染图（验收用）
├── qa/           网格图、放大图、对比图
├── figpdf/       最终矢量 PDF
└── figwork/      中间 PPTX
```

所有中间文件写进任务工作目录，不要散落别处。

## 常用检查

```bash
# PDF 尺寸与页数
python3 -c "import pymupdf;d=pymupdf.open('f.pdf');print(len(d),d[0].rect)"

# PPTX 对象统计与整页截图检测
python3 scripts/verify.py out.pptx

# 图片 alpha 通道
python3 -c "
from PIL import Image; import numpy as np
a = np.array(Image.open('f.png'))
print('透明占比 %.1f%%' % ((a[:,:,3] < 10).mean() * 100))
"

# 跨平台资源定位
python3 -c "
import sys; sys.path.insert(0, 'scripts')
import platform_paths as pp
print('平台', 'macOS' if pp.IS_MAC else ('Windows' if pp.IS_WIN else 'Linux'))
print('soffice', pp.soffice())
print('bold', pp.font_path(True, False))
"
```
