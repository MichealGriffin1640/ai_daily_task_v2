"""
AI 智能解析模块
支持 Google Gemini API 和本地 Ollama
支持识别：时间、任务名、重要程度
预留多步任务识别接口
"""

import json
import re
from datetime import datetime, timedelta, date
from typing import Dict, List, Optional, Tuple
import requests
from config import (
    AI_PROVIDER, 
    GEMINI_API_KEY, 
    OLLAMA_BASE_URL, 
    OLLAMA_MODEL, 
    OLLAMA_TIMEOUT,
    PRIORITY_LEVELS
)


class OllamaAIParser:
    """Ollama 本地 AI 解析器"""
    
    def __init__(self, base_url: str = "", model: str = ""):
        """
        初始化 Ollama AI 解析器
        Args:
            base_url: Ollama 服务地址，如果为空则从config读取
            model: 模型名称，如果为空则从config读取
        """
        self.base_url = base_url or OLLAMA_BASE_URL
        self.model = model or OLLAMA_MODEL
        self.timeout = OLLAMA_TIMEOUT
        self.enabled = self._check_ollama_available()
        
        # 用于回退的规则解析器
        self.rule_parser = RuleBasedParser()
    
    def _check_ollama_available(self) -> bool:
        """检查Ollama服务是否可用"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                models = response.json().get('models', [])
                model_names = [m['name'] for m in models]
                if self.model in model_names:
                    print(f"[Ollama] ✓ 服务可用，模型: {self.model}")
                    return True
                else:
                    print(f"[Ollama] ✗ 模型 {self.model} 不存在")
                    print(f"[Ollama] 可用模型: {', '.join(model_names)}")
                    return False
            return False
        except Exception as e:
            print(f"[Ollama] ✗ 服务不可用: {e}")
            return False
    
    def parse_task_input(self, user_input: str) -> Dict:
        """
        解析用户输入，提取任务信息
        
        Args:
            user_input: 用户输入的文本，如 "明天下午3点开会，重要"
        
        Returns:
            Dict: {
                'tasks': [  # 支持多个任务
                    {
                        'summary': str,           # 任务名称
                        'date': date,             # 日期
                        'time': str,              # 时间 (HH:MM)
                        'priority': str,          # 优先级 P0-P5
                        'description': str,       # 描述
                        'is_all_day': bool,       # 是否全天
                        'duration': float,        # 持续时间（小时）
                    }
                ],
                'method': str,  # 'ollama' 或 'rule'
                'confidence': float  # AI置信度 0-1
            }
        """
        if not self.enabled:
            print("[Ollama] 服务未启用，使用规则解析")
            return self.rule_parser.parse(user_input)
        
        try:
            result = self._call_ollama_api(user_input)
            return result
        except Exception as e:
            print(f"[Ollama] API 调用失败: {e}")
            print("[Ollama] 回退到规则解析")
            return self.rule_parser.parse(user_input)
    
    def _call_ollama_api(self, user_input: str) -> Dict:
        """调用 Ollama API 进行解析"""
        
        # 构建提示词
        prompt = self._build_prompt(user_input)
        
        # 构建请求
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.1,  # 降低随机性
                "top_k": 1,
                "top_p": 0.9,
                "num_predict": 500,  # 限制输出长度
            },
            "system": "你是一个任务解析助手。只返回JSON格式数据，不要输出思考过程。"
        }
        
        # 发送请求
        url = f"{self.base_url}/api/generate"
        response = requests.post(url, json=payload, timeout=self.timeout)
        response.raise_for_status()
        
        # 解析响应
        result = response.json()
        
        if 'response' in result:
            text = result['response']
            return self._parse_ollama_response(text, user_input)
        
        raise ValueError("Ollama API 返回格式错误")
    
    def _build_prompt(self, user_input: str) -> str:
        """构建发送给 Ollama 的提示词"""
        
        today = date.today()
        tomorrow = today + timedelta(days=1)
        
        # 计算本周和下周的日期
        weekday_names = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
        current_weekday = today.weekday()  # 0=周一, 6=周日
        
        # 本周剩余日期
        this_week_dates = {}
        for i in range(7):
            target_day = today + timedelta(days=(i - current_weekday))
            day_name = weekday_names[i]
            this_week_dates[day_name] = target_day.strftime('%Y-%m-%d')
        
        # 下周日期
        next_week_dates = {}
        for i in range(7):
            target_day = today + timedelta(days=(7 + i - current_weekday))
            day_name = weekday_names[i]
            next_week_dates[day_name] = target_day.strftime('%Y-%m-%d')
        
        # 下下周日期
        next_next_week_dates = {}
        for i in range(7):
            target_day = today + timedelta(days=(14 + i - current_weekday))
            day_name = weekday_names[i]
            next_next_week_dates[day_name] = target_day.strftime('%Y-%m-%d')
        
        prompt = f"""你是任务解析助手。**只返回JSON，不要有任何解释或思考过程**。

