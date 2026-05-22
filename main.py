"""
AI 日程任务规划器 - 主程序
整合所有模块，提供完整的任务管理功能
"""
import sys
import os
import json
import shutil
from datetime import date, datetime, timedelta
from task_manager import TaskManager, Task
from ical_manager import ICalManager
from ai_parser import parse_user_input  # AI解析（包含规则解析回退）
from gui import MainWindow
from gist_sync import GistSync
from icloud_sync import iCloudCalendarSync  # 新增
import icloud_config
from config import ICAL_SUBSCRIBE_URL, ICAL_OUTPUT_PATH, GITHUB_TOKEN, GIST_ID, ENABLE_AI_PARSING


def cleanup_invalid_backups():
    """清理损坏的备份"""
    invalid_count = 0
    
    for item in os.listdir('.'):
        if item.startswith('task_list_backup_') or item.startswith('task_list_before_restore_'):
            json_file = os.path.join(item, 'tasks.json')
            
            if not os.path.exists(json_file):
                try:
                    shutil.rmtree(item)
                    invalid_count += 1
                except:
                    pass
                continue
            
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    tasks = json.load(f)
                
                # 检查必要字段
                is_valid = True
                if not isinstance(tasks, list):
                    is_valid = False
                else:
                    for task in tasks:
                        if not all(key in task for key in ['uid', 'summary', 'date']):
                            is_valid = False
                            break
                
                if not is_valid:
                    shutil.rmtree(item)
                    invalid_count += 1
            
            except:
                try:
                    shutil.rmtree(item)
                    invalid_count += 1
                except:
                    pass
    
    if invalid_count > 0:
        print(f"✓ 已清理 {invalid_count} 个损坏的备份")


