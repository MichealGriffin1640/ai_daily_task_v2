@echo off
REM AI 任务规划器 - 无控制台窗口启动
REM 双击此文件启动程序，不会显示黑色命令行窗口

cd /d "%~dp0"
start "" venv\bin\pythonw.exe start_no_console.pyw
