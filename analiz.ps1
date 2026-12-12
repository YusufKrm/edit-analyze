param(
    [Parameter(Mandatory = $true)][string]$Video,
    [Parameter(Mandatory = $true)][string]$Name,
    [int]$Slow = 0,
    [string]$Model = "gemini-4-neon-high",
    [switch]$SkipGemini
)
$ErrorActionPreference = "Stop"
$inv = [Globalization.CultureInfo]::InvariantCulture
$root = $PSScriptRoot
$ffdir = if ($env:FFMPEG_DIR) { $env:FFMPEG_DIR } else { Split-Path (Get-Command ffmpeg).Source }
$ff = Join-Path $ffdir "ffmpeg.exe"
$ffprobe = Join-Path $ffdir "ffprobe.exe"
$agy = if ($env:AGY_EXE) { $env:AGY_EXE } else { "agy" }
$py = Join-Path $HOME ".venvs\editlab\Scripts\python.exe"

$work = Join-Path $root "analiz\$Name"
New-Item -ItemType Directory -Force $work | Out-Null
$ref = Join-Path $work "ref.mp4"

if (-not (Test-Path $ref)) { Copy-Item -LiteralPath $Video -Destination $ref -Force }

$duration = [double]::Parse((& $ffprobe -v error -show_entries format=duration -of csv=p=0 $ref), $inv)
$durationText = $duration.ToString("0.00", $inv)
if ($Slow -le 0) { $Slow = [Math]::Max(4, [Math]::Min(10, [int][Math]::Floor(180 / $duration))) }

Write-Host "[$Name] Detecting cuts..."
& $py -I (Join-Path $root "cuts.py") $ref (Join-Path $work "cuts.txt") | Out-Null
$cutsText = (Get-Content -Raw (Join-Path $work "cuts.txt")).Trim()

& $ff -y -loglevel error -i $ref -vf "fps=4,scale=180:-2,drawtext=fontfile='C\:/Windows/Fonts/arial.ttf':text='%{pts\:hms}':x=4:y=4:fontsize=14:fontcolor=yellow:box=1:boxcolor=black@0.6,tile=8x8:padding=2" (Join-Path $work "sheet_%02d.jpg")

Write-Host "[$Name] Measuring beats..."
& $ff -y -loglevel error -i $ref -vn -ac 1 -ar 22050 (Join-Path $work "audio.wav")
& $py -I (Join-Path $root "beats.py") (Join-Path $work "audio.wav") (Join-Path $work "cuts.txt") (Join-Path $work "measured.json")
$m = Get-Content -Raw (Join-Path $work "measured.json") | ConvertFrom-Json
$fmt = { param($a) if ($a -and @($a).Count) { (@($a) | ForEach-Object { ([double]$_).ToString("0.00", $inv) }) -join ", " } else { "none" } }
$beatsText = if (@($m.beat_grid).Count) { & $fmt $m.beat_grid } else { & $fmt $m.beats }
$onsetsText = & $fmt $m.strong_hits

if ($SkipGemini) { Write-Host "[$Name] Measurements done (Gemini skipped)"; exit 0 }
if (Test-Path (Join-Path $work "analysis.json")) { Write-Host "[$Name] analysis.json already exists, skipping Gemini"; exit 0 }

Write-Host "[$Name] Making ${Slow}x slow copy..."
& $ff -y -loglevel error -i $ref -an -vf "setpts=$Slow*PTS,scale='min(540,iw)':-2" -r 30 (Join-Path $work "ref_slow.mp4")

$prompt = Get-Content -Raw -Encoding UTF8 (Join-Path $root "prompts\gemini_edit_analiz.md")
$prompt = $prompt.Replace("{{SLOW}}", "$Slow").Replace("{{DURATION}}", $durationText).Replace("{{CUTS}}", $cutsText)
$prompt = $prompt.Replace("{{BPM}}", "$($m.bpm)").Replace("{{BEATS}}", $beatsText).Replace("{{ONSETS}}", $onsetsText)
[IO.File]::WriteAllText((Join-Path $work "prompt.md"), $prompt, (New-Object Text.UTF8Encoding $false))

Write-Host "[$Name] Asking $Model..."
Push-Location $work
try {
    $raw = & $agy --model $Model --print-timeout 900s -p "@prompt.md @ref.mp4 @ref_slow.mp4 Follow the instructions in prompt.md exactly and return only the JSON object."
} finally { Pop-Location }
$rawText = ($raw -join "`n")
[IO.File]::WriteAllText((Join-Path $work "gemini_raw.txt"), $rawText, (New-Object Text.UTF8Encoding $false))

$start = $rawText.IndexOf("{"); $end = $rawText.LastIndexOf("}")
if ($start -lt 0 -or $end -le $start) { Write-Host "[$Name] FAILED: no JSON in the answer, see gemini_raw.txt"; exit 1 }
$json = $rawText.Substring($start, $end - $start + 1)
try {
    $obj = $json | ConvertFrom-Json
    [IO.File]::WriteAllText((Join-Path $work "analysis.json"), $json, (New-Object Text.UTF8Encoding $false))
    Write-Host ("[{0}] OK: {1} shots, {2} effect types" -f $Name, @($obj.shots).Count, @($obj.effects_catalog).Count)
} catch {
    Write-Host "[$Name] FAILED: JSON did not parse, see gemini_raw.txt"; exit 1
}
