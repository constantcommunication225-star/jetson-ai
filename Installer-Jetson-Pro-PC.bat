@echo off
setlocal
title Jetson Pro
echo.
echo   INSTALLATION DE JETSON PRO SUR CET ORDINATEUR
echo.
set "ADRESSE=https://jetson-ai.onrender.com/admin"
echo   Adresse de ton administration : %ADRESSE%
echo   Appuie sur Entree si c'est la bonne. Sinon, ecris la bonne adresse.
set /p "ADRESSE=  Adresse : "
if /i not "%ADRESSE:~0,8%"=="https://" goto mauvaise
set "NAV="
if exist "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe" set "NAV=%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
if exist "%ProgramFiles%\Microsoft\Edge\Application\msedge.exe" set "NAV=%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"
if exist "%LocalAppData%\Google\Chrome\Application\chrome.exe" set "NAV=%LocalAppData%\Google\Chrome\Application\chrome.exe"
if exist "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe" set "NAV=%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"
if exist "%ProgramFiles%\Google\Chrome\Application\chrome.exe" set "NAV=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
if not defined NAV goto sansnav
set "DOSSIER=%LocalAppData%\JetsonPro"
if not exist "%DOSSIER%" mkdir "%DOSSIER%"
if exist "%~dp0jetson-pro.ico" copy /y "%~dp0jetson-pro.ico" "%DOSSIER%\jetson-pro.ico" >nul
powershell -NoProfile -Command "$w=New-Object -ComObject WScript.Shell; foreach($d in @([Environment]::GetFolderPath('Desktop'),[Environment]::GetFolderPath('Programs'))){ $s=$w.CreateShortcut((Join-Path $d 'Jetson Pro.lnk')); $s.TargetPath=$env:NAV; $s.Arguments='--app='+$env:ADRESSE; $s.Description='Administration de Jetson AI'; $i=Join-Path $env:DOSSIER 'jetson-pro.ico'; if(Test-Path $i){$s.IconLocation=$i+',0'}; $s.Save() }"
if errorlevel 1 goto rate
echo.
echo   C'est fait. L'icone Jetson Pro est sur le Bureau et dans le menu Demarrer.
start "" "%NAV%" "--app=%ADRESSE%"
goto fin
:mauvaise
echo.
echo   L'adresse doit commencer par https://  Recommence.
goto fin
:sansnav
echo.
echo   Chrome et Edge sont introuvables. Installe Chrome, puis recommence.
goto fin
:rate
echo.
echo   L'icone n'a pas pu etre creee. Envoie une photo de cet ecran.
:fin
echo.
pause