**重要日期信息：**
- 今天是：{today.strftime('%Y-%m-%d')} ({weekday_names[current_weekday]})
- 明天是：{tomorrow.strftime('%Y-%m-%d')} ({weekday_names[(current_weekday + 1) % 7]})

**本周日期：**
{chr(10).join([f'- {day}: {date_str}' for day, date_str in this_week_dates.items()])}

**下周日期：**
{chr(10).join([f'- 下{day}: {date_str}' for day, date_str in next_week_dates.items()])}

**下下周日期：**
{chr(10).join([f'- 下下{day}: {date_str}' for day, date_str in next_next_week_dates.items()])}

用户输入：{user_input}

**日期识别规则：**
- "今天"、"今晚"、"今天上午"、"今天下午"、"今天晚上" → {today.strftime('%Y-%m-%d')}
- "明天"、"明早"、"明天上午"、"明天下午"、"明天晚上" → {tomorrow.strftime('%Y-%m-%d')}
- "后天" → {(today + timedelta(days=2)).strftime('%Y-%m-%d')}
- "周一"到"周日" → 根据上述本周日期表
- "下周一"到"下周日" → 根据上述下周日期表
- "下下周一"到"下下周日" → 根据上述下下周日期表
- 只有时间没说日期（如"七点"、"下午3点"） → {today.strftime('%Y-%m-%d')}

**优先级识别规则（严格匹配关键词）：**
P0级（最高）- 关键词："紧急"、"立即"、"马上"、"最高优先"、"非常紧急"、"必须"、"火烧眉毛"
P1级（很高）- 关键词："最重要"、"很重要"、"非常重要"、"重要"、"尽快"、"高优先"
P2级（较高）- 关键词："比较重要"、"中高优先"、"挺重要"
P3级（中等）- 关键词："一般"、"普通"、"正常"、"中等优先" 或 **没有提到优先级**
P4级（较低）- 关键词："不急"、"低优先"、"慢慢来"、"不着急"
P5级（最低）- 关键词："有空再做"、"最低优先"、"可选"、"无所谓"、"随便"

**时间段识别规则：**
- "上午整段"、"整个上午"、"整上午" → time: "08:30", duration: 3.0 (8:30-11:30)
- "下午整段"、"整个下午"、"整下午" → time: "14:30", duration: 3.0 (14:30-17:30)
- "晚上整段"、"整个晚上"、"整晚上" → time: "19:00", duration: 2.5 (19:00-21:30)
- "整天"、"全天"、"一整天"（但不包含任何工作时段关键词） → is_all_day: true

**特殊时间段识别（需要拆分为多个任务）：**
当用户说以下关键词时，应该返回**两个任务**（上午+下午）：
- "白天"、"白天整段"、"整个白天"
- "工作时间"、"工作日时间"
- "上午下午"、"上午和下午"、"上午下午都"
- "一整天工作"、"一天工作"

拆分规则：
1. 第一个任务：上午时段 (time: "08:30", duration: 3.0, description加上"- 上午时段")
2. 第二个任务：下午时段 (time: "14:30", duration: 3.0, description加上"- 下午时段")
任务名称、日期、优先级都相同

提取信息：
1. summary - 任务名称
2. date - YYYY-MM-DD格式（严格按照上述规则）
3. time - HH:MM格式或null
4. priority - **必须严格按照上述关键词匹配**，默认P3
5. is_all_day - true/false
6. duration - 小时数或null
7. description - 详细描述

多任务请返回数组。

