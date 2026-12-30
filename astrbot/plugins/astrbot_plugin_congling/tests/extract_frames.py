# -*- coding: utf-8 -*-
"""每两帧抽一帧，输出24fps，时长约一半。"""
import cv2, os, sys, time

src = r"C:\kards\放映模拟_final.mp4"
dst = r"C:\kards\放映模拟_半速.mp4"

cap = cv2.VideoCapture(src)
if not cap.isOpened():
    print("ERROR: 打不开源视频", flush=True)
    sys.exit(1)

fps = cap.get(cv2.CAP_PROP_FPS)
w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
print(f"源: fps={fps:.2f} {w}x{h} total={total}", flush=True)

fourcc = cv2.VideoWriter_fourcc(*"mp4v")
out = cv2.VideoWriter(dst, fourcc, fps, (w, h))
if not out.isOpened():
    print("ERROR: VideoWriter 打不开", flush=True)
    sys.exit(1)

idx = 0
written = 0
t0 = time.time()
while True:
    ret, frame = cap.read()
    if not ret:
        break
    if idx % 2 == 0:
        out.write(frame)
        written += 1
    idx += 1
    if idx % 500 == 0:
        el = time.time() - t0
        print(f"进度 {idx}/{total} 写入{written} 耗时{el:.0f}s", flush=True)

cap.release()
out.release()
el = time.time() - t0
sz = os.path.getsize(dst) / 1e6
print(f"完成 读取{idx} 写入{written} 耗时{el:.0f}s 大小{sz:.1f}MB", flush=True)
