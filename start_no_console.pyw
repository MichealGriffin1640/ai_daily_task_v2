"""
AI 任务规划器 - 无控制台启动入口
使用 pythonw.exe 运行此文件不会显示控制台窗口
"""
import sys
import os

# 确保工作目录正确
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# 导入并运行主程序
from main import main

if __name__ == '__main__':
    main()
