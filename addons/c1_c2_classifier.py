# -*- coding: utf-8 -*-
"""
C1: 客户分级标签 (A/B/C/D)
C2: 跨账号去重
"""
import sqlite3
import hashlib
import threading
from datetime import datetime

class ClientClassifier:
    """客户分级引擎 - 多维度打分"""
    
    # 分级标准
    LEVELS = {
        "A": {"min_score": 85, "color": "🏆", "desc": "黄金客户"},
        "B": {"min_score": 70, "color": "🥈", "desc": "优质客户"},
        "C": {"min_score": 55, "color": "🥉", "desc": "潜在客户"},
        "D": {"min_score": 0,  "color": "📋", "desc": "普通客户"}
    }
    
    def classify(self, profile):
        """综合打分 + 分级"""
        score = 0
        tags = []
        
        # 维度1: 粉丝数 (最高25分)
        followers = profile.get("followers", 0)
        if 100 <= followers <= 500:
            score += 25
            tags.append("精准小V")
        elif 500 < followers <= 1000:
            score += 20
            tags.append("中等影响力")
        elif 50 <= followers < 100:
            score += 15
            tags.append("微影响力")
        
        # 维度2: 性别 (最高15分)
        if profile.get("gender") == "female":
            conf = profile.get("gender_confidence", 0)
            if conf >= 0.85:
                score += 15
                tags.append("确认女性")
            elif conf >= 0.7:
                score += 10
                tags.append("可能女性")
        
        # 维度3: 工作经历 (最高20分)
        exp_count = profile.get("experience_count", 0)
        if exp_count >= 5:
            score += 20
            tags.append("资深")
        elif exp_count >= 3:
            score += 15
            tags.append("有经验")
        elif exp_count >= 1:
            score += 10
        
        # 维度4: 教育背景 (最高15分)
        if profile.get("top_school"):
            school = profile.get("top_school", "").lower()
            elite = ["harvard", "stanford", "mit", "yale", "oxford", 
                     "cambridge", "tsinghua", "peking", "清华", "北大"]
            if any(e in school for e in elite):
                score += 15
                tags.append("名校")
            else:
                score += 8
        
        # 维度5: 职位级别 (最高25分)
        title = profile.get("title", "").lower()
        if any(k in title for k in ["ceo", "founder", "chief", "president", "vp"]):
            score += 25
            tags.append("决策层")
        elif any(k in title for k in ["director", "head of", "lead"]):
            score += 20
            tags.append("管理层")
        elif any(k in title for k in ["manager", "senior"]):
            score += 15
            tags.append("中层")
        elif any(k in title for k in ["marketing", "growth", "brand"]):
            score += 10
        
        # 评定等级
        level = "D"
        for lv, cfg in self.LEVELS.items():
            if score >= cfg["min_score"]:
                level = lv
                break
        
        return {
            "score": min(score, 100),
            "level": level,
            "level_icon": self.LEVELS[level]["color"],
            "level_desc": self.LEVELS[level]["desc"],
            "tags": tags
        }


class GlobalDedupe:
    """跨账号全局去重 - 防止多账号重复采集"""
    
    def __init__(self, db_path="global_dedupe.db"):
        self.db_path = db_path
        self.lock = threading.Lock()
        self._init_db()
    
    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS global_urls (
                url_hash TEXT PRIMARY KEY,
                url TEXT,
                first_seen TEXT,
                seen_count INTEGER DEFAULT 1,
                accounts TEXT
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_url ON global_urls(url)")
        conn.commit()
        conn.close()
    
    def _hash(self, url):
        """URL标准化+哈希"""
        clean = url.split("?")[0].rstrip("/").lower()
        return hashlib.md5(clean.encode()).hexdigest()
    
    def is_duplicate(self, url, account="default"):
        """检查是否全局重复"""
        url_hash = self._hash(url)
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            row = conn.execute(
                "SELECT accounts, seen_count FROM global_urls WHERE url_hash=?",
                (url_hash,)
            ).fetchone()
            
            if row:
                accounts = row[0].split(",") if row[0] else []
                # 同账号内已采集 = 真重复
                if account in accounts:
                    conn.close()
                    return True, f"账号{account}已采集"
                # 其他账号采集过 = 跨账号重复
                conn.execute(
                    "UPDATE global_urls SET seen_count=seen_count+1, accounts=? WHERE url_hash=?",
                    (",".join(accounts + [account]), url_hash)
                )
                conn.commit()
                conn.close()
                return True, f"其他账号已采集({row[1]}次)"
            
            # 首次采集
            conn.execute(
                "INSERT INTO global_urls VALUES (?, ?, ?, ?, ?)",
                (url_hash, url, datetime.now().isoformat(), 1, account)
            )
            conn.commit()
            conn.close()
            return False, "首次采集"
    
    def stats(self):
        conn = sqlite3.connect(self.db_path)
        total = conn.execute("SELECT COUNT(*) FROM global_urls").fetchone()[0]
        dup = conn.execute("SELECT COUNT(*) FROM global_urls WHERE seen_count > 1").fetchone()[0]
        conn.close()
        return {"total": total, "duplicates": dup}