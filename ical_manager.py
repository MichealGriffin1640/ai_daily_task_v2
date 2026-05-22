"""
iCal 管理模块
负责从订阅链接读取、解析和生成 iCal 文件
"""
try:
    import requests
except Exception:
    requests = None
from icalendar import Calendar, Event
from datetime import datetime, timedelta
import os
from config import ICAL_SUBSCRIBE_URL, ICAL_OUTPUT_PATH


class ICalManager:
    def __init__(self, subscribe_url=None, output_path=None):
        self.subscribe_url = subscribe_url or ICAL_SUBSCRIBE_URL
        self.output_path = output_path or ICAL_OUTPUT_PATH
        self.calendar = Calendar()
        self._init_calendar()
    
    def _init_calendar(self):
        """初始化日历基本属性"""
        self.calendar.add('prodid', '-//AI Daily Task Manager//mxm.dk//')
        self.calendar.add('version', '2.0')
        self.calendar.add('calscale', 'GREGORIAN')
        self.calendar.add('method', 'PUBLISH')
        self.calendar.add('x-wr-calname', 'AI任务规划')
        self.calendar.add('x-wr-timezone', 'Asia/Shanghai')
    
    def fetch_from_url(self):
        """从订阅链接获取日历数据"""
        if not self.subscribe_url:
            return []
        
        try:
            response = requests.get(self.subscribe_url, timeout=10)
            response.raise_for_status()
            cal = Calendar.from_ical(response.content)
            
            tasks = []
            for component in cal.walk():
                if component.name == "VEVENT":
                    task = self._parse_event(component)
                    if task:
                        tasks.append(task)
            return tasks
        except Exception as e:
            print(f"获取日历数据失败: {e}")
            return []
    
    def _parse_event(self, event):
        """解析单个事件"""
        try:
            task = {
                'uid': str(event.get('uid', '')),
                'summary': str(event.get('summary', '未命名任务')),
                'description': str(event.get('description', '')),
                'start': event.get('dtstart').dt if event.get('dtstart') else None,
                'end': event.get('dtend').dt if event.get('dtend') else None,
                'priority': self._extract_priority(event),
                'is_all_day': self._is_all_day_event(event),
            }
            return task
        except Exception as e:
            print(f"解析事件失败: {e}")
            return None
    
    def _extract_priority(self, event):
        """从事件中提取优先级"""
        # 检查 description 或 categories 中的优先级标记
        description = str(event.get('description', ''))
        categories = str(event.get('categories', ''))
        
        for p in ['P0', 'P1', 'P2', 'P3', 'P4', 'P5']:
            if p in description or p in categories:
                return p
        
        # 尝试从 RFC 5545 优先级字段读取
        ical_priority = event.get('priority')
        if ical_priority:
            priority_map = {0: 'P0', 1: 'P0', 2: 'P1', 3: 'P1', 
                          4: 'P2', 5: 'P3', 6: 'P4', 7: 'P5', 
                          8: 'P5', 9: 'P5'}
            return priority_map.get(int(ical_priority), 'P5')
        
        return 'P5'
    
    def _is_all_day_event(self, event):
        """判断是否为全天事件"""
        dtstart = event.get('dtstart')
        if dtstart:
            return not isinstance(dtstart.dt, datetime)
        return True
    
    def save_tasks(self, tasks):
        """将任务列表保存为 iCal 文件"""
        # 创建新的日历
        cal = Calendar()
        cal.add('prodid', '-//AI Daily Task Manager//mxm.dk//')
        cal.add('version', '2.0')
        cal.add('calscale', 'GREGORIAN')
        cal.add('method', 'PUBLISH')
        cal.add('x-wr-calname', 'AI任务规划')
        cal.add('x-wr-timezone', 'Asia/Shanghai')
        
        # 设置最短刷新间隔（5分钟 - iOS 支持的最小值）
        cal.add('x-published-ttl', 'PT5M')  # 5分钟刷新
        cal.add('refresh-interval;value=duration', 'PT5M')
        
        # 添加版本号和时间戳，强制客户端识别更新
        current_time = datetime.now()
        cal.add('x-wr-caldesc', f'AI任务规划 - 最后更新: {current_time.strftime("%Y-%m-%d %H:%M:%S")}')
        cal.add('x-wr-relcalid', str(int(current_time.timestamp())))  # 使用时间戳作为版本号
        
        # 添加唯一的同步标记 - 确保每次文件内容都不同
        cal.add('x-sync-token', f'sync-{int(current_time.timestamp())}-{len(tasks)}')
        cal.add('x-last-sync', current_time.strftime('%Y%m%dT%H%M%SZ'))
        
        # 添加所有任务
        for task in tasks:
            event = self._create_event(task)
            cal.add_component(event)
        
        # 保存到文件
        try:
            with open(self.output_path, 'wb') as f:
                f.write(cal.to_ical())
            print(f"✓ 已保存 {len(tasks)} 个任务到 {self.output_path}")
            return True
        except Exception as e:
            print(f"保存 iCal 文件失败: {e}")
            return False
    
    def _create_event(self, task):
        """创建 iCal 事件"""
        event = Event()
        
        # 基本信息
        event.add('uid', task.get('uid', f"{datetime.now().timestamp()}@ai-task-manager"))
        
        # 关键修复：添加 DTSTAMP 和 SEQUENCE 强制 Outlook 刷新
        current_time = datetime.now()
        event.add('dtstamp', current_time)  # 事件创建/修改时间戳
        
        # 使用任务的修改次数作为 SEQUENCE（如果没有则使用时间戳的秒数）
        sequence = task.get('sequence', int(current_time.timestamp()) % 1000)
        event.add('sequence', sequence)
        
        # 标题（已移除优先级 Emoji 前缀）
        priority = task.get('priority', 'P5')
        summary = task.get('summary', '未命名任务')
        
        # 关键修复：从 task 对象的 date 和 original_date 计算延迟天数
        # 不再依赖 summary 中的 [已延迟X天] 前缀
        delay_info = ""
        
        # 清理 summary 中可能存在的延迟标记（兼容旧数据）
        import re
        summary = re.sub(r'^\[已延迟\d+天\]\s*', '', summary)
        
        # 从 task 数据中计算实际延迟天数
        task_date = task.get('date')
        original_date = task.get('original_date')
        
        if task_date and original_date:
            # 确保都是 date 对象
            if isinstance(task_date, datetime):
                task_date = task_date.date()
            if isinstance(original_date, datetime):
                original_date = original_date.date()
            
            # 计算延迟天数
            delay_days = (task_date - original_date).days
            if delay_days > 0:
                delay_info = f"已推迟 {delay_days} 天\n\n"
        
        # 如果任务被标记为已完成，则在标题中不再使用 Emoji
        completed_flag = False
        if isinstance(task, dict):
            completed_flag = bool(task.get('completed', False))
        try:
            # 兼容 Task 对象
            if hasattr(task, 'completed'):
                completed_flag = bool(getattr(task, 'completed'))
        except Exception:
            pass

        if completed_flag:
            event.add('summary', f"已完成 {summary}")
            delay_info += "已完成\n\n"
        else:
            event.add('summary', summary)
        
        # 描述（包含优先级信息和延迟信息）
        description = task.get('description', '')
        
        # 将延迟信息和完成状态添加到描述开头
        full_description = delay_info
        
        # 添加优先级信息
        if priority:
            full_description += f"优先级: {priority}\n\n"
        
        # 添加用户描述
        if description:
            full_description += description
        
        event.add('description', full_description.strip())
        
        # 时间设置
        if task.get('is_all_day', True):
            # 全天事件
            start = task.get('start') or datetime.now().date()
            if isinstance(start, datetime):
                start = start.date()
            event.add('dtstart', start)
            
            end = task.get('end')
            if end:
                if isinstance(end, datetime):
                    end = end.date()
                event.add('dtend', end)
        else:
            # 定时事件
            start = task.get('start') or datetime.now()
            event.add('dtstart', start)
            
            end = task.get('end')
            if not end and task.get('duration'):
                # 根据持续时间计算结束时间
                duration_hours = task.get('duration', 1)
                end = start + timedelta(hours=duration_hours)
            event.add('dtend', end or start + timedelta(hours=1))
        
        # 优先级（RFC 5545 格式）
        priority_map = {'P0': 1, 'P1': 2, 'P2': 4, 'P3': 5, 'P4': 7, 'P5': 9}
        event.add('priority', priority_map.get(priority, 9))
        
        # 分类
        event.add('categories', [priority, '任务'])
        
        # 时间戳 - 使用当前时间，确保每次生成都不同
        event.add('dtstamp', datetime.now())
        
        # 添加最后修改时间 - 强制 iOS 识别更新
        event.add('last-modified', datetime.now())
        
        # 添加序列号 - 表示事件版本（使用时间戳）
        event.add('sequence', int(datetime.now().timestamp()))
        
        # 如果任务被标记为已完成，将该信息添加到 description（便于 iOS 显示任务状态）
        if completed_flag:
            # 在 description 中加上已完成标记
            event['description'] = (str(event.get('description', '')) + "\n已完成")
        
        return event
    
    def upload_calendar(self):
        """上传日历文件到服务器（如果需要）"""
        # 这个方法将在用户提供上传 API 后实现
        pass
