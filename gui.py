"""
图形化界面模块
提供清爽的日历视图和任务列表界面
"""
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from tkcalendar import Calendar, DateEntry
from datetime import datetime, date, timedelta
import calendar
from typing import Optional, Callable
from config import UI_COLORS, PRIORITY_LEVELS, FONT_CONFIG, get_font


class MonthCalendarView(tk.Frame):
    """月视图日历 """
    def __init__(self, parent, on_task_click=None):
        super().__init__(parent, bg='#ffffff')  # 纯白背景
        self.on_task_click = on_task_click
        self.tasks = []
        self.current_year = datetime.now().year
        self.current_month = datetime.now().month
        
        # 格子固定高度（增加到140，可以显示更多任务）
        self.cell_height = 140
        
        self._create_header()
        self._create_calendar_grid()
    
    def _create_header(self):
        """创建月份导航头部"""
        header = tk.Frame(self, bg='white', height=65)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        
        # 内容容器
        content = tk.Frame(header, bg='white')
        content.pack(fill=tk.BOTH, expand=True, padx=25, pady=15)
        
        # 左侧：月份标题
        title_frame = tk.Frame(content, bg='white')
        title_frame.pack(side=tk.LEFT)
        
        # 日历图标
        tk.Label(
            title_frame,
            text="",
            font=get_font('heading'),
            bg='white',
            fg='#666'
        ).pack(side=tk.LEFT, padx=(0, 8))
        
        # 月份文字
        self.month_label = tk.Label(
            title_frame,
            text=f"{self.current_month}月",
            font=get_font('title', bold=True),
            bg='white',
            fg='#333'
        )
        self.month_label.pack(side=tk.LEFT)
        
        # 右侧：导航按钮组
        nav_group = tk.Frame(content, bg='white')
        nav_group.pack(side=tk.RIGHT)
        
        # 月份选择器（简化版）
        month_selector = tk.Frame(nav_group, bg='white')
        month_selector.pack(side=tk.LEFT, padx=(0, 15))
        
        tk.Label(
            month_selector,
            text="月",
            font=get_font('button'),
            bg='white',
            fg='#666',
            cursor='hand2'
        ).pack(side=tk.LEFT, padx=5)
        
        tk.Label(
            month_selector,
            text="▼",
            font=get_font('small'),
            bg='white',
            fg='#999'
        ).pack(side=tk.LEFT)
        
        # 导航按钮容器
        nav_btns = tk.Frame(nav_group, bg='#f5f5f5', relief=tk.FLAT)
        nav_btns.pack(side=tk.LEFT, padx=(0, 10))
        
        # 上一月按钮
        prev_btn = tk.Label(
            nav_btns,
            text="〈",
            font=get_font('heading'),
            bg='#f5f5f5',
            fg='#666',
            cursor='hand2',
            padx=10,
            pady=4
        )
        prev_btn.pack(side=tk.LEFT)
        prev_btn.bind('<Button-1>', lambda e: self._prev_month())
        
        # 今天按钮
        today_btn = tk.Label(
            nav_btns,
            text="今天",
            font=get_font('button'),
            bg='#f5f5f5',
            fg='#666',
            cursor='hand2',
            padx=15,
            pady=4
        )
        today_btn.pack(side=tk.LEFT, padx=2)
        today_btn.bind('<Button-1>', lambda e: self._goto_today())
        
        # 下一月按钮
        next_btn = tk.Label(
            nav_btns,
            text="〉",
            font=get_font('heading'),
            bg='#f5f5f5',
            fg='#666',
            cursor='hand2',
            padx=10,
            pady=4
        )
        next_btn.pack(side=tk.LEFT)
        next_btn.bind('<Button-1>', lambda e: self._next_month())
        
        # 更多按钮
        more_btn = tk.Label(
            nav_group,
            text="⋯",
            font=get_font('title'),
            bg='white',
            fg='#999',
            cursor='hand2',
            padx=5
        )
        more_btn.pack(side=tk.LEFT)
        
        # 底部分隔线
        tk.Frame(header, bg='#e5e5e5', height=1).pack(side=tk.BOTTOM, fill=tk.X)
    
    def _create_calendar_grid(self):
        """创建日历网格"""
        # 星期标题
        weekdays_frame = tk.Frame(self, bg='white', height=40)
        weekdays_frame.pack(fill=tk.X, padx=25)
        weekdays_frame.pack_propagate(False)
        
        weekdays = ['日', '一', '二', '三', '四', '五', '六']
        
        for i, day in enumerate(weekdays):
            is_weekend = i == 0 or i == 6
            tk.Label(
                weekdays_frame,
                text=day,
                font=get_font('button'),
                bg='white',
                fg='#999',
                width=4
            ).pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 日历网格容器
        grid_container = tk.Frame(self, bg='white')
        grid_container.pack(fill=tk.BOTH, expand=True, padx=25, pady=(0, 10))
        
        # 创建Canvas滚动
        canvas = tk.Canvas(grid_container, bg='white', highlightthickness=0)
        scrollbar = tk.Scrollbar(grid_container, orient=tk.VERTICAL, command=canvas.yview)
        
        self.calendar_container = tk.Frame(canvas, bg='white')
        
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        canvas_window = canvas.create_window((0, 0), window=self.calendar_container, anchor='nw')
        
        def on_frame_configure(event):
            canvas.configure(scrollregion=canvas.bbox('all'))
            canvas.itemconfig(canvas_window, width=canvas.winfo_width())
        
        def on_canvas_configure(event):
            canvas.itemconfig(canvas_window, width=event.width)
        
        self.calendar_container.bind('<Configure>', on_frame_configure)
        canvas.bind('<Configure>', on_canvas_configure)
        
        self.calendar_canvas = canvas
        canvas.bind('<Enter>', lambda e: canvas.bind_all('<MouseWheel>', 
            lambda ev: canvas.yview_scroll(int(-1 * (ev.delta / 120)), "units")))
        canvas.bind('<Leave>', lambda e: canvas.unbind_all('<MouseWheel>'))
        
        self.update_idletasks()
        self._update_calendar_grid()
    
    def _update_calendar_grid(self):
        """更新日历网格"""
        for widget in self.calendar_container.winfo_children():
            widget.destroy()
        
        self.month_label.configure(text=f"{self.current_month}月")
        
        # 获取月份日历数据（周日开始）
        cal = calendar.Calendar(firstweekday=calendar.SUNDAY)
        month_days = cal.monthdayscalendar(self.current_year, self.current_month)
        
        # 创建网格
        for week in month_days:
            week_frame = tk.Frame(self.calendar_container, bg='white', height=self.cell_height)
            week_frame.pack(fill=tk.X, pady=0)
            week_frame.pack_propagate(False)
            
            for day_idx, day_num in enumerate(week):
                self._create_day_cell(week_frame, day_num, day_idx)
    
    def _create_day_cell(self, parent, day_num, day_idx):
        """创建单个日期格子 """
        is_weekend = day_idx == 0 or day_idx == 6  # 周日和周六
        
        # 格子容器
        cell = tk.Frame(
            parent,
            bg='white',
            highlightthickness=0
        )
        cell.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        if day_num == 0:
            # 空白格子（其他月份的日期）
            cell.configure(bg='#fafafa')
            return
        
        # 判断日期状态
        today = datetime.now().date()
        cell_date = date(self.current_year, self.current_month, day_num)
        is_today = (cell_date == today)
        is_past = cell_date < today
        
        # 内部容器（带细边框）
        inner = tk.Frame(
            cell,
            bg='white',
            highlightthickness=1,
            highlightbackground='#f0f0f0'
        )
        inner.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)
        
        # 如果是今天，添加蓝色高亮边框
        if is_today:
            inner.configure(highlightbackground='#4a90e2', highlightthickness=2)
        
        # 日期数字区域
        date_container = tk.Frame(inner, bg='white', height=28)
        date_container.pack(fill=tk.X)
        date_container.pack_propagate(False)
        
        # 日期数字
        if is_today:
            # 今天：蓝色圆形背景
            date_bg = tk.Frame(date_container, bg='#4a90e2', width=24, height=24)
            date_bg.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
            
            date_label = tk.Label(
                date_container,
                text=str(day_num),
                font=get_font('button', bold=True),
                bg='#4a90e2',
                fg='white'
            )
            date_label.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
        else:
            # 其他日期
            date_color = '#333'
            if is_past:
                date_color = '#999'
            elif is_weekend:
                date_color = '#666'
            
            date_label = tk.Label(
                date_container,
                text=str(day_num),
                font=get_font('button'),
                bg='white',
                fg=date_color
            )
            date_label.pack(pady=4)
        
        # 任务容器 - 支持滚动
        tasks_container = tk.Frame(inner, bg='white')
        tasks_container.pack(fill=tk.BOTH, expand=True, padx=2, pady=(0, 2))
        
        # 保存引用
        cell.tasks_container = tasks_container
        cell.cell_date = cell_date
    
    def update_tasks(self, tasks):
        """更新任务显示"""
        self.tasks = tasks
        
        # 清空所有日期格子的任务
        for week_frame in self.calendar_container.winfo_children():
            for cell in week_frame.winfo_children():
                if hasattr(cell, 'tasks_container'):
                    for widget in cell.tasks_container.winfo_children():
                        widget.destroy()
        
        # 按日期分组任务（确保日期格式统一）
        tasks_by_date = {}
        for task in tasks:
            if task.date:
                # 确保task.date是date对象
                if isinstance(task.date, str):
                    from datetime import datetime as dt
                    task_date = dt.strptime(task.date, '%Y-%m-%d').date()
                else:
                    task_date = task.date
                
                if task_date not in tasks_by_date:
                    tasks_by_date[task_date] = []
                tasks_by_date[task_date].append(task)
        
        # 在对应日期格子里显示任务
        for week_frame in self.calendar_container.winfo_children():
            for cell in week_frame.winfo_children():
                if hasattr(cell, 'cell_date'):
                    cell_date = cell.cell_date
                    if cell_date in tasks_by_date:
                        day_tasks = sorted(
                            tasks_by_date[cell_date],
                            key=lambda t: t.get_priority_value()
                        )
                        self._display_tasks_in_cell(cell.tasks_container, day_tasks)
    
    def _display_tasks_in_cell(self, container, tasks):
        """在日期格子里显示任务（彩色条带）"""
        # 增加到6个任务，格子更高了
        max_display = 6
        
        for i, task in enumerate(tasks[:max_display]):
            priority_info = PRIORITY_LEVELS.get(task.priority, PRIORITY_LEVELS['P5'])
            task_color = priority_info['color']
            
            # 任务条 - 彩色背景条
            task_bar = tk.Frame(
                container,
                bg=task_color,
                height=18,
                cursor='hand2'
            )
            task_bar.pack(fill=tk.X, pady=1)
            task_bar.pack_propagate(False)
            
            # 任务文本
            task_text = task.summary
            if len(task_text) > 10:
                task_text = task_text[:8] + ".."
            
            # 已完成任务显示删除线效果（用灰色）
            if task.completed:
                task_bar.configure(bg='#e0e0e0')
            
            label = tk.Label(
                task_bar,
                text=task_text,
                font=get_font('small'),
                bg=task_color if not task.completed else '#e0e0e0',
                fg='white' if not task.completed else '#999',
                anchor=tk.W,
                cursor='hand2',
                padx=6,
                pady=1
            )
            label.pack(fill=tk.BOTH, expand=True)
            
            # 点击事件
            if self.on_task_click:
                for widget in [task_bar, label]:
                    widget.bind('<Button-1>', lambda e, t=task: self.on_task_click(t))
        
        # 显示剩余任务数量
        if len(tasks) > max_display:
            more_label = tk.Label(
                container,
                text=f"+{len(tasks) - max_display}",
                font=get_font('small'),
                bg='white',
                fg='#999'
            )
            more_label.pack(pady=1)
    
    def _prev_month(self):
        """上个月"""
        if self.current_month == 1:
            self.current_month = 12
            self.current_year -= 1
        else:
            self.current_month -= 1
        self._update_calendar_grid()
        self.update_tasks(self.tasks)
    
    def _next_month(self):
        """下个月"""
        if self.current_month == 12:
            self.current_month = 1
            self.current_year += 1
        else:
            self.current_month += 1
        self._update_calendar_grid()
        self.update_tasks(self.tasks)
    
    def _goto_today(self):
        """回到今天"""
        today = datetime.now()
        self.current_year = today.year
        self.current_month = today.month
        self._update_calendar_grid()
        self.update_tasks(self.tasks)


