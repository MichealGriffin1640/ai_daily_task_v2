"""
清理损坏的备份工具
"""
import os
import json
import shutil

def cleanup_backups():
    """清理所有损坏的备份"""
    print("=" * 70)
    print("备份清理工具")
    print("=" * 70)
    print()
    
    valid_backups = []
    invalid_backups = []
    
    # 检查所有备份目录
    for item in os.listdir('.'):
        if item.startswith('task_list_backup_') or item.startswith('task_list_before_restore_'):
            json_file = os.path.join(item, 'tasks.json')
            
            # 检查是否存在 JSON 文件
            if not os.path.exists(json_file):
                invalid_backups.append((item, "缺少tasks.json"))
                continue
            
            # 验证 JSON 格式
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    tasks = json.load(f)
                
                # 检查数据结构
                if not isinstance(tasks, list):
                    invalid_backups.append((item, "JSON格式错误"))
                    continue
                
                # 检查必要字段
                missing_fields = 0
                for task in tasks:
                    if not all(key in task for key in ['uid', 'summary', 'date']):
                        missing_fields += 1
                
                if missing_fields > 0:
                    invalid_backups.append((item, f"{missing_fields}个任务缺少字段"))
                else:
                    valid_backups.append((item, len(tasks)))
            
            except json.JSONDecodeError as e:
                invalid_backups.append((item, f"JSON解析错误: {str(e)[:30]}"))
            except Exception as e:
                invalid_backups.append((item, str(e)[:30]))
    
    # 显示结果
    print(f"✓ 有效备份: {len(valid_backups)} 个")
    for backup, count in valid_backups:
        print(f"  - {backup}: {count}个任务")
    
    print()
    print(f"✗ 损坏备份: {len(invalid_backups)} 个")
    for backup, reason in invalid_backups:
        print(f"  - {backup}: {reason}")
    
    # 询问是否删除
    if invalid_backups:
        print()
        confirm = input(f"是否删除 {len(invalid_backups)} 个损坏的备份? (y/n): ").strip().lower()
        
        if confirm == 'y':
            deleted = 0
            for backup, reason in invalid_backups:
                try:
                    shutil.rmtree(backup)
                    print(f"✓ 已删除: {backup}")
                    deleted += 1
                except Exception as e:
                    print(f"✗ 删除失败 {backup}: {e}")
            
            print()
            print(f"✓ 已删除 {deleted} 个损坏的备份")
        else:
            print("已取消")
    else:
        print()
        print("✓ 所有备份都是有效的，无需清理")
    
    print()
    print("=" * 70)

if __name__ == "__main__":
    try:
        cleanup_backups()
    except KeyboardInterrupt:
        print("\n\n已取消")
    except Exception as e:
        print(f"\n错误: {e}")
    
    input("\n按任意键退出...")
