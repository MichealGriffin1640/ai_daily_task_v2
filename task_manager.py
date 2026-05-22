"""
任务管理模块
负责任务的创建、更新、删除和动态调度
"""
from datetime import datetime, timedelta, date
from typing import List, Dict, Optional
import uuid
import json
import os
from config import PRIORITY_LEVELS, DEFAULT_PRIORITY

# 数据存储路径
DATA_DIR = "task_list"
DATA_FILE = os.path.join(DATA_DIR, "tasks.json")


class Task:
    """任务类"""
    def __init__(self, summary: str, priority: str = DEFAULT_PRIORITY, 
                 start: Optional[datetime] = None, end: Optional[datetime] = None,
                 description: str = "", is_all_day: bool = True, 
                 duration: Optional[float] = None, uid: Optional[str] = None,
                 original_date: Optional[date] = None):
        self.uid = uid or str(uuid.uuid4())
        self.summary = summary
        self.priority = priority
        self.description = description
        self.is_all_day = is_all_day
        self.duration = duration  # 小时数
        self.completed = False
        
        # 时间设置
        if start:
            self.start = start
            # 提取日期部分
            if isinstance(start, datetime):
                self.date = start.date()
            elif isinstance(start, date):
                self.date = start
            else:
                self.date = date.today()
        else:
            self.start = datetime.now() if not is_all_day else datetime.now().date()
            self.date = date.today()
        
        # 设置原始创建日期（用于跟踪延迟）
        if original_date:
            self.original_date = original_date
        else:
            # 如果没有指定，使用当前日期作为原始日期
            self.original_date = self.date
        
        if end:
            self.end = end
        elif duration and not is_all_day:
            self.end = self.start + timedelta(hours=duration)
        else:
            self.end = None
    
    def to_dict(self) -> Dict:
        """转换为字典格式"""
        return {
            'uid': self.uid,
            'summary': self.summary,
            'priority': self.priority,
            'description': self.description,
            'start': self.start,
            'end': self.end,
            'date': self.date,
            'is_all_day': self.is_all_day,
            'duration': self.duration,
            'completed': self.completed,
            'original_date': self.original_date,
        }
    
    @classmethod
    def from_dict(cls, data: Dict):
        """从字典创建任务"""
        task = cls(
            summary=data.get('summary', '未命名任务'),
            priority=data.get('priority', DEFAULT_PRIORITY),
            start=data.get('start'),
            end=data.get('end'),
            description=data.get('description', ''),
            is_all_day=data.get('is_all_day', True),
            duration=data.get('duration'),
            uid=data.get('uid'),
        )
        task.completed = data.get('completed', False)
        
        # 处理 date 字段
        if data.get('date'):
            if isinstance(data['date'], str):
                try:
                    task.date = date.fromisoformat(data['date'])
                except:
                    task.date = None
            elif isinstance(data['date'], date):
                task.date = data['date']
        
        # 处理 original_date 字段
        if data.get('original_date'):
            if isinstance(data['original_date'], str):
                try:
                    task.original_date = date.fromisoformat(data['original_date'])
                except:
                    task.original_date = task.date
            elif isinstance(data['original_date'], date):
                task.original_date = data['original_date']
        else:
            # 如果没有 original_date，使用 date 作为原始日期
            task.original_date = task.date
        
        return task
    
    def get_priority_value(self) -> int:
        """获取优先级数值（用于排序）"""
        return PRIORITY_LEVELS.get(self.priority, PRIORITY_LEVELS['P5'])['value']


