# -*- coding: utf-8 -*-
"""🛡️ G13: 账号风险预警 - 提前24小时警告"""
import sqlite3
import threading
from datetime import datetime, timedelta


class RiskMonitor:
    """账号风险监测器"""
    
    THRESHOLDS = {
        "hourly_ops": 30,
        "daily_ops": 200,
        "error_rate": 0.15,
        "captcha_count": 2,
        "consecutive_errors": 5,
        "success_rate_min": 0.80,
    }
    
    def __init__(self, db_path="risk_monitor.db"):
        self.db_path = db_path
        self.lock = threading.Lock()
        self._init_db()
        self.consecutive_errors = {}
    
    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS risk_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                account TEXT,
                event_type TEXT,
                severity TEXT,
                message TEXT,
                timestamp TEXT
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_account_time ON risk_events(account, timestamp)")
        conn.commit()
        conn.close()
    
    def record_event(self, account, event_type, message="", severity="low"):
        """记录事件"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            conn.execute("""
                INSERT INTO risk_events (account, event_type, severity, message, timestamp)
                VALUES (?, ?, ?, ?, ?)
            """, (account, event_type, severity, message, datetime.now().isoformat()))
            conn.commit()
            conn.close()
            
            if event_type == "error":
                self.consecutive_errors[account] = self.consecutive_errors.get(account, 0) + 1
            elif event_type == "success":
                self.consecutive_errors[account] = 0
    
    def check_account_risk(self, account):
        """检查账号风险"""
        conn = sqlite3.connect(self.db_path)
        now = datetime.now()
        
        hour_ago = (now - timedelta(hours=1)).isoformat()
        day_ago = (now - timedelta(hours=24)).isoformat()
        
        hourly_ops = conn.execute("""
            SELECT COUNT(*) FROM risk_events 
            WHERE account=? AND event_type='operation' AND timestamp>?
        """, (account, hour_ago)).fetchone()[0]
        
        daily_ops = conn.execute("""
            SELECT COUNT(*) FROM risk_events 
            WHERE account=? AND event_type='operation' AND timestamp>?
        """, (account, day_ago)).fetchone()[0]
        
        daily_errors = conn.execute("""
            SELECT COUNT(*) FROM risk_events 
            WHERE account=? AND event_type='error' AND timestamp>?
        """, (account, day_ago)).fetchone()[0]
        
        captcha_count = conn.execute("""
            SELECT COUNT(*) FROM risk_events 
            WHERE account=? AND event_type='captcha' AND timestamp>?
        """, (account, hour_ago)).fetchone()[0]
        
        daily_success = conn.execute("""
            SELECT COUNT(*) FROM risk_events 
            WHERE account=? AND event_type='success' AND timestamp>?
        """, (account, day_ago)).fetchone()[0]
        
        conn.close()
        
        total_ops = daily_success + daily_errors
        success_rate = daily_success / total_ops if total_ops else 1.0
        error_rate = daily_errors / total_ops if total_ops else 0
        consecutive = self.consecutive_errors.get(account, 0)
        
        warnings = []
        risk_level = "safe"
        
        if hourly_ops > self.THRESHOLDS["hourly_ops"]:
            warnings.append(f"⚠️ 每小时操作过多({hourly_ops}次)")
            risk_level = "medium"
        
        if daily_ops > self.THRESHOLDS["daily_ops"]:
            warnings.append(f"⚠️ 每日操作过多({daily_ops}次)")
            risk_level = "medium"
        
        if error_rate > self.THRESHOLDS["error_rate"]:
            warnings.append(f"🔴 失败率过高({error_rate*100:.1f}%)")
            risk_level = "high"
        
        if captcha_count >= self.THRESHOLDS["captcha_count"]:
            warnings.append(f"🚨 验证码频繁({captcha_count}次/小时)")
            risk_level = "critical"
        
        if consecutive >= self.THRESHOLDS["consecutive_errors"]:
            warnings.append(f"🚨 连续失败{consecutive}次")
            risk_level = "critical"
        
        if total_ops > 10 and success_rate < self.THRESHOLDS["success_rate_min"]:
            warnings.append(f"🔴 成功率低({success_rate*100:.1f}%)")
            risk_level = "high"
        
        # 健康度评分
        health_score = 100
        health_score -= min(hourly_ops, 50)
        health_score -= min(daily_errors * 5, 30)
        health_score -= captcha_count * 15
        health_score -= consecutive * 10
        health_score = max(0, health_score)
        
        return {
            "account": account,
            "risk_level": risk_level,
            "health_score": health_score,
            "warnings": warnings,
            "metrics": {
                "hourly_ops": hourly_ops,
                "daily_ops": daily_ops,
                "daily_errors": daily_errors,
                "captcha_count": captcha_count,
                "success_rate": round(success_rate * 100, 1),
                "consecutive_errors": consecutive
            },
            "recommendation": self._get_recommendation(risk_level)
        }
    
    def _get_recommendation(self, risk_level):
        return {
            "safe": "✅ 状态良好，继续使用",
            "low": "💡 注意节奏，适当休息",
            "medium": "⚠️ 建议降低频率，休息30分钟",
            "high": "🔴 强烈建议暂停1小时，检查账号状态",
            "critical": "🚨 立即停止！账号有封禁风险！"
        }.get(risk_level, "")
    
    def get_all_accounts_risk(self):
        """获取所有账号风险报告"""
        conn = sqlite3.connect(self.db_path)
        accounts = conn.execute("SELECT DISTINCT account FROM risk_events").fetchall()
        conn.close()
        
        reports = []
        for (account,) in accounts:
            reports.append(self.check_account_risk(account))
        
        return reports
    
    def should_pause(self, account):
        """是否应该暂停"""
        report = self.check_account_risk(account)
        return report["risk_level"] in ["critical", "high"]
    
    def forecast_24h(self, account):
        """预测24小时风险"""
        conn = sqlite3.connect(self.db_path)
        
        rows = conn.execute("""
            SELECT strftime('%H', timestamp) as hour, COUNT(*) 
            FROM risk_events 
            WHERE account=? AND event_type='operation'
              AND timestamp > datetime('now', '-24 hours')
            GROUP BY hour
        """, (account,)).fetchall()
        
        hourly_trend = dict(rows)
        conn.close()
        
        high_risk_hours = []
        for h, count in hourly_trend.items():
            if count > 20:
                high_risk_hours.append(h)
        
        return {
            "trend": hourly_trend,
            "high_risk_hours": high_risk_hours,
            "forecast": "未来24小时在这些时段注意" if high_risk_hours else "风险可控"
        }