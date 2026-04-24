# -*- coding: utf-8 -*-
"""
D1-D7: 防封号全家桶
"""
import time
import random
import json
import requests
import sqlite3
import threading
from pathlib import Path
from datetime import datetime, timedelta


class SmartPacer:
    """D1: 智能节奏控制 - 模拟真人作息"""
    
    def __init__(self):
        # 工作时段（按真人习惯）
        self.peak_hours = [9, 10, 11, 14, 15, 16, 20, 21]      # 活跃时段
        self.normal_hours = [8, 12, 13, 17, 18, 19, 22]        # 一般时段
        self.sleep_hours = [0, 1, 2, 3, 4, 5, 23]              # 休息时段
    
    def get_delay_factor(self):
        """根据当前时间返回延时倍数"""
        hour = datetime.now().hour
        if hour in self.peak_hours:
            return 1.0        # 正常速度
        elif hour in self.normal_hours:
            return 1.5        # 慢一点
        elif hour in self.sleep_hours:
            return 3.0        # 很慢（深夜）
        else:
            return 2.0
    
    def smart_sleep(self, base_min=2, base_max=5):
        """智能睡眠"""
        factor = self.get_delay_factor()
        actual = random.uniform(base_min * factor, base_max * factor)
        time.sleep(actual)
        return actual
    
    def should_take_break(self, operations_count):
        """是否该休息（每50-80次操作强制休息）"""
        threshold = random.randint(50, 80)
        if operations_count > 0 and operations_count % threshold == 0:
            break_time = random.uniform(300, 900)  # 5-15分钟
            return True, break_time
        return False, 0
    
    def is_working_hour(self):
        """是否在工作时间内（非深夜）"""
        hour = datetime.now().hour
        return hour not in self.sleep_hours


class MouseSimulator:
    """D2: 鼠标轨迹模拟 - 防检测"""
    
    def human_move(self, page, target_x, target_y, steps=20):
        """模拟人类鼠标移动（贝塞尔曲线）"""
        try:
            # 获取当前位置（简化版：从随机点出发）
            start_x = random.randint(100, 500)
            start_y = random.randint(100, 500)
            
            # 贝塞尔曲线控制点
            ctrl1_x = start_x + (target_x - start_x) * 0.3 + random.randint(-50, 50)
            ctrl1_y = start_y + (target_y - start_y) * 0.3 + random.randint(-50, 50)
            ctrl2_x = start_x + (target_x - start_x) * 0.7 + random.randint(-50, 50)
            ctrl2_y = start_y + (target_y - start_y) * 0.7 + random.randint(-50, 50)
            
            # 分步移动
            for i in range(steps):
                t = i / steps
                # 三阶贝塞尔
                x = (1-t)**3 * start_x + 3*(1-t)**2*t * ctrl1_x + 3*(1-t)*t**2 * ctrl2_x + t**3 * target_x
                y = (1-t)**3 * start_y + 3*(1-t)**2*t * ctrl1_y + 3*(1-t)*t**2 * ctrl2_y + t**3 * target_y
                page.mouse.move(x, y)
                time.sleep(random.uniform(0.01, 0.03))
        except:
            pass
    
    def random_scroll(self, page):
        """随机滚动模式"""
        patterns = [
            [200, 500, 300, 600],           # 正常浏览
            [800, 1000, 200],                # 快速下滑
            [300, -200, 500, -100, 400],    # 上下查看
        ]
        pattern = random.choice(patterns)
        for amount in pattern:
            page.mouse.wheel(0, amount)
            time.sleep(random.uniform(0.5, 1.5))


