$venv = Join-Path $HOME ".venvs\editlab"
if (Test-Path (Join-Path $PSScriptRoot ".venv")) { Remove-Item -Recurse -Force (Join-Path $PSScriptRoot ".venv") }
if (-not (Test-Path "$venv\Scripts\python.exe")) { python -m venv $venv }
& "$venv\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check -r (Join-Path $PSScriptRoot "requirements.txt")
& "$venv\Scripts\python.exe" -c "import librosa; print('LIBROSA OK', librosa.__version__)"