示例1（最重要）：
输入："明天下午3点开会，最重要"
输出：
{{
  "tasks": [
    {{
      "summary": "开会",
      "date": "{tomorrow.strftime('%Y-%m-%d')}",
      "time": "15:00",
      "priority": "P1",
      "is_all_day": false,
      "duration": null,
      "description": "最重要的会议"
    }}
  ],
  "confidence": 0.95
}}

示例2（紧急）：
输入："今晚7点紧急会议"
输出：
{{
  "tasks": [
    {{
      "summary": "紧急会议",
      "date": "{today.strftime('%Y-%m-%d')}",
      "time": "19:00",
      "priority": "P0",
      "is_all_day": false,
      "duration": null,
      "description": "紧急会议"
    }}
  ],
  "confidence": 0.95
}}

示例3（整段时间）：
输入："明天下午整段写代码"
输出：
{{
  "tasks": [
    {{
      "summary": "写代码",
      "date": "{tomorrow.strftime('%Y-%m-%d')}",
      "time": "14:30",
      "priority": "P3",
      "is_all_day": false,
      "duration": 3.0,
      "description": "下午整段时间写代码"
    }}
  ],
  "confidence": 0.95
}}

示例4（白天/工作时间 - 多任务）：
输入："明天白天写代码"
输出：
{{
  "tasks": [
    {{
      "summary": "写代码",
      "date": "{tomorrow.strftime('%Y-%m-%d')}",
      "time": "08:30",
      "priority": "P3",
      "is_all_day": false,
      "duration": 3.0,
      "description": "写代码 - 上午时段"
    }},
    {{
      "summary": "写代码",
      "date": "{tomorrow.strftime('%Y-%m-%d')}",
      "time": "14:30",
      "priority": "P3",
      "is_all_day": false,
      "duration": 3.0,
      "description": "写代码 - 下午时段"
    }}
  ],
  "confidence": 0.95
}}

示例5（上午下午都 - 多任务）：
输入："后天上午下午都要开会"
输出：
{{
  "tasks": [
    {{
      "summary": "开会",
      "date": "{(today + timedelta(days=2)).strftime('%Y-%m-%d')}",
      "time": "08:30",
      "priority": "P3",
      "is_all_day": false,
      "duration": 3.0,
      "description": "开会 - 上午时段"
    }},
    {{
      "summary": "开会",
      "date": "{(today + timedelta(days=2)).strftime('%Y-%m-%d')}",
      "time": "14:30",
      "priority": "P3",
      "is_all_day": false,
      "duration": 3.0,
      "description": "开会 - 下午时段"
    }}
  ],
  "confidence": 0.95
}}

示例6（工作时间 - 多任务）：
输入："今天工作时间整理文档 P1"
输出：
{{
  "tasks": [
    {{
      "summary": "整理文档",
      "date": "{today.strftime('%Y-%m-%d')}",
      "time": "08:30",
      "priority": "P1",
      "is_all_day": false,
      "duration": 3.0,
      "description": "整理文档 - 上午时段"
    }},
    {{
      "summary": "整理文档",
      "date": "{today.strftime('%Y-%m-%d')}",
      "time": "14:30",
      "priority": "P1",
      "is_all_day": false,
      "duration": 3.0,
      "description": "整理文档 - 下午时段"
    }}
  ],
  "confidence": 0.95
}}

示例7（普通单任务）：
输入："今天晚上七点到九点"
输出：
{{
  "tasks": [
    {{
      "summary": "任务",
      "date": "{today.strftime('%Y-%m-%d')}",
      "time": "19:00",
      "priority": "P3",
      "is_all_day": false,
      "duration": 2.0,
      "description": ""
    }}
  ],
  "confidence": 0.95
}}

