@echo off
REM AI 任务规划器 - 带控制台窗口启动（用于调试）
REM 双击此文件启动程序，会显示控制台窗口

cd /d "%~dp0"
venv\bin\python.exe main.py
pause