class TaskManager:
    """任务管理器"""
    def __init__(self):
        self.tasks: List[Task] = []
        # 确保数据目录存在
        os.makedirs(DATA_DIR, exist_ok=True)
        # 自动加载数据
        self.load_from_file()
    
    def add_task(self, task: Task) -> bool:
        """添加任务"""
        self.tasks.append(task)
        self.save_to_file()  # 自动保存
        return True
    
    def remove_task(self, uid: str) -> bool:
        """删除任务"""
        original_length = len(self.tasks)
        self.tasks = [t for t in self.tasks if t.uid != uid]
        if len(self.tasks) < original_length:
            self.save_to_file()  # 自动保存
            return True
        return False
    
    def update_task(self, uid: str, **kwargs) -> bool:
        """更新任务"""
        for task in self.tasks:
            if task.uid == uid:
                for key, value in kwargs.items():
                    if hasattr(task, key):
                        setattr(task, key, value)
                self.save_to_file()  # 自动保存
                return True
        return False
    
    def get_task(self, uid: str) -> Optional[Task]:
        """获取特定任务"""
        for task in self.tasks:
            if task.uid == uid:
                return task
        return None
    
    def get_all_tasks(self) -> List[Task]:
        """获取所有任务"""
        return self.tasks
    
    def get_tasks_by_date(self, target_date: date) -> List[Task]:
        """获取特定日期的任务"""
        filtered_tasks = []
        for task in self.tasks:
            task_date = task.start
            if isinstance(task_date, datetime):
                task_date = task_date.date()
            
            if task_date == target_date:
                filtered_tasks.append(task)
        
        return filtered_tasks
    
    def get_tasks_sorted_by_priority(self) -> List[Task]:
        """按优先级排序任务"""
        return sorted(self.tasks, key=lambda t: t.get_priority_value())
    
    def get_tasks_by_priority(self, priority: str) -> List[Task]:
        """获取特定优先级的任务"""
        return [t for t in self.tasks if t.priority == priority]
    
    def schedule_tasks(self, start_date: Optional[date] = None) -> List[Task]:
        """
        智能调度任务
        根据优先级和时间安排任务
        """
        if not start_date:
            start_date = date.today()
        
        # 获取未完成的任务
        pending_tasks = [t for t in self.tasks if not t.completed]
        
        # 按优先级排序
        sorted_tasks = sorted(pending_tasks, key=lambda t: t.get_priority_value())
        
        # 重新分配时间（可以根据需求进一步优化）
        current_date = start_date
        scheduled = []
        
        for task in sorted_tasks:
            if task.is_all_day:
                task.start = current_date
                scheduled.append(task)
            else:
                # 对于定时任务，保持原有时间或设置为当前时间
                if not task.start or task.start < datetime.now():
                    task.start = datetime.combine(current_date, datetime.min.time().replace(hour=9))
                    if task.duration:
                        task.end = task.start + timedelta(hours=task.duration)
                scheduled.append(task)
        
        return scheduled
    
    def load_from_dicts(self, task_dicts: List[Dict]):
        """从字典列表加载任务"""
        self.tasks = [Task.from_dict(d) for d in task_dicts]
    
    def save_to_file(self):
        """保存任务到 JSON 文件"""
        try:
            # 序列化任务数据
            data = []
            for task in self.tasks:
                task_dict = task.to_dict()
                # 转换 datetime 和 date 对象为字符串
                if isinstance(task_dict['start'], (datetime, date)):
                    task_dict['start'] = task_dict['start'].isoformat()
                if task_dict['end'] and isinstance(task_dict['end'], (datetime, date)):
                    task_dict['end'] = task_dict['end'].isoformat()
                if task_dict.get('date') and isinstance(task_dict['date'], date):
                    task_dict['date'] = task_dict['date'].isoformat()
                if task_dict.get('original_date') and isinstance(task_dict['original_date'], date):
                    task_dict['original_date'] = task_dict['original_date'].isoformat()
                data.append(task_dict)
            
            # 写入文件
            with open(DATA_FILE, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            return True
        except Exception as e:
            print(f"保存任务失败: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def load_from_file(self):
        """从 JSON 文件加载任务"""
        if not os.path.exists(DATA_FILE):
            return []
        
        try:
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 反序列化任务
            self.tasks = []
            for item in data:
                # 转换字符串为 datetime 或 date 对象
                if item.get('start'):
                    try:
                        if 'T' in str(item['start']):
                            item['start'] = datetime.fromisoformat(item['start'])
                        else:
                            item['start'] = date.fromisoformat(item['start'])
                    except:
                        item['start'] = None
                
                if item.get('end'):
                    try:
                        if 'T' in str(item['end']):
                            item['end'] = datetime.fromisoformat(item['end'])
                        else:
                            item['end'] = date.fromisoformat(item['end'])
                    except:
                        item['end'] = None
                
                task = Task.from_dict(item)
                self.tasks.append(task)
            
            return self.tasks
        except Exception as e:
            print(f"加载任务失败: {e}")
            return []
    
    def to_dicts(self) -> List[Dict]:
        """转换为字典列表"""
        return [t.to_dict() for t in self.tasks]
