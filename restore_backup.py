"""
恢复任务列表备份
"""
import os
import json
import shutil
from datetime import datetime

def validate_backup(task_list_dir):
    """验证备份是否有效"""
    if not os.path.exists(task_list_dir):
        return False, "目录不存在"
    
    json_file = os.path.join(task_list_dir, 'tasks.json')
    if not os.path.exists(json_file):
        return False, "缺少tasks.json"
    
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            tasks = json.load(f)
        
        if not isinstance(tasks, list):
            return False, "JSON格式错误"
        
        # 检查必要字段
        for task in tasks:
            if not all(key in task for key in ['uid', 'summary', 'date']):
                return False, "任务缺少必要字段"
        
        return True, len(tasks)
    
    except json.JSONDecodeError as e:
        return False, f"JSON解析错误: {str(e)[:30]}"
    except Exception as e:
        return False, str(e)[:30]

def list_backups():
    """列出所有有效备份"""
    backup_files = []
    backup_dirs = []
    invalid_backups = []
    
    # 查找备份文件
    for file in os.listdir('.'):
        if file.startswith('tasks_backup_') and file.endswith('.ics'):
            backup_files.append(file)
        elif file.startswith('task_list_backup_') or file.startswith('task_list_before_restore_'):
            # 验证备份
            is_valid, result = validate_backup(file)
            if is_valid:
                backup_dirs.append((file, result))  # (目录名, 任务数)
            else:
                invalid_backups.append((file, result))  # 记录无效备份
    
    # 清理无效备份
    if invalid_backups:
        print(f"\n发现 {len(invalid_backups)} 个损坏的备份，正在删除...")
        for backup_dir, reason in invalid_backups:
            try:
                shutil.rmtree(backup_dir)
                print(f"✓ 已删除损坏备份: {backup_dir} ({reason})")
            except Exception as e:
                print(f"✗ 删除失败 {backup_dir}: {e}")
        print()
    
    # 按时间排序
    backup_files.sort(reverse=True)
    backup_dirs.sort(reverse=True, key=lambda x: x[0])
    
    return backup_files, backup_dirs

def restore_backup(ics_file, task_list_dir):
    """恢复备份"""
    try:
        # 备份当前文件（以防万一）
        if os.path.exists('tasks.ics'):
            shutil.copy('tasks.ics', f'tasks_before_restore_{datetime.now().strftime("%Y%m%d_%H%M%S")}.ics')
        
        if os.path.exists('task_list'):
            shutil.copytree('task_list', f'task_list_before_restore_{datetime.now().strftime("%Y%m%d_%H%M%S")}')
        
        # 恢复备份
        if ics_file and os.path.exists(ics_file):
            shutil.copy(ics_file, 'tasks.ics')
            print(f"✓ 已恢复 iCal 文件: {ics_file}")
        
        if task_list_dir and os.path.exists(task_list_dir):
            if os.path.exists('task_list'):
                shutil.rmtree('task_list')
            shutil.copytree(task_list_dir, 'task_list')
            print(f"✓ 已恢复任务列表: {task_list_dir}")
        
        print("\n✓ 恢复完成！")
        return True
        
    except Exception as e:
        print(f"✗ 恢复失败: {e}")
        return False

def main():
    print("=" * 70)
    print("任务列表备份恢复工具")
    print("=" * 70)
    
    ics_files, task_dirs = list_backups()
    
    if not ics_files and not task_dirs:
        print("\n未找到有效备份文件")
        return
    
    print("\n可用的有效备份：")
    print("-" * 70)
    
    backups = []
    for i, ((task_dir, task_count), ics) in enumerate(zip(task_dirs, ics_files), 1):
        # 从文件名提取时间戳
        timestamp = ics.replace('tasks_backup_', '').replace('.ics', '')
        try:
            dt = datetime.strptime(timestamp, '%Y%m%d_%H%M%S')
            time_str = dt.strftime('%Y-%m-%d %H:%M:%S')
        except:
            time_str = timestamp
        
        print(f"{i}. {time_str} ({task_count}个任务)")
        print(f"   iCal: {ics}")
        print(f"   任务: {task_dir}")
        print()
        
        backups.append((ics, task_dir))
    
    # 选择备份
    try:
        choice = input("请选择要恢复的备份（输入编号，0取消）: ").strip()
        choice = int(choice)
        
        if choice == 0:
            print("已取消")
            return
        
        if 1 <= choice <= len(backups):
            ics_file, task_dir = backups[choice - 1]
            
            confirm = input(f"\n确认恢复备份 {choice}？这将覆盖当前数据。(y/n): ").strip().lower()
            
            if confirm == 'y':
                restore_backup(ics_file, task_dir)
            else:
                print("已取消")
        else:
            print("无效的选择")
            
    except ValueError:
        print("无效的输入")
    except KeyboardInterrupt:
        print("\n已取消")

if __name__ == "__main__":
    main()