现在解析，只返回JSON："""
        
        return prompt
    
    def _parse_ollama_response(self, response_text: str, original_input: str) -> Dict:
        """解析 Ollama 的响应文本"""
        
        try:
            # 移除可能的 <think> 标签内容（某些模型会输出思考过程）
            cleaned_text = re.sub(r'<think>[\s\S]*?</think>', '', response_text)
            cleaned_text = cleaned_text.strip()
            
            # 提取JSON部分
            json_match = re.search(r'\{[\s\S]*\}', cleaned_text)
            if json_match:
                json_text = json_match.group(0)
            else:
                # 尝试直接解析
                json_text = cleaned_text
            
            # 解析JSON
            data = json.loads(json_text)
            
            # 转换日期格式 + 修正优先级 + 修正整段时间 + 修正周几日期
            if 'tasks' in data:
                for task in data['tasks']:
                    # 先尝试用关键词解析周几日期
                    weekday_date = self._parse_weekday_date(original_input)
                    if weekday_date:
                        task['date'] = datetime.strptime(weekday_date, '%Y-%m-%d').date()
                    elif 'date' in task and task['date']:
                        task['date'] = datetime.strptime(task['date'], '%Y-%m-%d').date()
                    
                    # 使用关键词强制修正优先级（弥补小模型识别不准的问题）
                    corrected_priority = self._correct_priority_by_keywords(original_input)
                    if corrected_priority:
                        task['priority'] = corrected_priority
                    
                    # 使用关键词强制修正整段时间（弥补小模型识别不准的问题）
                    time_segment = self._detect_time_segment(original_input)
                    if time_segment:
                        task['time'] = time_segment['time']
                        task['duration'] = time_segment['duration']
                        task['is_all_day'] = False
            
            return {
                'tasks': data.get('tasks', []),
                'method': 'ollama',
                'confidence': data.get('confidence', 0.8)
            }
            
        except Exception as e:
            print(f"[Ollama] 解析响应失败: {e}")
            print(f"[Ollama] 响应内容: {response_text[:500]}")
            # 回退到规则解析
            return self.rule_parser.parse(original_input)
    
    def _correct_priority_by_keywords(self, text: str) -> Optional[str]:
        """
        根据关键词强制修正优先级
        返回 None 表示没有匹配到关键词，使用模型的判断
        """
        text_lower = text.lower()
        
        # 首先检查是否直接包含优先级代码（如 "P0"、"p1" 等）
        priority_codes = ['p0', 'p1', 'p2', 'p3', 'p4', 'p5']
        for code in priority_codes:
            if code in text_lower:
                return code.upper()
        
        # P0 - 最高优先级（按优先级从高到低检查）
        p0_keywords = ['紧急', '立即', '马上', '最高优先', '非常紧急', '必须', '火烧眉毛', '刻不容缓', '重要级p0', '优先级p0']
        for keyword in p0_keywords:
            if keyword in text_lower:
                return 'P0'
        
        # P1 - 很重要
        p1_keywords = ['最重要', '很重要', '非常重要', '特别重要', '尽快', '高优先', '极其重要', '重要级p1', '优先级p1']
        for keyword in p1_keywords:
            if keyword in text_lower:
                return 'P1'
        
        # P2 - 比较重要
        p2_keywords = ['比较重要', '中高优先', '挺重要', '较重要', '重要级p2', '优先级p2']
        for keyword in p2_keywords:
            if keyword in text_lower:
                return 'P2'
        
        # P4 - 不急
        p4_keywords = ['不急', '低优先', '慢慢来', '不着急', '不用急', '有空再说', '重要级p4', '优先级p4']
        for keyword in p4_keywords:
            if keyword in text_lower:
                return 'P4'
        
        # P5 - 最低
        p5_keywords = ['有空再做', '最低优先', '可选', '无所谓', '随便', '不重要', '可做可不做', '重要级p5', '优先级p5']
        for keyword in p5_keywords:
            if keyword in text_lower:
                return 'P5'
        
        # 没有匹配到关键词，返回 None（使用模型判断，默认P3）
        return None
    
    def _detect_time_segment(self, text: str) -> Optional[Dict]:
        """
        检测"整段时间"关键词并返回对应的时间范围
        返回 None 表示没有匹配到整段时间
        """
        text_lower = text.lower()
        
        # 上午整段: 8:30-11:30 (3小时)
        morning_keywords = ['上午整段', '整个上午', '整上午', '上午全段']
        for keyword in morning_keywords:
            if keyword in text_lower:
                return {'time': '08:30', 'duration': 3.0}
        
        # 下午整段: 14:30-17:30 (3小时)
        afternoon_keywords = ['下午整段', '整个下午', '整下午', '下午全段']
        for keyword in afternoon_keywords:
            if keyword in text_lower:
                return {'time': '14:30', 'duration': 3.0}
        
        # 晚上整段: 19:00-21:30 (2.5小时)
        evening_keywords = ['晚上整段', '整个晚上', '整晚上', '晚上全段']
        for keyword in evening_keywords:
            if keyword in text_lower:
                return {'time': '19:00', 'duration': 2.5}
        
        # 没有匹配到整段时间关键词
        return None
    
    def _parse_weekday_date(self, text: str) -> Optional[str]:
        """
        解析周几表达式，返回对应的日期字符串
        支持: 周一/周二/.../周日, 下周一/下周二/..., 下下周一/...
        """
        text_lower = text.lower()
        today = date.today()
        current_weekday = today.weekday()  # 0=周一, 6=周日
        
        weekday_map = {
            '周一': 0, '周二': 1, '周三': 2, '周四': 3,
            '周五': 4, '周六': 5, '周日': 6
        }
        
        # 检查下下周
        for day_name, day_num in weekday_map.items():
            if f'下下{day_name}' in text_lower or f'下下周{day_name[1]}' in text_lower:
                days_ahead = (14 + day_num - current_weekday) % 7
                if days_ahead == 0:
                    days_ahead = 14  # 如果是同一天，跳到下下周
                else:
                    days_ahead += 14
                target_date = today + timedelta(days=days_ahead)
                return target_date.strftime('%Y-%m-%d')
        
        # 检查下周
        for day_name, day_num in weekday_map.items():
            if f'下{day_name}' in text_lower or f'下周{day_name[1]}' in text_lower:
                days_ahead = (7 + day_num - current_weekday) % 7
                if days_ahead == 0:
                    days_ahead = 7  # 如果是同一天，跳到下周
                else:
                    days_ahead += 7
                target_date = today + timedelta(days=days_ahead)
                return target_date.strftime('%Y-%m-%d')
        
        # 检查本周（不带"下"前缀）
        for day_name, day_num in weekday_map.items():
            # 确保不是"下周X"的一部分
            if day_name in text_lower and f'下{day_name}' not in text_lower:
                days_ahead = day_num - current_weekday
                if days_ahead < 0:
                    # 如果已经过了，指向下周
                    days_ahead += 7
                target_date = today + timedelta(days=days_ahead)
                return target_date.strftime('%Y-%m-%d')
        
        return None


class GeminiAIParser:
    """Google Gemini AI 解析器"""
    
    def __init__(self, api_key: str = ""):
        """
        初始化 AI 解析器
        Args:
            api_key: Google Gemini API Key，如果为空则从config读取
        """
        self.api_key = api_key or GEMINI_API_KEY
        self.api_url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"
        self.enabled = bool(self.api_key and self.api_key.strip())
        
        # 用于回退的规则解析器
        self.rule_parser = RuleBasedParser()
    
    def parse_task_input(self, user_input: str) -> Dict:
        """
        解析用户输入，提取任务信息
        
        Args:
            user_input: 用户输入的文本，如 "明天下午3点开会，重要"
        
        Returns:
            Dict: {
                'tasks': [  # 支持多个任务
                    {
                        'summary': str,           # 任务名称
                        'date': date,             # 日期
                        'time': str,              # 时间 (HH:MM)
                        'priority': str,          # 优先级 P0-P5
                        'description': str,       # 描述
                        'is_all_day': bool,       # 是否全天
                        'duration': float,        # 持续时间（小时）
                    }
                ],
                'method': str,  # 'ai' 或 'rule'
                'confidence': float  # AI置信度 0-1
            }
        """
        if not self.enabled:
            print("[AI] API Key未配置，使用规则解析")
            return self.rule_parser.parse(user_input)
        
        try:
            result = self._call_gemini_api(user_input)
            return result
        except Exception as e:
            print(f"[AI] Gemini API 调用失败: {e}")
            print("[AI] 回退到规则解析")
            return self.rule_parser.parse(user_input)
    
    def _call_gemini_api(self, user_input: str) -> Dict:
        """调用 Gemini API 进行解析"""
        
        # 构建提示词
        prompt = self._build_prompt(user_input)
        
        # 构建请求
        headers = {
            'Content-Type': 'application/json',
        }
        
        payload = {
            "contents": [{
                "parts": [{
                    "text": prompt
                }]
            }],
            "generationConfig": {
                "temperature": 0.1,  # 降低随机性
                "topK": 1,
                "topP": 1,
                "maxOutputTokens": 2048,
            }
        }
        
        # 发送请求
        url = f"{self.api_url}?key={self.api_key}"
        response = requests.post(url, headers=headers, json=payload, timeout=10)
        response.raise_for_status()
        
        # 解析响应
        result = response.json()
        
        if 'candidates' in result and len(result['candidates']) > 0:
            content = result['candidates'][0]['content']
            if 'parts' in content and len(content['parts']) > 0:
                text = content['parts'][0]['text']
                return self._parse_gemini_response(text, user_input)
        
        raise ValueError("Gemini API 返回格式错误")
    
    def _build_prompt(self, user_input: str) -> str:
        """构建发送给 Gemini 的提示词"""
        
        today = date.today()
        
        prompt = f"""你是一个任务解析助手。请解析用户输入的任务描述，提取以下信息并以JSON格式返回。

