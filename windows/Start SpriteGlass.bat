@echo off
setlocal
cd /d "%~dp0"
title SpriteGlass
set "VER=45.8.2"
set "SHA=995589212d0daceb6e37e828dcc565765c343aba9bf2b7acbc4f912c8b1be3b3"
set "EXE=%~dp0runtime\electron.exe"
if exist "%~dp0runtime\ready.txt" goto run

echo First run: fetching the app runtime from GitHub (about 150 MB, one time only)...
if exist runtime rmdir /s /q runtime
curl.exe -L --fail --retry 3 -o runtime.zip "https://github.com/electron/electron/releases/download/v%VER%/electron-v%VER%-win32-x64.zip"
if errorlevel 1 goto dlfail
echo Checking the download...
powershell -NoProfile -Command "if ((Get-FileHash -LiteralPath 'runtime.zip' -Algorithm SHA256).Hash -ne '%SHA%') { exit 1 }"
if errorlevel 1 goto badfile
echo Unpacking...
mkdir runtime
tar.exe -xf runtime.zip -C runtime
if errorlevel 1 goto unpackfail
del runtime.zip
echo ok> runtime\ready.txt

:run
start "" "%EXE%" "%~dp0app"
exit /b 0

:dlfail
echo.
echo The download failed. Check your internet connection and run this again.
pause
exit /b 1
:badfile
del runtime.zip
echo.
echo The downloaded file was damaged, so I deleted it. Run this again.
pause
exit /b 1
:unpackfail
echo.
echo Couldn't unpack the download. Move this folder somewhere like Documents and run it again.
pause
exit /b 1
