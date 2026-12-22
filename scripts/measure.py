# -*- coding: utf-8 -*-
"""测量辅助：区域内容包围盒、长横线/竖线检测、颜色统计、放大裁切。"""
import sys
import numpy as np
import cv2


def imread(p):
    return cv2.imread(p, cv2.IMREAD_COLOR)


def bbox_in(im, box, bg_tol=18, bg=None):
    """返回 box 内非背景像素的包围盒 (x1,y1,x2,y2)（源图绝对坐标）。"""
    x1, y1, x2, y2 = box
    sub = im[y1:y2, x1:x2].astype(np.int16)
    if bg is None:
        h, w = sub.shape[:2]
        corners = np.array([sub[0, 0], sub[0, w - 1], sub[h - 1, 0], sub[h - 1, w - 1]])
        bg = np.median(corners, axis=0)
    d = np.abs(sub - bg.astype(np.int16)).max(axis=2)
    m = d > bg_tol
    ys, xs = np.where(m)
    if len(xs) == 0:
        return None
    return (x1 + int(xs.min()), y1 + int(ys.min()), x1 + int(xs.max()) + 1, y1 + int(ys.max()) + 1)


def hlines(im, box, min_len=60, dark=110):
    """检测区域内的长横线：返回 [(y, x1, x2, color_hex)]"""
    x1, y1, x2, y2 = box
    g = cv2.cvtColor(im[y1:y2, x1:x2], cv2.COLOR_BGR2GRAY)
    out = []
    for i in range(g.shape[0]):
        row = g[i]
        m = row < dark
        if m.sum() < min_len:
            continue
        # 找最长连续段
        best, cur, s, bs = 0, 0, 0, 0
        for j, v in enumerate(m):
            if v:
                if cur == 0:
                    s = j
                cur += 1
                if cur > best:
                    best, bs = cur, s
            else:
                cur = 0
        if best >= min_len:
            px = im[y1 + i, x1 + bs + best // 2]
            out.append((y1 + i, x1 + bs, x1 + bs + best, "#%02X%02X%02X" % (px[2], px[1], px[0])))
    # 合并相邻行
    merged = []
    for r in out:
        if merged and abs(r[0] - merged[-1][0]) <= 2 and abs(r[1] - merged[-1][1]) < 12:
            merged[-1] = (merged[-1][0], min(merged[-1][1], r[1]), max(merged[-1][2], r[2]), merged[-1][3])
        else:
            merged.append(r)
    return merged


def vlines(im, box, min_len=60, dark=110):
    x1, y1, x2, y2 = box
    g = cv2.cvtColor(im[y1:y2, x1:x2], cv2.COLOR_BGR2GRAY)
    out = []
    for j in range(g.shape[1]):
        col = g[:, j]
        m = col < dark
        if m.sum() < min_len:
            continue
        best, cur, s, bs = 0, 0, 0, 0
        for i, v in enumerate(m):
            if v:
                if cur == 0:
                    s = i
                cur += 1
                if cur > best:
                    best, bs = cur, s
            else:
                cur = 0
        if best >= min_len:
            px = im[y1 + bs + best // 2, x1 + j]
            out.append((x1 + j, y1 + bs, y1 + bs + best, "#%02X%02X%02X" % (px[2], px[1], px[0])))
    merged = []
    for r in out:
        if merged and abs(r[0] - merged[-1][0]) <= 2 and abs(r[1] - merged[-1][1]) < 12:
            merged[-1] = (merged[-1][0], min(merged[-1][1], r[1]), max(merged[-1][2], r[2]), merged[-1][3])
        else:
            merged.append(r)
    return merged


def color_at(im, x, y, r=2):
    p = im[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1].reshape(-1, 3)
    b, g, rr = np.median(p, axis=0)
    return "#%02X%02X%02X" % (int(rr), int(g), int(b))


def color_hist(im, box, k=8):
    x1, y1, x2, y2 = box
    sub = im[y1:y2, x1:x2].reshape(-1, 3)
    sub = (sub // 8) * 8
    vals, cnt = np.unique(sub, axis=0, return_counts=True)
    o = np.argsort(-cnt)[:k]
    return [("#%02X%02X%02X" % (int(vals[i][2]), int(vals[i][1]), int(vals[i][0])), int(cnt[i]))
            for i in o]


def zoom(src, out, box, scale=3):
    im = cv2.imread(src, cv2.IMREAD_COLOR)
    x1, y1, x2, y2 = box
    c = im[y1:y2, x1:x2]
    c = cv2.resize(c, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    # 叠加刻度
    for x in range(0, x2 - x1, 10):
        col = (0, 0, 255) if (x1 + x) % 50 == 0 else (200, 200, 255)
        ln = 16 if (x1 + x) % 50 == 0 else 8
        cv2.line(c, (int(x * scale), 0), (int(x * scale), ln), col, 1)
    for y in range(0, y2 - y1, 10):
        col = (255, 0, 0) if (y1 + y) % 50 == 0 else (255, 200, 200)
        ln = 16 if (y1 + y) % 50 == 0 else 8
        cv2.line(c, (0, int(y * scale)), (ln, int(y * scale)), col, 1)
    cv2.imwrite(out, c)
    return out


if __name__ == "__main__":
    cmd = sys.argv[1]
    src = sys.argv[2]
    im = imread(src)
    if cmd == "bbox":
        box = tuple(map(int, sys.argv[3].split(",")))
        print(bbox_in(im, box))
    elif cmd == "hl":
        box = tuple(map(int, sys.argv[3].split(",")))
        ml = int(sys.argv[4]) if len(sys.argv) > 4 else 60
        for r in hlines(im, box, ml):
            print(r)
    elif cmd == "vl":
        box = tuple(map(int, sys.argv[3].split(",")))
        ml = int(sys.argv[4]) if len(sys.argv) > 4 else 60
        for r in vlines(im, box, ml):
            print(r)
    elif cmd == "col":
        for a in sys.argv[3:]:
            x, y = map(int, a.split(","))
            print((x, y), color_at(im, x, y))
    elif cmd == "hist":
        box = tuple(map(int, sys.argv[3].split(",")))
        print(color_hist(im, box))
    elif cmd == "zoom":
        box = tuple(map(int, sys.argv[3].split(",")))
        sc = float(sys.argv[5]) if len(sys.argv) > 5 else 3
        print(zoom(src, sys.argv[4], box, sc))