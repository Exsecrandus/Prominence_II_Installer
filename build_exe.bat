@echo off
chcp 65001 >nul
setlocal

set "OUT_DIR=dist"
set "OUT_EXE=%OUT_DIR%\Prominence_II_RU_Installer.exe"
set "ENV_FLAG="
if exist ".env" set "ENV_FLAG=--include-data-files=.env=.env"

python -m pip install nuitka zstandard ordered-set
python -m nuitka ^
  --onefile ^
  --windows-console-mode=disable ^
  --windows-icon-from-ico=bin\prominence_icon.ico ^
  --company-name="Prominence II RU" ^
  --product-name="Prominence II: Hasturian Era (RU) Installer" ^
  --file-version=1.0.0.0 ^
  --product-version=1.0.0.0 ^
  --file-description="Prominence II: Hasturian Era (RU) Installer" ^
  --copyright="Prominence II RU" ^
  --enable-plugin=pyside6 ^
  --include-data-dir=bin=bin ^
  %ENV_FLAG% ^
  --assume-yes-for-downloads ^
  --output-dir=%OUT_DIR% ^
  --output-filename=Prominence_II_RU_Installer.exe ^
  main.py

if errorlevel 1 (
  echo Ошибка сборки!
  pause
  exit /b 1
)

set "SIGNTOOL="
for /f "delims=" %%I in ('where signtool 2^>nul') do if not defined SIGNTOOL set "SIGNTOOL=%%I"
if not defined SIGNTOOL (
  for /f "delims=" %%I in ('dir /b /s "C:\Program Files (x86)\Windows Kits\10\bin\signtool.exe" 2^>nul ^| findstr /i "\\x64\\signtool.exe"') do set "SIGNTOOL=%%I"
)

if defined CODESIGN_PFX (
  if not defined SIGNTOOL (
    echo [WARN] signtool.exe не найден, файл не подписан.
  ) else (
    echo Подписание %OUT_EXE% с помощью PFX...
    if defined CODESIGN_PASSWORD (
      "%SIGNTOOL%" sign /fd sha256 /tr http://timestamp.digicert.com /td sha256 /f "%CODESIGN_PFX%" /p "%CODESIGN_PASSWORD%" "%OUT_EXE%"
    ) else (
      "%SIGNTOOL%" sign /fd sha256 /tr http://timestamp.digicert.com /td sha256 /f "%CODESIGN_PFX%" "%OUT_EXE%"
    )
    if errorlevel 1 (
      echo [ERROR] Ошибка подписи кода!
      pause
      exit /b 1
    )
  )
) else if defined CODESIGN_THUMBPRINT (
  if not defined SIGNTOOL (
    echo [WARN] signtool.exe не найден, файл не подписан.
  ) else (
    echo Подписание %OUT_EXE% по отпечатку сертификата...
    "%SIGNTOOL%" sign /fd sha256 /tr http://timestamp.digicert.com /td sha256 /sha1 "%CODESIGN_THUMBPRINT%" "%OUT_EXE%"
    if errorlevel 1 (
      echo [ERROR] Ошибка подписи кода!
      pause
      exit /b 1
    )
  )
) else (
  echo [INFO] Сертификат не задан (CODESIGN_PFX / CODESIGN_THUMBPRINT). EXE собран без цифровой подписи.
)

echo Готово! EXE находится в папке %OUT_EXE%
pause
