@echo off
cd /d "%~dp0"
title Jetson AI
py jetson_server.py || python jetson_server.py
pause