今天的日期是：{today.strftime('%Y年%m月%d日')} ({['周一', '周二', '周三', '周四', '周五', '周六', '周日'][today.weekday()]})

用户输入："{user_input}"

请提取以下信息：
1. **任务名称**（summary）：任务的核心内容
2. **日期**（date）：格式 YYYY-MM-DD，如果用户说"明天"、"后天"、"下周一"等相对时间，请计算具体日期
3. **时间**（time）：格式 HH:MM（24小时制），如果没有指定时间则返回 null
4. **优先级**（priority）：根据用户描述判断，返回 P0-P5 之一
   - P0: 最高优先级（紧急重要、必须完成）
   - P1: 高优先级（重要、很重要）
   - P2: 中高优先级（比较重要）
   - P3: 中等优先级（普通、一般）
   - P4: 低优先级（不急）
   - P5: 最低优先级（可选、有空再做）
5. **是否全天**（is_all_day）：true 或 false
6. **持续时间**（duration）：单位小时，如果没有指定则返回 null
7. **描述**（description）：任务的详细描述或备注

**重要**：如果用户输入包含多个任务（如"明天上午开会，下午写报告"），请返回一个任务数组。

请严格按照以下JSON格式返回，不要添加任何其他文字：

```json
{{
  "tasks": [
    {{
      "summary": "任务名称",
      "date": "YYYY-MM-DD",
      "time": "HH:MM" 或 null,
      "priority": "P0-P5",
      "is_all_day": true/false,
      "duration": 数字 或 null,
      "description": "描述"
    }}
  ],
  "confidence": 0.0-1.0
}}
```

