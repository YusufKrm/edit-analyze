import json
import sys

import numpy as np
import librosa

TOL = 0.06


def nearest_dist(times, refs):
    if len(refs) == 0:
        return [None] * len(times)
    refs = np.asarray(refs)
    return [float(np.min(np.abs(refs - t))) for t in times]


def main(wav, cuts_path, out_path):
    y, sr = librosa.load(wav, sr=22050, mono=True)
    duration = len(y) / sr

    tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr)
    tempo = float(np.atleast_1d(tempo)[0])
    beats = librosa.frames_to_time(beat_frames, sr=sr).tolist()

    env = librosa.onset.onset_strength(y=y, sr=sr)
    onset_frames = librosa.onset.onset_detect(onset_envelope=env, sr=sr)
    strengths = env[onset_frames] if len(onset_frames) else np.array([])
    strong = onset_frames[strengths >= np.percentile(strengths, 75)] if len(strengths) else []
    onsets = librosa.frames_to_time(strong, sr=sr).tolist()

    raw = open(cuts_path, encoding="ascii").read().strip()
    cuts = [] if (not raw or raw.startswith("none")) else [float(x) for x in raw.split(",")]

    grid, half_grid, period = [], [], 60.0 / tempo if tempo else None
    if period and len(beats) >= 4:
        b = np.asarray(beats)
        idx = np.round((b - b[0]) / period)
        period, phase = np.polyfit(idx, b, 1)
        k0 = int(np.floor(-phase / period))
        grid = [phase + k * period for k in range(k0, int((duration - phase) / period) + 2)]
        grid = [g for g in grid if -period / 2 <= g <= duration + period / 2]
        half_grid = sorted(grid + [g + period / 2 for g in grid])

    d_beat = nearest_dist(cuts, grid if grid else beats)
    d_half = nearest_dist(cuts, half_grid)
    d_hit = nearest_dist(cuts, onsets)
    on_beat = [d is not None and d <= TOL for d in d_beat]
    on_half = [d is not None and d <= TOL for d in d_half]
    on_hit = [d is not None and d <= TOL for d in d_hit]
    on_any = [a or b or c for a, b, c in zip(on_beat, on_half, on_hit)]

    shot_lengths = np.diff([0.0] + cuts + [duration]) if duration else np.array([])

    result = {
        "duration_s": round(duration, 2),
        "bpm": round(tempo, 1),
        "beats": [round(b, 2) for b in beats],
        "beat_period_s": round(float(period), 3) if period else None,
        "beat_grid": [round(float(g), 2) for g in grid],
        "strong_hits": [round(o, 2) for o in onsets],
        "cuts": cuts,
        "cut_count": len(cuts),
        "cuts_per_second": round(len(cuts) / duration, 2) if duration else None,
        "avg_shot_length_s": round(float(np.mean(shot_lengths)), 2) if len(shot_lengths) else None,
        "median_shot_length_s": round(float(np.median(shot_lengths)), 2) if len(shot_lengths) else None,
        "shortest_shot_s": round(float(np.min(shot_lengths)), 2) if len(shot_lengths) else None,
        "cuts_on_beat_ratio": round(sum(on_beat) / len(cuts), 2) if cuts else None,
        "chance_on_beat": round(min(1.0, 2 * TOL / period), 2) if period else None,
        "chance_on_half_beat": round(min(1.0, 4 * TOL / period), 2) if period else None,
        "cuts_on_half_beat_ratio": round(sum(on_half) / len(cuts), 2) if cuts else None,
        "cuts_on_hit_ratio": round(sum(on_hit) / len(cuts), 2) if cuts else None,
        "cuts_on_beat_or_hit_ratio": round(sum(on_any) / len(cuts), 2) if cuts else None,
        "per_cut": [
            {"t": c, "beat_dist_ms": None if db is None else round(db * 1000),
             "half_beat_dist_ms": None if dhb is None else round(dhb * 1000),
             "hit_dist_ms": None if dh is None else round(dh * 1000)}
            for c, db, dhb, dh in zip(cuts, d_beat, d_half, d_hit)
        ],
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=1)
    print(f"bpm {result['bpm']}, {len(beats)} beats ({len(grid)} on grid), {len(onsets)} hits, "
          f"{len(cuts)} cuts, on beat {result['cuts_on_beat_ratio']}, "
          f"on half-beat {result['cuts_on_half_beat_ratio']}, on beat/half/hit {result['cuts_on_beat_or_hit_ratio']}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
