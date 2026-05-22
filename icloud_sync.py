"""
iCloud Calendar 集成模块
使用 CalDAV 协议实现真正的实时同步
"""
import requests
from requests.auth import HTTPBasicAuth
from datetime import datetime, timedelta
from icalendar import Calendar, Event
import uuid
from config import PRIORITY_LEVELS


class iCloudCalendarSync:
    """iCloud 日历同步器（CalDAV 协议）"""
    
    def __init__(self, username="", password="", calendar_url=""):
        """
        初始化 iCloud 日历同步
        
        参数:
            username: iCloud 邮箱（Apple ID）
            password: 应用专用密码（App-Specific Password）
            calendar_url: CalDAV 日历 URL
        """
        self.username = username
        self.password = password
        self.calendar_url = calendar_url
        self.base_url = "https://caldav.icloud.com"
        
    def is_configured(self):
        """检查是否已配置"""
        return bool(self.username and self.password and self.calendar_url)
    
    def test_connection(self):
        """测试连接是否有效"""
        if not self.is_configured():
            return False, "未配置 iCloud 账号信息"
        
        try:
            response = requests.options(
                self.calendar_url,
                auth=HTTPBasicAuth(self.username, self.password),
                timeout=10
            )
            
            if response.status_code in [200, 204]:
                return True, "连接成功"
            else:
                return False, f"连接失败: {response.status_code}"
                
        except Exception as e:
            return False, f"连接错误: {str(e)}"
    
    def create_event(self, task):
        """
        创建日历事件
        
        参数:
            task: Task 对象或字典
        
        返回:
            (success, error_message)
        """
        if not self.is_configured():
            return False, "未配置 iCloud 账号"
        
        try:
            # 创建 iCal 事件
            cal = Calendar()
            cal.add('prodid', '-//AI Task Manager//iCloud//EN')
            cal.add('version', '2.0')
            
            event = Event()
            
            # 获取任务信息
            if isinstance(task, dict):
                summary = task.get('summary', '未命名任务')
                uid = task.get('uid', str(uuid.uuid4()))
                priority = task.get('priority', 'P5')
                description = task.get('description', '')
                start = task.get('start')
                end = task.get('end')
                is_all_day = task.get('is_all_day', True)
            else:
                summary = task.summary
                uid = task.uid
                priority = task.priority
                description = task.description
                start = task.start
                end = task.end
                is_all_day = task.is_all_day
            
            # 设置事件属性
            event.add('uid', uid)
            event.add('summary', summary)
            event.add('description', f"[{priority}] {description}")
            event.add('dtstamp', datetime.now())
            
            # 设置时间
            if is_all_day:
                if isinstance(start, datetime):
                    start = start.date()
                event.add('dtstart', start)
                if end:
                    if isinstance(end, datetime):
                        end = end.date()
                    event.add('dtend', end)
            else:
                event.add('dtstart', start)
                event.add('dtend', end or start + timedelta(hours=1))
            
            # 设置优先级
            priority_map = {'P0': 1, 'P1': 2, 'P2': 4, 'P3': 5, 'P4': 7, 'P5': 9}
            event.add('priority', priority_map.get(priority, 9))
            
            # 设置分类
            event.add('categories', [priority, '任务'])
            
            cal.add_component(event)
            
            # 发送到 iCloud
            event_url = f"{self.calendar_url}/{uid}.ics"
            response = requests.put(
                event_url,
                data=cal.to_ical(),
                auth=HTTPBasicAuth(self.username, self.password),
                headers={'Content-Type': 'text/calendar; charset=utf-8'},
                timeout=10
            )
            
            if response.status_code in [200, 201, 204]:
                return True, None
            else:
                return False, f"创建失败: {response.status_code} - {response.text[:200]}"
                
        except Exception as e:
            return False, f"创建事件错误: {str(e)}"
    
    def update_event(self, task):
        """
        更新日历事件
        
        参数:
            task: Task 对象或字典
        """
        # CalDAV 中，更新事件使用相同的 PUT 方法
        return self.create_event(task)
    
    def delete_event(self, uid):
        """
        删除日历事件
        
        参数:
            uid: 事件的唯一标识符
        """
        if not self.is_configured():
            return False, "未配置 iCloud 账号"
        
        try:
            event_url = f"{self.calendar_url}/{uid}.ics"
            response = requests.delete(
                event_url,
                auth=HTTPBasicAuth(self.username, self.password),
                timeout=10
            )
            
            if response.status_code in [200, 204]:
                return True, None
            else:
                return False, f"删除失败: {response.status_code}"
                
        except Exception as e:
            return False, f"删除事件错误: {str(e)}"
    
    def sync_all_tasks(self, tasks):
        """
        同步所有任务到 iCloud
        
        参数:
            tasks: 任务列表（Task 对象或字典）
        
        返回:
            (success_count, failed_count, errors)
        """
        success_count = 0
        failed_count = 0
        errors = []
        
        for task in tasks:
            success, error = self.create_event(task)
            if success:
                success_count += 1
            else:
                failed_count += 1
                errors.append(error)
        
        return success_count, failed_count, errors
    
    def get_calendar_list(self):
        """
        获取用户的日历列表
        
        返回:
            (calendars, error)
        """
        if not self.username or not self.password:
            return None, "未配置账号信息"
        
        try:
            # CalDAV principal URL
            principal_url = f"{self.base_url}/principals/{self.username}/"
            
            # PROPFIND 请求获取日历
            propfind_body = '''<?xml version="1.0" encoding="utf-8" ?>
            <D:propfind xmlns:D="DAV:" xmlns:C="urn:ietf:params:xml:ns:caldav">
                <D:prop>
                    <D:displayname />
                    <C:calendar-home-set />
                </D:prop>
            </D:propfind>'''
            
            response = requests.request(
                'PROPFIND',
                principal_url,
                data=propfind_body,
                auth=HTTPBasicAuth(self.username, self.password),
                headers={
                    'Content-Type': 'application/xml; charset=utf-8',
                    'Depth': '0'
                },
                timeout=10
            )
            
            if response.status_code == 207:
                # 解析响应获取日历列表
                # 这里简化处理，实际需要解析 XML
                return [], None
            else:
                return None, f"获取日历列表失败: {response.status_code}"
                
        except Exception as e:
            return None, f"获取日历列表错误: {str(e)}"
