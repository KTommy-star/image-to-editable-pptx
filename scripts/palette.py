# -*- coding: utf-8 -*-
"""提取整图主色板（量化后聚类），用于确定配色体系。"""
import sys
import numpy as np
import cv2


def palette(src, k=24, min_frac=0.0008):
    im = cv2.imread(src, cv2.IMREAD_COLOR)
    px = im.reshape(-1, 3).astype(np.int32)
    q = (px // 12) * 12
    key = (q[:, 0] << 16) | (q[:, 1] << 8) | q[:, 2]
    vals, cnt = np.unique(key, return_counts=True)
    order = np.argsort(-cnt)
    total = len(px)
    out = []
    for i in order[:k * 4]:
        v = int(vals[i])
        b, g, r = (v >> 16) & 255, (v >> 8) & 255, v & 255
        # 取该簇的真实均值
        m = key == vals[i]
        mean = px[m].mean(axis=0)
        hexc = "#%02X%02X%02X" % (int(round(mean[2])), int(round(mean[1])), int(round(mean[0])))
        frac = cnt[i] / total
        if frac < min_frac:
            continue
        out.append((hexc, round(frac * 100, 3)))
        if len(out) >= k:
            break
    return out


if __name__ == "__main__":
    k = int(sys.argv[2]) if len(sys.argv) > 2 else 24
    for h, f in palette(sys.argv[1], k):
        print(f"{h}\t{f}%")
