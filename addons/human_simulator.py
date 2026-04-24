#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🤖 人类行为模拟器
- 随机鼠标移动
- 自然滚动速度
- 随机停顿（看内容）
- 假点击/犹豫
- 整体节奏控制
"""

import time
import random
import math


class HumanSimulator:
    """人类行为模拟器 - 让操作看起来像真人"""
    
    # 🔥 速度档位配置
    SPEED_PROFILES = {
        "slow": {      # 🐢 慢速：每用户 90-120秒
            "read_time": (3, 6),         # 读一条内容
            "scroll_pause": (1.5, 3),    # 滚动后停顿
            "before_click": (1.5, 3),    # 点击前犹豫
            "page_load": (4, 7),         # 页面加载等待
            "between_profiles": (15, 30),# 用户间隔
            "rest_interval": 30,          # 每N人休息
            "rest_duration": (60, 180),  # 休息时长（秒）
        },
        "medium": {    # 🚶 中速：每用户 50-70秒（推荐）
            "read_time": (2, 4),
            "scroll_pause": (0.8, 2),
            "before_click": (0.8, 2),
            "page_load": (3, 5),
            "between_profiles": (8, 18),
            "rest_interval": 50,
            "rest_duration": (40, 120),
        },
        "fast": {      # 🏃 快速：每用户 25-40秒
            "read_time": (1, 2.5),
            "scroll_pause": (0.5, 1.2),
            "before_click": (0.5, 1.2),
            "page_load": (2, 3.5),
            "between_profiles": (4, 10),
            "rest_interval": 80,
            "rest_duration": (30, 90),
        }
    }
    
    def __init__(self, speed="medium"):
        self.speed = speed
        self.profile = self.SPEED_PROFILES.get(speed, self.SPEED_PROFILES["medium"])
        self.action_count = 0
        self.start_time = time.time()
    
    def read_content(self):
        """模拟读内容（随机停顿）"""
        t = random.uniform(*self.profile["read_time"])
        time.sleep(t)
    
    def scroll_pause(self):
        """滚动后停顿"""
        t = random.uniform(*self.profile["scroll_pause"])
        time.sleep(t)
    
    def before_click(self):
        """点击前犹豫"""
        t = random.uniform(*self.profile["before_click"])
        time.sleep(t)
    
    def page_load_wait(self):
        """页面加载等待"""
        t = random.uniform(*self.profile["page_load"])
        time.sleep(t)
    
    def between_profiles(self):
        """用户间隔"""
        t = random.uniform(*self.profile["between_profiles"])
        time.sleep(t)
    
    def natural_scroll(self, page, distance=None, direction="down"):
        """🔥 自然滚动（模拟真人滚轮）"""
        if distance is None:
            distance = random.randint(400, 900)
        
        # 方向
        if direction == "up":
            distance = -abs(distance)
        
        # 🔥 分段滚动（真人不会一次滚到底）
        segments = random.randint(3, 6)
        per_segment = distance // segments
        
        for i in range(segments):
            # 每段滚动的距离略微随机
            scroll_amount = per_segment + random.randint(-50, 50)
            try:
                page.mouse.wheel(0, scroll_amount)
            except:
                pass
            # 每段之间小停顿
            time.sleep(random.uniform(0.15, 0.45))
        
        # 滚完后读一下
        self.scroll_pause()
    
    def random_mouse_move(self, page):
        """🔥 随机鼠标移动（让鼠标不是死的）"""
        try:
            viewport = page.viewport_size
            if not viewport:
                return
            
            # 在页面随机位置移动
            x = random.randint(100, viewport["width"] - 100)
            y = random.randint(100, viewport["height"] - 100)
            
            # 分步移动（不是瞬移）
            steps = random.randint(5, 15)
            page.mouse.move(x, y, steps=steps)
        except:
            pass
    
    def simulate_reading_post(self, page):
        """🔥 模拟读帖子：滚一点 → 停 → 再滚一点"""
        for _ in range(random.randint(2, 4)):
            self.natural_scroll(page, distance=random.randint(200, 500))
            self.read_content()
    
    def simulate_browsing_profile(self, page):
        """🔥 模拟浏览主页：滚动 + 鼠标移动"""
        # 先整体滚一下（浏览头部）
        self.natural_scroll(page, distance=300)
        self.read_content()
        
        # 鼠标移动
        self.random_mouse_move(page)
        
        # 继续往下滚（看经历）
        self.natural_scroll(page, distance=500)
        self.read_content()
        
        # 再滚（看教育）
        self.natural_scroll(page, distance=400)
        self.read_content()
    
    def should_take_rest(self):
        """🔥 判断是否该休息了"""
        self.action_count += 1
        if self.action_count >= self.profile["rest_interval"]:
            self.action_count = 0
            return True
        return False
    
    def take_rest(self, logger=None, window_id=None):
        """🔥 休息一会儿（防封号）"""
        duration = random.uniform(*self.profile["rest_duration"])
        if logger:
            mm = int(duration // 60)
            ss = int(duration % 60)
            logger.log(f"😴 休息 {mm}分{ss}秒 防封号", "INFO", window_id)
        time.sleep(duration)
    
    def get_elapsed_time(self):
        """已运行时长"""
        return time.time() - self.start_time
    
    def get_speed_name(self):
        """速度档位名称"""
        names = {"slow": "🐢 慢速", "medium": "🚶 中速", "fast": "🏃 快速"}
        return names.get(self.speed, "🚶 中速")


# 🔥 便捷函数
def create_simulator(speed="medium"):
    """创建模拟器实例"""
    return HumanSimulator(speed=speed)