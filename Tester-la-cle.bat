@echo off
cd /d "%~dp0"
title Test de la cle
py tester_cle.py || python tester_cle.py
echo.
pause
