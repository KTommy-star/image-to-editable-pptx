# -*- coding: utf-8 -*-
"""图像工具：坐标网格标注、颜色取样、裁切、抠背景、去文字（inpaint）。"""
import sys, os, json
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont


def load(p):
    return cv2.imread(p, cv2.IMREAD_UNCHANGED)


def grid(src, out, step=50, major=100, scale=1.0):
    """生成带坐标网格的标注图，用于人工/模型量测元素坐标。"""
    im = Image.open(src).convert("RGB")
    if scale != 1.0:
        im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
    d = ImageDraw.Draw(im, "RGBA")
    try:
        from platform_paths import font_path
        f = ImageFont.truetype(font_path(True, False), 13)
    except Exception:
        f = ImageFont.load_default()
    W, H = im.size
    for x in range(0, W, step):
        col = (255, 0, 0, 150) if x % major == 0 else (255, 0, 0, 60)
        d.line([(x, 0), (x, H)], fill=col, width=1)
        if x % major == 0:
            d.text((x + 2, 2), str(int(x / scale)), fill=(255, 0, 0, 255), font=f)
            d.text((x + 2, H - 16), str(int(x / scale)), fill=(255, 0, 0, 255), font=f)
    for y in range(0, H, step):
        col = (0, 0, 255, 150) if y % major == 0 else (0, 0, 255, 60)
        d.line([(0, y), (W, y)], fill=col, width=1)
        if y % major == 0:
            d.text((2, y + 2), str(int(y / scale)), fill=(0, 0, 255, 255), font=f)
            d.text((W - 40, y + 2), str(int(y / scale)), fill=(0, 0, 255, 255), font=f)
    im.save(out)
    return out


def sample(src, pts, r=2):
    im = cv2.imread(src)
    res = []
    for (x, y) in pts:
        patch = im[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1]
        b, g, rr = np.median(patch.reshape(-1, 3), axis=0)
        res.append("#%02X%02X%02X" % (int(rr), int(g), int(b)))
    return res


def crop(src, out, box, pad=0, scale=1):
    """box=(x1,y1,x2,y2) 源图像素。scale>1 时放大输出（超分）。"""
    im = Image.open(src)
    x1, y1, x2, y2 = box
    x1, y1 = max(0, x1 - pad), max(0, y1 - pad)
    x2, y2 = min(im.width, x2 + pad), min(im.height, y2 + pad)
    c = im.crop((x1, y1, x2, y2))
    if scale != 1:
        c = c.resize((int(c.width * scale), int(c.height * scale)), Image.LANCZOS)
    c.save(out)
    return (x1, y1, x2, y2)


def crop_alpha(src, out, box, bg_tol=26, pad=0, scale=1, keep=None, bg=None):
    """裁切并去除与边框连通的背景色（保留图形内部的同色区域）。
    bg_tol: 与背景色容差；bg: 显式指定背景色 (B,G,R)；keep: 需强制保留不透明的矩形列表。"""
    im = cv2.imread(src, cv2.IMREAD_COLOR)
    x1, y1, x2, y2 = box
    x1, y1 = max(0, x1 - pad), max(0, y1 - pad)
    x2, y2 = min(im.shape[1], x2 + pad), min(im.shape[0], y2 + pad)
    c = im[y1:y2, x1:x2].copy()
    h, w = c.shape[:2]
    if bg is None:
        # 背景色取四角中位数
        corners = np.array([c[0, 0], c[0, w - 1], c[h - 1, 0], c[h - 1, w - 1]])
        bg = np.median(corners, axis=0)
    else:
        bg = np.array(bg, dtype=np.float32)
    diff = np.abs(c.astype(np.int16) - bg.astype(np.int16)).max(axis=2)
    cand = (diff <= bg_tol).astype(np.uint8)
    # 从四边 floodfill 连通背景
    ff = cand.copy()
    mask = np.zeros((h + 2, w + 2), np.uint8)
    for sx in range(w):
        for sy in (0, h - 1):
            if ff[sy, sx] == 1:
                cv2.floodFill(ff, mask, (sx, sy), 2)
    for sy in range(h):
        for sx in (0, w - 1):
            if ff[sy, sx] == 1:
                cv2.floodFill(ff, mask, (sx, sy), 2)
    alpha = np.where(ff == 2, 0, 255).astype(np.uint8)
    # 轻微羽化边缘
    alpha = cv2.GaussianBlur(alpha, (0, 0), 0.6)
    alpha = np.where(alpha < 40, 0, np.where(alpha > 215, 255, alpha)).astype(np.uint8)
    rgba = np.dstack([c, alpha])
    if scale != 1:
        rgba = cv2.resize(rgba, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_LANCZOS4)
    cv2.imwrite(out, rgba)
    return (x1, y1, x2, y2)


def inpaint(src, out, boxes, pad=3, radius=4, method="telea"):
    """把 boxes 内的文字抹除并修补背景。boxes: [(x1,y1,x2,y2)]"""
    im = cv2.imread(src, cv2.IMREAD_COLOR)
    mask = np.zeros(im.shape[:2], np.uint8)
    for (x1, y1, x2, y2) in boxes:
        mask[max(0, y1 - pad):y2 + pad, max(0, x1 - pad):x2 + pad] = 255
    flag = cv2.INPAINT_TELEA if method == "telea" else cv2.INPAINT_NS
    res = cv2.inpaint(im, mask, radius, flag)
    cv2.imwrite(out, res)
    return out


def inpaint_text(src, out, boxes, pad=4, radius=5):
    """只抹除框内偏深色（文字笔画）像素，保留底色，避免破坏图形内部色块。"""
    im = cv2.imread(src, cv2.IMREAD_COLOR)
    gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    mask = np.zeros(im.shape[:2], np.uint8)
    for (x1, y1, x2, y2) in boxes:
        sub = gray[y1:y2, x1:x2]
        # 底色取框内最亮 70% 分位
        bgv = np.percentile(sub, 70)
        m = (sub < bgv - 40).astype(np.uint8) * 255
        m = cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=1)
        mask[y1:y2, x1:x2] = np.maximum(mask[y1:y2, x1:x2], m)
    res = cv2.inpaint(im, mask, radius, cv2.INPAINT_TELEA)
    cv2.imwrite(out, res)
    return out


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "grid":
        grid(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 50)
    elif cmd == "sample":
        pts = [tuple(map(int, a.split(","))) for a in sys.argv[3:]]
        print(json.dumps(sample(sys.argv[2], pts)))
