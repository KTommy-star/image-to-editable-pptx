# -*- coding: utf-8 -*-
"""按源图文字实测宽度，反推字号（保证渲染后宽度一致）。"""
from PIL import ImageFont

FONT_FILES = {
    ("Lato", False): "fonts/Lato-Regular.ttf",
    ("Lato", True): "fonts/Lato-Bold.ttf",
    ("Lato Black", False): "fonts/Lato-Black.ttf",
    ("Lato Black", True): "fonts/Lato-Black.ttf",
}
_cache = {}


def _font(name, bold, size):
    key = (name, bold, size)
    if key not in _cache:
        fp = FONT_FILES.get((name, bold), "fonts/Lato-Bold.ttf")
        _cache[key] = ImageFont.truetype(fp, size)
    return _cache[key]


def width(text, name="Lato", bold=True, size=40):
    """返回文本在给定字号（源图像素）下的渲染宽度（像素）。"""
    f = _font(name, bold, size)
    return f.getbbox(text)[2] - f.getbbox(text)[0]


def fit_size(text, target_w, name="Lato", bold=True, lo=8, hi=120):
    """二分查找使文本宽度最接近 target_w 的字号。"""
    best, bd = lo, 1e9
    while lo <= hi:
        mid = (lo + hi) // 2
        w = width(text, name, bold, mid)
        if abs(w - target_w) < bd:
            best, bd = mid, abs(w - target_w)
        if w < target_w:
            lo = mid + 1
        else:
            hi = mid - 1
    return best


def cap_height(text, name="Lato", bold=True, size=40):
    """文本墨迹高度（像素）。"""
    f = _font(name, bold, size)
    b = f.getbbox(text)
    return b[3] - b[1]


if __name__ == "__main__":
    import sys
    if sys.argv[1] == "fit":
        print(fit_size(sys.argv[2], float(sys.argv[3]), sys.argv[4] if len(sys.argv) > 4 else "Lato"))
    else:
        print(width(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "Lato",
                    True, int(sys.argv[4]) if len(sys.argv) > 4 else 40))
