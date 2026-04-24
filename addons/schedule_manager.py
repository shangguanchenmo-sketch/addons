# -*- coding: utf-8 -*-
"""F3: 账号作息时间表"""
from datetime import datetime


class ScheduleManager:
    """账号作息管理 - 模拟真人工作时间"""
    
    # 默认作息表（24小时）
    DEFAULT_SCHEDULE = {
        # 工作时段：高强度
        "peak":   {"hours": [9,10,11,14,15,16,20,21], "speed": 1.0, "active": True},
        # 正常时段：中等强度
        "normal": {"hours": [8,12,13,17,18,19,22],    "speed": 0.7, "active": True},
        # 午休时段：低强度
        "lunch":  {"hours": [],                        "speed": 0.5, "active": True},
        # 睡眠时段：不工作
        "sleep":  {"hours": [0,1,2,3,4,5,6,7,23],    "speed": 0,   "active": False},
    }
    
    def __init__(self, schedule=None):
        self.schedule = schedule or self.DEFAULT_SCHEDULE
    
    def get_current_period(self):
        """返回当前时段信息"""
        hour = datetime.now().hour
        
        for period, cfg in self.schedule.items():
            if hour in cfg["hours"]:
                return {
                    "period": period,
                    "speed_factor": cfg["speed"],
                    "should_work": cfg["active"],
                    "hour": hour
                }
        
        # 默认正常
        return {
            "period": "normal",
            "speed_factor": 0.7,
            "should_work": True,
            "hour": hour
        }
    
    def should_work_now(self):
        """现在是否应该工作"""
        info = self.get_current_period()
        return info["should_work"]
    
    def get_delay_factor(self):
        """获取延时系数 - 越大越慢"""
        info = self.get_current_period()
        speed = info["speed_factor"]
        return 1.0 / speed if speed > 0 else 999
    
    def wait_until_work_time(self):
        """等到工作时间才继续"""
        import time
        while not self.should_work_now():
            now = datetime.now()
            print(f"💤 [{now.strftime('%H:%M')}] 非工作时段，休眠中...")
            time.sleep(600)  # 10分钟检查一次
    
    def get_schedule_summary(self):
        """返回作息表摘要"""
        lines = ["📅 账号作息时间表:"]
        for period, cfg in self.schedule.items():
            hours = cfg["hours"]
            if hours:
                hour_str = ",".join([f"{h:02d}" for h in sorted(hours)])
                status = "✅工作" if cfg["active"] else "💤休息"
                lines.append(f"  {period}: {hour_str}时 - 速度{cfg['speed']}x {status}")
        return "\n".join(lines)