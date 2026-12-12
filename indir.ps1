$root = $PSScriptRoot
$ytdlp = if ($env:YTDLP_EXE) { $env:YTDLP_EXE } else { "yt-dlp" }
$ffdir = if ($env:FFMPEG_DIR) { $env:FFMPEG_DIR } else { Split-Path (Get-Command ffmpeg).Source }
$out = Join-Path $root "videolar"
New-Item -ItemType Directory -Force $out | Out-Null

foreach ($r in (Import-Csv (Join-Path $root "referanslar.csv"))) {
    $target = Join-Path $out "$($r.name).mp4"
    if (Test-Path $target) { Write-Host "$($r.name) already here"; continue }
    Write-Host "== $($r.name) ($($r.topic))"
    & $ytdlp --no-playlist --no-progress --sleep-requests 1 `
        -S "vcodec:h264,res,br" --merge-output-format mp4 `
        --ffmpeg-location $ffdir --write-info-json `
        -o (Join-Path $out "$($r.name).%(ext)s") $r.url
    if (-not (Test-Path $target)) { Write-Host "FAILED: $($r.name)" }
}
Write-Host "DONE"
Get-ChildItem $out -Filter *.mp4 | Measure-Object | ForEach-Object { Write-Host "$($_.Count) videos in videolar\" }
