import sys, json
import numpy as np
import librosa

path = sys.argv[1]
y, sr = librosa.load(path, sr=22050, mono=True)
dur = len(y) / sr
tempo, beats = librosa.beat.beat_track(y=y, sr=sr, units="time")
tempo = float(np.atleast_1d(tempo)[0])
idx = np.arange(len(beats))
p = np.polyfit(idx, beats, 1)
period, t0 = p[0], p[1]
while t0 - period > 0:
    t0 -= period
grid = np.arange(t0, dur, period)

hop = 512
rms = librosa.feature.rms(y=y, hop_length=hop)[0]
rt = librosa.frames_to_time(np.arange(len(rms)), sr=sr, hop_length=hop)
S = np.abs(librosa.stft(y, hop_length=hop))
freqs = librosa.fft_frequencies(sr=sr)
bass = S[freqs < 150].mean(axis=0)
onset = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)

def mean_between(arr, a, b):
    m = (rt >= a) & (rt < b)
    return float(arr[m].mean()) if m.any() else 0.0

bars = []
for i in range(0, len(grid) - 4, 4):
    a, b = grid[i], grid[i + 4]
    bars.append({"bar": i // 4, "t": round(float(a), 3),
                 "rms": round(mean_between(rms, a, b), 4),
                 "bass": round(mean_between(bass, a, b), 3),
                 "onset": round(mean_between(onset, a, b), 3)})
cands = []
for i in range(1, len(bars)):
    prev, cur = bars[i - 1], bars[i]
    score = (cur["bass"] / (prev["bass"] + 1e-6)) + (cur["rms"] / (prev["rms"] + 1e-6))
    cands.append((score, cur["t"], cur["bar"]))
cands.sort(reverse=True)
out = {"duration": round(dur, 3), "tempo_librosa": round(tempo, 2),
       "bpm_grid": round(60 / period, 3), "period": round(float(period), 5),
       "t0": round(float(t0), 4), "beats": [round(float(b), 4) for b in grid],
       "bars": bars, "drop_candidates": [{"score": round(s, 2), "t": t, "bar": b} for s, t, b in cands[:8]]}
json.dump(out, open(sys.argv[2], "w"), indent=1)
print("dur", out["duration"], "bpm", out["bpm_grid"], "t0", out["t0"])
for b in bars:
    print(f'bar {b["bar"]:3d} t={b["t"]:7.2f} rms={b["rms"]:.3f} bass={b["bass"]:7.2f} onset={b["onset"]:.2f}')
print("drop candidates:", out["drop_candidates"])
