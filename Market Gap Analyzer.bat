@echo off
rem Market Gap Analyzer'i baslatir: sunucuyu acar ve siteyi tarayicida gosterir.
rem Sunucu penceresi acik kaldigi surece site calisir; pencereyi kapatinca site durur.
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
start "Market Gap Analyzer - sunucu (kapatmayin)" /min venv\Scripts\python.exe web\sunucu.py
timeout /t 4 /nobreak >nul
start "" http://127.0.0.1:8050
