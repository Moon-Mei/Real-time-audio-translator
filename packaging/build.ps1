# Creates dist\RealTimeAudioTranslator and the installer dist\RealTimeAudioTranslator-Setup.exe
# Needs pyinstaller in .venv, and Inno Setup 6 (winget install JRSoftware.InnoSetup)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot)  # run from the repo root
& .\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --windowed --name RealTimeAudioTranslator --icon packaging\icon.ico `
    --log-level WARN --exclude-module av `
    --collect-data faster_whisper `
    --add-data "packaging\icon.ico;packaging" `
    --add-binary ".venv\Lib\site-packages\nvidia\cublas\bin\*.dll;nvidia\cublas\bin" `
    main.py
if ($LASTEXITCODE) { exit $LASTEXITCODE }
Copy-Item LICENSE, THIRD_PARTY.md dist\RealTimeAudioTranslator
$iscc = "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" |
    Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw "Inno Setup 6 is not installed" }
& $iscc /Qp packaging\installer.iss
exit $LASTEXITCODE
