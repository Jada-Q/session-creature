#!/usr/bin/env python3
"""生物之歌：用会话生物同款三角波 chirp 合成 BGM。
120 BPM（beat=0.5s，与节奏版剪辑网格一致），35s，欢快跳跃。
音色 = 页面 chirp() 的同族：triangle + 指数滑音 + 短包络。
"""
import math, wave, array, random

SR = 44100
DUR = 35.0
BPM = 120
BEAT = 60.0 / BPM          # 0.5s
N = int(SR * DUR)
buf = [0.0] * N
rng = random.Random(20260825)

def tri(phase):
    x = phase - math.floor(phase)
    return 4.0 * abs(x - 0.5) - 1.0

def note(start, f0, f1, dur, amp, wave_fn=tri):
    """三角波音符，指数滑音 f0→f1，快攻慢衰包络（chirp 同族）"""
    s0 = int(start * SR)
    n = int(dur * SR)
    phase = 0.0
    ratio = f1 / f0
    for i in range(n):
        idx = s0 + i
        if idx >= N: break
        t = i / n
        f = f0 * (ratio ** t)
        phase += f / SR
        att = min(1.0, i / (0.008 * SR))
        dec = math.exp(-3.0 * t)
        buf[idx] += wave_fn(phase) * amp * att * dec

def kick(start, amp=0.5):
    s0 = int(start * SR)
    n = int(0.18 * SR)
    phase = 0.0
    for i in range(n):
        idx = s0 + i
        if idx >= N: break
        t = i / n
        f = 150 * (45 / 150) ** t
        phase += f / SR
        buf[idx] += math.sin(2 * math.pi * phase) * amp * math.exp(-6 * t)

def hat(start, amp=0.10):
    s0 = int(start * SR)
    n = int(0.03 * SR)
    prev = 0.0
    for i in range(n):
        idx = s0 + i
        if idx >= N: break
        v = rng.random() * 2 - 1
        buf[idx] += (v - prev) * amp * math.exp(-8 * i / n)   # 差分≈高通
        prev = v

# 六只生物的音高族（映射自 f0=950-body_r*4.2 的量级）→ 落到大调五声音阶
MELODY = [523.3, 587.3, 659.3, 784.0, 880.0]        # C5 D5 E5 G5 A5（小生物们）
BASS   = [130.8, 130.8, 98.0, 110.0]                 # C3 C3 G2 A2（华山巨兽的音域）
CHIRP_F = 440.0                                      # 标志性"啾"

beats = int(DUR / BEAT) - 2
for b in range(beats):
    t = b * BEAT
    bar = b // 4
    pos = b % 4
    # 底鼓：四踩，最后半拍留白呼吸
    kick(t, 0.42 if pos != 3 else 0.3)
    # 踩镲：反拍
    hat(t + BEAT * 0.5)
    # 贝斯（华山音域）
    if pos in (0, 2):
        note(t, BASS[bar % 4], BASS[bar % 4], 0.42, 0.30)
    # 旋律 blips：八分网格，孵化期(前2小节)稀疏
    density = 0.35 if bar < 2 else 0.62
    for eighth in (0.0, 0.5):
        if rng.random() < density:
            f = MELODY[rng.randrange(len(MELODY))]
            glide = f * 1.335 if rng.random() < 0.22 else f     # 两成上滑音
            note(t + BEAT * eighth, f, glide, 0.13, 0.16)
    # 标志性三连"啾啾啾"：每 4 小节小节头
    if pos == 0 and bar % 4 == 2:
        for k in range(3):
            note(t + k * 0.115, CHIRP_F, CHIRP_F * 1.35, 0.09, 0.22)

# 归一化 + 写 16-bit WAV
peak = max(abs(v) for v in buf) or 1.0
gain = 0.85 / peak
out = array.array('h', (int(max(-1, min(1, v * gain)) * 32767) for v in buf))
with wave.open('creature_bgm.wav', 'wb') as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(out.tobytes())
print('creature_bgm.wav written')
