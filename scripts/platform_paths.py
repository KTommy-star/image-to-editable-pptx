# -*- coding: utf-8 -*-
"""跨平台资源定位：字体与 LibreOffice。

macOS / Windows / Linux 都能用。找不到时抛出带排查提示的异常，
而不是静默回退成错误字体。
"""
import os
import sys
import shutil

IS_WIN = sys.platform.startswith("win")
IS_MAC = sys.platform == "darwin"


# ---------------------------------------------------------------- 字体
# Arial 在三个平台上的文件名不同；Linux 通常没有 Arial，
# 退到度量兼容的 Liberation Sans / DejaVu Sans。
_FONT_CANDIDATES = {
    (False, False): ["Arial.ttf", "arial.ttf", "LiberationSans-Regular.ttf",
                     "DejaVuSans.ttf"],
    (True, False): ["Arial Bold.ttf", "arialbd.ttf", "LiberationSans-Bold.ttf",
                    "DejaVuSans-Bold.ttf"],
    (False, True): ["Arial Italic.ttf", "ariali.ttf", "LiberationSans-Italic.ttf",
                    "DejaVuSans-Oblique.ttf"],
    (True, True): ["Arial Bold Italic.ttf", "arialbi.ttf",
                   "LiberationSans-BoldItalic.ttf", "DejaVuSans-BoldOblique.ttf"],
}

_FONT_DIRS = []
if IS_MAC:
    _FONT_DIRS += ["/System/Library/Fonts/Supplemental", "/Library/Fonts",
                   os.path.expanduser("~/Library/Fonts")]
elif IS_WIN:
    _FONT_DIRS += [os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"),
                   os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Windows\Fonts")]
else:
    _FONT_DIRS += ["/usr/share/fonts", "/usr/local/share/fonts",
                   os.path.expanduser("~/.fonts"),
                   os.path.expanduser("~/.local/share/fonts")]

_resolved = {}


def font_path(bold=False, italic=False):
    """返回 (bold, italic) 组合的字体文件绝对路径。"""
    key = (bool(bold), bool(italic))
    if key in _resolved:
        return _resolved[key]
    for name in _FONT_CANDIDATES[key]:
        # 直接路径
        for d in _FONT_DIRS:
            p = os.path.join(d, name)
            if os.path.exists(p):
                _resolved[key] = p
                return p
        # 递归找（Linux 字体目录层级不固定）
        if not IS_MAC and not IS_WIN:
            for d in _FONT_DIRS:
                for root, _, files in os.walk(d):
                    if name in files:
                        p = os.path.join(root, name)
                        _resolved[key] = p
                        return p
    raise FileNotFoundError(
        f"找不到字体 {key}（bold={bold}, italic={italic}）。\n"
        f"已搜索目录：{_FONT_DIRS}\n"
        f"候选文件名：{_FONT_CANDIDATES[key]}\n"
        f"解决：安装 Arial 或 Liberation Sans；"
        f"或用 font_path_override() 指定自己的字体文件。"
    )


_override = {}


def font_path_override(bold=False, italic=False, path=None):
    """手动指定字体文件（用于非标准环境）。path=None 表示取消覆盖。"""
    _override[(bool(bold), bool(italic))] = path
    _resolved.pop((bool(bold), bool(italic)), None)


def _fp(bold, italic):
    k = (bool(bold), bool(italic))
    if k in _override and _override[k]:
        return _override[k]
    return font_path(bold, italic)


# ---------------------------------------------------------------- LibreOffice
_SOFFICE_CANDIDATES = []
if IS_MAC:
    _SOFFICE_CANDIDATES += [
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
        os.path.expanduser("~/Applications/LibreOffice.app/Contents/MacOS/soffice"),
    ]
elif IS_WIN:
    _SOFFICE_CANDIDATES += [
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    ]
else:
    _SOFFICE_CANDIDATES += ["/usr/bin/soffice", "/usr/bin/libreoffice",
                            "/usr/local/bin/soffice"]

_soffice = None


def soffice():
    """返回 LibreOffice 可执行文件路径。优先环境变量 SOFFICE，其次 PATH。"""
    global _soffice
    if _soffice:
        return _soffice
    env = os.environ.get("SOFFICE")
    if env and os.path.exists(env):
        _soffice = env
        return _soffice
    for p in _SOFFICE_CANDIDATES:
        if os.path.exists(p):
            _soffice = p
            return _soffice
    for name in ("soffice", "libreoffice", "soffice.exe"):
        p = shutil.which(name)
        if p:
            _soffice = p
            return _soffice
    raise FileNotFoundError(
        "找不到 LibreOffice。\n"
        f"已尝试：{_SOFFICE_CANDIDATES} 以及 PATH 中的 soffice/libreoffice\n"
        "解决：安装 LibreOffice，或设置环境变量 SOFFICE 指向可执行文件。\n"
        "  macOS  : brew install --cask libreoffice\n"
        "  Windows: winget install TheDocumentFoundation.LibreOffice\n"
        "  Linux  : sudo apt install libreoffice"
    )


def font_install_hint():
    """返回当前平台的字体安装说明。"""
    if IS_MAC:
        return ("字体装两处：\n"
                "  cp Font.ttf ~/Library/Fonts/\n"
                "  cp Font.ttf /Applications/LibreOffice.app/Contents/Resources/fonts/truetype/\n"
                "只装第一处 LibreOffice 识别不到。")
    if IS_WIN:
        return ("字体装到系统字体目录（需管理员）：\n"
                "  copy Font.ttf C:\\Windows\\Fonts\\\n"
                "或双击字体文件选「为所有用户安装」。\n"
                "LibreOffice 会自动扫描系统字体。")
    return ("字体装到用户字体目录：\n"
            "  mkdir -p ~/.local/share/fonts && cp Font.ttf ~/.local/share/fonts/\n"
            "  fc-cache -fv\n"
            "或系统目录 /usr/share/fonts（需 sudo）。")


def profile_url(path):
    """LibreOffice 的 -env:UserInstallation 值（需要 file:// URL）。"""
    p = os.path.abspath(path)
    if IS_WIN:
        return "file:///" + p.replace("\\", "/")
    return "file://" + p