class TaskPlannerApp:
    """任务规划器应用主类"""
    
    def __init__(self):
        # 初始化各模块
        self.task_manager = TaskManager()
        self.ical_manager = ICalManager()
        self.gist_sync = GistSync()  # GitHub 同步器
        
        # 初始化 iCloud 同步器
        self.icloud_sync = iCloudCalendarSync(
            username=icloud_config.ICLOUD_USERNAME,
            password=icloud_config.ICLOUD_PASSWORD,
            calendar_url=icloud_config.ICLOUD_CALENDAR_URL
        )
        
        self.gui = MainWindow()
        
        # 当前选中的日期
        self.current_date = date.today()
        
        # 自动同步相关
        self.auto_sync_interval = 5000  # 5秒（毫秒）
        self.last_task_hash = None  # 上次任务数据的哈希值
        
        # 绑定 GUI 回调
        self._bind_callbacks()
        
        # 初始化加载
        self._initial_load()
        
        # 启动自动同步
        self._start_auto_sync()
    
    def _bind_callbacks(self):
        """绑定 GUI 回调函数"""
        self.gui.on_add_task = self.handle_add_task
        self.gui.on_complete_task = self.handle_complete_task
        self.gui.on_delete_task = self.handle_delete_task
        self.gui.on_edit_task = self.handle_edit_task  # 新增：编辑任务回调
        self.gui.on_date_selected = self.handle_date_selected
        self.gui.on_refresh = self.handle_refresh
        self.gui.on_sync_ical = self.handle_sync_ical
        self.gui.on_backup = self.handle_backup  # 新增：备份回调
        self.gui.on_restore = self.handle_restore  # 新增：恢复回调
    
    def _initial_load(self):
        """初始化加载数据"""
        try:
            # TaskManager 已在 __init__ 中自动加载本地任务
            # 这里只需更新显示,不要重新加载
            
            # 更新界面
            self._update_display()
            
        except Exception as e:
            # 静默处理错误，不影响用户体验
            pass
    
    def handle_add_task(self, user_input):
        """
        处理添加任务 - 支持AI解析和直接表单输入
        参数可以是：
        - str: 用户自然语言描述（AI解析）
        - dict: 表单直接提交的任务数据
        """
        try:
            # 判断输入类型
            if isinstance(user_input, dict):
                # 直接表单输入 - 使用新的表单数据
                tasks_data = [user_input]
                method = "表单输入"
            else:
                # 字符串输入 - 使用AI解析
                from task_splitter import should_split_task, format_split_warning
                
                # 使用 AI 解析用户输入
                if ENABLE_AI_PARSING:
                    parse_result = parse_user_input(user_input)
                    tasks_data = parse_result['tasks']
                    method = parse_result['method']
                    confidence = parse_result.get('confidence', 0)
                    
                    print(f"[解析] 方法: {method}, 置信度: {confidence:.2f}, 任务数: {len(tasks_data)}")
                else:
                    # AI未启用，使用规则解析（ai_parser中的RuleBasedParser）
                    parse_result = parse_user_input(user_input)
                    tasks_data = parse_result.get('tasks', [])
                    method = parse_result['method']
            
            # 创建并添加所有任务
            added_tasks = []
            split_warnings = []
            
            # 判断是否是字符串输入（用于拆分检查）
            is_string_input = isinstance(user_input, str)
            
            for task_data in tasks_data:
                # 处理日期
                task_date = task_data.get('date', self.current_date)
                if isinstance(task_date, str):
                    task_date = datetime.strptime(task_date, '%Y-%m-%d').date()
                
                # 处理时间
                task_time = task_data.get('time')
                # 过滤无效时间值
                if task_time in ('null', 'None', None, ''):
                    task_time = None
                
                # 处理结束时间和持续时间
                end_time = task_data.get('end_time')
                duration = task_data.get('duration')
                
                if task_time and not task_data.get('is_all_day', True):
                    # 组合日期和时间
                    time_parts = task_time.split(':')
                    start_datetime = datetime.combine(
                        task_date,
                        datetime.strptime(task_time, '%H:%M').time()
                    )
                    
                    # 检查是否需要拆分任务（仅对字符串输入的AI解析任务）
                    if is_string_input and duration and duration > 0:
                        from task_splitter import should_split_task, format_split_warning
                        needs_split, segments = should_split_task(task_time, duration)
                        
                        if needs_split:
                            # 拆分任务
                            for i, segment in enumerate(segments, 1):
                                # 计算每个子任务的开始时间
                                seg_time_parts = segment['start_time'].split(':')
                                seg_start_datetime = datetime.combine(
                                    task_date,
                                    datetime.strptime(segment['start_time'], '%H:%M').time()
                                )
                                
                                # 创建子任务
                                task = Task(
                                    summary=f"{task_data.get('summary', '未命名任务')} ({i})",
                                    priority=task_data.get('priority', 'P3'),
                                    description=f"{task_data.get('description', user_input if is_string_input else '')} - {segment['segment_name']}时段",
                                    is_all_day=False,
                                    duration=segment['duration'],
                                    start=seg_start_datetime
                                )
                                
                                self.task_manager.add_task(task)
                                added_tasks.append(task)
                            
                            # 记录拆分警告
                            split_warnings.append(format_split_warning(segments))
                            continue
                    
                    # 处理结束时间（如果有）
                    if end_time:
                        try:
                            end_parts = end_time.split(':')
                            end_datetime = datetime.combine(
                                task_date,
                                datetime.strptime(end_time, '%H:%M').time()
                            )
                            # 如果结束时间早于开始时间，说明跨越了午夜
                            if end_datetime <= start_datetime:
                                end_datetime = end_datetime + timedelta(days=1)
                        except:
                            end_datetime = None
                    else:
                        end_datetime = None
                else:
                    start_datetime = task_date
                    end_datetime = None
                
                # 创建任务（未拆分的情况）
                task = Task(
                    summary=task_data.get('summary', '未命名任务'),
                    priority=task_data.get('priority', 'P3'),
                    description=task_data.get('description', user_input if is_string_input else ''),
                    is_all_day=task_data.get('is_all_day', True),
                    duration=duration,
                    start=start_datetime,
                    end=end_datetime
                )
                
                # 添加到任务管理器
                self.task_manager.add_task(task)
                added_tasks.append(task)
            
            # 保存到 iCal（自动更新）
            self._save_to_ical()
            
            # 更新显示
            self._update_display()
            
            # 显示成功消息
            message_parts = []
            
            if len(added_tasks) == 1:
                task = added_tasks[0]
                message_parts.append(
                    f"已添加任务：{task.summary}\n"
                    f"优先级：{task.priority}\n"
                    f"解析方式：{method.upper()}"
                )
            else:
                task_list = '\n'.join([f"• {t.summary} ({t.priority})" for t in added_tasks])
                message_parts.append(
                    f"已添加 {len(added_tasks)} 个任务：\n{task_list}\n"
                    f"解析方式：{method.upper()}"
                )
            
            # 添加拆分警告
            if split_warnings:
                message_parts.append("\n" + "\n".join(split_warnings))
            
            self.gui.show_message("成功", "\n".join(message_parts), 'info')
            
        except Exception as e:
            print(f"[错误] 添加任务失败: {e}")
            import traceback
            traceback.print_exc()
            self.gui.show_message("错误", f"添加任务失败：{str(e)}", 'error')
    
    def handle_complete_task(self, uid: str, completed: bool):
        """处理任务完成状态变更"""
        try:
            self.task_manager.update_task(uid, completed=completed)
            self._save_to_ical()
            self._update_display()
        except Exception as e:
            self.gui.show_message("错误", f"更新失败：{str(e)}", 'error')
    
    def handle_delete_task(self, uid: str):
        """处理删除任务"""
        try:
            task = self.task_manager.get_task(uid)
            if task:
                self.task_manager.remove_task(uid)
                self._save_to_ical()
                self._update_display()
                self.gui.show_message("成功", f"已删除任务：{task.summary}", 'info')
        except Exception as e:
            self.gui.show_message("错误", f"删除失败：{str(e)}", 'error')
    
    def handle_edit_task(self, uid: str, update_data: dict):
        """处理编辑任务"""
        try:
            task = self.task_manager.get_task(uid)
            if not task:
                self.gui.show_message("错误", "任务不存在！", 'error')
                return
            
            # 更新任务名称
            if 'summary' in update_data:
                task.summary = update_data['summary']
            
            # 更新优先级
            if 'priority' in update_data:
                task.priority = update_data['priority']
            
            # ==================== 处理全天任务逻辑 ====================
            if 'is_all_day' in update_data:
                task.is_all_day = update_data['is_all_day']
                
                if task.is_all_day:
                    # 全天任务：忽略所有时间信息
                    task.duration = None
                    task.end = None
            
            # 更新持续时间（仅非全天任务）
            if 'duration' in update_data and not task.is_all_day:
                task.duration = update_data['duration']
            
            # ==================== 处理日期更新和延迟调整 ====================
            if 'date' in update_data and update_data['date']:
                old_date = task.date
                new_date = update_data['date']
                
                # 检查日期是否发生变化
                if old_date != new_date:
                    # 如果任务往前调整（new_date < old_date），需要重新计算 original_date
                    # 如果任务往后推迟（new_date > old_date），保持 original_date 不变
                    
                    if not hasattr(task, 'original_date') or task.original_date is None:
                        # 如果任务没有 original_date，使用旧日期作为原始日期
                        task.original_date = old_date
                    
                    # 如果新日期早于原始日期，更新 original_date（往前调整）
                    if new_date < task.original_date:
                        task.original_date = new_date
                
                # 更新任务日期
                task.date = new_date
                
                # 如果有具体时间，也要更新 start 的日期部分
                if task.start and not task.is_all_day:
                    old_time = task.start.time()
                    task.start = datetime.combine(new_date, old_time)
            
            # ==================== 处理时间更新（非全天任务） ====================
            if not task.is_all_day:
                # 处理起始时间
                if 'time' in update_data:
                    time_str = update_data['time']
                    
                    if time_str:  # 有时间值：更新时间
                        try:
                            hour, minute = map(int, time_str.split(':'))
                            # 使用当前任务的日期或更新后的日期
                            task_date = task.date
                            task.start = datetime.combine(task_date, datetime.min.time().replace(hour=hour, minute=minute))
                        except Exception as e:
                            print(f"⚠ 解析起始时间失败: {e}")
                
                # 处理结束时间
                if 'end_time' in update_data:
                    end_time_str = update_data['end_time']
                    
                    if end_time_str and task.start:
                        try:
                            end_hour, end_minute = map(int, end_time_str.split(':'))
                            task_date = task.date
                            end_dt = datetime.combine(task_date, datetime.min.time().replace(hour=end_hour, minute=end_minute))
                            
                            # 如果结束时间早于开始时间，说明跨越了午夜
                            if end_dt <= task.start:
                                from datetime import timedelta
                                end_dt = end_dt + timedelta(days=1)
                            
                            task.end = end_dt
                            
                            # 根据起始和结束时间计算持续时间
                            if task.start:
                                task.duration = (task.end - task.start).total_seconds() / 3600
                        except Exception as e:
                            print(f"⚠ 解析结束时间失败: {e}")
                
                # 如果有持续时间但没有结束时间，根据持续时间计算结束时间
                if task.duration and task.start and not task.end:
                    from datetime import timedelta
                    task.end = task.start + timedelta(hours=task.duration)
            else:
                # 全天任务：清除所有时间信息
                task.start = task.date if isinstance(task.date, datetime) else datetime.combine(task.date, datetime.min.time())
                task.end = None
                task.duration = None
            
            # 保存并更新显示
            # 由于我们直接修改了task对象(通过引用),只需要保存即可
            self.task_manager.save_to_file()
            self._save_to_ical()
            self._update_display()
            self.gui.show_message("成功", f"已更新任务：{task.summary}", 'info')
            
        except Exception as e:
            self.gui.show_message("错误", f"编辑失败：{str(e)}", 'error')
    
    def handle_date_selected(self, selected_date: date):
        """处理日期选择"""
        self.current_date = selected_date
        self._update_display()
    
    def handle_refresh(self):
        """处理刷新"""
        try:
            # 重新从 iCal 加载
            if ICAL_SUBSCRIBE_URL:
                tasks = self.ical_manager.fetch_from_url()
                if tasks:
                    self.task_manager.load_from_dicts(tasks)
            
            self._update_display()
            self.gui.show_message("成功", "已刷新任务列表", 'info')
        except Exception as e:
            self.gui.show_message("错误", f"刷新失败：{str(e)}", 'error')
    
    def handle_sync_ical(self):
        """处理同步 - 支持 Gist (iCal) 和 iCloud (CalDAV)"""
        try:
            # 模式选择
            sync_method = getattr(icloud_config, 'SYNC_METHOD', 'ical')
            
            # === iCloud 实时同步模式 ===
            if sync_method == 'icloud':
                if not self.icloud_sync.is_configured():
                     self.gui.show_message(
                        "配置 iCloud 同步",
                        "您选择了 iCloud 实时同步模式，但尚未配置账号。\n\n"
                        "请在 icloud_config.py 中填写：\n"
                        "1. ICLOUD_USERNAME (Apple ID)\n"
                        "2. ICLOUD_PASSWORD (应用专用密码)\n"
                        "3. ICLOUD_CALENDAR_URL (CalDAV URL)\n\n"
                        "详细配置指南请查看项目文档。",
                        'info'
                    )
                     return

                # 开始同步到 iCloud
                # 这里我们执行全量推送（更新所有任务）
                tasks = self.task_manager.get_all_tasks()
                success_count, failed_count, errors = self.icloud_sync.sync_all_tasks(tasks)
                
                msg = f"iCloud 同步完成\n\n成功推送: {success_count} 个任务"
                if failed_count > 0:
                    msg += f"\n 失败: {failed_count} 个"
                    if errors:
                        msg += f"\n首个错误: {errors[0]}"
                
                self.gui.show_message("iCloud 同步结果", msg, 'info' if failed_count == 0 else 'warning')
                return

            # === GitHub Gist 订阅同步模式 (默认) ===
            
            # 保存到本地 iCal 文件
            self._save_to_ical()
            
            # 检查是否配置了 GitHub Token
            if not self.gist_sync.is_configured():
                # 未配置，显示配置向导
                self._show_github_setup_wizard()
                return
            
            # 自动同步到 GitHub Gist
            result, error = self.gist_sync.sync(ICAL_OUTPUT_PATH)
            
            if error:
                # 显示详细错误信息
                error_msg = f"同步失败\n\n错误: {error}\n\n"
                error_msg += "请检查:\n"
                error_msg += f"1. Token 是否已配置: {'是' if self.gist_sync.is_configured() else '否'}\n"
                error_msg += "2. 请勿在界面或日志中显示 Token 内容\n"
                error_msg += "3. 是否有网络连接\n"
                error_msg += "4. Token 权限是否包含 'gist'\n"
                self.gui.show_message("同步失败", error_msg, 'error')
                return
            
            # 同步成功 - 保存 Gist ID（如果是首次创建或ID已变更）
            gist_id = result['gist_id']
            if not self.gist_sync.has_gist_id() or gist_id != self.gist_sync.gist_id:
                # 提示用户保存 Gist ID
                save_msg = (
                    f"重要：请保存新的 Gist ID 到 config.py\n"
                    f"（原 Gist ID 可能已失效或被删除）\n\n"
                    f"New Gist ID: {gist_id}\n\n"
                    f"操作步骤:\n"
                    f"1. 打开 config.py\n"
                    f"2. 找到 GIST_ID 项\n"
                    f"3. 修改为 GIST_ID = \"{gist_id}\"\n"
                    f"4. 保存文件\n\n"
                    f"更新后订阅链接才会生效！"
                )
                self.gui.show_message("Gist ID 已更新", save_msg, 'warning')
            
            # 显示订阅链接
            raw_url = result['raw_url']
            
            # 获取任务数量
            task_count = len(self.task_manager.get_all_tasks())
            
            # 提取 URL 版本号（如果有）
            url_version = ""
            if '/raw/' in raw_url:
                parts = raw_url.split('/raw/')
                if len(parts) > 1:
                    version_part = parts[1].split('/')[0]
                    url_version = f"\n 文件版本: {version_part[:8]}..."
            
            # 创建详细的同步成功消息
            success_msg = (
                f"云端同步成功！\n\n"
                f" 同步信息:\n"
                f"• 任务总数: {task_count}\n"
                f"• 同步时间: {__import__('datetime').datetime.now().strftime('%H:%M:%S')}{url_version}\n\n"
                f" iOS 订阅链接:\n{raw_url}\n\n"
                f" 立即查看更新（10秒）:\n"
                f"1. 打开 iPhone「日历」App\n"
                f"2. 点击底部「日历」按钮\n"
                f"3. 下拉刷新列表（等待2-3秒）\n"
                f"4. 返回 → 任务已更新！\n\n"
                f"觉得更新慢？\n"
                f"尝试切换到 iCloud 实时同步模式！\n"
                f"详情查看 icloud_config.py"
            )
            
            self.gui.show_message("同步成功", success_msg, 'info')
            
            # 同步到 Windows 日历（自动本地同步）
            try:
                from windows_calendar_sync import WindowsCalendarSync
                win_cal = WindowsCalendarSync()
                success, msg = win_cal.sync_to_windows_calendar()
                if success:
                    print(f" Windows 日历同步: {msg.split(chr(10))[0]}")  # 只打印第一行
                else:
                    print(f" Windows 日历: {msg}")
            except Exception as e:
                print(f" Windows 日历同步失败: {e}")
            
        except Exception as e:
            self.gui.show_message("错误", f"同步失败：{str(e)}", 'error')
    
    def _show_github_setup_wizard(self):
        """显示 GitHub 配置向导"""
        message = (
                "首次使用需要配置 GitHub 自动同步\n\n"
            "配置步骤：\n"
            "1. 访问 https://github.com/settings/tokens\n"
            "2. 点击 'Generate new token (classic)'\n"
            "3. 勾选 'gist' 权限\n"
            "4. 生成并复制 Token\n"
            "5. 打开 config.py 文件\n"
            "6. 将 Token 填入 GITHUB_TOKEN\n"
            "7. 重启程序，再次点击同步\n\n"
            "详细教程请查看：自动同步设置指南.md"
        )
        
        self.gui.show_message("配置 GitHub 自动同步", message, 'info')
    
    def _save_to_ical(self):
        """保存任务到 iCal 文件"""
        tasks = self.task_manager.to_dicts()
        success = self.ical_manager.save_tasks(tasks)
        return success
    
    def handle_backup(self):
        """处理备份任务"""
        try:
            import shutil
            from datetime import datetime
            
            # 生成备份文件名（带时间戳）
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_ics = f"tasks_backup_{timestamp}.ics"
            backup_dir = f"task_list_backup_{timestamp}"
            
            # 备份 iCal 文件
            if os.path.exists(ICAL_OUTPUT_PATH):
                shutil.copy(ICAL_OUTPUT_PATH, backup_ics)
            
            # 备份任务数据库
            if os.path.exists('task_list'):
                shutil.copytree('task_list', backup_dir)
            
            self.gui.show_message(
                "备份成功",
                f"✓ 已创建备份：\n\n"
                f"📄 {backup_ics}\n"
                f"📁 {backup_dir}\n\n"
                f"时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                'info'
            )
            
        except Exception as e:
            self.gui.show_message("备份失败", f"备份失败：{str(e)}", 'error')
    
    def handle_restore(self):
        """处理恢复任务"""
        try:
            import subprocess
            import sys
            
            # 显示确认对话框
            from tkinter import messagebox
            result = messagebox.askyesno(
                "恢复备份",
                "将打开恢复工具\n\n"
                "这将启动交互式恢复程序。\n"
                "继续吗？"
            )
            
            if result:
                # 启动恢复工具
                if sys.platform == 'win32':
                    subprocess.Popen(['python', 'restore_backup.py'], creationflags=subprocess.CREATE_NEW_CONSOLE)
                else:
                    subprocess.Popen(['python', 'restore_backup.py'])
                
                self.gui.show_message(
                    "恢复工具",
                    "✓ 恢复工具已启动\n\n"
                    "请在新窗口中选择要恢复的备份。\n"
                    "恢复完成后需要重启程序。",
                    'info'
                )
                
        except Exception as e:
            self.gui.show_message("启动失败", f"无法启动恢复工具：{str(e)}", 'error')
    
    def _update_display(self):
        """更新界面显示"""
        # 获取所有任务（用于日历视图）
        all_tasks = self.task_manager.get_all_tasks()
        
        # 更新任务列表（GUI会根据当前视图决定显示哪些任务）
        self.gui.update_task_list(all_tasks)
        
        # 获取当前日期的任务（用于统计）
        tasks = self.task_manager.get_tasks_by_date(self.current_date)
        
        # 更新统计信息
        total = len(tasks)
        completed = sum(1 for t in tasks if t.completed)
        self.gui.update_stats(total, completed)
        
        # 更新标题
        if self.current_date == date.today():
            date_str = "今日"
        elif self.current_date == date.today() + __import__('datetime').timedelta(days=1):
            date_str = "明日"
        else:
            date_str = self.current_date.strftime('%Y年%m月%d日')
        
        self.gui.update_list_title(date_str)
    
    def _start_auto_sync(self):
        """启动自动同步定时器"""
        self._auto_sync_check()
    
    def _auto_sync_check(self):
        """自动检测任务变化并同步"""
        try:
            # 计算当前任务数据的哈希值
            import hashlib
            from datetime import date, datetime
            
            # 序列化任务数据（处理 date 对象）
            tasks_data = []
            for t in self.task_manager.get_all_tasks():
                task_dict = t.to_dict()
                # 转换 date 和 datetime 对象为字符串
                for key in ['start', 'end', 'date', 'original_date']:
                    if key in task_dict and task_dict[key]:
                        if isinstance(task_dict[key], (datetime, date)):
                            task_dict[key] = task_dict[key].isoformat()
                tasks_data.append(task_dict)
            
            tasks_json = json.dumps(tasks_data, sort_keys=True, ensure_ascii=False)
            current_hash = hashlib.md5(tasks_json.encode()).hexdigest()
            
            # 如果数据有变化，则同步
            if self.last_task_hash != current_hash:
                self.last_task_hash = current_hash
                
                # 自动保存到本地
                self.task_manager.save_to_file()
                
                # 自动生成并上传 iCal 到 Gist（让 iOS 订阅立即更新）
                try:
                    # 生成 iCal 文件
                    from ical_manager import ICalManager
                    ical = ICalManager()
                    ical.save_tasks(self.task_manager.get_all_tasks())

                    # 上传 iCal 到 Gist（需要 token + gist id 配置）
                    if GIST_ID and GITHUB_TOKEN:
                        result, error = self.gist_sync.sync(ICAL_OUTPUT_PATH)
                        if error:
                            print(f"⚠ 自动上传 iCal 失败: {error}")
                        else:
                            print(f"✓ iCal 已上传，raw_url: {result.get('raw_url_with_cache_bust', result.get('raw_url'))}")
                    else:
                        print("⚠ 未配置 GIST_ID 或 GITHUB_TOKEN，跳过上传")
                    
                    # 同步到 Windows 日历
                    try:
                        from windows_calendar_sync import WindowsCalendarSync
                        win_cal = WindowsCalendarSync()
                        success, msg = win_cal.sync_to_windows_calendar()
                        if success:
                            print(f"✓ Windows 日历: {msg.split(chr(10))[0]}")
                    except Exception as e:
                        print(f"⚠ Windows 日历同步失败: {e}")
                        
                except Exception as e:
                    print(f"⚠ 自动同步失败: {e}")
        
        except Exception as e:
            print(f"⚠ 自动检测错误: {e}")
        
        # 5秒后再次检查
        self.gui.root.after(self.auto_sync_interval, self._auto_sync_check)
    
    def run(self):
        """运行应用"""
        self.gui.run()


def main():
    """主函数"""
    try:
        # 启动时清理损坏的备份
        cleanup_invalid_backups()
        
        app = TaskPlannerApp()
        app.run()
    except Exception as e:
        import tkinter as tk
        from tkinter import messagebox
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("启动失败", f"程序启动失败：\n{str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
