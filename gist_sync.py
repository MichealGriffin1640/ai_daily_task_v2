"""
GitHub Gist 自动同步模块
实现一键同步到 GitHub Gist，自动更新 iOS 日历
"""
import requests
import json
from config import GITHUB_TOKEN, GIST_ID, GIST_FILENAME


class GistSync:
    """GitHub Gist 同步器"""
    
    def __init__(self):
        # 重新读取配置，确保获取最新值
        from config import GITHUB_TOKEN, GIST_ID, GIST_FILENAME
        self.token = GITHUB_TOKEN.strip() if GITHUB_TOKEN else ""
        self.gist_id = GIST_ID.strip() if GIST_ID else ""
        self.filename = GIST_FILENAME
        self.api_base = "https://api.github.com"
    
    def is_configured(self):
        """检查是否已配置 Token"""
        return bool(self.token and len(self.token) > 0)
    
    def has_gist_id(self):
        """检查是否有 Gist ID"""
        return bool(self.gist_id and len(self.gist_id) > 0)
    
    def create_gist(self, content, description="AI Tasks Calendar"):
        """创建新的 Gist"""
        if not self.token:
            return None, "未配置 GitHub Token"
        
        url = f"{self.api_base}/gists"
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/vnd.github.v3+json"
        }
        
        data = {
            "description": description,
            "public": False,  # 私密 Gist
            "files": {
                self.filename: {
                    "content": content
                }
            }
        }
        
        try:
            response = requests.post(url, headers=headers, json=data, timeout=10)
            response.raise_for_status()
            
            result = response.json()
            gist_id = result['id']
            raw_url = result['files'][self.filename]['raw_url']
            
            return {
                'gist_id': gist_id,
                'raw_url': raw_url,
                'html_url': result['html_url']
            }, None
            
        except Exception as e:
            return None, f"创建 Gist 失败: {str(e)}"
    
    def update_gist(self, content):
        """更新现有的 Gist"""
        if not self.token or not self.gist_id:
            return None, "未配置 GitHub Token 或 Gist ID"
        
        url = f"{self.api_base}/gists/{self.gist_id}"
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/vnd.github.v3+json"
        }
        
        data = {
            "files": {
                self.filename: {
                    "content": content
                }
            }
        }
        
        # 增加重试机制
        max_retries = 3
        last_error = None
        import time

        for i in range(max_retries):
            try:
                # 第一次不等待，之后每次重试前等待
                if i > 0:
                    time.sleep(2)
                
                response = requests.patch(url, headers=headers, json=data, timeout=30)
                response.raise_for_status()
                
                result = response.json()
                raw_url = result['files'][self.filename]['raw_url']
                
                return {
                    'gist_id': self.gist_id,
                    'raw_url': raw_url,
                    'html_url': result['html_url']
                }, None
                
            except Exception as e:
                last_error = e
                # 如果是 404 或 401，重试也没用，直接跳出
                error_msg = str(e)
                if "404" in error_msg or "401" in error_msg:
                    break
        
        # 处理最终错误
        error_msg = str(last_error)
        if "404" in error_msg:
            return None, f"更新 Gist 失败: 404 Not Found (Gist ID 无效或已被删除)。请清空 config.py 中的 Gist ID 以创建新的。"
        elif "401" in error_msg:
            return None, f"更新 Gist 失败: 401 Unauthorized (Token 无效或过期)"
            
        return None, f"更新 Gist 失败 (重试{max_retries}次): {error_msg}"
    
    def sync(self, ical_file_path):
        """同步 iCal 文件到 Gist"""
        # 读取文件内容
        try:
            with open(ical_file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except Exception as e:
            return None, f"读取文件失败: {str(e)}"
        
        # 检查是否配置了 Token
        if not self.is_configured():
            return None, "未配置 GitHub Token"
        
        # 如果有 Gist ID，则必须更新，而不是创建新的
        if self.has_gist_id():
            result, error = self.update_gist(content)
        else:
            result, error = self.create_gist(content)
        
        if error:
            return None, error
        
        # 添加带时间戳的 URL，强制 iOS 重新下载
        import time
        timestamp = int(time.time())
        result['raw_url_with_cache_bust'] = f"{result['raw_url']}?t={timestamp}"
        
        return result, None
    
    def get_raw_url(self):
        """获取 Raw URL"""
        if not self.gist_id:
            return None
        
        # Raw URL 格式固定，不会改变
        return f"https://gist.githubusercontent.com/raw/{self.gist_id}/{self.filename}"
    
    def upload_tasks(self, tasks):
        """上传任务列表到 Gist（iOS 友好格式）"""
        if not self.is_configured():
            raise Exception("未配置 GitHub Token")
        
        # 优先级图标映射
        priority_icons = {
            '低': '',
            '中': '',
            '高': ''
        }
        
        # 生成任务列表内容
        lines = []
        lines.append("# AI 任务清单\n")
        
        # 按日期排序任务
        sorted_tasks = sorted(tasks, key=lambda t: t.date if hasattr(t, 'date') else t.start)
        
        current_date = None
        for task in sorted_tasks:
            task_date = task.date if hasattr(task, 'date') else task.start.date()
            
            # 添加日期标题
            if task_date != current_date:
                current_date = task_date
                date_str = task_date.strftime('%Y-%m-%d %A')
                lines.append(f"\n## {date_str}\n")
            
            # 已完成的任务和优先级图标已移除 emoji
            icon = ''
            
            # 任务行
            task_line = f"{icon} {task.summary}"
            if task.description:
                task_line += f" — {task.description}"
            lines.append(task_line + "\n")
        
        content = ''.join(lines)
        
        # 上传到 Gist
        if self.has_gist_id():
            result, error = self.update_gist(content)
        else:
            result, error = self.create_gist(content, "AI Tasks List")
        
        if error:
            raise Exception(error)
        
        return result