class ModernButton(tk.Button):
    """现代风格按钮"""
    def __init__(self, parent, text, command=None, color=None, **kwargs):
        self.color = color or UI_COLORS['primary']
        super().__init__(
            parent,
            text=text,
            command=command,
            bg=self.color,
            fg='white',
            font=get_font('button'),
            relief=tk.FLAT,
            padx=20,
            pady=8,
            cursor='hand2',
            **kwargs
        )
        self.bind('<Enter>', self._on_enter)
        self.bind('<Leave>', self._on_leave)
    
    def _on_enter(self, e):
        self['bg'] = self._darken_color(self.color)
    
    def _on_leave(self, e):
        self['bg'] = self.color
    
    def _darken_color(self, color):
        """让颜色变暗"""
        # 简单的颜色变暗算法
        if color.startswith('#'):
            r, g, b = int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)
            r, g, b = max(0, r - 30), max(0, g - 30), max(0, b - 30)
            return f'#{r:02x}{g:02x}{b:02x}'
        return color


class QuickTaskInputDialog:
    """快捷任务输入对话框 - 一句话AI智能识别"""
    def __init__(self, parent, on_submit: Callable):
        self.parent = parent
        self.on_submit = on_submit
        self.dialog = None
    
    def show(self):
        """显示快捷输入对话框"""
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("快捷添加任务")
        self.dialog.geometry("600x500")  # 加大初始尺寸，确保所有内容完整显示
        self.dialog.configure(bg=UI_COLORS['background'])
        self.dialog.resizable(True, True)  # 允许调整窗口大小
        self.dialog.minsize(500, 400)  # 设置最小尺寸
        
        # 居中显示
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        # 标题
        title_label = tk.Label(
            self.dialog,
            text="快捷添加任务",
            font=get_font('subtitle', bold=True),
            bg=UI_COLORS['background'],
            fg=UI_COLORS['text_dark']
        )
        title_label.pack(pady=20)
        
        # 输入框
        input_frame = tk.Frame(self.dialog, bg=UI_COLORS['background'])
        input_frame.pack(padx=30, fill=tk.BOTH, expand=True)
        
        tk.Label(
            input_frame,
            text="用一句话描述您的任务（AI会智能识别时间和优先级）：",
            font=get_font('button'),
            bg=UI_COLORS['background'],
            fg=UI_COLORS['text_dark']
        ).pack(anchor=tk.W, pady=(0, 10))
        
        self.text_input = scrolledtext.ScrolledText(
            input_frame,
            height=8,
            font=get_font('button'),
            wrap=tk.WORD,
            relief=tk.FLAT,
            bg='white',
            fg=UI_COLORS['text_dark'],
            padx=10,
            pady=10
        )
        self.text_input.pack(fill=tk.BOTH, expand=True)
        self.text_input.focus()
        
        # 提示信息
        hint_frame = tk.Frame(input_frame, bg=UI_COLORS['background'])
        hint_frame.pack(fill=tk.X, pady=(10, 0))
        
        tk.Label(
            hint_frame,
            text="示例：",
            font=get_font('small', bold=True),
            bg=UI_COLORS['background'],
            fg=UI_COLORS['primary']
        ).pack(anchor=tk.W)
        
        examples = [
            "• 明天下午3点开会，持续2小时，很重要",
            "• 今晚8点看电影",
            "• 下周一交报告，优先级P0"
        ]
        
        for example in examples:
            tk.Label(
                hint_frame,
                text=example,
                font=get_font('small'),
                bg=UI_COLORS['background'],
                fg=UI_COLORS['text_light'],
                justify=tk.LEFT
            ).pack(anchor=tk.W, padx=(10, 0))
        
        # 按钮
        button_frame = tk.Frame(self.dialog, bg=UI_COLORS['background'])
        button_frame.pack(pady=(10, 15))  # 减小顶部间距
        
        add_btn = ModernButton(
            button_frame,
            text="智能添加",
            command=self._submit,
            color=UI_COLORS['success']
        )
        add_btn.configure(font=get_font('button', bold=True))
        add_btn.pack(side=tk.LEFT, padx=8, ipadx=20, ipady=6)  # 缩小按钮尺寸
        
        cancel_btn = ModernButton(
            button_frame,
            text="取消",
            command=self.dialog.destroy,
            color=UI_COLORS['text_light']
        )
        cancel_btn.configure(font=get_font('button', bold=True))
        cancel_btn.pack(side=tk.LEFT, padx=8, ipadx=20, ipady=6)  # 缩小按钮尺寸
        
        # 绑定快捷键
        self.text_input.bind('<Control-Return>', lambda e: self._submit())
    
    def _submit(self):
        """提交任务"""
        text = self.text_input.get('1.0', tk.END).strip()
        if text:
            self.on_submit(text)  # 提交字符串，让AI解析
            self.dialog.destroy()
        else:
            messagebox.showwarning("警告", "请输入任务描述！")


