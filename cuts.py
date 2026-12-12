import argparse

from scenedetect import open_video, SceneManager
from scenedetect.detectors import AdaptiveDetector


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("out")
    ap.add_argument("--adaptive", type=float, default=1.5)
    ap.add_argument("--min-content", type=float, default=6.0)
    ap.add_argument("--min-frames", type=int, default=2)
    a = ap.parse_args()

    video = open_video(a.video)
    sm = SceneManager()
    sm.add_detector(AdaptiveDetector(adaptive_threshold=a.adaptive,
                                     min_content_val=a.min_content,
                                     min_scene_len=a.min_frames))
    sm.detect_scenes(video)
    scenes = sm.get_scene_list()
    secs = lambda tc: tc.seconds if hasattr(type(tc), "seconds") else tc.get_seconds()
    cuts = [round(secs(s[0]), 2) for s in scenes[1:]]
    with open(a.out, "w", encoding="ascii") as f:
        f.write(", ".join(f"{c:.2f}" for c in cuts) if cuts else "none detected")
    print(f"{len(cuts)} cuts: " + ", ".join(f"{c:.2f}" for c in cuts))


if __name__ == "__main__":
    main()
