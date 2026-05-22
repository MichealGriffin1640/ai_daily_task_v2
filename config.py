# 配置文件
# 数据存储配置
DATA_DIR = "task_list"  # 任务数据存储目录

# GitHub 自动同步配置
GITHUB_TOKEN = "xxxxxxxx"  # 你自己的 GitHub Personal Access Token（留空则手动上传）
GIST_ID = "xxxxxxxx"  # 你自己的 Gist ID（首次创建 Gist 后填写）
GIST_FILENAME = "tasks.ics"  # Gist 文件名

# AI API 配置
# 支持 Google Gemini 和本地 Ollama

# AI 提供商选择: 'gemini' 或 'ollama'
AI_PROVIDER = "ollama"  # 默认使用本地 Ollama

# Google Gemini API 配置
# 获取API Key: https://makersuite.google.com/app/apikey
GEMINI_API_KEY = "xxxxxxxx"  # 你自己的 Gemini API Key
AI_API_KEY = GEMINI_API_KEY  # 向后兼容

# Ollama 配置
OLLAMA_BASE_URL = "http://localhost:11434"  # Ollama 服务地址
OLLAMA_MODEL = "qwen3:1.7b"  # 使用的模型名称
OLLAMA_TIMEOUT = 30  # 请求超时时间（秒）

# AI 功能开关
ENABLE_AI_PARSING = True  # 是否启用AI解析（如果配置错误会自动回退到规则解析）

# iCal 配置
ICAL_SUBSCRIBE_URL = ""  # 订阅链接（读取）- 暂不使用，程序将生成新文件
ICAL_OUTPUT_PATH = "tasks.ics"  # 输出文件路径（写入）
ICAL_PUBLISH_URL = ""  # 发布链接 - 用户可以将生成的 tasks.ics 上传到云端后填写此链接

# 优先级配置
PRIORITY_LEVELS = {
    "P0": {"name": "最高优先级", "color": "#ed1941", "value": 0},
    "P1": {"name": "高优先级", "color": "#f26522", "value": 1},
    "P2": {"name": "中高优先级", "color": "#FFBB00", "value": 2},
    "P3": {"name": "中等优先级", "color": "#007d65", "value": 3},
    "P4": {"name": "低优先级", "color": "#694d9f", "value": 4},
    "P5": {"name": "最低优先级", "color": "#AAAAAA", "value": 5},
}



DEFAULT_PRIORITY = "P5"
DEFAULT_DURATION = "全天"

# 工作时段定义
WORK_SEGMENTS = {
    "MORNING": {
        "name": "上午",
        "start": (8, 30),  # (小时, 分钟)
        "end": (11, 30),
        "duration_hours": 3.0
    },
    "AFTERNOON": {
        "name": "下午",
        "start": (14, 30),
        "end": (17, 30),
        "duration_hours": 3.0
    },
    "EVENING": {
        "name": "晚上",
        "start": (19, 0),
        "end": (21, 30),
        "duration_hours": 2.5
    }
}

# UI 配色方案
UI_COLORS = {
    "background": "#F5F7FA",
    "sidebar": "#FFFFFF",
    "primary": "#4A90E2",
    "secondary": "#E8F4FD",
    "text_dark": "#2C3E50",
    "text_light": "#7F8C8D",
    "border": "#E1E8ED",
    "hover": "#D6E9F8",
    "success": "#5CB85C",
    "warning": "#F0AD4E",
    "danger": "#D9534F",
}

# 字体配置
# 可以调整这些数值来改变整个界面的字体大小
FONT_CONFIG = {
    "family": "Microsoft YaHei UI",  # 字体族
    # "emoji_family": "Segoe UI Emoji",  # 已移除 Emoji字体
    
    # 字号设置 (可以整体调大或调小)
    "title": 20,        # 主标题 (原18)
    "subtitle": 18,     # 副标题 (原16)
    "heading": 16,      # 小标题 (原14)
    "task_name": 15,    # 任务名称 (原12)
    "normal": 14,       # 普通文本 (原11)
    "button": 12,       # 按钮文字 (原10)
    "small": 12,         # 小字 (原9)
    
    # 表情符号字号
    # "emoji": 12,        # 已移除 Emoji大小
}

# 快捷字体设置函数
def get_font(size_key='normal', bold=False):
    """获取字体配置
    
    Args:
        size_key: 字号键名,如 'title', 'normal', 'small' 等
        bold: 是否加粗
    
    Returns:
        字体元组 (family, size, style)
    """
    family = FONT_CONFIG['family']
    size = FONT_CONFIG.get(size_key, FONT_CONFIG['normal'])
    style = 'bold' if bold else 'normal'
    return (family, size, style)
