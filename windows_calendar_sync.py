"""
Windows 日历同步模块
自动将任务同步到 Windows 日历应用
"""
import os
import shutil
from pathlib import Path
from config import ICAL_OUTPUT_PATH

class WindowsCalendarSync:
    """Windows 日历本地同步"""
    
    def __init__(self):
        # Windows 日历的 iCalendar 文件路径
        # Windows 10/11 的日历应用会读取这个位置
        self.appdata = os.getenv('LOCALAPPDATA')
        
        # Windows 日历可能的路径
        self.calendar_paths = [
            # Windows 10/11 日历和邮件应用
            Path(self.appdata) / "Packages" / "microsoft.windowscommunicationsapps_8wekyb3d8bbwe" / "LocalState" / "LiveComm",
            # 备用路径：用户文档中的日历文件夹
            Path.home() / "Documents" / "日历",
            Path.home() / "Documents" / "Calendar",
        ]
        
        self.target_filename = "AI任务待办.ics"
        self.source_file = ICAL_OUTPUT_PATH
        
    def find_calendar_folder(self):
        """查找 Windows 日历文件夹"""
        for path in self.calendar_paths:
            if path.exists():
                return path
        return None
    
    def sync_to_windows_calendar(self):
        """同步 ICS 文件到 Windows 日历"""
        try:
            # 确保源文件存在
            if not os.path.exists(self.source_file):
                return False, f"源文件不存在: {self.source_file}"
            
            # 查找日历文件夹
            calendar_folder = self.find_calendar_folder()
            
            use_fallback = False
            if not calendar_folder:
                # 如果找不到，创建一个备用文件夹
                calendar_folder = Path.home() / "Documents" / "AI日历同步"
                calendar_folder.mkdir(parents=True, exist_ok=True)
                use_fallback = True
            
            # 复制文件到目标路径
            target_path = calendar_folder / self.target_filename
            shutil.copy2(self.source_file, target_path)
            
            if use_fallback:
                return True, (
                    f"✓ 已保存到: {target_path}\n\n"
                    f"未找到 Windows 日历文件夹，使用备用位置\n\n"
                    f"📌 订阅方法：\n"
                    f"1. 打开 Windows 日历应用\n"
                    f"2. 设置 → 管理账户 → 添加账户 → iCalendar\n"
                    f"3. 输入地址：file:///{target_path}\n"
                )
            else:
                return True, f"已同步到 Windows 日历: {target_path}"
            
        except Exception as e:
            return False, f"同步失败: {str(e)}"
    
    def get_subscription_url(self):
        """获取可用于订阅的 URL"""
        try:
            from gist_sync import GistSync
            gist = GistSync()
            
            if gist.has_gist_id():
                raw_url = gist.get_raw_url()
                return raw_url
        except Exception as e:
            # 导入失败或没有配置 Gist
            pass
        
        # 如果没有 Gist，返回本地文件路径
        calendar_folder = self.find_calendar_folder()
        if calendar_folder:
            local_path = calendar_folder / self.target_filename
            return f"file:///{local_path}"
        
        return None
    
    def show_setup_instructions(self):
        """显示设置说明"""
        subscription_url = self.get_subscription_url()
        
        instructions = """
╔══════════════════════════════════════════════════════════════╗
║          Windows 日历同步设置指南                              ║
╚══════════════════════════════════════════════════════════════╝

方法 1：从互联网订阅（推荐，支持跨设备）
────────────────────────────────────────────────────────
1. 打开 Windows「日历」应用
2. 点击左下角 设置
3. 选择「管理账户」
4. 点击「添加账户」
5. 选择「iCalendar」
6. 输入订阅地址：
"""
        
        if subscription_url and subscription_url.startswith('http'):
            instructions += f"\n   {subscription_url}\n"
        else:
            instructions += "\n   请先配置 GitHub Gist（见 config.py）\n"
        
        instructions += """
7. 点击「登录」
8. 等待同步完成

方法 2：本地文件同步（无需网络）
────────────────────────────────────────────────────────
程序会自动生成 tasks.ics 文件，您可以：

1. 打开文件资源管理器
2. 导航到项目文件夹
3. 双击 tasks.ics 文件
4. 选择「导入到 Windows 日历」

注意：本地文件导入后不会自动更新，每次任务变化需重新导入

推荐使用方法 1（互联网订阅），可以自动同步更新！
"""
        
        return instructions


def sync_to_windows():
    """便捷函数：同步到 Windows 日历"""
    syncer = WindowsCalendarSync()
    success, message = syncer.sync_to_windows_calendar()
    print(message)
    
    if not success:
        print("\n" + syncer.show_setup_instructions())
    
    return success


if __name__ == "__main__":
    # 测试同步
    sync_to_windows()
