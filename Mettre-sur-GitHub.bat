@echo off
cd /d "%~dp0"
title Mettre Jetson AI sur GitHub
where git >nul 2>nul
if errorlevel 1 (
  echo Git n est pas installe. Installe-le depuis https://git-scm.com/download/win puis relance ce fichier.
  pause
  exit /b
)
set /p URL=Colle l adresse de ton depot GitHub (ex : https://github.com/toi/jetson-ai.git) : 
if not exist .git ( git init
 git branch -M main )
git config user.name >nul 2>nul || git config user.name "Jetson AI"
git config user.email >nul 2>nul || git config user.email "jetson@example.com"
git add -A
git ls-files | findstr /i "cle-" >nul
if not errorlevel 1 (
  echo STOP : un fichier cle-... est dans la liste. Rien n est envoye.
  pause
  exit /b
)
git commit -m "Jetson AI"
git remote remove origin >nul 2>nul
git remote add origin %URL%
git push -u origin main
echo.
echo Termine. Si une fenetre de connexion GitHub s est ouverte, connecte-toi puis relance ce fichier.
pause