class TaskInputDialog:
    """任务输入对话框 - 完整的表单输入界面"""
    def __init__(self, parent, on_submit: Callable, initial_date: date = None):
        self.parent = parent
        self.on_submit = on_submit
        self.initial_date = initial_date or date.today()
        self.dialog = None
    
    def show(self):
        """显示对话框 - 使用与编辑任务相同的界面"""
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("添加新任务")
        self.dialog.geometry("550x850")  # 加大初始尺寸，确保所有内容完整显示
        self.dialog.configure(bg=UI_COLORS['background'])
        self.dialog.resizable(True, True)  # 允许调整窗口大小
        self.dialog.minsize(500, 700)  # 设置最小尺寸，防止缩太小看不到按钮
        
        # 居中显示
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        # 标题
        title_label = tk.Label(
            self.dialog,
            text="添加新任务",
            font=get_font('subtitle', bold=True),
            bg=UI_COLORS['background'],
            fg=UI_COLORS['text_dark']
        )
        title_label.pack(pady=20)
        
        # 表单容器
        form_frame = tk.Frame(self.dialog, bg=UI_COLORS['background'])
        form_frame.pack(padx=30, fill=tk.BOTH, expand=True)
        
        # 1. 任务名称
        self._create_label(form_frame, "任务名称：")
        self.name_entry = tk.Entry(
            form_frame,
            font=get_font('button'),
            relief=tk.FLAT,
            bg='white',
            fg=UI_COLORS['text_dark']
        )
        self.name_entry.pack(fill=tk.X, pady=(0, 15), ipady=5)
        self.name_entry.focus()
        
        # 2. 日期选择
        self._create_label(form_frame, "日期：")
        self.date_entry = DateEntry(
            form_frame,
            font=get_font('button'),
            date_pattern='yyyy-mm-dd',
            width=30,
            background=UI_COLORS['primary'],
            foreground='white',
            borderwidth=0
        )
        self.date_entry.set_date(self.initial_date)
        self.date_entry.pack(fill=tk.X, pady=(0, 15), ipady=5)
        
        # 2.1. 起始时间
        self._create_label(form_frame, "起始时间（HH:MM，可选）：")
        self.time_entry = tk.Entry(
            form_frame,
            font=get_font('button'),
            relief=tk.FLAT,
            bg='white',
            fg=UI_COLORS['text_dark']
        )
        self.time_entry.pack(fill=tk.X, pady=(0, 15), ipady=5)
        
        # 3. 结束时间
        self._create_label(form_frame, "结束时间（HH:MM，可选）：")
        self.end_time_entry = tk.Entry(
            form_frame,
            font=get_font('button'),
            relief=tk.FLAT,
            bg='white',
            fg=UI_COLORS['text_dark']
        )
        self.end_time_entry.pack(fill=tk.X, pady=(0, 15), ipady=5)
        
        # 4. 持续时间
        self._create_label(form_frame, "持续时间（小时，可选）：")
        self.duration_entry = tk.Entry(
            form_frame,
            font=get_font('button'),
            relief=tk.FLAT,
            bg='white',
            fg=UI_COLORS['text_dark']
        )
        self.duration_entry.pack(fill=tk.X, pady=(0, 15), ipady=5)
        
        # 5. 优先级（下拉选择）
        self._create_label(form_frame, "优先级：")
        priority_frame = tk.Frame(form_frame, bg=UI_COLORS['background'])
        priority_frame.pack(fill=tk.X, pady=(0, 15))
        
        self.priority_var = tk.StringVar(value='P3')
        priorities = ['P0', 'P1', 'P2', 'P3', 'P4', 'P5']
        priority_labels = {
            'P0': 'P0 - 最高优先级',
            'P1': 'P1 - 很重要',
            'P2': 'P2 - 比较重要',
            'P3': 'P3 - 普通',
            'P4': 'P4 - 不急',
            'P5': 'P5 - 最低优先级'
        }
        
        priority_combo = ttk.Combobox(
            priority_frame,
            textvariable=self.priority_var,
            values=[priority_labels[p] for p in priorities],
            state='readonly',
            font=get_font('button'),
            width=30
        )
        # 设置默认值为 P3
        priority_combo.current(3)
        priority_combo.pack(fill=tk.X, ipady=3)
        
        # 6. 是否全天
        self.all_day_var = tk.BooleanVar(value=True)
        all_day_check = tk.Checkbutton(
            form_frame,
            text="全天任务",
            variable=self.all_day_var,
            font=get_font('button'),
            bg=UI_COLORS['background'],
            fg=UI_COLORS['text_dark']
        )
        all_day_check.pack(anchor=tk.W, pady=(0, 10))
        
        # 按钮 - 缩小按钮尺寸，减少底部空隙
        button_frame = tk.Frame(self.dialog, bg=UI_COLORS['background'])
        button_frame.pack(pady=(10, 15))  # 减小顶部间距
        
        save_btn = ModernButton(
            button_frame,
            text="添加任务",
            command=self._submit,
            color=UI_COLORS['success']
        )
        save_btn.configure(font=get_font('button', bold=True))
        save_btn.pack(side=tk.LEFT, padx=8, ipadx=20, ipady=6)  # 缩小按钮尺寸
        
        cancel_btn = ModernButton(
            button_frame,
            text="取消",
            command=self.dialog.destroy,
            color=UI_COLORS['text_light']
        )
        cancel_btn.configure(font=get_font('button', bold=True))
        cancel_btn.pack(side=tk.LEFT, padx=8, ipadx=20, ipady=6)  # 缩小按钮尺寸
        
        # 绑定回车键
        self.name_entry.bind('<Return>', lambda e: self._submit())
    
    def _create_label(self, parent, text):
        """创建标签"""
        label = tk.Label(
            parent,
            text=text,
            font=get_font('button'),
            bg=UI_COLORS['background'],
            fg=UI_COLORS['text_dark'],
            anchor=tk.W
        )
        label.pack(anchor=tk.W, pady=(0, 5))
    
    def _submit(self):
        """提交任务 - 实现严格的时间计算逻辑"""
        # 获取输入值
        task_name = self.name_entry.get().strip()
        task_date = self.date_entry.get_date()
        start_time = self.time_entry.get().strip()
        end_time = self.end_time_entry.get().strip()
        duration = self.duration_entry.get().strip()
        priority_label = self.priority_var.get()
        is_all_day = self.all_day_var.get()
        
        # 验证任务名称
        if not task_name:
            messagebox.showwarning("警告", "请输入任务名称！")
            return
        
        # 从标签中提取优先级代码
        priority = priority_label.split(' - ')[0]  # "P0 - 最高优先级" -> "P0"
        
        # 构建任务数据
        task_data = {
            'summary': task_name,
            'priority': priority,
            'date': task_date,
            'is_all_day': is_all_day
        }
        
        # ==================== 时间计算逻辑 ====================
        if is_all_day:
            # 全天任务：忽略所有时间输入
            task_data['time'] = None
            task_data['end_time'] = None
            task_data['duration'] = None
        else:
            # 统计有效输入数量
            start_hour, start_minute = None, None
            end_hour, end_minute = None, None
            duration_value = None
            valid_input_count = 0
            
            # 解析起始时间
            if start_time:
                try:
                    time_parts = start_time.split(':')
                    if len(time_parts) != 2:
                        raise ValueError
                    start_hour, start_minute = int(time_parts[0]), int(time_parts[1])
                    if not (0 <= start_hour < 24 and 0 <= start_minute < 60):
                        raise ValueError
                    valid_input_count += 1
                except ValueError:
                    messagebox.showerror("错误", "起始时间格式不正确！请使用 HH:MM 格式（如 14:30）")
                    return
            
            # 解析结束时间
            if end_time:
                try:
                    time_parts = end_time.split(':')
                    if len(time_parts) != 2:
                        raise ValueError
                    end_hour, end_minute = int(time_parts[0]), int(time_parts[1])
                    if not (0 <= end_hour < 24 and 0 <= end_minute < 60):
                        raise ValueError
                    valid_input_count += 1
                except ValueError:
                    messagebox.showerror("错误", "结束时间格式不正确！请使用 HH:MM 格式（如 14:30）")
                    return
            
            # 解析持续时间
            if duration:
                try:
                    duration_value = float(duration)
                    if duration_value <= 0:
                        raise ValueError
                    valid_input_count += 1
                except ValueError:
                    messagebox.showerror("错误", "持续时间必须是正数！")
                    return
            
            # 输入不足2项时，视为全天任务
            if valid_input_count < 2:
                messagebox.showinfo("提示", "未勾选全天任务时，需要输入至少两项（起始时间、结束时间、持续时长）\n已自动设置为全天任务")
                task_data['is_all_day'] = True
                task_data['time'] = None
                task_data['end_time'] = None
                task_data['duration'] = None
            else:
                # 有至少2项有效输入 - 计算并补全
                from datetime import datetime, timedelta
                
                calculated_data = {}
                
                # 情况1: 有起始时间 + 持续时间
                if start_hour is not None and duration_value is not None:
                    start_dt = datetime.combine(task_date, datetime.min.time().replace(hour=start_hour, minute=start_minute))
                    end_dt = start_dt + timedelta(hours=duration_value)
                    calculated_data = {
                        'time': f"{start_hour:02d}:{start_minute:02d}",
                        'end_time': end_dt.strftime('%H:%M'),
                        'duration': duration_value
                    }
                
                # 情况2: 有起始时间 + 结束时间
                elif start_hour is not None and end_hour is not None:
                    start_dt = datetime.combine(task_date, datetime.min.time().replace(hour=start_hour, minute=start_minute))
                    end_dt = datetime.combine(task_date, datetime.min.time().replace(hour=end_hour, minute=end_minute))
                    
                    # 如果结束时间早于开始时间，说明跨越了午夜
                    if end_dt <= start_dt:
                        end_dt = end_dt + timedelta(days=1)
                    
                    duration_hours = (end_dt - start_dt).total_seconds() / 3600
                    calculated_data = {
                        'time': f"{start_hour:02d}:{start_minute:02d}",
                        'end_time': f"{end_hour:02d}:{end_minute:02d}",
                        'duration': duration_hours
                    }
                
                # 情况3: 有结束时间 + 持续时间
                elif end_hour is not None and duration_value is not None:
                    end_dt = datetime.combine(task_date, datetime.min.time().replace(hour=end_hour, minute=end_minute))
                    start_dt = end_dt - timedelta(hours=duration_value)
                    calculated_data = {
                        'time': start_dt.strftime('%H:%M'),
                        'end_time': f"{end_hour:02d}:{end_minute:02d}",
                        'duration': duration_value
                    }
                
                # 情况4: 三项都有 - 以起始时间和持续时间为准
                elif start_hour is not None and end_hour is not None and duration_value is not None:
                    start_dt = datetime.combine(task_date, datetime.min.time().replace(hour=start_hour, minute=start_minute))
                    end_dt = start_dt + timedelta(hours=duration_value)
                    calculated_data = {
                        'time': f"{start_hour:02d}:{start_minute:02d}",
                        'end_time': end_dt.strftime('%H:%M'),
                        'duration': duration_value
                    }
                
                task_data.update(calculated_data)
        
        # 提交任务
        self.on_submit(task_data)
        self.dialog.destroy()


