# -*- coding: utf-8 -*-
"""最近活跃度检测 - 7天内互动记录"""
import re
from datetime import datetime, timedelta


class ActivityDetector:
    """检测用户最近活跃度"""
    
    def __init__(self, page):
        self.page = page
    
    def detect(self, profile_url):
        """检测用户最近7天活跃度"""
        result = {
            "is_active_7d": False,           # 7天内是否活跃
            "recent_posts": 0,                # 最近帖子数
            "recent_likes": 0,                # 最近点赞数
            "recent_comments": 0,             # 最近评论数
            "last_activity_days": 999,        # 最后活跃距今天数
            "activity_score": 0,              # 活跃度评分(0-100)
            "activity_level": "inactive"      # 等级
        }
        
        try:
            # 访问用户的活动页
            activity_url = profile_url.rstrip("/") + "/recent-activity/all/"
            self.page.goto(activity_url, timeout=30000)
            
            import time, random
            time.sleep(random.uniform(3, 5))
            
            # 滚动加载
            for _ in range(3):
                self.page.mouse.wheel(0, 800)
                time.sleep(1)
            
            # 提取最近的活动
            activities = self._extract_activities()
            
            # 统计7天内活动
            now = datetime.now()
            cutoff = now - timedelta(days=7)
            
            for act in activities:
                try:
                    act_time = self._parse_time(act.get("time_text", ""))
                    if not act_time:
                        continue
                    
                    days_ago = (now - act_time).days
                    result["last_activity_days"] = min(result["last_activity_days"], days_ago)
                    
                    if act_time >= cutoff:
                        act_type = act.get("type", "post")
                        if act_type == "post":
                            result["recent_posts"] += 1
                        elif act_type == "like":
                            result["recent_likes"] += 1
                        elif act_type == "comment":
                            result["recent_comments"] += 1
                except:
                    continue
            
            # 综合判断
            total_activity = (result["recent_posts"] + 
                            result["recent_likes"] + 
                            result["recent_comments"])
            
            result["is_active_7d"] = total_activity > 0
            
            # 活跃度评分
            score = 0
            score += min(result["recent_posts"] * 15, 50)      # 发帖最高50分
            score += min(result["recent_likes"] * 3, 30)       # 点赞最高30分
            score += min(result["recent_comments"] * 5, 20)    # 评论最高20分
            result["activity_score"] = min(score, 100)
            
            # 等级评定
            if score >= 70:
                result["activity_level"] = "very_active"  # 非常活跃
            elif score >= 40:
                result["activity_level"] = "active"        # 活跃
            elif score >= 10:
                result["activity_level"] = "low"           # 低活跃
            else:
                result["activity_level"] = "inactive"      # 不活跃
        
        except Exception as e:
            print(f"活跃度检测失败: {e}")
        
        return result
    
    def _extract_activities(self):
        """提取页面上的活动项"""
        activities = []
        try:
            # 所有feed项
            items = self.page.locator("div.feed-shared-update-v2, div.occludable-update").all()
            
            for item in items[:20]:  # 最近20条
                try:
                    text = item.inner_text()
                    
                    # 时间戳
                    time_match = re.search(r'(\d+[hdwmy])', text[:100])
                    time_text = time_match.group(1) if time_match else ""
                    
                    # 活动类型
                    if "liked" in text[:100].lower() or "likes this" in text[:100].lower():
                        act_type = "like"
                    elif "commented" in text[:100].lower() or "commented on" in text[:100].lower():
                        act_type = "comment"
                    elif "shared" in text[:100].lower() or "reposted" in text[:100].lower():
                        act_type = "share"
                    else:
                        act_type = "post"
                    
                    activities.append({
                        "type": act_type,
                        "time_text": time_text
                    })
                except:
                    continue
        except:
            pass
        return activities
    
    def _parse_time(self, time_text):
        """解析相对时间文本 "2d" "3w" "1mo" """
        if not time_text:
            return None
        
        now = datetime.now()
        match = re.match(r'(\d+)([hdwmy])', time_text.lower())
        if not match:
            return None
        
        num = int(match.group(1))
        unit = match.group(2)
        
        if unit == 'h':
            return now - timedelta(hours=num)
        elif unit == 'd':
            return now - timedelta(days=num)
        elif unit == 'w':
            return now - timedelta(weeks=num)
        elif unit == 'm':
            return now - timedelta(days=num*30)
        elif unit == 'y':
            return now - timedelta(days=num*365)
        return None