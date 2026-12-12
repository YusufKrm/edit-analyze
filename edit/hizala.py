import sys
import numpy as np
import librosa

song, ref = sys.argv[1], sys.argv[2]
sr, hop = 22050, 256
ys, _ = librosa.load(song, sr=sr)
yr, _ = librosa.load(ref, sr=sr)
fps = sr / hop
cs = librosa.feature.chroma_stft(y=ys, sr=sr, hop_length=hop)
cr = librosa.feature.chroma_stft(y=yr, sr=sr, hop_length=hop)
os_ = librosa.onset.onset_strength(y=ys, sr=sr, hop_length=hop)
or_ = librosa.onset.onset_strength(y=yr, sr=sr, hop_length=hop)
ts = np.arange(cs.shape[1]) / fps
tr = np.arange(cr.shape[1]) / fps
def z(a):
    a = a - a.mean(axis=-1, keepdims=True)
    return a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-9)
best = []
for r in np.arange(0.90, 1.16, 0.005):
    L = tr[-1] * r
    for s0 in np.arange(0, ts[-1] - L, 0.05):
        q = s0 + r * tr
        idx = np.clip((q * fps).astype(int), 0, cs.shape[1] - 1)
        a = cs[:, idx]
        sc = float((z(a.flatten()) * z(cr.flatten())).sum())
        o = os_[idx]
        sc2 = float((z(o) * z(or_)).sum())
        best.append((sc + sc2, sc, sc2, r, s0))
best.sort(reverse=True)
for b in best[:8]:
    print("score %.3f chroma %.3f onset %.3f  rate %.3f  song_start %.2f" % b)