示例：
输入："明天下午3点开会，很重要，预计2小时"
输出：
```json
{{
  "tasks": [
    {{
      "summary": "开会",
      "date": "{(today + timedelta(days=1)).strftime('%Y-%m-%d')}",
      "time": "15:00",
      "priority": "P1",
      "is_all_day": false,
      "duration": 2.0,
      "description": "很重要的会议"
    }}
  ],
  "confidence": 0.95
}}
```

现在请解析用户输入并返回JSON："""
        
        return prompt
    
    def _parse_gemini_response(self, response_text: str, original_input: str) -> Dict:
        """解析 Gemini 的响应文本"""
        
        try:
            # 提取JSON部分
            json_match = re.search(r'```json\s*(.*?)\s*```', response_text, re.DOTALL)
            if json_match:
                json_text = json_match.group(1)
            else:
                # 尝试直接解析
                json_text = response_text.strip()
            
            # 解析JSON
            data = json.loads(json_text)
            
            # 转换日期格式
            if 'tasks' in data:
                for task in data['tasks']:
                    if 'date' in task and task['date']:
                        task['date'] = datetime.strptime(task['date'], '%Y-%m-%d').date()
            
            return {
                'tasks': data.get('tasks', []),
                'method': 'ai',
                'confidence': data.get('confidence', 0.8)
            }
            
        except Exception as e:
            print(f"[AI] 解析Gemini响应失败: {e}")
            print(f"[AI] 响应内容: {response_text[:200]}")
            # 回退到规则解析
            return self.rule_parser.parse(original_input)


class RuleBasedParser:
    """基于规则的解析器（作为AI解析的回退方案）"""
    
    def parse(self, user_input: str) -> Dict:
        """使用规则解析用户输入"""
        
        tasks = []
        
        # 检查是否是需要拆分成多个任务的特殊时间段
        if self._is_full_day_work(user_input):
            # 白天/工作时间 - 拆分为上午+下午
            tasks = self._parse_full_day_work(user_input)
        else:
            # 普通单任务解析
            task_info = {
                'summary': '',
                'date': date.today(),
                'time': None,
                'priority': 'P3',
                'is_all_day': True,
                'duration': None,
                'description': user_input
            }
            
            # 提取日期
            date_result = self._extract_date(user_input)
            if date_result:
                task_info['date'] = date_result
            
            # 提取时间
            time_result = self._extract_time(user_input)
            if time_result:
                task_info['time'] = time_result
                task_info['is_all_day'] = False
            
            # 提取优先级
            priority_result = self._extract_priority(user_input)
            if priority_result:
                task_info['priority'] = priority_result
            
            # 提取持续时间
            duration_result = self._extract_duration(user_input)
            if duration_result:
                task_info['duration'] = duration_result
            
            # 提取任务名称（移除时间和优先级相关的词）
            task_info['summary'] = self._extract_summary(user_input)
            
            tasks.append(task_info)
        
        return {
            'tasks': tasks,
            'method': 'rule',
            'confidence': 0.6
        }
    
    def _is_full_day_work(self, text: str) -> bool:
        """检查是否是全天工作时间段（需要拆分为上午+下午）"""
        keywords = ['白天', '工作时间', '上午下午', '上午和下午', '工作日']
        return any(keyword in text for keyword in keywords)
    
    def _parse_full_day_work(self, user_input: str) -> List[Dict]:
        """解析全天工作时间，返回上午+下午两个任务"""
        # 提取基本信息
        task_date = self._extract_date(user_input) or date.today()
        priority = self._extract_priority(user_input)
        summary = self._extract_summary(user_input)
        
        # 创建上午任务
        morning_task = {
            'summary': summary,
            'date': task_date,
            'time': '08:30',
            'priority': priority,
            'is_all_day': False,
            'duration': 3.0,
            'description': f"{user_input} - 上午时段"
        }
        
        # 创建下午任务
        afternoon_task = {
            'summary': summary,
            'date': task_date,
            'time': '14:30',
            'priority': priority,
            'is_all_day': False,
            'duration': 3.0,
            'description': f"{user_input} - 下午时段"
        }
        
        return [morning_task, afternoon_task]
    
    def _extract_date(self, text: str) -> Optional[date]:
        """提取日期"""
        today = date.today()
        
        # 今天
        if '今天' in text or '今日' in text:
            return today
        
        # 明天
        if '明天' in text or '明日' in text:
            return today + timedelta(days=1)
        
        # 后天
        if '后天' in text:
            return today + timedelta(days=2)
        
        # 下周
        weekdays = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
        for i, weekday in enumerate(weekdays):
            if f'下{weekday}' in text or f'下周{weekday}' in text:
                days_ahead = i - today.weekday()
                if days_ahead <= 0:
                    days_ahead += 7
                return today + timedelta(days=days_ahead + 7)
        
        # 具体日期 (MM月DD日 或 MM-DD)
        date_pattern = r'(\d{1,2})[月\-](\d{1,2})'
        match = re.search(date_pattern, text)
        if match:
            month, day = int(match.group(1)), int(match.group(2))
            year = today.year
            # 如果日期已过，则为明年
            try:
                target_date = date(year, month, day)
                if target_date < today:
                    target_date = date(year + 1, month, day)
                return target_date
            except ValueError:
                pass
        
        return None
    
    def _extract_time(self, text: str) -> Optional[str]:
        """提取时间"""
        # HH:MM 格式
        time_pattern = r'(\d{1,2}):(\d{2})'
        match = re.search(time_pattern, text)
        if match:
            hour, minute = int(match.group(1)), int(match.group(2))
            if 0 <= hour < 24 and 0 <= minute < 60:
                return f"{hour:02d}:{minute:02d}"
        
        # 上午/下午/晚上 + 数字点
        time_keywords = {
            '早上': 8, '上午': 10, '中午': 12,
            '下午': 14, '傍晚': 18, '晚上': 19
        }
        
        for keyword, default_hour in time_keywords.items():
            if keyword in text:
                # 查找具体小时数
                hour_match = re.search(rf'{keyword}(\d{{1,2}})[点时]', text)
                if hour_match:
                    hour = int(hour_match.group(1))
                    if keyword in ['下午', '傍晚', '晚上'] and hour < 12:
                        hour += 12
                    return f"{hour:02d}:00"
                else:
                    return f"{default_hour:02d}:00"
        
        return None
    
    def _extract_priority(self, text: str) -> str:
        """提取优先级"""
        text_lower = text.lower()
        
        # 高优先级关键词
        if any(word in text for word in ['紧急', '必须', '立即', '马上', 'P0']):
            return 'P0'
        
        if any(word in text for word in ['重要', '很重要', '非常重要', 'P1']):
            return 'P1'
        
        if any(word in text for word in ['比较重要', 'P2']):
            return 'P2'
        
        # 低优先级关键词
        if any(word in text for word in ['不急', '有空', '可选', 'P4', 'P5']):
            return 'P4'
        
        # 默认中等优先级
        return 'P3'
    
    def _extract_duration(self, text: str) -> Optional[float]:
        """提取持续时间（小时）"""
        # X小时
        hour_pattern = r'(\d+(?:\.\d+)?)\s*(?:小时|个小时|h)'
        match = re.search(hour_pattern, text)
        if match:
            return float(match.group(1))
        
        # X分钟
        minute_pattern = r'(\d+)\s*(?:分钟|分)'
        match = re.search(minute_pattern, text)
        if match:
            return float(match.group(1)) / 60
        
        return None
    
    def _extract_summary(self, text: str) -> str:
        """提取任务名称"""
        # 移除时间、日期、优先级等关键词
        summary = text
        
        # 移除日期相关
        for word in ['今天', '明天', '后天', '今日', '明日']:
            summary = summary.replace(word, '')
        
        # 移除时间相关
        summary = re.sub(r'\d{1,2}:\d{2}', '', summary)
        summary = re.sub(r'[上下中][午晚]', '', summary)
        summary = re.sub(r'\d{1,2}[点时]', '', summary)
        
        # 移除优先级相关
        for word in ['重要', '紧急', '必须', '不急', '有空']:
            summary = summary.replace(word, '')
        
        # 移除持续时间
        summary = re.sub(r'\d+(?:\.\d+)?\s*(?:小时|个小时|分钟|分|h)', '', summary)
        
        # 清理多余的标点和空格
        summary = re.sub(r'[，,。、；;]+', ' ', summary)
        summary = summary.strip()
        
        return summary or '未命名任务'


# 全局解析器实例
_ai_parser = None


def get_ai_parser():
    """获取全局AI解析器实例（单例模式）"""
    global _ai_parser
    if _ai_parser is None:
        if AI_PROVIDER == "ollama":
            _ai_parser = OllamaAIParser()
        else:
            _ai_parser = GeminiAIParser()
    return _ai_parser


def parse_user_input(user_input: str) -> Dict:
    """
    便捷函数：解析用户输入
    
    Args:
        user_input: 用户输入的任务描述
    
    Returns:
        Dict: 解析结果
    """
    parser = get_ai_parser()
    return parser.parse_task_input(user_input)


# 预留接口：多步任务识别
class MultiStepTaskParser:
    """
    多步任务解析器（预留接口）
    未来可用于识别复杂的多步骤任务
    """
    
    def parse_multi_step_task(self, user_input: str) -> List[Dict]:
        """
        解析多步骤任务
        
        Args:
            user_input: 用户输入，如 "先准备材料，然后开会讨论，最后整理记录"
        
        Returns:
            List[Dict]: 多个任务的列表，按顺序排列
        """
        # TODO: 实现多步任务识别
        # 可以使用 Gemini API 或规则识别任务之间的依赖关系
        # 返回格式：[task1, task2, task3]，其中每个task包含依赖信息
        pass
    
    def identify_task_dependencies(self, tasks: List[Dict]) -> Dict:
        """
        识别任务之间的依赖关系
        
        Args:
            tasks: 任务列表
        
        Returns:
            Dict: 依赖关系图
        """
        # TODO: 实现依赖关系识别
        pass