class TaskEditDialog:
    """任务编辑对话框"""
    def __init__(self, parent, task, on_save: Callable):
        self.parent = parent
        self.task = task
        self.on_save = on_save
        self.dialog = None
    
    def show(self):
        """显示编辑对话框"""
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("编辑任务")
        self.dialog.geometry("550x900")  # 加大初始尺寸，确保所有内容完整显示
        self.dialog.configure(bg=UI_COLORS['background'])
        self.dialog.resizable(True, True)  # 允许调整窗口大小
        self.dialog.minsize(500, 750)  # 设置最小尺寸，防止缩太小看不到按钮
        
        # 居中显示
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        # 标题
        title_label = tk.Label(
            self.dialog,
            text="编辑任务",
            font=get_font('subtitle', bold=True),
            bg=UI_COLORS['background'],
            fg=UI_COLORS['text_dark']
        )
        title_label.pack(pady=20)
        
        # 表单容器
        form_frame = tk.Frame(self.dialog, bg=UI_COLORS['background'])
        form_frame.pack(padx=30, fill=tk.BOTH, expand=True)
        
        # 导入 re 模块用于清理延迟标记
        import re
        
        # 1. 任务名称
        self._create_label(form_frame, "任务名称：")
        self.name_entry = tk.Entry(
            form_frame,
            font=get_font('button'),
            relief=tk.FLAT,
            bg='white',
            fg=UI_COLORS['text_dark']
        )
        self.name_entry.insert(0, re.sub(r'^\[已延迟\d+天\]\s*', '', self.task.summary))
        self.name_entry.pack(fill=tk.X, pady=(0, 15), ipady=5)
        
        # 2. 日期选择
        self._create_label(form_frame, "日期：")
        self.date_entry = DateEntry(
            form_frame,
            font=get_font('button'),
            date_pattern='yyyy-mm-dd',
            width=30,
            background=UI_COLORS['primary'],
            foreground='white',
            borderwidth=0
        )
        # 设置当前任务日期
        if self.task.date:
            self.date_entry.set_date(self.task.date)
        self.date_entry.pack(fill=tk.X, pady=(0, 15), ipady=3)
        
        # 3. 时间
        self._create_label(form_frame, "时间（HH:MM 格式，如 14:30）：")
        self.time_entry = tk.Entry(
            form_frame,
            font=get_font('button'),
            relief=tk.FLAT,
            bg='white',
            fg=UI_COLORS['text_dark']
        )
        # 获取当前任务的时间
        if not self.task.is_all_day and self.task.start:
            current_time = self.task.start.strftime('%H:%M') if isinstance(self.task.start, datetime) else ''
            self.time_entry.insert(0, current_time)
        self.time_entry.pack(fill=tk.X, pady=(0, 15), ipady=5)
        
        # 3. 结束时间
        self._create_label(form_frame, "结束时间（HH:MM，可选）：")
        self.end_time_entry = tk.Entry(
            form_frame,
            font=get_font('button'),
            relief=tk.FLAT,
            bg='white',
            fg=UI_COLORS['text_dark']
        )
        # 获取当前任务的结束时间
        if not self.task.is_all_day and self.task.end:
            current_end_time = self.task.end.strftime('%H:%M') if isinstance(self.task.end, datetime) else ''
            self.end_time_entry.insert(0, current_end_time)
        self.end_time_entry.pack(fill=tk.X, pady=(0, 15), ipady=5)
        
        # 4. 持续时间
        self._create_label(form_frame, "持续时间（小时，可选）：")
        self.duration_entry = tk.Entry(
            form_frame,
            font=get_font('button'),
            relief=tk.FLAT,
            bg='white',
            fg=UI_COLORS['text_dark']
        )
        if self.task.duration:
            self.duration_entry.insert(0, str(self.task.duration))
        self.duration_entry.pack(fill=tk.X, pady=(0, 15), ipady=5)
        
        # 5. 优先级（下拉选择）
        self._create_label(form_frame, "优先级：")
        priority_frame = tk.Frame(form_frame, bg=UI_COLORS['background'])
        priority_frame.pack(fill=tk.X, pady=(0, 15))
        
        self.priority_var = tk.StringVar(value=self.task.priority)
        priorities = ['P0', 'P1', 'P2', 'P3', 'P4', 'P5']
        priority_labels = {
            'P0': 'P0 - 最高优先级',
            'P1': 'P1 - 很重要',
            'P2': 'P2 - 比较重要',
            'P3': 'P3 - 普通',
            'P4': 'P4 - 不急',
            'P5': 'P5 - 最低优先级'
        }
        
        priority_combo = ttk.Combobox(
            priority_frame,
            textvariable=self.priority_var,
            values=[priority_labels[p] for p in priorities],
            state='readonly',
            font=get_font('button'),
            width=30
        )
        # 设置当前值
        current_index = priorities.index(self.task.priority)
        priority_combo.current(current_index)
        priority_combo.pack(fill=tk.X, ipady=3)
        
        # 6. 是否全天
        self.all_day_var = tk.BooleanVar(value=self.task.is_all_day)
        all_day_check = tk.Checkbutton(
            form_frame,
            text="全天任务",
            variable=self.all_day_var,
            font=get_font('button'),
            bg=UI_COLORS['background'],
            fg=UI_COLORS['text_dark']
        )
        all_day_check.pack(anchor=tk.W, pady=(0, 10))
        
        # 7. 下次再做功能
        postpone_frame = tk.Frame(form_frame, bg=UI_COLORS['background'])
        postpone_frame.pack(fill=tk.X, pady=(10, 15))
        
        self._create_label(postpone_frame, "下次再做：")
        
        postpone_control = tk.Frame(postpone_frame, bg=UI_COLORS['background'])
        postpone_control.pack(fill=tk.X)
        
        self.postpone_var = tk.BooleanVar(value=False)
        postpone_check = tk.Checkbutton(
            postpone_control,
            text="推迟任务",
            variable=self.postpone_var,
            font=get_font('button'),
            bg=UI_COLORS['background'],
            fg=UI_COLORS['text_dark'],
            command=self._toggle_postpone
        )
        postpone_check.pack(side=tk.LEFT)
        
        tk.Label(
            postpone_control,
            text="推迟",
            font=get_font('button'),
            bg=UI_COLORS['background'],
            fg=UI_COLORS['text_dark']
        ).pack(side=tk.LEFT, padx=(10, 5))
        
        self.postpone_days_var = tk.StringVar(value="1")
        self.postpone_days_spinbox = tk.Spinbox(
            postpone_control,
            from_=1,
            to=30,
            textvariable=self.postpone_days_var,
            width=5,
            font=get_font('button'),
            state='disabled'
        )
        self.postpone_days_spinbox.pack(side=tk.LEFT, padx=2)
        
        tk.Label(
            postpone_control,
            text="天",
            font=get_font('button'),
            bg=UI_COLORS['background'],
            fg=UI_COLORS['text_dark']
        ).pack(side=tk.LEFT, padx=(2, 0))
        
        # 按钮 - 缩小按钮尺寸，减少底部空隙
        button_frame = tk.Frame(self.dialog, bg=UI_COLORS['background'])
        button_frame.pack(pady=(10, 15))  # 减小顶部间距
        
        save_btn = ModernButton(
            button_frame,
            text="保存",
            command=self._save,
            color=UI_COLORS['success']
        )
        save_btn.configure(font=get_font('button', bold=True))
        save_btn.pack(side=tk.LEFT, padx=8, ipadx=20, ipady=6)  # 缩小按钮尺寸
        
        cancel_btn = ModernButton(
            button_frame,
            text="取消",
            command=self.dialog.destroy,
            color=UI_COLORS['text_light']
        )
        cancel_btn.configure(font=get_font('button', bold=True))
        cancel_btn.pack(side=tk.LEFT, padx=8, ipadx=20, ipady=6)  # 缩小按钮尺寸
    
    def _toggle_postpone(self):
        """切换推迟功能"""
        if self.postpone_var.get():
            self.postpone_days_spinbox.config(state='normal')
        else:
            self.postpone_days_spinbox.config(state='disabled')
    
    def _create_label(self, parent, text):
        """创建标签"""
        label = tk.Label(
            parent,
            text=text,
            font=get_font('button'),
            bg=UI_COLORS['background'],
            fg=UI_COLORS['text_dark'],
            anchor=tk.W
        )
        label.pack(anchor=tk.W, pady=(0, 5))
    
    def _save(self):
        """保存修改 - 实现严格的时间计算逻辑"""
        # 获取输入值
        new_name = self.name_entry.get().strip()
        new_date = self.date_entry.get_date()  # 获取选择的日期
        new_start_time = self.time_entry.get().strip()
        new_end_time = self.end_time_entry.get().strip()
        new_duration = self.duration_entry.get().strip()
        new_priority_label = self.priority_var.get()
        new_is_all_day = self.all_day_var.get()
        is_postpone = self.postpone_var.get()
        
        # 验证任务名称
        if not new_name:
            messagebox.showwarning("警告", "请输入任务名称！")
            return
        
        # 从标签中提取优先级代码
        new_priority = new_priority_label.split(' - ')[0]  # "P0 - 最高优先级" -> "P0"
        
        # 清理任务名称中的延迟标记（如果用户手动输入了）
        import re
        new_name = re.sub(r'^\[已延迟\d+天\]\s*', '', new_name)
        
        # 处理"下次再做"功能
        if is_postpone:
            try:
                postpone_days = int(self.postpone_days_var.get())
                from datetime import timedelta
                new_date = new_date + timedelta(days=postpone_days)
            except ValueError:
                messagebox.showerror("错误", "推迟天数无效！")
                return
        
        # ==================== 时间计算逻辑 ====================
        # 规则1: 如果勾选全天任务，忽略所有时间输入
        if new_is_all_day:
            update_data = {
                'summary': new_name,
                'priority': new_priority,
                'is_all_day': True,
                'time': None,
                'end_time': None,
                'duration': None,
                'date': new_date
            }
        else:
            # 规则2: 未勾选全天任务 - 根据输入的时间信息计算
            # 统计有效输入数量
            time_inputs = {
                'start': new_start_time,
                'end': new_end_time,
                'duration': new_duration
            }
            
            # 验证并解析时间输入
            start_hour, start_minute = None, None
            end_hour, end_minute = None, None
            duration_value = None
            valid_input_count = 0
            
            # 解析起始时间
            if new_start_time:
                try:
                    time_parts = new_start_time.split(':')
                    if len(time_parts) != 2:
                        raise ValueError
                    start_hour, start_minute = int(time_parts[0]), int(time_parts[1])
                    if not (0 <= start_hour < 24 and 0 <= start_minute < 60):
                        raise ValueError
                    valid_input_count += 1
                except ValueError:
                    messagebox.showerror("错误", "起始时间格式不正确！请使用 HH:MM 格式（如 14:30）")
                    return
            
            # 解析结束时间
            if new_end_time:
                try:
                    time_parts = new_end_time.split(':')
                    if len(time_parts) != 2:
                        raise ValueError
                    end_hour, end_minute = int(time_parts[0]), int(time_parts[1])
                    if not (0 <= end_hour < 24 and 0 <= end_minute < 60):
                        raise ValueError
                    valid_input_count += 1
                except ValueError:
                    messagebox.showerror("错误", "结束时间格式不正确！请使用 HH:MM 格式（如 14:30）")
                    return
            
            # 解析持续时间
            if new_duration:
                try:
                    duration_value = float(new_duration)
                    if duration_value <= 0:
                        raise ValueError
                    valid_input_count += 1
                except ValueError:
                    messagebox.showerror("错误", "持续时间必须是正数！")
                    return
            
            # 规则3: 输入不足2项时，视为全天任务
            if valid_input_count < 2:
                messagebox.showinfo("提示", "未勾选全天任务时，需要输入至少两项（起始时间、结束时间、持续时长）\n已自动设置为全天任务")
                update_data = {
                    'summary': new_name,
                    'priority': new_priority,
                    'is_all_day': True,
                    'time': None,
                    'end_time': None,
                    'duration': None,
                    'date': new_date
                }
            else:
                # 有至少2项有效输入 - 计算并补全
                from datetime import datetime, timedelta
                
                calculated_data = {}
                
                # 情况1: 有起始时间 + 持续时间
                if start_hour is not None and duration_value is not None:
                    start_dt = datetime.combine(new_date, datetime.min.time().replace(hour=start_hour, minute=start_minute))
                    end_dt = start_dt + timedelta(hours=duration_value)
                    calculated_data = {
                        'time': f"{start_hour:02d}:{start_minute:02d}",
                        'end_time': end_dt.strftime('%H:%M'),
                        'duration': duration_value
                    }
                
                # 情况2: 有起始时间 + 结束时间
                elif start_hour is not None and end_hour is not None:
                    start_dt = datetime.combine(new_date, datetime.min.time().replace(hour=start_hour, minute=start_minute))
                    end_dt = datetime.combine(new_date, datetime.min.time().replace(hour=end_hour, minute=end_minute))
                    
                    # 如果结束时间早于开始时间，说明跨越了午夜
                    if end_dt <= start_dt:
                        end_dt = end_dt + timedelta(days=1)
                    
                    duration_hours = (end_dt - start_dt).total_seconds() / 3600
                    calculated_data = {
                        'time': f"{start_hour:02d}:{start_minute:02d}",
                        'end_time': f"{end_hour:02d}:{end_minute:02d}",
                        'duration': duration_hours
                    }
                
                # 情况3: 有结束时间 + 持续时间
                elif end_hour is not None and duration_value is not None:
                    end_dt = datetime.combine(new_date, datetime.min.time().replace(hour=end_hour, minute=end_minute))
                    start_dt = end_dt - timedelta(hours=duration_value)
                    calculated_data = {
                        'time': start_dt.strftime('%H:%M'),
                        'end_time': f"{end_hour:02d}:{end_minute:02d}",
                        'duration': duration_value
                    }
                
                # 情况4: 三项都有 - 以起始时间和持续时间为准
                elif start_hour is not None and end_hour is not None and duration_value is not None:
                    start_dt = datetime.combine(new_date, datetime.min.time().replace(hour=start_hour, minute=start_minute))
                    end_dt = start_dt + timedelta(hours=duration_value)
                    calculated_data = {
                        'time': f"{start_hour:02d}:{start_minute:02d}",
                        'end_time': end_dt.strftime('%H:%M'),
                        'duration': duration_value
                    }
                
                update_data = {
                    'summary': new_name,
                    'priority': new_priority,
                    'is_all_day': False,
                    'date': new_date,
                    **calculated_data
                }
        
        # 调用保存回调
        self.on_save(self.task.uid, update_data)
        self.dialog.destroy()


