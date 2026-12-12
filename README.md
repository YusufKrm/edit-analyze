# edit-analyze

Breaks down fast TikTok fan edits into data: where the cuts are, how well they line up with the music, and which effects and transitions are used. I use the results to plan my own beat-synced edits.

## Approach

If you just give a fast edit to Gemini, the timings it returns are wrong and the descriptions are vague. So the timing is measured first and the model only describes what happens between the measured points:

1. `cuts.py` finds every cut with PySceneDetect's adaptive detector. Thresholds were tuned by hand-counting cuts in a dark, heavily graded edit (ffmpeg's scene score missed about half of them).
2. `beats.py` gets tempo, beats and strong hits with librosa and fits a constant beat grid.
3. `analiz.ps1` writes those times into the prompt (`prompts/gemini_edit_analiz.md`) and sends the video plus a 4x-10x slowed copy to Gemini, which returns one JSON object using a fixed list of ~70 effect/transition names.
4. `ozet.py` merges all videos into `ozet.md`: pace and on-beat ratio per edit, effects ranked by how many edits use them (weighted by likes), and the After Effects / Premiere recipes collected for each effect.

`measured.json` has `cuts_on_beat_ratio` (cuts within 60 ms of a beat) and `chance_on_beat` (what random cuts would get). Comparing the two shows if an editor actually cuts on the beat or just looks like it.

## edit/

Scripts for building a new edit:

- `sarki_analiz.py` - tempo, beat grid, energy per bar, possible drop points
- `hizala.py` - finds which part of the full song a reference edit uses (also with 0.90x-1.15x speed change)
- `hazirla.py` - cuts the planned shots, crops to square, interpolates to 120 fps for slow motion
- `aday_sayfa.py` - contact sheets of candidate shots

## Usage (Windows)

Needs PowerShell, Python 3.12, ffmpeg, yt-dlp and a Gemini CLI. Tools are taken from PATH or from `FFMPEG_DIR`, `YTDLP_EXE`, `AGY_EXE`.

```powershell
.\kurulum.ps1
.\indir.ps1               # downloads the videos in referanslar.csv
.\toplu.ps1               # analyses every video, continues where it stopped
.\toplu.ps1 -SkipGemini   # only measurements
python -I ozet.py .
```

Videos and analysis outputs are not in the repo since they contain other people's content.
