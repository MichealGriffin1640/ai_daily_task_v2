# AI 任务规划器 (ai_daily_task_v2)

基于 Tkinter 的本地任务管理工具，支持 iCal 导出、GitHub Gist 同步与 AI 自然语言解析。

**本仓库为可公开发布版本**：代码完整，任务数据为示例，密钥与路径均为占位符。

---

## 快速开始

### 1. 克隆与依赖

```powershell
git clone https://github.com/你的用户名/ai_daily_task_v2.git
cd ai_daily_task_v2
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

（若使用 Git Bash / WSL，Python 路径可能为 `venv/bin/python`。）

### 2. 填写配置

编辑 [`config.py`](config.py)，将 `xxxxxxxx` 替换为你自己的值：

| 变量 | 说明 |
|------|------|
| `GITHUB_TOKEN` | GitHub Personal Access Token（需 `gist` 权限） |
| `GIST_ID` | 你的 Gist ID |
| `GEMINI_API_KEY` | Google Gemini API Key（可选，不用 AI 可保持占位） |

可选：编辑 [`icloud_config.py`](icloud_config.py) 启用 iCloud CalDAV 同步。

### 3. 启动

- **日常使用**：双击 `启动（无控制台）.bat`
- **调试**：双击 `启动（带控制台）.bat`

任务数据默认从 [`task_list/tasks.json`](task_list/tasks.json) 读取（当前为**示例数据**）。

---

## 发布到 GitHub

本目录已脱敏，可直接初始化远程仓库：

```powershell
cd ai_daily_task_v2
git init
git add .
git status
git commit -m "Initial release: AI daily task planner with sample data"
git branch -M main
git remote add origin https://github.com/你的用户名/ai_daily_task_v2.git
git push -u origin main
```

推送前请确认 `git status` 中**没有** `venv/` 与个人备份文件。

---

## 目录说明

| 路径 | 说明 |
|------|------|
| `main.py` / `gui.py` | 程序入口与界面 |
| `task_manager.py` | 任务 CRUD |
| `config.py` | 主配置（密钥占位） |
| `task_list/tasks.json` | 示例任务数据 |
| `tasks.ics` | 示例日历导出 |
| `gist_sync.py` | GitHub Gist 上传 |
| `ai_parser.py` | Gemini / Ollama 解析 |

---

## iOS 日历订阅

配置 Gist 后，订阅链接格式为：

```
https://gist.githubusercontent.com/你的GitHub用户名/你的GIST_ID/raw/tasks.ics
```

---

## 许可证

未指定许可证时，他人默认无权二次分发；如需开源请自行添加 `LICENSE` 文件。