class TaskListItem(tk.Frame):
    """任务列表项"""
    def __init__(self, parent, task, on_complete, on_delete, on_edit, **kwargs):
        super().__init__(parent, bg='white', **kwargs)
        self.task = task
        self.on_edit = on_edit
        
        # 创建边框
        self.configure(relief=tk.FLAT, borderwidth=1, highlightthickness=1,
                      highlightbackground=UI_COLORS['border'])
        
        # 主容器
        main_frame = tk.Frame(self, bg='white')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)
        
        # 左侧：复选框和内容
        left_frame = tk.Frame(main_frame, bg='white')
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 复选框
        self.check_var = tk.BooleanVar(value=task.completed)
        check = tk.Checkbutton(
            left_frame,
            variable=self.check_var,
            command=lambda: on_complete(task.uid, self.check_var.get()),
            bg='white',
            font=get_font('task_name')
        )
        check.pack(side=tk.LEFT, padx=(0, 10))
        
        # 内容区域（可点击）
        content_frame = tk.Frame(left_frame, bg='white', cursor='hand2')
        content_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        content_frame.bind('<Button-1>', lambda e: self._on_click_edit())
        
        # 计算延迟天数并生成显示文本
        import re
        from datetime import date
        
        # 清理任务名称中可能存在的延迟标记
        clean_summary = re.sub(r'^\[已延迟\d+天\]\s*', '', task.summary)
        
        # 计算延迟天数
        delay_days = 0
        if hasattr(task, 'original_date') and task.original_date and hasattr(task, 'date') and task.date:
            task_date = task.date if isinstance(task.date, date) else task.date.date()
            original_date = task.original_date if isinstance(task.original_date, date) else task.original_date.date()
            delay_days = (task_date - original_date).days
        
        # 生成显示文本
        if delay_days > 0:
            # 在GUI中显示延迟标记，但不修改存储的summary
            title_text = f"[已延迟{delay_days}天] {clean_summary}"
        else:
            title_text = clean_summary
        
        if task.completed:
            title_text = f"✓ {title_text}"
        
        title_label = tk.Label(
            content_frame,
            text=title_text,
            font=get_font('normal', bold=(not task.completed)),
            bg='white',
            fg=UI_COLORS['text_dark'] if not task.completed else UI_COLORS['text_light'],
            anchor=tk.W,
            justify=tk.LEFT,
            cursor='hand2'
        )
        title_label.pack(anchor=tk.W)
        title_label.bind('<Button-1>', lambda e: self._on_click_edit())
        
        # 任务详情（显示时间范围和延迟信息）
        details = []
        
        # 显示延迟信息
        if hasattr(task, 'original_date') and hasattr(task, 'date'):
            original_date = task.original_date
            current_date = task.date
            
            # 确保都是 date 对象
            if isinstance(original_date, datetime):
                original_date = original_date.date()
            if isinstance(current_date, datetime):
                current_date = current_date.date()
            
            # 计算延迟天数
            if original_date and current_date and current_date > original_date:
                delay_days = (current_date - original_date).days
                details.append(f" 已推迟 {delay_days} 天")
        
        if not task.is_all_day and task.start:
            start_time = task.start.strftime('%H:%M') if isinstance(task.start, datetime) else ''
            if start_time and task.duration:
                # 计算结束时间
                from datetime import timedelta
                start_dt = task.start
                end_dt = start_dt + timedelta(hours=task.duration)
                end_time = end_dt.strftime('%H:%M')
                details.append(f" {start_time}-{end_time}")
            elif start_time:
                details.append(f" {start_time}")
        
        if task.is_all_day:
            details.append(" 全天")
        
        priority_info = PRIORITY_LEVELS.get(task.priority, PRIORITY_LEVELS['P5'])
        details.append(f"[{task.priority}]")
        
        if details:
            detail_label = tk.Label(
                content_frame,
                text=" · ".join(details),
                font=get_font('small'),
                bg='white',
                fg=UI_COLORS['text_light'],
                anchor=tk.W,
                cursor='hand2'
            )
            detail_label.pack(anchor=tk.W)
            detail_label.bind('<Button-1>', lambda e: self._on_click_edit())
        
        # 右侧：优先级标记和操作按钮
        right_frame = tk.Frame(main_frame, bg='white')
        right_frame.pack(side=tk.RIGHT)
        
        # 优先级标记
        priority_color = priority_info['color']
        priority_label = tk.Label(
            right_frame,
            text=task.priority,
            font=get_font('button', bold=True),
            bg=priority_color,
            fg='white',
            padx=8,
            pady=2
        )
        priority_label.pack(side=tk.LEFT, padx=5)
        
        # 编辑按钮
        edit_btn = tk.Button(
            right_frame,
            text="编辑",
            command=self._on_click_edit,
            bg='white',
            fg=UI_COLORS['primary'],
            relief=tk.FLAT,
            cursor='hand2',
            # font=(FONT_CONFIG['emoji_family'], FONT_CONFIG['emoji'])  # 已移除 emoji 字体
        )
        edit_btn.pack(side=tk.LEFT, padx=2)
        
        # 删除按钮
        delete_btn = tk.Button(
            right_frame,
            text="🗑",
            command=lambda: on_delete(task.uid),
            bg='white',
            fg=UI_COLORS['danger'],
            relief=tk.FLAT,
            cursor='hand2',
            # font=(FONT_CONFIG['emoji_family'], FONT_CONFIG['emoji'])  # 已移除 emoji 字体
        )
        delete_btn.pack(side=tk.LEFT, padx=2)
        
        # 鼠标悬停效果
        self.bind('<Enter>', self._on_enter)
        self.bind('<Leave>', self._on_leave)
    
    def _on_click_edit(self):
        """点击编辑"""
        self.on_edit(self.task)
    
    def _on_enter(self, e):
        self.configure(bg=UI_COLORS['hover'])
        for child in self.winfo_children():
            child.configure(bg=UI_COLORS['hover'])
    
    def _on_leave(self, e):
        self.configure(bg='white')
        for child in self.winfo_children():
            child.configure(bg='white')


