"""
任务拆分工具
根据工作时段自动拆分跨时段任务
"""
from datetime import datetime, date, timedelta
from typing import List, Dict, Tuple, Optional
from config import WORK_SEGMENTS

def get_segment_info(hour: int, minute: int) -> Optional[str]:
    """
    根据时间判断属于哪个工作时段
    返回: 'MORNING', 'AFTERNOON', 'EVENING' 或 None
    """
    time_minutes = hour * 60 + minute
    
    for segment_key, segment in WORK_SEGMENTS.items():
        start_h, start_m = segment['start']
        end_h, end_m = segment['end']
        
        start_minutes = start_h * 60 + start_m
        end_minutes = end_h * 60 + end_m
        
        if start_minutes <= time_minutes < end_minutes:
            return segment_key
    
    return None

def time_to_minutes(hour: int, minute: int) -> int:
    """将时间转换为分钟数"""
    return hour * 60 + minute

def minutes_to_time(minutes: int) -> Tuple[int, int]:
    """将分钟数转换为时间"""
    return minutes // 60, minutes % 60

def calculate_task_segments(start_time: str, duration_hours: float) -> List[Dict]:
    """
    计算任务需要拆分的时段
    
    Args:
        start_time: 开始时间 "HH:MM"
        duration_hours: 持续时间（小时）
    
    Returns:
        List[Dict]: [
            {
                'segment': 'MORNING' | 'AFTERNOON' | 'EVENING',
                'start_time': 'HH:MM',
                'duration': float  # 小时
            },
            ...
        ]
    """
    # 解析开始时间
    start_h, start_m = map(int, start_time.split(':'))
    start_minutes = time_to_minutes(start_h, start_m)
    
    # 计算结束时间
    end_minutes = start_minutes + int(duration_hours * 60)
    
    # 获取所有工作时段边界（按时间顺序）
    segment_boundaries = []
    for segment_key, segment in WORK_SEGMENTS.items():
        start_h, start_m = segment['start']
        end_h, end_m = segment['end']
        segment_boundaries.append({
            'key': segment_key,
            'name': segment['name'],
            'start': time_to_minutes(start_h, start_m),
            'end': time_to_minutes(end_h, end_m)
        })
    
    # 按开始时间排序
    segment_boundaries.sort(key=lambda x: x['start'])
    
    # 分割任务
    segments = []
    current_time = start_minutes
    
    while current_time < end_minutes:
        # 找到当前时间所在的工作时段
        current_segment = None
        for seg in segment_boundaries:
            if seg['start'] <= current_time < seg['end']:
                current_segment = seg
                break
        
        if current_segment:
            # 在工作时段内
            segment_end = min(current_segment['end'], end_minutes)
            duration_minutes = segment_end - current_time
            
            h, m = minutes_to_time(current_time)
            segments.append({
                'segment': current_segment['key'],
                'segment_name': current_segment['name'],
                'start_time': f"{h:02d}:{m:02d}",
                'duration': duration_minutes / 60.0
            })
            
            current_time = segment_end
        else:
            # 不在工作时段内，跳到下一个工作时段
            next_segment = None
            for seg in segment_boundaries:
                if seg['start'] > current_time:
                    next_segment = seg
                    break
            
            if next_segment:
                current_time = next_segment['start']
            else:
                # 没有下一个时段了，结束
                break
    
    return segments

def should_split_task(start_time: str, duration_hours: float) -> Tuple[bool, List[Dict]]:
    """
    判断任务是否需要拆分
    
    Returns:
        (需要拆分, 拆分后的时段列表)
    """
    if not duration_hours or duration_hours <= 0:
        return False, []
    
    segments = calculate_task_segments(start_time, duration_hours)
    
    # 如果拆分成多个时段，则需要拆分
    needs_split = len(segments) > 1
    
    return needs_split, segments

def format_split_warning(segments: List[Dict]) -> str:
    """
    格式化拆分警告信息
    
    Returns:
        警告文本
    """
    segment_count = len(segments)
    segment_names = [seg['segment_name'] for seg in segments]
    
    warning = f"任务持续时间较长，已自动拆分为 {segment_count} 个时段：\n"
    
    for i, seg in enumerate(segments, 1):
        warning += f"  {i}. {seg['segment_name']}: {seg['start_time']} ({seg['duration']:.1f}小时)\n"
    
    return warning

# 测试代码
if __name__ == "__main__":
    print("=== 任务拆分工具测试 ===\n")
    
    # 测试用例
    test_cases = [
        ("09:00", 2.0, "上午时段内，不需要拆分"),
        ("11:00", 4.0, "跨上午和下午，需要拆分"),
        ("14:00", 5.0, "跨下午和晚上，需要拆分"),
        ("10:00", 8.0, "跨三个时段，需要拆分"),
    ]
    
    for start_time, duration, description in test_cases:
        print(f"测试: {description}")
        print(f"  开始时间: {start_time}, 持续: {duration}小时")
        
        needs_split, segments = should_split_task(start_time, duration)
        
        if needs_split:
            print(f"  ✓ 需要拆分为 {len(segments)} 个时段:")
            for i, seg in enumerate(segments, 1):
                print(f"    {i}. {seg['segment_name']}: {seg['start_time']} ({seg['duration']:.1f}h)")
            print(f"\n{format_split_warning(segments)}")
        else:
            print(f"  ✗ 不需要拆分")
        
        print()