class ProxyMonitor:
    """D3: 代理IP检测+切换"""
    
    def __init__(self):
        self.current_ip = None
        self.check_url = "https://api.ipify.org?format=json"
    
    def get_current_ip(self, page=None):
        """获取当前IP"""
        try:
            if page:
                page.goto(self.check_url, timeout=10000)
                text = page.inner_text("body")
                data = json.loads(text)
                self.current_ip = data.get("ip")
                return self.current_ip
            else:
                r = requests.get(self.check_url, timeout=10)
                return r.json().get("ip")
        except:
            return None
    
    def check_leak(self, page, expected_region="US"):
        """检测IP是否泄露"""
        try:
            page.goto("https://ipinfo.io/json", timeout=10000)
            text = page.inner_text("body")
            data = json.loads(text)
            country = data.get("country", "")
            if country != expected_region:
                return False, f"IP地区异常: {country}(期望{expected_region})"
            return True, f"IP正常: {data.get('ip')} @ {country}"
        except Exception as e:
            return False, f"检测失败: {e}"


class AnomalyDetector:
    """D4: 异常行为监测"""
    
    ANOMALY_SIGNALS = [
        # 验证页面
        "captcha", "challenge", "verify", "verification",
        "checkpoint", "security-verification",
        # 限制页面
        "restricted", "suspended", "banned",
        # 登出提示
        "session expired", "please sign in"
    ]
    
    def detect(self, page):
        """综合异常检测"""
        warnings = []
        
        try:
            url = page.url.lower()
            content = page.content().lower()[:5000]
            
            # URL检测
            for signal in self.ANOMALY_SIGNALS:
                if signal in url:
                    warnings.append(f"URL异常:{signal}")
                    break
            
            # 内容检测
            for signal in ["verify your identity", "unusual activity", "temporarily restricted"]:
                if signal in content:
                    warnings.append(f"内容异常:{signal}")
                    break
            
            # 元素检测
            captcha = page.locator("iframe[src*='captcha'], div.captcha").count()
            if captcha > 0:
                warnings.append("检测到验证码")
            
            return {
                "is_normal": len(warnings) == 0,
                "warnings": warnings,
                "severity": "high" if warnings else "none"
            }
        except Exception as e:
            return {"is_normal": True, "warnings": [], "severity": "none"}