class MainWindow:
    """主窗口"""
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("AI 日程任务规划器")
        self.root.geometry("1200x700")
        self.root.configure(bg=UI_COLORS['background'])
        
        # 启动时隐藏控制台窗口（如果存在）
        self._hide_console_on_startup()
        
        # 回调函数（将在主程序中设置）
        self.on_add_task = None
        self.on_complete_task = None
        self.on_delete_task = None
        self.on_edit_task = None  # 新增：编辑任务回调
        self.on_date_selected = None
        self.on_refresh = None
        self.on_sync_ical = None
        self.on_backup = None  # 新增：备份回调
        self.on_restore = None  # 新增：恢复回调
        
        # 视图状态
        self.current_view = "tasks"  # "tasks" 或 "calendar"
        
        self._setup_ui()
    
    def _hide_console_on_startup(self):
        """启动时隐藏控制台窗口"""
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            user32 = ctypes.windll.user32
            
            # 获取控制台窗口句柄
            hwnd = kernel32.GetConsoleWindow()
            if hwnd:
                # 隐藏控制台
                user32.ShowWindow(hwnd, 0)  # SW_HIDE
        except Exception:
            # 如果失败（比如在非 Windows 系统），忽略
            pass
    
    def _setup_ui(self):
        """设置界面"""
        # 左侧边栏（导航）
        self._create_sidebar()
        
        # 主内容区域容器
        self.main_container = tk.Frame(self.root, bg=UI_COLORS['background'])
        self.main_container.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # 顶部工具栏
        self._create_toolbar()
        
        # 内容区域（可切换）
        self.content_container = tk.Frame(self.main_container, bg=UI_COLORS['background'])
        self.content_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))
        
        # 初始显示任务列表视图
        self._show_tasks_view()
    
    def _create_toolbar(self):
        """创建工具栏"""
        toolbar = tk.Frame(self.main_container, bg=UI_COLORS['sidebar'], height=70)
        toolbar.pack(fill=tk.X, padx=20, pady=20)
        
        # 标题
        self.view_title = tk.Label(
            toolbar,
            text="我的任务",
            font=get_font('title', bold=True),
            bg=UI_COLORS['sidebar'],
            fg=UI_COLORS['text_dark']
        )
        self.view_title.pack(side=tk.LEFT, padx=20)
        
        # 按钮区域
        button_frame = tk.Frame(toolbar, bg=UI_COLORS['sidebar'])
        button_frame.pack(side=tk.RIGHT, padx=20)
        
        ModernButton(
            button_frame,
            text="+ 添加任务",
            command=self._show_add_task_dialog
        ).pack(side=tk.LEFT, padx=5)
        
        ModernButton(
            button_frame,
            text="刷新",
            command=lambda: self.on_refresh() if self.on_refresh else None,
            color=UI_COLORS['text_light']
        ).pack(side=tk.LEFT, padx=5)
        
        ModernButton(
            button_frame,
            text="备份",
            command=lambda: self.on_backup() if self.on_backup else None,
            color=UI_COLORS['warning']
        ).pack(side=tk.LEFT, padx=5)
        
        ModernButton(
            button_frame,
            text="恢复",
            command=lambda: self.on_restore() if self.on_restore else None,
            color=UI_COLORS['warning']
        ).pack(side=tk.LEFT, padx=5)
        
        ModernButton(
            button_frame,
            text="同步 iCal",
            command=lambda: self.on_sync_ical() if self.on_sync_ical else None,
            color=UI_COLORS['success']
        ).pack(side=tk.LEFT, padx=5)
    
    def _create_sidebar(self):
        """创建侧边栏导航"""
        sidebar = tk.Frame(self.root, bg=UI_COLORS['sidebar'], width=220)
        sidebar.pack(side=tk.LEFT, fill=tk.Y)
        sidebar.pack_propagate(False)
        
        # 应用标题
        app_title_frame = tk.Frame(sidebar, bg=UI_COLORS['sidebar'], height=90)
        app_title_frame.pack(fill=tk.X)
        app_title_frame.pack_propagate(False)
        
        tk.Label(
            app_title_frame,
            text="📅",
            # font=(FONT_CONFIG['emoji_family'], 32),  # 已移除 emoji 字体
            bg=UI_COLORS['sidebar'],
            fg=UI_COLORS['primary']
        ).pack(pady=(20, 5))
        
        tk.Label(
            app_title_frame,
            text="AI 任务规划器",
            font=get_font('heading', bold=True),
            bg=UI_COLORS['sidebar'],
            fg=UI_COLORS['text_dark']
        ).pack()
        
        # 分割线
        tk.Frame(sidebar, bg=UI_COLORS['border'], height=1).pack(fill=tk.X, pady=10)
        
        # 导航菜单
        nav_frame = tk.Frame(sidebar, bg=UI_COLORS['sidebar'])
        nav_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 导航按钮列表
        self.nav_buttons = {}
        
        # 我的任务
        self.nav_buttons['tasks'] = self._create_nav_button(
            nav_frame,
            "",
            "我的任务",
            lambda: self._switch_view("tasks"),
            is_active=True
        )
        self.nav_buttons['tasks'].pack(fill=tk.X, pady=2)
        
        # 日历视图
        self.nav_buttons['calendar'] = self._create_nav_button(
            nav_frame,
            "",
            "日历视图",
            lambda: self._switch_view("calendar"),
            is_active=False
        )
        self.nav_buttons['calendar'].pack(fill=tk.X, pady=2)
        
        # 分割线
        tk.Frame(nav_frame, bg=UI_COLORS['border'], height=1).pack(fill=tk.X, pady=15)
        
        # 设置区域
        settings_frame = tk.Frame(nav_frame, bg=UI_COLORS['sidebar'])
        settings_frame.pack(fill=tk.X, pady=5)
        
        tk.Label(
            settings_frame,
            text="设置",
            font=get_font('small', bold=True),
            bg=UI_COLORS['sidebar'],
            fg=UI_COLORS['text_light']
        ).pack(anchor=tk.W, padx=10, pady=(5, 8))
        
        # 控制台显示选项
        self.console_var = tk.BooleanVar(value=False)  # 默认不显示
        console_check = tk.Checkbutton(
            settings_frame,
            text="显示控制台窗口",
            variable=self.console_var,
            command=self._toggle_console,
            font=get_font('small'),
            bg=UI_COLORS['sidebar'],
            fg=UI_COLORS['text_dark'],
            selectcolor=UI_COLORS['sidebar'],
            activebackground=UI_COLORS['sidebar'],
            activeforeground=UI_COLORS['text_dark'],
            cursor='hand2',
            relief=tk.FLAT
        )
        console_check.pack(anchor=tk.W, padx=25, pady=2)
        
        # 底部信息
        info_frame = tk.Frame(sidebar, bg=UI_COLORS['sidebar'])
        info_frame.pack(side=tk.BOTTOM, fill=tk.X, padx=15, pady=15)
        
        tk.Label(
            info_frame,
            text=f"今天是 {datetime.now().strftime('%m月%d日')}",
            font=get_font('small'),
            bg=UI_COLORS['sidebar'],
            fg=UI_COLORS['text_light']
        ).pack(anchor=tk.W)
    
    def _create_nav_button(self, parent, icon, text, command, is_active=False):
        """创建导航按钮"""
        btn_frame = tk.Frame(
            parent,
            bg=UI_COLORS['hover'] if is_active else UI_COLORS['sidebar'],
            cursor='hand2'
        )
        
        # 左侧激活指示条
        indicator = tk.Frame(
            btn_frame,
            bg=UI_COLORS['primary'] if is_active else UI_COLORS['sidebar'],
            width=4
        )
        indicator.pack(side=tk.LEFT, fill=tk.Y)
        
        # 内容区域
        content = tk.Frame(btn_frame, bg=btn_frame['bg'])
        content.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=15, pady=12)
        
        # 图标
        icon_label = tk.Label(
            content,
            text=icon,
            # font=(FONT_CONFIG['emoji_family'], FONT_CONFIG['emoji']),  # 已移除 emoji 字体
            bg=content['bg'],
            fg=UI_COLORS['text_dark']
        )
        icon_label.pack(side=tk.LEFT, padx=(0, 10))
        
        # 文字
        text_label = tk.Label(
            content,
            text=text,
            font=get_font('button', bold=is_active),
            bg=content['bg'],
            fg=UI_COLORS['text_dark'] if is_active else UI_COLORS['text_light']
        )
        text_label.pack(side=tk.LEFT)
        
        # 绑定点击事件
        for widget in [btn_frame, content, icon_label, text_label, indicator]:
            widget.bind('<Button-1>', lambda e: command())
        
        # 悬停效果
        def on_enter(e):
            if not is_active:
                btn_frame.configure(bg=UI_COLORS['hover'])
                content.configure(bg=UI_COLORS['hover'])
                icon_label.configure(bg=UI_COLORS['hover'])
                text_label.configure(bg=UI_COLORS['hover'])
        
        def on_leave(e):
            if not is_active:
                btn_frame.configure(bg=UI_COLORS['sidebar'])
                content.configure(bg=UI_COLORS['sidebar'])
                icon_label.configure(bg=UI_COLORS['sidebar'])
                text_label.configure(bg=UI_COLORS['sidebar'])
        
        for widget in [btn_frame, content, icon_label, text_label]:
            widget.bind('<Enter>', on_enter)
            widget.bind('<Leave>', on_leave)
        
        # 保存状态
        btn_frame.is_active = is_active
        btn_frame.indicator = indicator
        btn_frame.content = content
        btn_frame.icon_label = icon_label
        btn_frame.text_label = text_label
        
        return btn_frame
    
    def _switch_view(self, view_name):
        """切换视图"""
        if self.current_view == view_name:
            return
        
        self.current_view = view_name
        
        # 更新导航按钮状态
        for name, btn in self.nav_buttons.items():
            is_active = (name == view_name)
            btn.is_active = is_active
            
            # 更新样式
            bg_color = UI_COLORS['hover'] if is_active else UI_COLORS['sidebar']
            btn.configure(bg=bg_color)
            btn.content.configure(bg=bg_color)
            btn.icon_label.configure(bg=bg_color)
            btn.text_label.configure(
                bg=bg_color,
                font=get_font('button', bold=is_active),
                fg=UI_COLORS['text_dark'] if is_active else UI_COLORS['text_light']
            )
            btn.indicator.configure(
                bg=UI_COLORS['primary'] if is_active else UI_COLORS['sidebar']
            )
        
        # 清空内容区域
        for widget in self.content_container.winfo_children():
            widget.destroy()
        
        # 显示对应视图
        if view_name == "tasks":
            self._show_tasks_view()
            self.view_title.configure(text="我的任务")
            # 强制更新UI，确保所有组件创建完成
            self.root.update_idletasks()
            # 恢复任务数据
            if hasattr(self, 'all_tasks') and self.all_tasks:
                self.update_task_list(self.all_tasks)
        elif view_name == "calendar":
            self._show_calendar_view()
            self.view_title.configure(text="日历视图")
    
    def _show_tasks_view(self):
        """显示任务列表视图"""
        # 创建主布局容器
        main_layout = tk.Frame(self.content_container, bg=UI_COLORS['background'])
        main_layout.pack(fill=tk.BOTH, expand=True)
        
        # 左侧：日历微缩图
        left_frame = tk.Frame(main_layout, bg='white', relief=tk.FLAT)
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        
        # 日历标题
        tk.Label(
            left_frame,
            text="日历",
            font=get_font('heading', bold=True),
            bg='white',
            fg=UI_COLORS['text_dark']
        ).pack(pady=15)
        
        # 日历控件
        self.calendar = Calendar(
            left_frame,
            selectmode='day',
            date_pattern='yyyy-mm-dd',
            background=UI_COLORS['primary'],
            foreground='white',
            selectbackground=UI_COLORS['success'],
            font=get_font('button')
        )
        self.calendar.pack(padx=20, pady=10)
        # 重新绑定日历选择事件
        self.calendar.bind('<<CalendarSelected>>', self._on_calendar_select)
        
        # 统计信息
        stats_frame = tk.Frame(left_frame, bg='white')
        stats_frame.pack(fill=tk.X, padx=20, pady=20)
        
        self.stats_label = tk.Label(
            stats_frame,
            text="选择日期查看任务",
            font=get_font('button'),
            bg='white',
            fg=UI_COLORS['text_light']
        )
        self.stats_label.pack()
        
        # 右侧：任务列表（三栏时间段布局）
        self._create_task_list_view(main_layout)
    
    def _show_calendar_view(self):
        """显示月视图日历 - 在每个日期格子里显示任务"""
        # 创建月视图日历
        self.month_calendar = MonthCalendarView(
            self.content_container,
            on_task_click=self._show_edit_dialog
        )
        self.month_calendar.pack(fill=tk.BOTH, expand=True)
        
        # 如果已有任务数据，立即显示
        if hasattr(self, 'all_tasks'):
            self.month_calendar.update_tasks(self.all_tasks)
    
    def _create_task_list_view(self, parent):
        """创建任务列表视图 - 三栏时间段布局"""
        list_frame = tk.Frame(parent, bg='white', relief=tk.FLAT)
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题栏
        header_frame = tk.Frame(list_frame, bg='white')
        header_frame.pack(fill=tk.X, pady=15, padx=20)
        
        self.list_title = tk.Label(
            header_frame,
            text="今日任务",
            font=get_font('heading', bold=True),
            bg='white',
            fg=UI_COLORS['text_dark']
        )
        self.list_title.pack(side=tk.LEFT)
        
        # 筛选器
        filter_frame = tk.Frame(header_frame, bg='white')
        filter_frame.pack(side=tk.RIGHT)
        
        tk.Label(
            filter_frame,
            text="优先级：",
            font=get_font('small'),
            bg='white',
            fg=UI_COLORS['text_light']
        ).pack(side=tk.LEFT, padx=(0, 5))
        
        self.priority_filter = ttk.Combobox(
            filter_frame,
            values=['全部', 'P0', 'P1', 'P2', 'P3', 'P4', 'P5'],
            state='readonly',
            width=8,
            font=get_font('small')
        )
        self.priority_filter.set('全部')
        self.priority_filter.pack(side=tk.LEFT)
        self.priority_filter.bind('<<ComboboxSelected>>', lambda e: self._refresh_task_list())
        
        # 三栏时间段布局 - 从上到下排列，使用grid确保等高分配
        time_periods_frame = tk.Frame(list_frame, bg='white')
        time_periods_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        
        # 配置grid行权重，确保三行等高
        time_periods_frame.grid_rowconfigure(0, weight=1, uniform='period_row')
        time_periods_frame.grid_rowconfigure(1, weight=1, uniform='period_row')
        time_periods_frame.grid_rowconfigure(2, weight=1, uniform='period_row')
        time_periods_frame.grid_columnconfigure(0, weight=1)
        
        # 创建三个时间段的容器
        self.time_period_containers = {}
        periods = [
            ('morning', '上午 (08:30-11:30)', '#FFF9E6', 0),
            ('noon', '下午 (14:30-17:30)', '#E6F7FF', 1),
            ('evening', '晚上 (19:00-21:30)', '#F0E6FF', 2)
        ]
        
        for period_id, period_name, bg_color, row_idx in periods:
            # 每个时间段的外框 - 使用grid布局，确保等高
            period_frame = tk.Frame(time_periods_frame, bg='white', relief=tk.SOLID, borderwidth=1)
            period_frame.grid(row=row_idx, column=0, sticky='nsew', pady=5)
            
            # 时间段标题
            period_header = tk.Frame(period_frame, bg=bg_color, height=35)
            period_header.pack(fill=tk.X)
            period_header.pack_propagate(False)
            
            period_label = tk.Label(
                period_header,
                text=period_name,
                font=get_font('button', bold=True),
                bg=bg_color,
                fg=UI_COLORS['text_dark']
            )
            period_label.pack(pady=6)
            
            # 滚动区域
            scroll_frame = tk.Frame(period_frame, bg='white')
            scroll_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
            
            # 创建 Canvas 和滚动条
            canvas = tk.Canvas(scroll_frame, bg='white', highlightthickness=0)
            scrollbar = ttk.Scrollbar(scroll_frame, orient=tk.VERTICAL, command=canvas.yview)
            container = tk.Frame(canvas, bg='white')
            
            # 绑定容器大小变化事件，用于重新布局
            def on_container_configure(event, c=canvas, pid=period_id):
                c.configure(scrollregion=c.bbox('all'))
            
            container.bind('<Configure>', on_container_configure)
            
            canvas.create_window((0, 0), window=container, anchor=tk.NW)
            canvas.configure(yscrollcommand=scrollbar.set)
            
            canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
            
            # 绑定鼠标滚轮
            canvas.bind('<Enter>', lambda e, c=canvas: c.bind_all('<MouseWheel>', lambda ev: c.yview_scroll(int(-1 * (ev.delta / 120)), "units")))
            canvas.bind('<Leave>', lambda e, c=canvas: c.unbind_all('<MouseWheel>'))
            
            # 绑定画布大小变化事件，用于自动调整列数
            def on_canvas_resize(event, pid=period_id):
                self._reorganize_tasks_layout(pid)
            
            canvas.bind('<Configure>', on_canvas_resize)
            
            # 保存容器引用
            self.time_period_containers[period_id] = {
                'canvas': canvas,
                'container': container,
                'scrollbar': scrollbar,
                'tasks': []  # 保存任务列表用于重新布局
            }
    
    def _on_calendar_select(self, event):
        """任务视图中的日历选择事件"""
        # 确保calendar对象存在
        if not hasattr(self, 'calendar'):
            return
        
        selected_date = self.calendar.get_date()
        date_obj = datetime.strptime(selected_date, '%Y-%m-%d').date()
        
        # 保存选择的日期
        self.selected_date = date_obj
        
        # 更新任务视图显示（只显示选中日期的任务）
        if hasattr(self, 'all_tasks'):
            self.update_task_list(self.all_tasks)
        
        # 更新统计信息
        if hasattr(self, 'all_tasks') and hasattr(self, 'stats_label'):
            day_tasks = [t for t in self.all_tasks if t.date == date_obj]
            if day_tasks:
                total = len(day_tasks)
                completed = sum(1 for t in day_tasks if t.completed)
                self.stats_label.configure(
                    text=f"{total} 个任务 | {completed} 已完成"
                )
            else:
                self.stats_label.configure(text="这天还没有任务")
        
        # 通知主程序日期选择变化
        if self.on_date_selected:
            self.on_date_selected(date_obj)
    
    def _on_calendar_view_select(self, event):
        """日历视图中的日历选择事件 - 显示任务列表"""
        if not hasattr(self, 'calendar_view_calendar'):
            return
        
        selected_date = self.calendar_view_calendar.get_date()
        date_obj = datetime.strptime(selected_date, '%Y-%m-%d').date()
        
        # 清空任务容器
        if hasattr(self, 'calendar_tasks_container'):
            for widget in self.calendar_tasks_container.winfo_children():
                widget.destroy()
        
        # 更新标题
        if date_obj == datetime.now().date():
            date_str = "今日任务"
        elif date_obj == datetime.now().date() + timedelta(days=1):
            date_str = "明日任务"
        else:
            date_str = f"{date_obj.strftime('%m月%d日')} 任务"
        
        if hasattr(self, 'calendar_tasks_title'):
            self.calendar_tasks_title.configure(text=date_str)
        
        # 获取选中日期的任务
        if hasattr(self, 'all_tasks'):
            day_tasks = [t for t in self.all_tasks if t.date == date_obj]
            day_tasks = sorted(day_tasks, key=lambda t: t.get_priority_value())
            
            if day_tasks:
                # 更新统计信息
                total = len(day_tasks)
                completed = sum(1 for t in day_tasks if t.completed)
                if hasattr(self, 'calendar_view_stats_label'):
                    self.calendar_view_stats_label.configure(
                        text=f"{total} 个任务 | {completed} 已完成"
                    )
                
                # 显示任务列表
                for task in day_tasks:
                    TaskListItem(
                        self.calendar_tasks_container,
                        task,
                        on_complete=self.on_complete_task,
                        on_delete=self.on_delete_task,
                        on_edit=self._show_edit_dialog
                    ).pack(fill=tk.X, padx=10, pady=5)
            else:
                # 显示空状态
                if hasattr(self, 'calendar_view_stats_label'):
                    self.calendar_view_stats_label.configure(text="0 个任务")
                tk.Label(
                    self.calendar_tasks_container,
                    text="✨ 这天还没有任务\n点击「添加任务」开始规划",
                    font=get_font('normal'),
                    bg='white',
                    fg=UI_COLORS['text_light'],
                    justify=tk.CENTER
                ).pack(pady=50)
        
        # 通知主程序日期选择变化
        if self.on_date_selected:
            self.on_date_selected(date_obj)
    
    def _show_add_task_dialog(self):
        """显示添加任务对话框 - 让用户选择添加方式"""
        # 创建选择对话框
        choice_dialog = tk.Toplevel(self.root)
        choice_dialog.title("添加任务")
        choice_dialog.geometry("480x360")  # 增大尺寸确保内容完整显示
        choice_dialog.configure(bg=UI_COLORS['background'])
        choice_dialog.resizable(True, True)
        choice_dialog.minsize(450, 320)  # 设置最小尺寸
        
        # 居中显示
        choice_dialog.transient(self.root)
        choice_dialog.grab_set()
        
        # 标题
        tk.Label(
            choice_dialog,
            text="请选择添加方式",
            font=get_font('subtitle', bold=True),
            bg=UI_COLORS['background'],
            fg=UI_COLORS['text_dark']
        ).pack(pady=20)
        
        # 按钮容器
        buttons_frame = tk.Frame(choice_dialog, bg=UI_COLORS['background'])
        buttons_frame.pack(pady=20, padx=40, fill=tk.BOTH, expand=True)
        
        # 快捷输入按钮
        quick_frame = tk.Frame(buttons_frame, bg='white', relief=tk.SOLID, borderwidth=1)
        quick_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        quick_frame.configure(cursor='hand2')
        
        tk.Label(
            quick_frame,
            text="⚡",
            font=get_font('heading'),
            bg='white'
        ).pack(pady=(15, 5))
        
        tk.Label(
            quick_frame,
            text="快捷输入",
            font=get_font('button', bold=True),
            bg='white',
            fg=UI_COLORS['text_dark']
        ).pack()
        
        tk.Label(
            quick_frame,
            text="一句话描述，AI智能识别",
            font=get_font('small'),
            bg='white',
            fg=UI_COLORS['text_light']
        ).pack(pady=(2, 15))
        
        # 详细表单按钮
        detail_frame = tk.Frame(buttons_frame, bg='white', relief=tk.SOLID, borderwidth=1)
        detail_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        detail_frame.configure(cursor='hand2')
        
        tk.Label(
            detail_frame,
            text="📝",
            font=get_font('heading'),
            bg='white'
        ).pack(pady=(15, 5))
        
        tk.Label(
            detail_frame,
            text="详细表单",
            font=get_font('button', bold=True),
            bg='white',
            fg=UI_COLORS['text_dark']
        ).pack()
        
        tk.Label(
            detail_frame,
            text="逐项填写，精确控制",
            font=get_font('small'),
            bg='white',
            fg=UI_COLORS['text_light']
        ).pack(pady=(2, 15))
        
        # 绑定点击事件
        def show_quick_input():
            choice_dialog.destroy()
            if self.on_add_task:
                QuickTaskInputDialog(self.root, self.on_add_task).show()
        
        def show_detail_form():
            choice_dialog.destroy()
            if self.on_add_task:
                TaskInputDialog(self.root, self.on_add_task).show()
        
        # 为整个框架添加点击事件
        for widget in [quick_frame] + list(quick_frame.winfo_children()):
            widget.bind('<Button-1>', lambda e: show_quick_input())
        
        for widget in [detail_frame] + list(detail_frame.winfo_children()):
            widget.bind('<Button-1>', lambda e: show_detail_form())
        
        # 悬停效果
        def on_enter_quick(e):
            quick_frame.configure(bg=UI_COLORS['hover'])
            for widget in quick_frame.winfo_children():
                widget.configure(bg=UI_COLORS['hover'])
        
        def on_leave_quick(e):
            quick_frame.configure(bg='white')
            for widget in quick_frame.winfo_children():
                widget.configure(bg='white')
        
        def on_enter_detail(e):
            detail_frame.configure(bg=UI_COLORS['hover'])
            for widget in detail_frame.winfo_children():
                widget.configure(bg=UI_COLORS['hover'])
        
        def on_leave_detail(e):
            detail_frame.configure(bg='white')
            for widget in detail_frame.winfo_children():
                widget.configure(bg='white')
        
        quick_frame.bind('<Enter>', on_enter_quick)
        quick_frame.bind('<Leave>', on_leave_quick)
        detail_frame.bind('<Enter>', on_enter_detail)
        detail_frame.bind('<Leave>', on_leave_detail)
    
    def _show_edit_dialog(self, task):
        """显示编辑任务对话框"""
        if self.on_edit_task:
            TaskEditDialog(self.root, task, self.on_edit_task).show()
    
    def update_task_list(self, tasks):
        """更新任务列表 - 三栏时间段布局，支持多列自适应"""
        # 保存所有任务供日历视图使用
        self.all_tasks = tasks
        
        # 如果当前在日历视图，更新月视图日历（显示所有任务）
        if self.current_view == "calendar":
            if hasattr(self, 'month_calendar'):
                self.month_calendar.update_tasks(tasks)
            return
        
        # 在任务视图中，只显示当前选择日期的任务
        if hasattr(self, 'selected_date'):
            tasks = [t for t in tasks if t.date == self.selected_date]
        else:
            # 如果没有选择日期，默认显示今天的任务
            from datetime import date
            today = date.today()
            tasks = [t for t in tasks if t.date == today]
            self.selected_date = today
        
        # 如果没有时间段容器（任务视图未创建），直接返回
        if not hasattr(self, 'time_period_containers'):
            return
        
        # 清空所有时间段的容器和任务列表
        for period_id, period_data in self.time_period_containers.items():
            container = period_data['container']
            for widget in container.winfo_children():
                widget.destroy()
            period_data['tasks'] = []  # 清空任务列表
        
        # 应用优先级过滤
        filter_priority = self.priority_filter.get()
        if filter_priority != '全部':
            tasks = [t for t in tasks if t.priority == filter_priority]
        
        # 按优先级排序
        tasks = sorted(tasks, key=lambda t: t.get_priority_value())
        
        if not tasks:
            # 在下午栏显示空状态
            empty_label = tk.Label(
                self.time_period_containers['noon']['container'],
                text="暂无任务 ✨\n点击「添加任务」开始规划",
                font=get_font('task_name'),
                bg='white',
                fg=UI_COLORS['text_light'],
                justify=tk.CENTER
            )
            empty_label.pack(pady=50)
        else:
            # 根据时间段分配任务
            for task in tasks:
                # 确定任务属于哪个时间段
                periods = self._get_task_periods(task)
                
                # 保存任务到对应时间段的任务列表
                for period in periods:
                    if period in self.time_period_containers:
                        self.time_period_containers[period]['tasks'].append(task)
            
            # 为每个时间段布局任务
            # 延迟布局以确保窗口完全渲染
            self.root.update_idletasks()
            for period_id in self.time_period_containers.keys():
                self._layout_tasks_for_period(period_id)
    
    def _layout_tasks_for_period(self, period_id):
        """为指定时间段布局任务，支持多列显示，窗口较窄时自动切换为垂直布局"""
        period_data = self.time_period_containers[period_id]
        container = period_data['container']
        canvas = period_data['canvas']
        tasks = period_data['tasks']
        
        # 清空现有widget
        for widget in container.winfo_children():
            widget.destroy()
        
        if not tasks:
            return
        
        # 获取画布宽度
        canvas.update_idletasks()  # 强制更新以获取真实宽度
        canvas_width = canvas.winfo_width()
        
        # 如果画布还未初始化，估算宽度
        if canvas_width <= 1:
            # 使用窗口宽度的估算值
            window_width = self.root.winfo_width()
            if window_width > 1:
                canvas_width = int(window_width * 0.6)  # 任务列表占60%
            else:
                canvas_width = 700  # 默认700宽，可以显示2列
        
        # 关键修改：根据宽度智能计算列数
        # 窗口较窄时（< 500px）强制单列垂直布局
        # 中等宽度（500-800px）使用2列
        # 宽窗口（> 800px）使用3列
        if canvas_width < 500:
            num_columns = 1  # 窄窗口：垂直布局（从上往下）
        elif canvas_width < 800:
            num_columns = 2  # 中等宽度：2列
        else:
            # 宽窗口：动态计算（每列最小宽度300px）
            min_column_width = 300
            num_columns = min(3, max(1, canvas_width // min_column_width))  # 最多3列
        
        # 创建列容器
        columns = []
        for i in range(num_columns):
            col_frame = tk.Frame(container, bg='white')
            col_frame.grid(row=0, column=i, sticky='nsew', padx=3)
            container.grid_columnconfigure(i, weight=1, uniform='column')
            columns.append(col_frame)
        
        # 分配任务到各列（轮流分配以平衡高度）
        for idx, task in enumerate(tasks):
            col_idx = idx % num_columns
            item = TaskListItem(
                columns[col_idx],
                task,
                on_complete=self.on_complete_task,
                on_delete=self.on_delete_task,
                on_edit=self._show_edit_dialog  # 编辑回调
            )
            item.pack(fill=tk.X, pady=3, padx=2)
    
    def _reorganize_tasks_layout(self, period_id):
        """当窗口大小改变时重新组织任务布局"""
        if period_id in self.time_period_containers:
            # 延迟执行以避免频繁重绘
            if hasattr(self, '_reorganize_timer'):
                self.root.after_cancel(self._reorganize_timer)
            self._reorganize_timer = self.root.after(100, lambda: self._layout_tasks_for_period(period_id))
    
    def _get_task_periods(self, task):
        """根据任务时间确定所属时间段
        返回: ['morning'], ['noon'], ['evening'] 或 ['morning', 'noon', 'evening']
        """
        # 全天任务显示在所有时间段
        if task.is_all_day:
            return ['morning', 'noon', 'evening']
        
        # 如果有具体时间,根据时间分配
        if task.start and isinstance(task.start, datetime):
            hour = task.start.hour
            
            # 时间段划分:
            # 上午: 6:00-11:59
            # 中午: 12:00-17:59
            # 晚上: 18:00-23:59, 0:00-5:59
            if 8 <= hour < 11:
                return ['morning']
            elif 14 <= hour < 18:
                return ['noon']
            else:  # 18-23 和 0-5
                return ['evening']
        
        # 没有时间信息,显示在所有时间段
        return ['morning', 'noon', 'evening']
    
    def update_stats(self, total, completed):
        """更新统计信息"""
        stats_text = f"共 {total} 个任务 · 已完成 {completed} 个"
        self.stats_label.configure(text=stats_text)
    
    def update_list_title(self, date_str):
        """更新列表标题"""
        self.list_title.configure(text=f"{date_str} 的任务")
    
    def _refresh_task_list(self):
        """刷新任务列表"""
        if self.on_refresh:
            self.on_refresh()
    
    def _toggle_console(self):
        """切换控制台窗口显示/隐藏"""
        import ctypes
        import sys
        
        # 获取控制台窗口句柄
        kernel32 = ctypes.windll.kernel32
        user32 = ctypes.windll.user32
        
        # 获取当前控制台窗口
        hwnd = kernel32.GetConsoleWindow()
        
        if hwnd:
            if self.console_var.get():
                # 显示控制台
                user32.ShowWindow(hwnd, 1)  # SW_SHOWNORMAL
                print("✓ 控制台窗口已显示")
            else:
                # 隐藏控制台
                user32.ShowWindow(hwnd, 0)  # SW_HIDE
        else:
            # 如果没有控制台窗口（使用 pythonw.exe 启动）
            if self.console_var.get():
                # 分配一个新的控制台
                kernel32.AllocConsole()
                # 重定向标准输出
                sys.stdout = open('CONOUT$', 'w')
                sys.stderr = open('CONOUT$', 'w')
                print("✓ 控制台窗口已创建")
                print("="*50)
                print("AI 任务规划器 - 调试控制台")
                print("="*50)
            else:
                # 无法隐藏不存在的控制台
                pass
    
    def run(self):
        """运行应用"""
        self.root.mainloop()
    
    def show_message(self, title, message, type='info'):
        """显示消息"""
        if type == 'info':
            messagebox.showinfo(title, message)
        elif type == 'warning':
            messagebox.showwarning(title, message)
        elif type == 'error':
            messagebox.showerror(title, message)
