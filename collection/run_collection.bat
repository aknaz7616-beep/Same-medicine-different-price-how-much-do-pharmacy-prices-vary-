@echo off
rem One price snapshot. Schedule in Windows Task Scheduler at 09:00 and 19:00.
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
cd /d "%~dp0.."
call "C:\Users\Asus\anaconda3\Scripts\activate.bat"
python collection\collect.py >> data\raw\collect_log.txt 2>&1