class HealthScorer:
    """D5: 账号健康度评分"""
    
    def __init__(self, db_path="account_health.db"):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS health (
                account TEXT PRIMARY KEY,
                score INTEGER DEFAULT 100,
                total_ops INTEGER DEFAULT 0,
                errors INTEGER DEFAULT 0,
                warnings INTEGER DEFAULT 0,
                last_check TEXT,
                status TEXT DEFAULT 'healthy'
            )
        """)
        conn.commit()
        conn.close()
    
    def update(self, account, event_type="operation"):
        """更新健康度"""
        conn = sqlite3.connect(self.db_path)
        row = conn.execute("SELECT score, total_ops, errors, warnings FROM health WHERE account=?", 
                          (account,)).fetchone()
        
        if not row:
            conn.execute("INSERT INTO health (account, last_check) VALUES (?, ?)",
                        (account, datetime.now().isoformat()))
            score, ops, errs, warns = 100, 0, 0, 0
        else:
            score, ops, errs, warns = row
        
        # 根据事件调整
        if event_type == "error":
            score = max(0, score - 10)
            errs += 1
        elif event_type == "warning":
            score = max(0, score - 5)
            warns += 1
        elif event_type == "operation":
            ops += 1
            if score < 100:
                score = min(100, score + 1)  # 缓慢恢复
        elif event_type == "captcha":
            score = max(0, score - 30)
            warns += 1
        
        # 状态评定
        if score >= 80:
            status = "healthy"
        elif score >= 50:
            status = "warning"
        elif score >= 20:
            status = "danger"
        else:
            status = "banned_risk"
        
        conn.execute("""
            UPDATE health SET score=?, total_ops=?, errors=?, warnings=?,
                              last_check=?, status=? WHERE account=?
        """, (score, ops, errs, warns, datetime.now().isoformat(), status, account))
        conn.commit()
        conn.close()
        
        return {"score": score, "status": status}
    
    def get_health(self, account):
        """查询账号健康度"""
        conn = sqlite3.connect(self.db_path)
        row = conn.execute("SELECT * FROM health WHERE account=?", (account,)).fetchone()
        conn.close()
        if row:
            return {
                "account": row[0], "score": row[1], "total_ops": row[2],
                "errors": row[3], "warnings": row[4], "status": row[6]
            }
        return None


class CookieManager:
    """D6: Cookies自动备份恢复"""
    
    def __init__(self, backup_dir="cookies_backup"):
        self.backup_dir = Path(backup_dir)
        self.backup_dir.mkdir(exist_ok=True)
    
    def save(self, context, account):
        """备份cookies"""
        try:
            cookies = context.cookies()
            filepath = self.backup_dir / f"{account}_{datetime.now().strftime('%Y%m%d')}.json"
            filepath.write_text(json.dumps(cookies, ensure_ascii=False, indent=2), encoding="utf-8")
            return True, str(filepath)
        except Exception as e:
            return False, str(e)
    
    def restore(self, context, account):
        """恢复cookies"""
        try:
            # 找最新备份
            backups = sorted(self.backup_dir.glob(f"{account}_*.json"), reverse=True)
            if not backups:
                return False, "无备份"
            
            cookies = json.loads(backups[0].read_text(encoding="utf-8"))
            context.add_cookies(cookies)
            return True, str(backups[0])
        except Exception as e:
            return False, str(e)
    
    def cleanup_old(self, keep_days=7):
        """清理旧备份"""
        cutoff = datetime.now() - timedelta(days=keep_days)
        count = 0
        for f in self.backup_dir.glob("*.json"):
            if f.stat().st_mtime < cutoff.timestamp():
                f.unlink()
                count += 1
        return count


class RateLimiter:
    """D7: 操作次数限制"""
    
    LIMITS = {
        "profile_view": {"daily": 200, "hourly": 30},
        "search": {"daily": 100, "hourly": 20},
        "connect_request": {"daily": 50, "hourly": 10},
        "message": {"daily": 30, "hourly": 5},
        "like": {"daily": 100, "hourly": 20},
    }
    
    def __init__(self, db_path="rate_limits.db"):
        self.db_path = db_path
        self.lock = threading.Lock()
        self._init_db()
    
    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS operations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                account TEXT,
                op_type TEXT,
                timestamp TEXT
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_account_type ON operations(account, op_type)")
        conn.commit()
        conn.close()
    
    def check(self, account, op_type):
        """检查是否允许操作"""
        if op_type not in self.LIMITS:
            return True, "无限制"
        
        limit = self.LIMITS[op_type]
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            
            # 当日计数
            today = datetime.now().strftime("%Y-%m-%d")
            daily_count = conn.execute("""
                SELECT COUNT(*) FROM operations 
                WHERE account=? AND op_type=? AND date(timestamp)=?
            """, (account, op_type, today)).fetchone()[0]
            
            if daily_count >= limit["daily"]:
                conn.close()
                return False, f"达到每日限制({limit['daily']})"
            
            # 当前小时计数
            hour_ago = (datetime.now() - timedelta(hours=1)).isoformat()
            hourly_count = conn.execute("""
                SELECT COUNT(*) FROM operations 
                WHERE account=? AND op_type=? AND timestamp>?
            """, (account, op_type, hour_ago)).fetchone()[0]
            
            if hourly_count >= limit["hourly"]:
                conn.close()
                return False, f"达到每小时限制({limit['hourly']})"
            
            conn.close()
            return True, f"已用{daily_count}/{limit['daily']}"
    
    def record(self, account, op_type):
        """记录一次操作"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            conn.execute(
                "INSERT INTO operations (account, op_type, timestamp) VALUES (?, ?, ?)",
                (account, op_type, datetime.now().isoformat())
            )
            conn.commit()
            conn.close()
    
    def stats(self, account):
        """查询使用情况"""
        today = datetime.now().strftime("%Y-%m-%d")
        conn = sqlite3.connect(self.db_path)
        rows = conn.execute("""
            SELECT op_type, COUNT(*) FROM operations 
            WHERE account=? AND date(timestamp)=? GROUP BY op_type
        """, (account, today)).fetchall()
        conn.close()
        
        return {op: count for op, count in rows}