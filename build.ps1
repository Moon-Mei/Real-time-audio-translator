# Đóng gói vào dist\JPLiveSubtitles. Cần: pip install pyinstaller
& "$PSScriptRoot\.venv\Scripts\python.exe" -m PyInstaller --noconfirm --windowed --name JPLiveSubtitles `
    --collect-data faster_whisper `
    --add-binary "$PSScriptRoot\.venv\Lib\site-packages\nvidia\cublas\bin\*.dll;nvidia\cublas\bin" `
    "$PSScriptRoot\main.py"
exit $LASTEXITCODE
