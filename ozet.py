import csv
import json
import os
import sys
from collections import defaultdict


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def main(root):
    manifest = {r["name"]: r for r in csv.DictReader(open(os.path.join(root, "manifest.csv"), encoding="utf-8-sig"))}
    videos = []
    for name, meta in manifest.items():
        a = load(os.path.join(root, "analiz", name, "analysis.json"))
        m = load(os.path.join(root, "analiz", name, "measured.json"))
        videos.append({"name": name, "meta": meta, "a": a, "m": m})

    done = [v for v in videos if v["a"]]
    eff_videos = defaultdict(set)
    eff_count = defaultdict(int)
    eff_likes = defaultdict(int)
    trans_videos = defaultdict(set)
    easing = defaultdict(lambda: defaultdict(int))
    recipes = defaultdict(list)
    techniques = []
    speed_types = defaultdict(int)

    for v in done:
        a, name = v["a"], v["name"]
        likes = int(v["meta"].get("likes") or 0)
        for s in a.get("shots", []) or []:
            sp = (s.get("speed") or {}).get("type")
            if sp:
                speed_types[sp] += 1
            t = (s.get("transition_in") or {}).get("type")
            if t:
                trans_videos[t].add(name)
            for e in s.get("effects", []) or []:
                n = e.get("name")
                if not n:
                    continue
                eff_count[n] += 1
                eff_videos[n].add(name)
                if e.get("easing"):
                    easing[n][e["easing"]] += 1
        for n in eff_videos:
            pass
        for c in a.get("effects_catalog", []) or []:
            if c.get("name"):
                recipes[c["name"]].append({
                    "video": name, "looks": c.get("how_it_looks"),
                    "ae": c.get("after_effects_recipe"), "premiere": c.get("premiere_recipe"),
                    "plugins": c.get("likely_plugins"), "difficulty": c.get("difficulty_1_5")})
        for t in a.get("editing_techniques", []) or []:
            techniques.append({"video": name, "likes": likes, **t})
        for n in {e.get("name") for s in a.get("shots", []) or [] for e in (s.get("effects") or []) if e.get("name")}:
            eff_likes[n] += likes

    total_likes = sum(int(v["meta"].get("likes") or 0) for v in done) or 1
    out = []
    out.append(f"# Edit analysis summary ({len(done)}/{len(videos)} videos analyzed)\n")

    out.append("## Per video\n")
    out.append("| video | topic | likes | ratio | dur | bpm | cuts/s | median shot | on-beat (chance) | pace | tool | style |")
    out.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for v in videos:
        mt, m, a = v["meta"], v["m"] or {}, v["a"] or {}
        vm = a.get("video_meta", {}) if a else {}
        out.append("| {} | {} | {} | {} | {} | {} | {} | {} | {} ({}) | {} | {} | {} |".format(
            v["name"], mt["topic"], mt["likes"], mt.get("res"), mt["dur"], m.get("bpm"), m.get("cuts_per_second"),
            m.get("median_shot_length_s"), m.get("cuts_on_beat_ratio"), m.get("chance_on_beat"),
            vm.get("edit_pace", "-"), vm.get("likely_tool", "-"), (vm.get("overall_style") or "-").replace("|", "/")))

    out.append("\n## Structure, hook and audio per video\n")
    for v in done:
        a = v["a"]
        vm, au = a.get("video_meta", {}), a.get("audio", {})
        secs = "; ".join(f"{s.get('start')}-{s.get('end')} {s.get('type')}: {s.get('note')}" for s in au.get("sections", []) or [])
        out.append(f"### {v['name']} ({v['meta']['topic']}, {v['meta']['likes']} likes)")
        out.append(f"- hook: {vm.get('hook_first_second')}")
        out.append(f"- audio: {au.get('is_sped_up_or_slowed')}, dialogue {au.get('uses_show_dialogue')}: {au.get('dialogue_note')}")
        out.append(f"- sections: {secs}")
        gl = a.get("global_look", {})
        out.append(f"- look: {gl.get('color_grade')} | contrast {gl.get('contrast')}, sat {gl.get('saturation')}, {gl.get('temperature')}, overlays {gl.get('persistent_overlays')}, sharpen {gl.get('sharpening')}")
        txt = a.get("text_overlays") or []
        if txt:
            out.append("- text: " + " / ".join(f"{t.get('content_type')}: {t.get('font_style')}, {t.get('animation')}" for t in txt[:4]))
        out.append(f"- why: {' | '.join(a.get('why_it_works', []) or [])}\n")

    out.append("## Effects by number of videos (like-weighted share)\n")
    out.append("| effect | videos | occurrences | like share | common easing |")
    out.append("|---|---|---|---|---|")
    for n in sorted(eff_videos, key=lambda k: (-len(eff_videos[k]), -eff_count[k])):
        ease = ", ".join(f"{k} {c}" for k, c in sorted(easing[n].items(), key=lambda x: -x[1])[:3])
        out.append(f"| {n} | {len(eff_videos[n])} | {eff_count[n]} | {eff_likes[n] / total_likes:.0%} | {ease} |")

    out.append("\n## Transitions by number of videos\n")
    for n in sorted(trans_videos, key=lambda k: -len(trans_videos[k])):
        out.append(f"- {n}: {len(trans_videos[n])} videos")
    out.append("\n## Shot speed types (count of shots)\n")
    for n, c in sorted(speed_types.items(), key=lambda x: -x[1]):
        out.append(f"- {n}: {c}")

    out.append("\n## Editing techniques (all, most-liked videos first)\n")
    for t in sorted(techniques, key=lambda t: -t["likes"]):
        out.append(f"- **{t.get('name')}** [{t['video']}, {t['likes']} likes]: {t.get('description')}")

    out.append("\n## Recipes per effect (from each video's catalog)\n")
    for n in sorted(recipes, key=lambda k: -len(recipes[k])):
        out.append(f"### {n} ({len(recipes[n])} videos)")
        for r in recipes[n]:
            out.append(f"- [{r['video']}] looks: {r['looks']}")
            out.append(f"  - AE: {r['ae']}")
            out.append(f"  - PR: {r['premiere']}")
            if r["plugins"]:
                out.append(f"  - plugins: {', '.join(r['plugins'])}")
    with open(os.path.join(root, "ozet.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    with open(os.path.join(root, "ozet.json"), "w", encoding="utf-8") as f:
        json.dump({"effects": {n: {"videos": sorted(eff_videos[n]), "count": eff_count[n]} for n in eff_videos},
                   "techniques": techniques, "recipes": recipes}, f, indent=1, ensure_ascii=False)
    print(f"{len(done)}/{len(videos)} analyzed, {len(eff_videos)} effects, {len(techniques)} techniques -> ozet.md")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
