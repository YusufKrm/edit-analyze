param([string[]]$Only, [switch]$SkipGemini)
$root = $PSScriptRoot
$names = @($Only | ForEach-Object { $_ -split "," } | ForEach-Object { $_.Trim() } | Where-Object { $_ })
foreach ($r in (Import-Csv (Join-Path $root "referanslar.csv"))) {
    if ($names.Count -and ($names -notcontains $r.name)) { continue }
    $video = Join-Path $root "videolar\$($r.name).mp4"
    if (-not (Test-Path $video)) { Write-Host "[$($r.name)] no video, skipped"; continue }
    if (-not $SkipGemini -and (Test-Path (Join-Path $root "analiz\$($r.name)\analysis.json"))) { Write-Host "[$($r.name)] done already"; continue }
    $a = @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", (Join-Path $root "analiz.ps1"), "-Video", $video, "-Name", $r.name)
    if ($SkipGemini) { $a += "-SkipGemini" }
    & powershell @a
}
Write-Host "BATCH DONE"
