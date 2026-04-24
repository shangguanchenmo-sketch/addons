#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
========================================================================
🚀 阿鹤LinkedIn采集系统 - 精准获客升级版 V2.0
========================================================================
✅ 只用Proxy浏览器（端口11021）
✅ 三窗口并发
✅ A1 粉丝数采集（50-1000小V筛选）
✅ A2 头像性别识别（AI判断）
✅ A3 工作经历采集（公司+职位）
✅ A4 教育背景采集（学校+年份）
✅ 严格登录检测 + 实时监控
========================================================================
"""

import os
import sys
import json
import time
import random
import sqlite3
import threading
import argparse
import urllib.parse
import re
import hashlib
from pathlib import Path
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
# ==================== 🔥 屏蔽 Flask/Werkzeug 日志 ====================
import logging as _flask_logging
_flask_logging.getLogger('werkzeug').disabled = True
_flask_logging.getLogger('werkzeug').setLevel(_flask_logging.CRITICAL + 1)

# 屏蔽Flask启动横幅
try:
    import flask.cli
    flask.cli.show_server_banner = lambda *args, **kwargs: None
except ImportError:
    pass

# 🔥 注意：不要设置 WERKZEUG_RUN_MAIN，会导致 Flask 启动失败
# ==================== 结束 ====================
import requests
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from playwright.sync_api import sync_playwright

# ==================== 🔥 阶段B：导入新引擎 ====================
try:
    from addons.human_simulator import HumanSimulator
    from addons.reaction_crawler import ReactionCrawler
    HAS_REACTION_ENGINE = True
    print("✅ 反挖引擎加载成功")
except ImportError as e:
    HAS_REACTION_ENGINE = False
    print(f"⚠️ 反挖引擎未加载: {e}")
# ==================== 阶段B 导入结束 ====================

# ==================== 🔥 启用Windows PowerShell的ANSI颜色支持 ====================
import os as _os
import sys as _sys
if _sys.platform == "win32":
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)
    except Exception:
        pass
    try:
        _sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
# ==================== 启用结束 ====================

# ==================== 🎨 全局颜色工具 ====================
class TC:
    """终端颜色常量"""
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    MAGENTA = "\033[95m"
    BLUE = "\033[94m"
    WHITE = "\033[97m"
    GOLD = "\033[38;5;220m"
    PINK = "\033[38;5;213m"
    LIME = "\033[38;5;154m"
    ORANGE = "\033[38;5;208m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    UNDERLINE = "\033[4m"
    RESET = "\033[0m"
    GRAY = "\033[90m"
# ==================== 🎨 颜色工具结束 ====================

# 🆕 导入升级包
try:
    from addons import (
        ClientClassifier, GlobalDedupe,
        SmartPacer, MouseSimulator, AnomalyDetector, 
        HealthScorer, CookieManager, RateLimiter,
        ProgressBar, LogViewer,
        GPTEvaluator, FaceRecognizer, KeywordExpander
    )
    HAS_ADDONS = True
    print("✅ 升级包加载成功")
except ImportError as e:
    HAS_ADDONS = False
    print(f"⚠️ 升级包未加载: {e}")
# ========================================================================
# 📋 一、全局配置区
# ========================================================================

CONFIG = {
    # ====== Proxy浏览器配置 ======
    "proxy": {
        "api_url": "http://127.0.0.1:11021",
        "token": "47dc382508e5ac9f98a7cc36d1886a2b",
        "workspace_id": None,
        "window_count": 0,          # 🔥 0=自动识别所有窗口
        "max_windows": 10,          # 🔥 最多启动10个（保护）
        "min_windows": 1,           # 🔥 最少启动1个
        "launch_interval": 12,  
    },
    
    # ====== LinkedIn行为参数 ======
    "linkedin": {
        "login_timeout": 900,
        "search_delay": [4, 7],
        "profile_delay": [5, 8],
        "scroll_delay": [1.5, 2.5],
        "keyword_rest": [20, 40],
        "pages_per_keyword": 3,
        "cards_per_page": 15,
        "deep_scrape": True,
    },
    
    # ====== 搜索模式 ======
    "search_mode": {
        "enabled": True,
        "keywords": [
            "marketing li", "growth chen", "brand wang",
            "digital kim",  "manager park", "director lee",
            "marketing zhang", "growth liu", "brand lin"
        ],
        "geo_filter": ["103644427", "101174742"],
    },
    
    # ====== 链接库模式 ======
    "link_mode": {
        "enabled": True,
        "link_file": r"C:\Users\Administrator\Desktop\links.txt",
        "batch_size": 50,
        "visit_delay": [5, 10],
    },
    
    # ====== 🔥🔥🔥 阶段B：反挖引擎配置 ======
    "reaction_mode": {
        "enabled": True,                    # 是否启用反挖
        "speed": "medium",                  # 速度: slow/medium/fast
        "posts_per_seed": 3,                # 每个种子挖几个帖子（精挖=3）
        "users_per_post": 50,               # 每个帖子挖前N个点赞者
        "max_seeds_per_window": 30,         # 每个窗口处理的种子数
        "auto_writeback": True,             # 自动回写 links.txt
        "writeback_file": r"C:\Users\Administrator\Desktop\new_leads.txt",
        "deep_scrape_after_filter": True,   # 预筛通过后是否深度采集
    },
    
    # ====== 筛选规则（严格女性+老员工规则）======
    "filtering": {
        "require_asian": True,
        "exclude_indian": True,
        "require_female": True,
        
        "enable_follower_filter": True,
        "min_followers": 50,
        "max_followers": 1000,
        
        "enable_gender_detect": True,
        "gender_confidence": 0.7,
        
        "require_experience": True,
        "min_experience_count": 1,
        
        "require_education": False,
        "max_graduation_year": 2008,
        "work_before_2008_skip_edu": True,
        "master_first_job_year": 2011,
        "phd_first_job_year": 2015,
    },
    
    # ====== 文件路径（绝对路径）======
    "files": {
        "database": r"C:\Users\Administrator\Desktop\asian_clients.db",
        "excel": r"C:\Users\Administrator\Desktop\asian_clients.xlsx",
        "log": r"C:\Users\Administrator\Desktop\scraper.log",
        "avatar_cache": r"C:\Users\Administrator\Desktop\avatars",
    },
    
    # ====== 监控看板 ======
    "monitoring": {
        "dashboard_update": 10,
        "auto_save": True,
    },
    
    # ====== 🆕 邮箱推送 ======
    "email": {
        "enabled": False,
        "smtp_server": "smtp.qq.com",
        "smtp_port": 465,
        "sender_email": "你的QQ邮箱@qq.com",
        "sender_password": "QQ邮箱授权码",
        "receiver_email": "接收通知的邮箱"
    },
    
    # ====== 🆕 Web控制台 ======
    "web_console": {
        "enabled": True,
        "port": 5000
    },
    
    # ====== 🆕 自动备份 ======
    "backup": {
        "enabled": True,
        "keep_days": 7,
        "backup_dir": r"C:\Users\Administrator\Desktop\backups"
    },
    
    # ====== 🆕 活跃度检测 ======
    "activity": {
        "enabled": True,
        "min_activity_days": 7
    }
}

# ========================================================================
# 📋 二、词库区
# ========================================================================

ASIAN_NAMES = {
    "zhang", "li", "wang", "liu", "chen", "yang", "huang", "zhao", "wu", "zhou",
    "xu", "sun", "ma", "zhu", "hu", "guo", "he", "gao", "lin", "luo", "zheng",
    "liang", "xie", "song", "tang", "han", "feng", "deng", "cao", "peng", "zeng",
    "kim", "lee", "park", "choi", "jung", "kang", "cho", "yoon", "jang", "lim",
    "sato", "suzuki", "takahashi", "tanaka", "watanabe", "ito", "yamamoto",
    "nakamura", "kobayashi", "yoshida", "yamada", "sasaki", "matsumoto",
    "nguyen", "tran", "pham", "le", "vo", "ng", "tan", "lim", "ong", "wong",
    "cheng", "leung", "lau", "yip", "ho", "chua", "teo", "goh",
    "mei", "ling", "hui", "jing", "yan", "min", "xin", "ying", "fang"
}

EXCLUDE_NAMES = {
    "singh", "kumar", "sharma", "patel", "reddy", "nair", "iyer", "rao",
    "gupta", "agarwal", "mehta", "shah", "joshi", "desai", "pandey",
    "srinivasan", "krishnan", "ramakrishnan", "venkatesh", "balakrishnan",
    "chandra", "prasad", "murthy", "shankar", "ganesh", "india", "bangalore",
    "mumbai", "delhi", "chennai", "hyderabad", "pune", "kolkata", "jaipur",
    "ahmed", "mohammed", "ali", "hussain", "khan"
}

TARGET_TITLES = {
    "marketing", "growth", "brand", "digital", "manager", "director",
    "head of", "vp", "chief", "ceo", "founder", "president", "lead",
    "product", "ecommerce", "e-commerce", "partnership", "bd", "business development",
    "social media", "content", "influencer", "pr", "public relations",
    "creative", "strategy", "operations"
}

EXCLUDE_TITLES = {
    "intern", "assistant", "student", "freelancer", "trainee", "junior",
    "fresher", "looking for", "seeking", "open to work", "unemployed"
}

FEMALE_FIRST_NAMES = {
    "mei", "ling", "yan", "jing", "min", "hui", "xin", "fang", "lan", "ying",
    "lily", "cindy", "jenny", "wendy", "amy", "tina", "nancy", "grace",
    "vivian", "sophia", "jessica", "linda", "helen", "cathy", "alice",
    "jisoo", "jennie", "rose", "lisa", "minji", "sujin", "hyejin",
    "yuki", "sakura", "hana", "aoi", "rin", "yui",
    "emma", "olivia", "ava", "isabella", "charlotte", "amelia",
    "sarah", "emily", "michelle", "stephanie", "rachel", "jennifer"
}

# 🔥 男性名字库（用于性别排除）
MALE_FIRST_NAMES = {
    "wei", "ming", "jun", "bin", "tao", "qiang", "lei", "feng", "peng",
    "john", "michael", "david", "james", "robert", "william", "richard",
    "jin", "seok", "joon", "min", "hyun", "sung",
    "taro", "hiroshi", "kenji", "takeshi", "akira"
}

# 🔥🔥🔥 阶段A新增：排除行业关键词（软件/网络/律师/投资/经纪人）
EXCLUDE_INDUSTRIES = {
    # === 软件/网络/IT ===
    "software engineer", "software developer", "software development",
    "developer", "programmer", "coding", "coder", "cto",
    "backend", "frontend", "full stack", "fullstack", "full-stack",
    "devops", "sre", "site reliability", "it support", "it manager",
    "network engineer", "network administrator", "sysadmin", "system admin",
    "cyber security", "cybersecurity", "security engineer", "infosec",
    "data engineer", "data scientist", "data analyst",
    "machine learning engineer", "ml engineer", "ai engineer",
    "blockchain", "smart contract",
    "算法", "开发工程师", "程序员", "软件工程", "网络工程", "系统工程师",
    
    # === 律师/法律 ===
    "lawyer", "attorney", "legal counsel", "paralegal",
    "law firm", "litigation", "prosecutor",
    "associate attorney", "senior counsel",
    "律师", "法律顾问", "法务",
    
    # === 投资/金融投资 ===
    "investment banker", "investment banking", "investment analyst",
    "venture capital", "venture capitalist",
    "private equity", "hedge fund",
    "trader", "trading", "quant",
    "portfolio manager", "fund manager",
    "asset management", "wealth management",
    "investment advisor", "financial advisor",
    "投资经理", "基金经理", "私募", "风投", "证券",
    
    # === 经纪人/中介 ===
    "real estate broker", "real estate agent", "realtor",
    "insurance broker", "insurance agent",
    "mortgage broker", "loan officer",
    "stock broker", "business broker",
    "经纪人", "地产中介", "房地产经纪", "保险经纪",
}

# ========================================================================
# 📋 三、日志模块
# ========================================================================
# ==================== 🔥 全局输出锁 ====================
OUTPUT_LOCK = threading.Lock()
# ==================== 结束 ====================
class Logger:
    COLORS = {
        "INFO": "\033[36m", "SUCCESS": "\033[32m", "WARNING": "\033[33m",
        "ERROR": "\033[31m", "DEBUG": "\033[90m", "RESET": "\033[0m"
    }
    
    def __init__(self, log_file=None):
        self.log_file = log_file
    
    def log(self, msg, level="INFO", window_id=None):
        """🔥 只写日志文件，不打印到控制台（避免破坏看板刷新）"""
        ts = datetime.now().strftime("%H:%M:%S")
        prefix = f"[W{window_id}]" if window_id else ""
        if self.log_file:
            try:
                with OUTPUT_LOCK:
                    with open(self.log_file, "a", encoding="utf-8") as f:
                        f.write(f"[{ts}] [{level}]{prefix} {msg}\n")
            except:
                pass
logger = Logger(CONFIG["files"]["log"])

# ========================================================================
# 📋 四、Proxy客户端
# ========================================================================

class ProxyClient:
    def __init__(self, config):
        self.base_url = config["api_url"]
        self.token = config["token"]
        self.workspace_id = config["workspace_id"]
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
    
    def health_check(self):
        try:
            r = requests.get(f"{self.base_url}/health", timeout=5)
            return True
        except:
            try:
                r = requests.get(f"{self.base_url}/browser/workspace",
                               headers=self.headers, timeout=5)
                return r.status_code == 200
            except:
                return False
    
    def get_workspace_id(self):
        if self.workspace_id:
            return self.workspace_id
        try:
            r = requests.get(f"{self.base_url}/browser/workspace",
                           headers=self.headers, timeout=15)
            data = r.json()
            if data.get("code") == 0:
                rows = data.get("data", {}).get("rows", [])
                if rows:
                    self.workspace_id = rows[0]["id"]
                    return self.workspace_id
        except Exception as e:
            logger.log(f"获取workspace失败: {e}", "ERROR")
        return None
    
    def browser_list(self):
        try:
            r = requests.get(f"{self.base_url}/browser/list",
                           headers=self.headers,
                           params={"workspaceId": self.workspace_id, "page": 1, "pageSize": 100},
                           timeout=15)
            data = r.json()
            if data.get("code") == 0:
                return data.get("data", {}).get("rows", [])
        except Exception as e:
            logger.log(f"获取窗口列表失败: {e}", "ERROR")
        return []
    
    def browser_open(self, dir_id):
        payload = {
            "workspaceId": self.workspace_id, "dirId": dir_id,
            "args": ["--remote-allow-origins=*", "--disable-blink-features=AutomationControlled"],
            "forceOpen": True
        }
        try:
            r = requests.post(f"{self.base_url}/browser/open",
                            headers=self.headers, json=payload, timeout=30)
            data = r.json()
            if data.get("code") == 0:
                return data.get("data", {})
        except Exception as e:
            logger.log(f"打开窗口失败: {e}", "ERROR")
        return None


# ========================================================================
# 📋 五、数据库模块（🔥 升级：新增8个字段）
# ========================================================================

class Database:
    def __init__(self, db_path):
        self.db_path = db_path
        self.lock = threading.Lock()
        self._init_db()
    
    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        # 🔥 升级版表结构
        conn.execute("""
            CREATE TABLE IF NOT EXISTS clients (
                url TEXT PRIMARY KEY,
                name TEXT,
                title TEXT,
                location TEXT,
                keyword TEXT,
                source TEXT,
                window_id INTEGER,
                
                -- A1 粉丝数
                followers INTEGER DEFAULT 0,
                connections INTEGER DEFAULT 0,
                
                -- A2 头像+性别
                avatar_url TEXT,
                gender TEXT,
                gender_confidence REAL DEFAULT 0,
                
                -- A3 工作经历
                current_company TEXT,
                experience_count INTEGER DEFAULT 0,
                experience_json TEXT,
                
                -- A4 教育背景
                top_school TEXT,
                graduation_year INTEGER,
                education_json TEXT,
                
                -- 评分
                quality_score INTEGER DEFAULT 0,
                
                -- 🔥 阶段A新增：动态活跃度
                has_recent_post INTEGER DEFAULT 0,
                has_recent_like INTEGER DEFAULT 0,
                last_post_days INTEGER DEFAULT 999,
                
                -- 🔥 阶段A新增：溯源信息（从哪个种子挖到的）
                seed_url TEXT DEFAULT '',
                source_post_url TEXT DEFAULT '',
                
                created_at TEXT
            )
        """)
        
        # 🔥 新增：种子使用记录表（避免重复挖）
        conn.execute("""
            CREATE TABLE IF NOT EXISTS seed_usage (
                url TEXT PRIMARY KEY,
                status TEXT DEFAULT 'pending',
                used_by_window INTEGER DEFAULT 0,
                used_at TEXT,
                post_count INTEGER DEFAULT 0,
                harvest_count INTEGER DEFAULT 0
            )
        """)
        
        # 🔥🔥🔥 新增：任务队列表（防止多窗口重复抓取同一链接）
        conn.execute("""
            CREATE TABLE IF NOT EXISTS task_queue (
                url TEXT PRIMARY KEY,
                status TEXT DEFAULT 'pending',
                window_id INTEGER DEFAULT 0,
                claimed_at TEXT,
                finished_at TEXT,
                retry_count INTEGER DEFAULT 0
            )
        """)
        
        conn.execute("CREATE INDEX IF NOT EXISTS idx_source ON clients(source)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_followers ON clients(followers)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_gender ON clients(gender)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_score ON clients(quality_score)")
        # 🔥 新增任务队列索引
        conn.execute("CREATE INDEX IF NOT EXISTS idx_task_status ON task_queue(status)")
        
        conn.commit()
        conn.close()
    
    def save(self, data):
        """保存完整客户信息"""
        with self.lock:
            try:
                conn = sqlite3.connect(self.db_path)
                conn.execute("""
                    INSERT OR REPLACE INTO clients VALUES (
                        :url, :name, :title, :location, :keyword, :source, :window_id,
                        :followers, :connections,
                        :avatar_url, :gender, :gender_confidence,
                        :current_company, :experience_count, :experience_json,
                        :top_school, :graduation_year, :education_json,
                        :quality_score,
                        :has_recent_post, :has_recent_like, :last_post_days,
                        :seed_url, :source_post_url,
                        :created_at
                    )
                """, data)
                affected = conn.total_changes
                conn.commit()
                conn.close()
                return affected > 0
            except Exception as e:
                logger.log(f"数据库保存失败: {e}", "ERROR")
                return False
    
    def exists(self, url):
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            r = conn.execute("SELECT 1 FROM clients WHERE url=?", (url,)).fetchone()
            conn.close()
            return r is not None
    
    def get_all(self):
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            rows = conn.execute("SELECT * FROM clients ORDER BY quality_score DESC, created_at DESC").fetchall()
            conn.close()
            return rows
    
    def stats(self):
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            total = conn.execute("SELECT COUNT(*) FROM clients").fetchone()[0]
            today = conn.execute("SELECT COUNT(*) FROM clients WHERE date(created_at)=date('now')").fetchone()[0]
            by_source = dict(conn.execute("SELECT source, COUNT(*) FROM clients GROUP BY source").fetchall())
            
            # 🔥 升级统计
            female_count = conn.execute("SELECT COUNT(*) FROM clients WHERE gender='female'").fetchone()[0]
            small_v = conn.execute("SELECT COUNT(*) FROM clients WHERE followers BETWEEN 50 AND 1000").fetchone()[0]
            high_quality = conn.execute("SELECT COUNT(*) FROM clients WHERE quality_score >= 80").fetchone()[0]
            
            conn.close()
            return {
                "total": total, "today": today, "by_source": by_source,
                "female_count": female_count, "small_v": small_v, "high_quality": high_quality
            }
        
    def init_task_queue(self, urls):
        """初始化任务队列"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            try:
                existing = set(row[0] for row in conn.execute("SELECT url FROM clients").fetchall())
                added = 0
                for url in urls:
                    if url in existing:
                        continue
                    cursor = conn.execute(
                        "INSERT OR IGNORE INTO task_queue (url, status) VALUES (?, 'pending')",
                        (url,)
                    )
                    if cursor.rowcount > 0:
                        added += 1
                conn.commit()
                conn.close()
                return added
            except Exception as e:
                try:
                    conn.close()
                except:
                    pass
                logger.log(f"初始化任务队列失败: {e}", "ERROR")
                return 0
    
    def claim_task(self, window_id):
        """抢占一个任务"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            try:
                conn.execute("BEGIN IMMEDIATE")
                row = conn.execute(
                    "SELECT url FROM task_queue WHERE status='pending' ORDER BY rowid LIMIT 1"
                ).fetchone()
                if not row:
                    conn.rollback()
                    conn.close()
                    return None
                url = row[0]
                conn.execute(
                    "UPDATE task_queue SET status='processing', window_id=?, claimed_at=? WHERE url=?",
                    (window_id, datetime.now().isoformat(), url)
                )
                conn.commit()
                conn.close()
                return url
            except Exception as e:
                try:
                    conn.rollback()
                    conn.close()
                except:
                    pass
                return None
    
    def finish_task(self, url, status="done"):
        """标记任务完成"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            try:
                if status == "pending":
                    conn.execute(
                        "UPDATE task_queue SET status='pending', window_id=0, retry_count=retry_count+1 WHERE url=?",
                        (url,)
                    )
                else:
                    conn.execute(
                        "UPDATE task_queue SET status=?, finished_at=? WHERE url=?",
                        (status, datetime.now().isoformat(), url)
                    )
                conn.commit()
            except Exception as e:
                logger.log(f"更新任务状态失败: {e}", "ERROR")
            finally:
                conn.close()
    
    def task_stats(self):
        """任务队列统计"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            try:
                total = conn.execute("SELECT COUNT(*) FROM task_queue").fetchone()[0]
                pending = conn.execute("SELECT COUNT(*) FROM task_queue WHERE status='pending'").fetchone()[0]
                processing = conn.execute("SELECT COUNT(*) FROM task_queue WHERE status='processing'").fetchone()[0]
                done = conn.execute("SELECT COUNT(*) FROM task_queue WHERE status='done'").fetchone()[0]
                failed = conn.execute("SELECT COUNT(*) FROM task_queue WHERE status='failed'").fetchone()[0]
                return {
                    "total": total, "pending": pending,
                    "processing": processing, "done": done, "failed": failed
                }
            finally:
                conn.close()
    
    def recover_stale_tasks(self, timeout_minutes=10):
        """恢复卡住的任务"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            try:
                cutoff = datetime.now().timestamp() - timeout_minutes * 60
                cutoff_iso = datetime.fromtimestamp(cutoff).isoformat()
                cursor = conn.execute(
                    "UPDATE task_queue SET status='pending', window_id=0, retry_count=retry_count+1 WHERE status='processing' AND claimed_at < ?",
                    (cutoff_iso,)
                )
                recovered = cursor.rowcount
                conn.commit()
                return recovered
            finally:
                conn.close()    
    # ==================== 🔥 阶段B：种子管理方法 ====================
    def init_seeds(self, urls):
        """初始化种子队列（从 links.txt 读取）"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            try:
                added = 0
                for url in urls:
                    cursor = conn.execute(
                        "INSERT OR IGNORE INTO seed_usage (url, status) VALUES (?, 'pending')",
                        (url,)
                    )
                    if cursor.rowcount > 0:
                        added += 1
                conn.commit()
                return added
            finally:
                conn.close()
    
    def claim_seed(self, window_id):
        """抢占一个未使用的种子（多窗口协作）"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            try:
                conn.execute("BEGIN IMMEDIATE")
                row = conn.execute(
                    "SELECT url FROM seed_usage WHERE status='pending' ORDER BY rowid LIMIT 1"
                ).fetchone()
                if not row:
                    conn.rollback()
                    return None
                url = row[0]
                conn.execute(
                    "UPDATE seed_usage SET status='processing', used_by_window=?, used_at=? WHERE url=?",
                    (window_id, datetime.now().isoformat(), url)
                )
                conn.commit()
                return url
            except Exception as e:
                try:
                    conn.rollback()
                except:
                    pass
                return None
            finally:
                conn.close()
    
    def finish_seed(self, url, post_count=0, harvest_count=0, status="done"):
        """标记种子已使用完"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            try:
                conn.execute(
                    "UPDATE seed_usage SET status=?, post_count=?, harvest_count=? WHERE url=?",
                    (status, post_count, harvest_count, url)
                )
                conn.commit()
            finally:
                conn.close()
    
    def seed_stats(self):
        """种子队列统计"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            try:
                total = conn.execute("SELECT COUNT(*) FROM seed_usage").fetchone()[0]
                pending = conn.execute("SELECT COUNT(*) FROM seed_usage WHERE status='pending'").fetchone()[0]
                processing = conn.execute("SELECT COUNT(*) FROM seed_usage WHERE status='processing'").fetchone()[0]
                done = conn.execute("SELECT COUNT(*) FROM seed_usage WHERE status='done'").fetchone()[0]
                total_harvest = conn.execute("SELECT SUM(harvest_count) FROM seed_usage").fetchone()[0] or 0
                return {
                    "total": total, "pending": pending,
                    "processing": processing, "done": done,
                    "total_harvest": total_harvest
                }
            finally:
                conn.close()
    # ==================== 阶段B 种子方法结束 ====================

# ========================================================================
# 📋 六、🔥 头像性别识别模块（A2核心）
# ========================================================================

class GenderDetector:
    """头像性别识别（基于名字+头像分析）"""
    
    def __init__(self, cache_dir):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
    
    def detect_from_name(self, name):
        """从名字判断性别（第一层）"""
        if not name:
            return None, 0.0
        
        first_name = name.lower().split()[0] if name else ""
        
        # 女性匹配
        female_match = any(fn in first_name for fn in FEMALE_FIRST_NAMES)
        # 男性匹配
        male_match = any(mn in first_name for mn in MALE_FIRST_NAMES)
        
        if female_match and not male_match:
            return "female", 0.85
        elif male_match and not female_match:
            return "male", 0.85
        elif female_match and male_match:
            return "unknown", 0.3
        else:
            return "unknown", 0.0
    
    def detect_from_avatar(self, avatar_url, name):
        """从头像URL判断（第二层 - 简化版用名字+URL特征）"""
        # 先用名字判断
        gender, conf = self.detect_from_name(name)
        if conf >= 0.7:
            return gender, conf
        
        # 下载头像做进一步判断（这里简化处理）
        # 真实项目可接入: face++、百度AI、阿里云人脸识别
        # 这里用URL hash做模拟，实际部署时替换成真实API
        
        if not avatar_url or "ghosts" in avatar_url:  # 默认头像
            return "unknown", 0.0
        
        # 可以在这里接入 face++ API
        # result = self._call_face_api(avatar_url)
        
        return gender, conf
    
    def download_avatar(self, url, user_id):
        """下载头像到缓存"""
        try:
            if not url:
                return None
            filename = hashlib.md5(user_id.encode()).hexdigest() + ".jpg"
            filepath = self.cache_dir / filename
            if filepath.exists():
                return str(filepath)
            
            r = requests.get(url, timeout=10)
            if r.status_code == 200:
                filepath.write_bytes(r.content)
                return str(filepath)
        except:
            pass
        return None


# ========================================================================
# 📋 七、🔥 升级版筛选引擎
# ========================================================================

class Filter:
    def __init__(self, config):
        self.config = config["filtering"]
        self.gender_detector = GenderDetector(config["files"]["avatar_cache"])
    
    def is_valid(self, profile):
        """综合筛选 - 智能老员工规则版"""
        name = (profile.get("name") or "").lower()
        title = (profile.get("title") or "").lower()
        location = (profile.get("location") or "").lower()
        followers = profile.get("followers", 0)
        
        # 1. 亚洲姓名
        if self.config["require_asian"]:
            if not any(kw in name for kw in ASIAN_NAMES):
                return False, "非亚洲姓名"
        
        # 2. 排除印度
        if self.config["exclude_indian"]:
            if any(kw in name for kw in EXCLUDE_NAMES):
                return False, "印度/中东姓名"
            if any(kw in location for kw in EXCLUDE_NAMES):
                return False, "印度地区"
        
        # 3. 职位匹配
        if not any(kw in title for kw in TARGET_TITLES):
            return False, "职位不匹配"
        
        # 4. 排除低质职位
        if any(kw in title for kw in EXCLUDE_TITLES):
            return False, "低质职位"
        
        # 🔥 阶段A新增：排除特定行业（软件/律师/投资/经纪人）
        title_and_company = (title + " " + (profile.get("current_company", "") or "")).lower()
        for excluded_kw in EXCLUDE_INDUSTRIES:
            if excluded_kw in title_and_company:
                return False, f"排除行业({excluded_kw})"        
        # 🔥 A1. 粉丝数筛选
        if self.config["enable_follower_filter"]:
            if followers > 0:
                if followers < self.config["min_followers"]:
                    return False, f"粉丝不足({followers})"
                if followers > self.config["max_followers"]:
                    return False, f"粉丝过多({followers})"
        
        # 🔥 A2. 严格女性筛选
        if self.config.get("require_female", False):
            gender = profile.get("gender", "unknown")
            conf = profile.get("gender_confidence", 0)
            if gender != "female":
                return False, f"非女性({gender})"
            if conf < self.config.get("gender_confidence", 0.7):
                return False, f"性别置信度不足({conf:.2f})"
        
        # 🔥 A3. 工作经历
        experiences = []
        try:
            experiences = json.loads(profile.get("experience_json", "[]"))
        except:
            pass
        
        exp_count = profile.get("experience_count", 0)
        if self.config.get("require_experience", False):
            if exp_count < self.config.get("min_experience_count", 1):
                return False, "工作经历不足"
        
        # 🔥 提取第一份工作年份（最早的）
        first_job_year = self._extract_first_job_year(experiences)
        
        # 🔥 A4. 教育背景智能规则
        grad_year = profile.get("graduation_year", 0)
        education_json = profile.get("education_json", "[]")
        
        try:
            educations = json.loads(education_json)
        except:
            educations = []
        
        degree_level = self._detect_degree_level(educations)
        
        # 🎯 规则1: 2008年前工作的老员工，可跳过学历检查
        if self.config.get("work_before_2008_skip_edu", True):
            if first_job_year > 0 and first_job_year < 2008:
                return True, "老员工(2008前入职)"
        
        # 🎯 规则2: 毕业年份检查（不能晚于2008）
        max_grad_year = self.config.get("max_graduation_year", 2008)
        if grad_year > 0:
            if grad_year > max_grad_year:
                return False, f"毕业太晚({grad_year}>{max_grad_year})"
        
        # 🎯 规则3: 硕士第一份工作必须≥2011
        if degree_level == "master":
            min_master_year = self.config.get("master_first_job_year", 2011)
            if first_job_year > 0 and first_job_year < min_master_year:
                return False, f"硕士第一份工作过早({first_job_year}<{min_master_year})"
        
        # 🎯 规则4: 博士第一份工作必须≥2015
        if degree_level == "phd":
            min_phd_year = self.config.get("phd_first_job_year", 2015)
            if first_job_year > 0 and first_job_year < min_phd_year:
                return False, f"博士第一份工作过早({first_job_year}<{min_phd_year})"
        
        return True, "OK"
    
    def _extract_first_job_year(self, experiences):
        """提取最早一份工作的起始年份"""
        years = []
        for exp in experiences:
            duration = exp.get("duration", "")
            found_years = re.findall(r'(\d{4})', duration)
            for y in found_years:
                year = int(y)
                if 1980 <= year <= 2025:
                    years.append(year)
        return min(years) if years else 0
    
    def _detect_degree_level(self, educations):
        """判断学位等级: phd/master/bachelor/unknown"""
        for edu in educations:
            degree = (edu.get("degree", "") + " " + edu.get("school", "")).lower()
            if any(k in degree for k in ["phd", "ph.d", "doctor", "doctoral", "博士"]):
                return "phd"
            if any(k in degree for k in ["master", "msc", "ma", "mba", "m.s", "硕士"]):
                return "master"
            if any(k in degree for k in ["bachelor", "bs", "ba", "b.s", "b.a", "本科", "学士"]):
                return "bachelor"
        return "unknown"
    
    def calculate_score(self, profile):
        """🔥 质量评分（0-100）"""
        score = 60
        
        followers = profile.get("followers", 0)
        if 100 <= followers <= 500:
            score += 20
        elif 500 <= followers <= 1000:
            score += 15
        elif 50 <= followers <= 100:
            score += 10
        
        if profile.get("gender") == "female" and profile.get("gender_confidence", 0) >= 0.7:
            score += 10
        
        exp_count = profile.get("experience_count", 0)
        if exp_count >= 3:
            score += 5
        elif exp_count >= 1:
            score += 3
        
        if profile.get("top_school"):
            score += 5
        
        return min(score, 100)
# ========================================================================
# 📋 八、实时监控看板（升级版）
# ========================================================================
class Dashboard:
    """🔥 Rich图形化看板 V4 - 清理重复+修复状态刷新"""
    
    def __init__(self, config):
        self.config = config
        self.stats = {
            "total_windows": 0,
            "active_windows": 0,
            "logged_in": 0,
            "total_saved": 0,
            "total_visited": 0,
            "total_filtered": 0,
            "female_found": 0,
            "small_v_found": 0,
            "high_quality": 0,
            "current_tasks": {},
            "login_countdown": {},
        }
        self.start_time = time.time()
        self.lock = threading.Lock()
        self.running = False
        self.live = None
        self.console = None
        self._has_rich = False
        self._has_rich = False
        self._last_lines = 0
        try:
            from rich.console import Console
            from rich.live import Live
            from rich.panel import Panel
            from rich.table import Table
            from rich.text import Text
            self.Console = Console
            self.Live = Live
            self.Panel = Panel
            self.Table = Table
            self.Text = Text
            self.console = self.console = Console(force_terminal=True, force_interactive=True, width=200)
            self._has_rich = True
        except ImportError:
            pass
    
    def update(self, key, delta=None, value=None):
        with self.lock:
            if value is not None:
                self.stats[key] = value
            elif delta is not None:
                self.stats[key] = self.stats.get(key, 0) + delta
    
    def set_task(self, window_id, task):
        with self.lock:
            self.stats["current_tasks"][window_id] = task
    
    def start_login_countdown(self, window_id, timeout):
        with self.lock:
            self.stats["login_countdown"][window_id] = {
                "start": time.time(),
                "timeout": timeout
            }
    
    def stop_login_countdown(self, window_id):
        with self.lock:
            if window_id in self.stats["login_countdown"]:
                del self.stats["login_countdown"][window_id]
    
    def start(self):
        self.running = True
        if self._has_rich:
            threading.Thread(target=self._rich_loop, daemon=True).start()
        else:
            threading.Thread(target=self._basic_loop, daemon=True).start()
    
    def _make_dashboard(self):
        """生成看板"""
        elapsed = time.time() - self.start_time
        h, r = divmod(int(elapsed), 3600)
        m, s = divmod(r, 60)
        time_str = f"{h:02d}:{m:02d}:{s:02d}"
        
        # 标题
        title_table = self.Table.grid(padding=(0, 1))
        title_table.add_column(justify="left")
        title_table.add_column(justify="right")
        title_table.add_row(
            self.Text("🦆 阿鹤精准获客系统", style="bold magenta"),
            self.Text(f"⏱️ {time_str}", style="bold cyan")
        )
        title_panel = self.Panel(title_table, border_style="bright_magenta", padding=(0, 1))
        
        # 数据
        stats_table = self.Table.grid(padding=(0, 2))
        for _ in range(5):
            stats_table.add_column(justify="left")
        
        stats_table.add_row(
            f"[cyan]🖥️ {self.stats['active_windows']}/{self.stats['total_windows']}[/cyan]",
            f"[green]✅ {self.stats['logged_in']}[/green]",
            f"[yellow]💾 {self.stats['total_saved']}[/yellow]",
            f"[blue]👀 {self.stats['total_visited']}[/blue]",
            f"[red]🚫 {self.stats['total_filtered']}[/red]"
        )
        stats_table.add_row(
            f"[magenta]👩 {self.stats['female_found']}[/magenta]",
            f"[cyan]🎯 {self.stats['small_v_found']}[/cyan]",
            f"[yellow]⭐ {self.stats['high_quality']}[/yellow]",
            "", ""
        )
        stats_panel = self.Panel(stats_table, border_style="bright_cyan", padding=(0, 1))
        
        # 登录倒计时
        login_panel = None
        countdown = self.stats.get("login_countdown", {})
        if countdown:
            login_table = self.Table.grid(padding=(0, 1))
            login_table.add_column()
            
            for wid in sorted(countdown.keys()):
                info = countdown[wid]
                elapsed_login = time.time() - info["start"]
                remaining = max(0, info["timeout"] - elapsed_login)
                mm, ss = divmod(int(remaining), 60)
                
                if remaining > 600:
                    color = "yellow"
                elif remaining > 300:
                    color = "orange1"
                else:
                    color = "red"
                
                login_table.add_row(
                    f"[bold yellow][W{wid}][/bold yellow] "
                    f"⏳ [white]请登录[/white] "
                    f"剩余 [{color}]{mm:02d}:{ss:02d}[/{color}]"
                )
            
            login_panel = self.Panel(
                login_table,
                title="[bold yellow]🔐 等待登录[/bold yellow]",
                border_style="bright_yellow",
                padding=(0, 1)
            )
        
        # 任务
        tasks = self.stats["current_tasks"]
        tasks_table = self.Table.grid(padding=(0, 1))
        tasks_table.add_column()
        
        if tasks:
            for wid in sorted(tasks.keys()):
                task_str = str(tasks[wid])
                if "✅" in task_str or "完成" in task_str:
                    color = "green"
                elif "❌" in task_str or "失败" in task_str or "关闭" in task_str:
                    color = "red"
                elif "🔐" in task_str or "登录" in task_str:
                    color = "yellow"
                elif "🔗" in task_str or "🔍" in task_str or "采集" in task_str:
                    color = "cyan"
                else:
                    color = "white"
                tasks_table.add_row(f"[bold]W{wid}:[/bold] [{color}]{task_str}[/{color}]")
        else:
            tasks_table.add_row("[dim]等待任务...[/dim]")
        
        tasks_panel = self.Panel(tasks_table, border_style="bright_yellow", padding=(0, 1))
        
        # 组合
        main_table = self.Table.grid()
        main_table.add_column()
        if login_panel:
            main_table.add_row(login_panel)
        main_table.add_row(title_panel)
        main_table.add_row(stats_panel)
        main_table.add_row(tasks_panel)
        
        return main_table
    
    def _rich_loop(self):
        """PowerShell不兼容Rich Live，降级为basic模式"""
        self._basic_loop()
    
    def _basic_loop(self):
        """基础模式 - 原地刷新看板（不刷屏）"""
        # 先打印一次初始看板
        self._basic_display(first=True)
        
        while self.running:
            time.sleep(1)
            if not self.running:
                break
            self._basic_display(first=False)
    
    def _basic_display(self, first=False):
        """科技感看板 - 原地刷新"""
        import sys
        
        elapsed = time.time() - self.start_time
        h, r = divmod(int(elapsed), 3600)
        m, s = divmod(r, 60)
        
        # ========== ANSI颜色 ==========
        C = {
            "cyan": "\033[96m",
            "green": "\033[92m",
            "yellow": "\033[93m",
            "red": "\033[91m",
            "magenta": "\033[95m",
            "blue": "\033[94m",
            "white": "\033[97m",
            "orange": "\033[38;5;208m",
            "pink": "\033[38;5;213m",
            "lime": "\033[38;5;154m",
            "gold": "\033[38;5;220m",
            "bold": "\033[1m",
            "dim": "\033[2m",
            "reset": "\033[0m",
            "gray": "\033[90m",
        }
        
        lines = []
        
        # ========== 顶部：标题栏 ==========
        lines.append(f"{C['cyan']}╔══════════════════════════════════════════════════════════════════════╗{C['reset']}")
        
        title = f"{C['bold']}{C['magenta']}🦆 阿鹤精准获客系统{C['reset']} {C['dim']}│{C['reset']} {C['cyan']}v2.0{C['reset']}"
        time_display = f"{C['bold']}{C['gold']}⏱  {h:02d}:{m:02d}:{s:02d}{C['reset']}"
        lines.append(f"{C['cyan']}║{C['reset']}  {title}" + " " * 27 + f"{time_display}  {C['cyan']}║{C['reset']}")
        
        lines.append(f"{C['cyan']}╠══════════════════════════════════════════════════════════════════════╣{C['reset']}")
        
        # ========== 状态栏：窗口进度条 ==========
        active = self.stats['active_windows']
        total = self.stats['total_windows'] or 1
        bar_len = 20
        filled = int(bar_len * active / total) if total > 0 else 0
        bar = f"{C['green']}{'█' * filled}{C['gray']}{'░' * (bar_len - filled)}{C['reset']}"
        
        win_status = f"{C['bold']}🖥  窗口{C['reset']} [{bar}] {C['cyan']}{active}/{total}{C['reset']}"
        lines.append(f"{C['cyan']}║{C['reset']}  {win_status}" + " " * 25 + f"{C['cyan']}║{C['reset']}")
        
        # ========== 数据统计行 ==========
        stats1 = (
            f"{C['green']}✅ 登录{C['reset']} {C['bold']}{self.stats['logged_in']:>3}{C['reset']}  "
            f"{C['yellow']}💾 保存{C['reset']} {C['bold']}{self.stats['total_saved']:>3}{C['reset']}  "
            f"{C['blue']}👀 访问{C['reset']} {C['bold']}{self.stats['total_visited']:>3}{C['reset']}  "
            f"{C['red']}🚫 过滤{C['reset']} {C['bold']}{self.stats['total_filtered']:>3}{C['reset']}"
        )
        lines.append(f"{C['cyan']}║{C['reset']}  {stats1}" + "  " + f"{C['cyan']}║{C['reset']}")
        
        stats2 = (
            f"{C['pink']}👩 女性{C['reset']} {C['bold']}{self.stats['female_found']:>3}{C['reset']}  "
            f"{C['lime']}🎯 小V{C['reset']}  {C['bold']}{self.stats['small_v_found']:>3}{C['reset']}  "
            f"{C['gold']}⭐ 高质{C['reset']} {C['bold']}{self.stats['high_quality']:>3}{C['reset']}"
        )
        lines.append(f"{C['cyan']}║{C['reset']}  {stats2}" + " " * 24 + f"{C['cyan']}║{C['reset']}")
        
        # ========== 登录倒计时区 ==========
        countdown = self.stats.get("login_countdown", {})
        shown_wids = set()
        
        if countdown:
            lines.append(f"{C['cyan']}╠══════════════════════════════════════════════════════════════════════╣{C['reset']}")
            lines.append(f"{C['cyan']}║{C['reset']}  {C['bold']}{C['yellow']}⚡ 登录等待区{C['reset']}" + " " * 55 + f"{C['cyan']}║{C['reset']}")
            
            for wid in sorted(countdown.keys()):
                info = countdown[wid]
                remaining = max(0, info["timeout"] - (time.time() - info["start"]))
                mm, ss = divmod(int(remaining), 60)
                total_t = info["timeout"]
                
                # 进度条（越来越短）
                pct = remaining / total_t if total_t > 0 else 0
                pbar_len = 15
                pbar_filled = int(pbar_len * pct)
                
                if pct > 0.5:
                    pbar_color = C['green']
                elif pct > 0.2:
                    pbar_color = C['yellow']
                else:
                    pbar_color = C['red']
                
                pbar = f"{pbar_color}{'▰' * pbar_filled}{C['gray']}{'▱' * (pbar_len - pbar_filled)}{C['reset']}"
                time_color = C['green'] if pct > 0.5 else (C['yellow'] if pct > 0.2 else C['red'])
                
                line = (
                    f"{C['cyan']}║{C['reset']}    "
                    f"{C['bold']}[W{wid}]{C['reset']} "
                    f"🔐 等待登录  [{pbar}]  "
                    f"{time_color}{mm:02d}:{ss:02d}{C['reset']}"
                )
                lines.append(line + " " * 5 + f"{C['cyan']}║{C['reset']}")
                shown_wids.add(wid)
        
        # ========== 窗口任务区 ==========
        remaining_tasks = {k: v for k, v in self.stats['current_tasks'].items() if k not in shown_wids}
        
        if remaining_tasks:
            lines.append(f"{C['cyan']}╠══════════════════════════════════════════════════════════════════════╣{C['reset']}")
            lines.append(f"{C['cyan']}║{C['reset']}  {C['bold']}{C['magenta']}🚀 采集任务区{C['reset']}" + " " * 55 + f"{C['cyan']}║{C['reset']}")
            
            for wid in sorted(remaining_tasks.keys()):
                task = remaining_tasks[wid]
                if "✅" in task or "完成" in task:
                    color = C['green']
                    icon = "🟢"
                elif "❌" in task or "关闭" in task or "失败" in task:
                    color = C['red']
                    icon = "🔴"
                elif "🔐" in task:
                    color = C['yellow']
                    icon = "🟡"
                elif "🔗" in task or "🔍" in task or "采集" in task:
                    color = C['cyan']
                    icon = "🔵"
                else:
                    color = C['white']
                    icon = "⚪"
                
                # 截断太长的任务
                task_display = task[:50] if len(task) > 50 else task
                line = f"{C['cyan']}║{C['reset']}    {icon} {C['bold']}W{wid}:{C['reset']} {color}{task_display}{C['reset']}"
                lines.append(line + "  " + f"{C['cyan']}║{C['reset']}")
        
        # ========== 底部 ==========
        lines.append(f"{C['cyan']}╚══════════════════════════════════════════════════════════════════════╝{C['reset']}")
        
        total_lines = len(lines)
        
        if first or self._last_lines == 0:
            # 首次打印
            sys.stdout.write("\n".join(lines) + "\n")
            sys.stdout.flush()
            self._last_lines = total_lines
        else:
            # 🔥 原地刷新
            # 光标上移到看板第一行的位置
            sys.stdout.write(f"\033[{self._last_lines}F")  # 🔥 F=光标移到N行之上的行首
            # 清除从光标到屏幕末尾
            sys.stdout.write("\033[0J")
            # 重新打印
            sys.stdout.write("\n".join(lines) + "\n")
            sys.stdout.flush()
            self._last_lines = total_lines
    
    def display(self):
        """手动刷新"""
        self._basic_display(first=False)
    
    def final_report(self, results):
        """最终报告 - 科技感版本"""
        self.running = False
        time.sleep(1.5)
        
        elapsed = time.time() - self.start_time
        h, r = divmod(int(elapsed), 3600)
        m, s = divmod(r, 60)
        
        C_CYAN = "\033[96m"
        C_GREEN = "\033[92m"
        C_YELLOW = "\033[93m"
        C_RED = "\033[91m"
        C_MAGENTA = "\033[95m"
        C_GOLD = "\033[38;5;220m"
        C_BOLD = "\033[1m"
        C_RESET = "\033[0m"
        
        print()
        print(f"{C_CYAN}╔══════════════════════════════════════════════════════════════════════╗{C_RESET}")
        print(f"{C_CYAN}║{C_RESET}  {C_BOLD}{C_GOLD}🎉 采集任务完成 - 精准获客报告{C_RESET}" + " " * 38 + f"{C_CYAN}║{C_RESET}")
        print(f"{C_CYAN}╠══════════════════════════════════════════════════════════════════════╣{C_RESET}")
        print(f"{C_CYAN}║{C_RESET}  ⏱  总耗时:       {C_BOLD}{C_CYAN}{h:02d}:{m:02d}:{s:02d}{C_RESET}" + " " * 46 + f"{C_CYAN}║{C_RESET}")
        print(f"{C_CYAN}║{C_RESET}  💾 保存客户:     {C_BOLD}{C_YELLOW}{self.stats['total_saved']}{C_RESET}" + " " * 50 + f"{C_CYAN}║{C_RESET}")
        print(f"{C_CYAN}║{C_RESET}  👀 访问用户:     {C_BOLD}{self.stats['total_visited']}{C_RESET}" + " " * 50 + f"{C_CYAN}║{C_RESET}")
        print(f"{C_CYAN}║{C_RESET}  🚫 过滤掉:       {C_BOLD}{C_RED}{self.stats['total_filtered']}{C_RESET}" + " " * 50 + f"{C_CYAN}║{C_RESET}")
        print(f"{C_CYAN}║{C_RESET}  👩 女性客户:     {C_BOLD}{C_MAGENTA}{self.stats['female_found']}{C_RESET}" + " " * 50 + f"{C_CYAN}║{C_RESET}")
        print(f"{C_CYAN}║{C_RESET}  🎯 精准小V:      {C_BOLD}{C_GREEN}{self.stats['small_v_found']}{C_RESET}" + " " * 50 + f"{C_CYAN}║{C_RESET}")
        print(f"{C_CYAN}║{C_RESET}  ⭐ 高质量(80+):  {C_BOLD}{C_GOLD}{self.stats['high_quality']}{C_RESET}" + " " * 50 + f"{C_CYAN}║{C_RESET}")
        print(f"{C_CYAN}╠══════════════════════════════════════════════════════════════════════╣{C_RESET}")
        print(f"{C_CYAN}║{C_RESET}  {C_BOLD}📋 窗口详情:{C_RESET}" + " " * 54 + f"{C_CYAN}║{C_RESET}")
        for r in results:
            status = r['status']
            if "成功" in status or "✅" in status:
                color = C_GREEN
            elif "关闭" in status or "失败" in status:
                color = C_RED
            else:
                color = C_YELLOW
            line = f"    W{r['window_id']}: {color}{status[:30]}{C_RESET} - 保存 {C_BOLD}{r.get('saved',0)}{C_RESET} 人"
            print(f"{C_CYAN}║{C_RESET}  {line}" + "  " + f"{C_CYAN}║{C_RESET}")
        print(f"{C_CYAN}╚══════════════════════════════════════════════════════════════════════╝{C_RESET}")
        print()
# ========================================================================
# 📋 九、智能登录
# ========================================================================
def smart_login(page, config, window_id, dashboard=None, login_event=None):
    """🔥 智能登录 V4 - Proxy浏览器适配版"""
    timeout = config["linkedin"]["login_timeout"]
    
    # 🔥 先检测当前页面是否已登录（Proxy浏览器可能直接打开了LinkedIn）
    try:
        current_url = page.url.lower()
        logger.log(f"当前URL: {current_url[:80]}", "DEBUG", window_id)
        
        # 如果当前已在LinkedIn，直接检测
        if "linkedin.com" in current_url and "/login" not in current_url:
            time.sleep(2)
            if is_logged_in(page):
                if dashboard:
                    dashboard.stop_login_countdown(window_id)
                    dashboard.update("logged_in", delta=1)
                    dashboard.set_task(window_id, "✅ 已登录-准备采集")
                logger.log("✅ 已登录（当前页面）", "SUCCESS", window_id)
                if login_event:
                    login_event.set()
                return "logged_in"
    except:
        pass
    
    # 第一次检测：访问 feed
    try:
        page.goto("https://www.linkedin.com/feed/", timeout=30000)
        time.sleep(6) # 🔥 等待完全加载
        
        # 🔥 连续检测3次确认（避免页面未加载完就误判）
        logged_in_confirmed = 0
        for _ in range(3):
            if is_logged_in(page):
                logged_in_confirmed += 1
            time.sleep(1)
        
        if logged_in_confirmed >= 2:  # 3次里至少2次都显示已登录
            if dashboard:
                dashboard.stop_login_countdown(window_id)
                dashboard.update("logged_in", delta=1)
                dashboard.set_task(window_id, "✅ 已登录-准备采集")
            logger.log("✅ 已登录", "SUCCESS", window_id)
            if login_event:
                login_event.set()
            return "logged_in"
    except Exception as e:
        if _is_closed_error(str(e)):
            _handle_closed(dashboard, window_id, login_event)
            return "closed"
    
    # 跳转登录页
    try:
        page.goto("https://www.linkedin.com/login", timeout=30000)
        time.sleep(3)
    except Exception as e:
        if _is_closed_error(str(e)):
            _handle_closed(dashboard, window_id, login_event)
            return "closed"
    
    start = time.time()
    fail_count = 0
    last_log_time = 0
    
    while time.time() - start < timeout:
        # 🔥 关键：每次检测都确认多次
        try:
            confirmed = 0
            for _ in range(2):
                if is_logged_in(page):
                    confirmed += 1
                time.sleep(0.8)
            
            if confirmed >= 2:  # 必须2次都确认
                # 🔥 额外延迟3秒，让页面完全稳定
                time.sleep(3)
                
                # 再次确认
                if is_logged_in(page):
                    if dashboard:
                        dashboard.stop_login_countdown(window_id)
                        dashboard.update("logged_in", delta=1)
                        dashboard.set_task(window_id, "✅ 登录成功-准备采集")
                    logger.log("🎉 登录成功！", "SUCCESS", window_id)
                    if login_event:
                        login_event.set()
                    time.sleep(3)  # 稳定等待
                    return "logged_in"
        except Exception as e:
            if _is_closed_error(str(e)):
                fail_count += 1
                if fail_count >= 5:
                    _handle_closed(dashboard, window_id, login_event)
                    return "closed"
        
        # 窗口存活探测（每15秒log一次）
        try:
            _ = page.evaluate("1+1")
            fail_count = 0
        except Exception as e:
            if _is_closed_error(str(e)):
                fail_count += 1
                now = time.time()
                if now - last_log_time > 15:
                    logger.log(f"窗口探测失败 {fail_count}/5", "DEBUG", window_id)
                    last_log_time = now
                if fail_count >= 5:
                    _handle_closed(dashboard, window_id, login_event)
                    return "closed"
                time.sleep(2)
                continue
        
        time.sleep(3)
    
    # 超时
    if dashboard:
        dashboard.stop_login_countdown(window_id)
        dashboard.set_task(window_id, "❌ 超时")
    logger.log("❌ 登录超时", "ERROR", window_id)
    if login_event:
        login_event.set()
    return "timeout"
def _is_closed_error(err_msg):
    """🔥 严格判断 - 只匹配真正的'窗口已关闭'信号"""
    err = str(err_msg).lower()
    # ✅ 只匹配非常明确的关闭信号，排除正常导航异常
    strict_keywords = [
        "browser has been closed",
        "target page, context or browser has been closed",
        "target closed",
        "browser closed",
        "browser has disconnected",
        "websocket closed",
        "websocket is closed",
        "connection closed",
        "page.goto: target page",
    ]
    return any(k in err for k in strict_keywords)
def _handle_closed(dashboard, window_id, login_event):
    """统一处理窗口关闭"""
    if dashboard:
        dashboard.stop_login_countdown(window_id)
        dashboard.set_task(window_id, "❌ 窗口已关闭")
        dashboard.update("active_windows", delta=-1)
    logger.log("⚠️ 窗口被关闭", "WARNING", window_id)
    if login_event:
        login_event.set()

def is_logged_in(page):
    """🔥 平衡版登录检测 - 准确 + 不会误判"""
    try:
        url = page.url.lower()
        
        # ❌ 明确的未登录URL
        if "/login" in url or "/signup" in url:
            return False
        if "/checkpoint" in url or "/authwall" in url:
            return False
        if "/uas/login" in url:
            return False
        
        # 🔥 先检测明确的登录表单（最可靠的判断）
        try:
            if page.locator("input#username").count() > 0:
                # 有用户名输入框 → 未登录
                return False
            if page.locator("input[name='session_key']").count() > 0:
                return False
        except:
            pass
        
        # 🔥 URL判断：在 LinkedIn 任何非登录页都认为登录
        if "linkedin.com" not in url:
            return False  # 不在 LinkedIn 域名
        
        # 🔥 检测任一登录后才有的元素
        try:
            # nav 导航栏
            if page.locator("nav#global-nav").count() > 0:
                return True
            # 个人头像
            if page.locator("img.global-nav__me-photo").count() > 0:
                return True
            # 搜索框
            if page.locator("input.search-global-typeahead__input").count() > 0:
                return True
            # 我的菜单
            if page.locator("div.global-nav__me").count() > 0:
                return True
        except:
            pass
        
        # 🔥 兜底：URL是 /feed/in/等登录后页面
        if any(x in url for x in ["/feed/", "/in/", "/mynetwork/", "/messaging/", 
                                    "/jobs/", "/search/", "/notifications/"]):
            return True
        
        return False
    except:
        return False
# ========================================================================
# 📋 十、🔥🔥🔥 升级版Profile解析器（A1+A2+A3+A4核心）
# ========================================================================

class ProfileParser:
    """完整Profile解析 - 采集粉丝/头像/经历/教育"""
    
    def __init__(self, page, gender_detector):
        self.page = page
        self.gender = gender_detector
    
    def parse(self, url):
        """完整解析Profile页面"""
        result = {
            "url": url, "name": "", "title": "", "location": "",
            "followers": 0, "connections": 0,
            "avatar_url": "", "gender": "unknown", "gender_confidence": 0.0,
            "current_company": "", "experience_count": 0, "experience_json": "[]",
            "top_school": "", "graduation_year": 0, "education_json": "[]",
            # 🔥 阶段A新增字段（现在先占位，阶段B会填充）
            "has_recent_post": 0,
            "has_recent_like": 0,
            "last_post_days": 999,
            "seed_url": "",
            "source_post_url": "",
        }
        
        try:
            # 滚动加载所有内容
            for _ in range(5):
                self.page.mouse.wheel(0, 800)
                time.sleep(1)
            
            # 基础信息
            result["name"] = self._get_text("h1")
            result["title"] = self._get_text("div.text-body-medium.break-words")
            result["location"] = self._get_text("span.text-body-small.inline.t-black--light")
            
            # 🔥 A1 粉丝数+连接数
            followers, connections = self._parse_followers()
            result["followers"] = followers
            result["connections"] = connections
            
            # 🔥 A2 头像+性别
            result["avatar_url"] = self._get_avatar()
            gender, conf = self.gender.detect_from_avatar(result["avatar_url"], result["name"])
            result["gender"] = gender
            result["gender_confidence"] = conf
            
            # 🔥 A3 工作经历
            experiences = self._parse_experience()
            result["experience_json"] = json.dumps(experiences, ensure_ascii=False)
            result["experience_count"] = len(experiences)
            if experiences:
                result["current_company"] = experiences[0].get("company", "")
            
            # 🔥 A4 教育背景
            educations = self._parse_education()
            result["education_json"] = json.dumps(educations, ensure_ascii=False)
            if educations:
                result["top_school"] = educations[0].get("school", "")
                result["graduation_year"] = educations[0].get("end_year", 0)
        
        except Exception as e:
            logger.log(f"解析异常: {e}", "ERROR")
        
        return result
    
    def _get_text(self, selector):
        try:
            el = self.page.locator(selector).first
            return el.inner_text().strip() if el.count() > 0 else ""
        except:
            return ""
    
    def _parse_followers(self):
        """A1: 解析粉丝数和连接数"""
        followers, connections = 0, 0
        try:
            # 粉丝数
            selectors = [
                "p.text-body-small:has-text('followers')",
                "span:has-text('followers')",
                "a[href*='followers'] span"
            ]
            for sel in selectors:
                try:
                    el = self.page.locator(sel).first
                    if el.count() > 0:
                        text = el.inner_text()
                        match = re.search(r'([\d,]+)\s*followers', text, re.I)
                        if match:
                            followers = int(match.group(1).replace(",", ""))
                            break
                except:
                    continue
            
            # 连接数
            try:
                el = self.page.locator("span:has-text('connections')").first
                if el.count() > 0:
                    text = el.inner_text()
                    match = re.search(r'([\d,]+)', text)
                    if match:
                        connections = int(match.group(1).replace(",", ""))
                    # 500+ 的情况
                    if "500+" in text:
                        connections = 500
            except:
                pass
        except Exception as e:
            logger.log(f"粉丝数解析失败: {e}", "DEBUG")
        
        return followers, connections
    
    def _get_avatar(self):
        """A2: 获取头像URL"""
        try:
            selectors = [
                "img.pv-top-card-profile-picture__image",
                "img.profile-photo-edit__preview",
                "button.profile-photo-edit__edit-btn img",
                "img[alt*='profile']"
            ]
            for sel in selectors:
                try:
                    el = self.page.locator(sel).first
                    if el.count() > 0:
                        src = el.get_attribute("src")
                        if src and "ghosts" not in src:
                            return src
                except:
                    continue
        except:
            pass
        return ""
    
    def _parse_experience(self):
        """A3: 解析工作经历"""
        experiences = []
        try:
            # 滚动到Experience部分
            try:
                self.page.locator("section:has(div#experience)").scroll_into_view_if_needed()
                time.sleep(1)
            except:
                pass
            
            items = self.page.locator("section:has(div#experience) li.artdeco-list__item").all()
            
            for item in items[:5]:  # 最多5条
                try:
                    text = item.inner_text()
                    lines = [l.strip() for l in text.split("\n") if l.strip()]
                    
                    exp = {
                        "title": lines[0] if len(lines) > 0 else "",
                        "company": lines[1] if len(lines) > 1 else "",
                        "duration": lines[2] if len(lines) > 2 else "",
                    }
                    
                    # 清理公司名（有时带·全职等）
                    if "·" in exp["company"]:
                        exp["company"] = exp["company"].split("·")[0].strip()
                    
                    if exp["title"]:
                        experiences.append(exp)
                except:
                    continue
        except Exception as e:
            logger.log(f"工作经历解析失败: {e}", "DEBUG")
        
        return experiences
    
    def _parse_education(self):
        """A4: 解析教育背景"""
        educations = []
        try:
            try:
                self.page.locator("section:has(div#education)").scroll_into_view_if_needed()
                time.sleep(1)
            except:
                pass
            
            items = self.page.locator("section:has(div#education) li.artdeco-list__item").all()
            
            for item in items[:3]:
                try:
                    text = item.inner_text()
                    lines = [l.strip() for l in text.split("\n") if l.strip()]
                    
                    edu = {
                        "school": lines[0] if len(lines) > 0 else "",
                        "degree": lines[1] if len(lines) > 1 else "",
                        "duration": lines[2] if len(lines) > 2 else "",
                        "start_year": 0, "end_year": 0
                    }
                    
                    # 提取年份
                    years = re.findall(r'(\d{4})', edu.get("duration", ""))
                    if years:
                        edu["start_year"] = int(years[0]) if len(years) > 0 else 0
                        edu["end_year"] = int(years[-1]) if len(years) > 1 else int(years[0])
                    
                    if edu["school"]:
                        educations.append(edu)
                except:
                    continue
        except Exception as e:
            logger.log(f"教育背景解析失败: {e}", "DEBUG")
        
        return educations


# ========================================================================
# 📋 十一、搜索模式采集（升级版）
# ========================================================================

class SearchScraper:
    def __init__(self, page, config, db, dashboard, window_id):
        self.page = page
        self.config = config
        self.db = db
        self.dashboard = dashboard
        self.window_id = window_id
        self.filter = Filter(config)
        self.parser = ProfileParser(page, self.filter.gender_detector)
    
    def _is_page_alive(self):
        """🔥 检测窗口是否还活着"""
        try:
            self.page.evaluate("1+1")
            return True
        except:
            return False
    
    def run(self):
        keywords = self.config["search_mode"]["keywords"]
        
        # 🔥 动态获取总窗口数（适配任意窗口数量）
        total_windows = self.dashboard.stats.get("total_windows", 1)
        if total_windows < 1:
            total_windows = 1
        
        # 按窗口轮询分配关键词
        my_kws = [k for i, k in enumerate(keywords) if i % total_windows == (self.window_id - 1)]
        logger.log(
            f"分配{len(my_kws)}个关键词 (总{len(keywords)}, {total_windows}窗口)",
            "INFO", self.window_id
        )
        
        total_saved = 0
        for idx, kw in enumerate(my_kws, 1):
            # 🔥 窗口存活检测
            if not self._is_page_alive():
                logger.log(
                    f"窗口已关闭，停止搜索（已完成 {idx-1}/{len(my_kws)}）",
                    "WARNING", self.window_id
                )
                self.dashboard.set_task(self.window_id, "❌ 窗口关闭-已停止")
                break
            
            self.dashboard.set_task(self.window_id, f"🔍 [{idx}/{len(my_kws)}] {kw}")
            
            try:
                saved = self._search(kw)
                total_saved += saved
            except Exception as e:
                if _is_closed_error(str(e)):
                    logger.log("窗口已关闭，停止搜索", "WARNING", self.window_id)
                    self.dashboard.set_task(self.window_id, "❌ 窗口关闭-已停止")
                    break
                logger.log(f"搜索异常: {e}", "ERROR", self.window_id)
                continue
            
            time.sleep(random.uniform(*self.config["linkedin"]["keyword_rest"]))
        
        return total_saved
    
    def _search(self, keyword):
        saved = 0
        encoded = urllib.parse.quote(keyword)
        geo = self.config["search_mode"]["geo_filter"]
        geo_str = urllib.parse.quote(json.dumps(geo))
        url = f"https://www.linkedin.com/search/results/people/?keywords={encoded}&geoUrn={geo_str}"
        
        try:
            self.page.goto(url, timeout=60000)
            time.sleep(random.uniform(*self.config["linkedin"]["search_delay"]))
        except Exception as e:
            if _is_closed_error(str(e)):
                raise
            logger.log(f"搜索失败: {e}", "ERROR", self.window_id)
            return 0
        
        for page_num in range(1, self.config["linkedin"]["pages_per_keyword"] + 1):
            # 🔥 每页前检测窗口
            if not self._is_page_alive():
                logger.log("窗口已关闭，停止分页", "WARNING", self.window_id)
                break
            
            self.dashboard.set_task(self.window_id, f"🔍 {keyword} - P{page_num}")
            
            # 滚动加载
            try:
                for _ in range(4):
                    self.page.mouse.wheel(0, random.randint(500, 900))
                    time.sleep(random.uniform(*self.config["linkedin"]["scroll_delay"]))
            except Exception as e:
                if _is_closed_error(str(e)):
                    raise
            
            # 收集候选链接
            candidate_urls = self._extract_candidate_urls()
            
            # 🔥 深度采集每个候选
            for candidate_url in candidate_urls:
                # 🔥 每次都检测窗口
                if not self._is_page_alive():
                    logger.log("窗口已关闭，停止采集", "WARNING", self.window_id)
                    return saved
                
                if self.db.exists(candidate_url):
                    continue
                
                # 深度采集
                if self.config["linkedin"]["deep_scrape"]:
                    try:
                        profile = self.parser.parse(candidate_url)
                    except Exception as e:
                        if _is_closed_error(str(e)):
                            raise
                        logger.log(f"解析异常: {e}", "ERROR", self.window_id)
                        continue
                    
                    self.dashboard.update("total_visited", delta=1)
                    
                    if not profile["name"]:
                        continue
                    
                    ok, reason = self.filter.is_valid(profile)
                    if ok:
                        profile["keyword"] = keyword
                        profile["source"] = "search"
                        profile["window_id"] = self.window_id
                        profile["quality_score"] = self.filter.calculate_score(profile)
                        profile["created_at"] = datetime.now().isoformat()
                        
                        if self.db.save(profile):
                            saved += 1
                            self.dashboard.update("total_saved", delta=1)
                            if profile["gender"] == "female":
                                self.dashboard.update("female_found", delta=1)
                            if 50 <= profile["followers"] <= 1000:
                                self.dashboard.update("small_v_found", delta=1)
                            if profile["quality_score"] >= 80:
                                self.dashboard.update("high_quality", delta=1)
                            
                            logger.log(
                                f"✅ {profile['name']} | 粉丝:{profile['followers']} | "
                                f"性别:{profile['gender']} | 评分:{profile['quality_score']}",
                                "SUCCESS", self.window_id
                            )
                    else:
                        self.dashboard.update("total_filtered", delta=1)
                        logger.log(f"🚫 过滤: {reason}", "DEBUG", self.window_id)
                
                # 深度采集间隔
                time.sleep(random.uniform(3, 6))
                
                # 回搜索页继续
                try:
                    if self._is_page_alive():
                        self.page.goto(url + f"&page={page_num}", timeout=60000)
                        time.sleep(3)
                except Exception as e:
                    if _is_closed_error(str(e)):
                        raise
            
            if not self._next_page():
                break
        
        return saved
    
    def _extract_candidate_urls(self):
        """提取候选人URL列表"""
        urls = []
        try:
            links = self.page.locator("a[href*='/in/']").all()
            for link in links[:self.config["linkedin"]["cards_per_page"]]:
                try:
                    href = link.get_attribute("href")
                    if href and "/in/" in href:
                        clean_url = href.split("?")[0]
                        if clean_url not in urls:
                            urls.append(clean_url)
                except:
                    continue
        except:
            pass
        return urls
    
    def _next_page(self):
        try:
            btn = self.page.locator("button[aria-label='Next']")
            if btn.count() > 0 and btn.is_enabled():
                btn.click()
                time.sleep(random.uniform(4, 7))
                return True
        except:
            pass
        return False

# ========================================================================
# 📋 十二、链接库模式采集（升级版）
# ========================================================================

class LinkScraper:
    def __init__(self, page, config, db, dashboard, window_id):
        self.page = page
        self.config = config
        self.db = db
        self.dashboard = dashboard
        self.window_id = window_id
        self.filter = Filter(config)
        self.parser = ProfileParser(page, self.filter.gender_detector)
    
    def _is_page_alive(self):
        """检测窗口是否还活着"""
        try:
            self.page.evaluate("1+1")
            return True
        except:
            return False
    
    def run(self):
        # 加载链接文件
        links = self._load_links()
        if not links:
            logger.log("链接库为空", "WARNING", self.window_id)
            return 0
        
        # 🔥 只让W1初始化任务队列，避免并发问题
        if self.window_id == 1:
            # 先恢复上次卡住的任务
            recovered = self.db.recover_stale_tasks(timeout_minutes=10)
            if recovered > 0:
                logger.log(f"恢复{recovered}个卡住的任务", "INFO", self.window_id)
            
            # 初始化队列
            added = self.db.init_task_queue(links)
            stats = self.db.task_stats()
            logger.log(
                f"队列初始化: 新增{added} | 总{stats['total']} | "
                f"待处理{stats['pending']} | 已完成{stats['done']}",
                "INFO", self.window_id
            )
        else:
            # 其他窗口等W1初始化完
            time.sleep(3)
        
        batch_size = self.config["link_mode"]["batch_size"]
        total_saved = 0
        processed = 0
        empty_retries = 0
        
        while processed < batch_size:
            # 🔥 窗口存活检测
            if not self._is_page_alive():
                logger.log(
                    f"窗口已关闭，停止采集（已处理{processed}条）",
                    "WARNING", self.window_id
                )
                self.dashboard.set_task(self.window_id, "❌ 窗口关闭-已停止")
                break
            
            # 🔥 从数据库抢占一个任务
            url = self.db.claim_task(self.window_id)
            
            if not url:
                # 队列暂时空了，等一会再试
                empty_retries += 1
                if empty_retries >= 3:
                    logger.log(f"任务队列已空，共处理{processed}条", "INFO", self.window_id)
                    self.dashboard.set_task(self.window_id, "✅ 队列已空")
                    break
                time.sleep(2)
                continue
            
            empty_retries = 0
            processed += 1
            
            # 更新看板（显示剩余任务数）
            task_stats = self.db.task_stats()
            self.dashboard.set_task(
                self.window_id,
                f"🔗 [{processed}/{batch_size}] 剩余{task_stats['pending']}"
            )
            
            # 🔥 访问页面
            try:
                self.page.goto(url, timeout=60000)
                time.sleep(random.uniform(*self.config["linkedin"]["profile_delay"]))
            except Exception as e:
                if _is_closed_error(str(e)):
                    # 窗口关闭，任务还回队列给其他窗口
                    self.db.finish_task(url, "pending")
                    logger.log("窗口已关闭，任务已归还队列", "WARNING", self.window_id)
                    self.dashboard.set_task(self.window_id, "❌ 窗口关闭-已停止")
                    break
                logger.log(f"访问失败: {url[:50]} - {e}", "ERROR", self.window_id)
                self.db.finish_task(url, "failed")
                continue
            
            # 🔥 深度采集
            try:
                profile = self.parser.parse(url)
            except Exception as e:
                if _is_closed_error(str(e)):
                    self.db.finish_task(url, "pending")
                    logger.log("窗口已关闭，任务已归还队列", "WARNING", self.window_id)
                    break
                logger.log(f"解析异常: {e}", "ERROR", self.window_id)
                self.db.finish_task(url, "failed")
                continue
            
            self.dashboard.update("total_visited", delta=1)
            
            if not profile["name"]:
                logger.log(f"⚠️ 解析为空: {url[:50]}", "WARNING", self.window_id)
                self.db.finish_task(url, "failed")
                continue
            
            # 🔥 筛选
            ok, reason = self.filter.is_valid(profile)
            if ok:
                profile["keyword"] = ""
                profile["source"] = "link"
                profile["window_id"] = self.window_id
                profile["quality_score"] = self.filter.calculate_score(profile)
                profile["created_at"] = datetime.now().isoformat()
                
                if self.db.save(profile):
                    total_saved += 1
                    self.dashboard.update("total_saved", delta=1)
                    if profile["gender"] == "female":
                        self.dashboard.update("female_found", delta=1)
                    if 50 <= profile["followers"] <= 1000:
                        self.dashboard.update("small_v_found", delta=1)
                    if profile["quality_score"] >= 80:
                        self.dashboard.update("high_quality", delta=1)
                    
                    logger.log(
                        f"✅ {profile['name']} | 粉丝:{profile['followers']} | "
                        f"性别:{profile['gender']} | 公司:{profile['current_company'][:20]} | "
                        f"评分:{profile['quality_score']}",
                        "SUCCESS", self.window_id
                    )
            else:
                self.dashboard.update("total_filtered", delta=1)
                logger.log(f"🚫 {profile['name']}: {reason}", "DEBUG", self.window_id)
            
            # 🔥 不管筛选是否通过，任务都标记为done
            self.db.finish_task(url, "done")
            
            time.sleep(random.uniform(*self.config["link_mode"]["visit_delay"]))
        
        return total_saved
    
    def _load_links(self):
        path = Path(self.config["link_mode"]["link_file"])
        if not path.exists():
            path.write_text("# LinkedIn链接库\n", encoding="utf-8")
            return []
        links = []
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "/in/" in line:
                links.append(line.split("?")[0])
        return links
# ========================================================================
# 📋 十二、🔥 阶段B：反挖引擎（ReactionHunter）
# ========================================================================

class ReactionHunter:
    """
    🎯 完整5阶段反挖引擎
    
    流程：
    1. 从 links.txt 读取种子
    2. 种子主页 → 动态页 → REACTIONS标签
    3. 提取她点赞的3个帖子
    4. 进入帖子 → 打开点赞列表
    5. 列表预筛（亚裔+女性+非排除行业）
    6. 通过预筛 → 进主页深度筛选
    7. 全部通过 → 保存 + 回写 links.txt
    """
    
    def __init__(self, page, config, db, dashboard, window_id):
        self.page = page
        self.config = config
        self.db = db
        self.dashboard = dashboard
        self.window_id = window_id
        self.filter = Filter(config)
        self.parser = ProfileParser(page, self.filter.gender_detector)
        
        # 🔥 人类行为模拟器
        speed = config.get("reaction_mode", {}).get("speed", "medium")
        if HAS_REACTION_ENGINE:
            self.human = HumanSimulator(speed=speed)
            self.crawler = ReactionCrawler(page, self.human, logger, window_id)
        else:
            self.human = None
            self.crawler = None
        
        # 🔥 配置参数
        rm = config.get("reaction_mode", {})
        self.posts_per_seed = rm.get("posts_per_seed", 3)
        self.users_per_post = rm.get("users_per_post", 50)
        self.max_seeds = rm.get("max_seeds_per_window", 30)
        self.auto_writeback = rm.get("auto_writeback", True)
        self.writeback_file = rm.get("writeback_file", "")
        
        # 统计
        self.saved_count = 0
        self.visited_seeds = 0
        self.total_harvested = 0
    
    def _is_page_alive(self):
        """检测窗口是否还活着"""
        try:
            self.page.evaluate("1+1")
            return True
        except:
            return False
    
    def run(self):
        """🔥 主入口：执行完整5阶段流程"""
        if not self.crawler:
            logger.log("❌ 反挖引擎未加载，跳过", "ERROR", self.window_id)
            return 0
        
        # 加载种子
        seeds = self._load_seeds()
        if not seeds:
            logger.log("⚠️ 链接库为空", "WARNING", self.window_id)
            return 0
        
        # W1 初始化种子队列
        if self.window_id == 1:
            added = self.db.init_seeds(seeds)
            stats = self.db.seed_stats()
            logger.log(
                f"🌱 种子队列: 新增{added} | 总{stats['total']} | "
                f"待挖{stats['pending']} | 已挖{stats['done']}",
                "INFO", self.window_id
            )
        else:
            time.sleep(3)  # 等W1初始化
        
        # 🔥 主循环：逐个处理种子
        while self.visited_seeds < self.max_seeds:
            # 窗口存活检测
            if not self._is_page_alive():
                logger.log("窗口已关闭，停止挖掘", "WARNING", self.window_id)
                self.dashboard.set_task(self.window_id, "❌ 窗口关闭")
                break
            
            # 抢占种子
            seed_url = self.db.claim_seed(self.window_id)
            if not seed_url:
                logger.log("种子队列已空", "INFO", self.window_id)
                self.dashboard.set_task(self.window_id, "✅ 种子已空")
                break
            
            self.visited_seeds += 1
            
            # 更新看板
            stats = self.db.seed_stats()
            self.dashboard.set_task(
                self.window_id,
                f"🌱 种子{self.visited_seeds}/{self.max_seeds} (剩{stats['pending']})"
            )
            
            # 🔥 处理一个种子
            try:
                harvest = self._process_seed(seed_url)
                self.db.finish_seed(seed_url, post_count=self.posts_per_seed, 
                                    harvest_count=harvest)
                self.total_harvested += harvest
            except Exception as e:
                if _is_closed_error(str(e)):
                    self.db.finish_seed(seed_url, status="pending")  # 还回
                    break
                logger.log(f"处理种子失败: {e}", "ERROR", self.window_id)
                self.db.finish_seed(seed_url, status="failed")
            
            # 休息检测
            if self.human and self.human.should_take_rest():
                self.dashboard.set_task(self.window_id, "😴 防封号休息中...")
                self.human.take_rest(logger, self.window_id)
        
        return self.saved_count
    
    def _process_seed(self, seed_url):
        """🔥 处理单个种子（完整5阶段）"""
        harvest = 0
        
        logger.log(f"🌱 开始挖掘种子: {seed_url[:60]}", "INFO", self.window_id)
        
        # === 阶段1：进入种子动态页 ===
        self.dashboard.set_task(self.window_id, "🌱 进入种子动态...")
        if not self.crawler.goto_seed_activity(seed_url):
            return 0
        
        # === 阶段2：点击 REACTIONS 标签 ===
        self.dashboard.set_task(self.window_id, "🔥 打开REACTIONS...")
        if not self.crawler.click_reactions_tab():
            logger.log("⚠️ REACTIONS标签不可见", "WARNING", self.window_id)
            return 0
        
        # === 阶段3：提取她点赞的帖子 ===
        self.dashboard.set_task(self.window_id, f"📝 提取{self.posts_per_seed}个点赞帖...")
        posts = self.crawler.extract_liked_posts(max_posts=self.posts_per_seed)
        if not posts:
            logger.log("⚠️ 未找到点赞帖子", "WARNING", self.window_id)
            return 0
        
        logger.log(f"✅ 提取到 {len(posts)} 个点赞帖子", "SUCCESS", self.window_id)
        
        # === 阶段4：循环处理每个帖子 ===
        for post_idx, post_info in enumerate(posts, 1):
            if not self._is_page_alive():
                break
            
            # 🔥 兼容新旧格式
            if isinstance(post_info, dict):
                post_url = post_info.get("url", "")
                post_author = post_info.get("author", "")
            else:
                post_url = post_info
                post_author = ""
            
            if not post_url:
                continue
            
            self.dashboard.set_task(
                self.window_id, 
                f"📝 帖子[{post_idx}/{len(posts)}] 挖点赞列表..."
            )
            
            try:
                harvest += self._process_post(post_url, seed_url)
            except Exception as e:
                if _is_closed_error(str(e)):
                    raise
                logger.log(f"处理帖子失败: {e}", "WARNING", self.window_id)
                continue
            
            # 帖子间隔
            self.human.between_profiles()
        
        logger.log(f"🎯 种子完成，收获 {harvest} 个客户", "SUCCESS", self.window_id)
        return harvest
    
    def _process_post(self, post_url, seed_url):
        """🔥 处理单个帖子：挖点赞列表 → 筛选 → 深度采集"""
        harvest = 0
        
        # 进入帖子并打开点赞列表
        if not self.crawler.open_post_reactions(post_url):
            logger.log("⚠️ 无法打开点赞列表", "WARNING", self.window_id)
            return 0
        
        # 提取点赞用户
        users = self.crawler.extract_reactions_users(max_users=self.users_per_post)
        if not users:
            return 0
        
        logger.log(f"👥 提取到 {len(users)} 个点赞用户", "INFO", self.window_id)
        
        # 🔥 逐个处理用户
        for user_idx, user_info in enumerate(users, 1):
            if not self._is_page_alive():
                break
            
            # 跳过已有用户
            if self.db.exists(user_info["url"]):
                continue
            
            # === 预筛选（列表页快速过滤） ===
            ok, reason = self.crawler.quick_filter(
                user_info,
                asian_names=ASIAN_NAMES,
                exclude_names=EXCLUDE_NAMES,
                female_names=FEMALE_FIRST_NAMES,
                exclude_industries=EXCLUDE_INDUSTRIES
            )
            
            if not ok:
                self.dashboard.update("total_filtered", delta=1)
                continue
            
            # === 预筛通过，进入深度采集 ===
            self.dashboard.set_task(
                self.window_id,
                f"💎 深度采集 {user_info['name'][:15]}"
            )
            
            try:
                # 返回帖子页挖下一个前，先深度采集
                saved = self._deep_scrape_user(user_info, seed_url, post_url)
                if saved:
                    harvest += 1
                    self.saved_count += 1
                    
                    # 🔥 回写到新链接库
                    if self.auto_writeback:
                        self._writeback_url(user_info["url"])
                
            except Exception as e:
                if _is_closed_error(str(e)):
                    raise
                logger.log(f"深度采集失败: {e}", "WARNING", self.window_id)
                continue
            
            # 人类节奏：用户间隔
            self.human.between_profiles()
        
        return harvest
    
    def _deep_scrape_user(self, user_info, seed_url, post_url):
        """🔥 深度采集单个用户（进主页做完整筛选）"""
        url = user_info["url"]
        
        # 进入主页
        try:
            self.page.goto(url, timeout=45000)
            self.human.page_load_wait()
            self.human.simulate_browsing_profile(self.page)
        except Exception as e:
            if _is_closed_error(str(e)):
                raise
            return False
        
        # 完整解析
        profile = self.parser.parse(url)
        
        if not profile["name"]:
            return False
        
        self.dashboard.update("total_visited", delta=1)
        
        # 🔥 完整筛选（粉丝+学历年份+行业+动态）
        ok, reason = self.filter.is_valid(profile)
        
        if not ok:
            self.dashboard.update("total_filtered", delta=1)
            logger.log(
                f"🚫 {profile['name']}: {reason}",
                "DEBUG", self.window_id
            )
            return False
        
        # ✅ 全部通过，保存
        profile["keyword"] = ""
        profile["source"] = "reaction_hunt"
        profile["window_id"] = self.window_id
        profile["seed_url"] = seed_url
        profile["source_post_url"] = post_url
        profile["quality_score"] = self.filter.calculate_score(profile)
        profile["created_at"] = datetime.now().isoformat()
        
        if self.db.save(profile):
            self.dashboard.update("total_saved", delta=1)
            if profile["gender"] == "female":
                self.dashboard.update("female_found", delta=1)
            if 50 <= profile["followers"] <= 1000:
                self.dashboard.update("small_v_found", delta=1)
            if profile["quality_score"] >= 80:
                self.dashboard.update("high_quality", delta=1)
            
            logger.log(
                f"✅ {profile['name']} | 粉丝:{profile['followers']} | "
                f"评分:{profile['quality_score']}",
                "SUCCESS", self.window_id
            )
            return True
        
        return False
    
    def _load_seeds(self):
        """加载种子链接"""
        path = Path(self.config["link_mode"]["link_file"])
        if not path.exists():
            path.write_text("# 种子链接库\n", encoding="utf-8")
            return []
        
        seeds = []
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "/in/" in line:
                seeds.append(line.split("?")[0])
        return seeds
    
    def _writeback_url(self, url):
        """🔥 回写URL到新链接库文件"""
        if not self.writeback_file:
            return
        try:
            path = Path(self.writeback_file)
            path.parent.mkdir(exist_ok=True)
            
            # 读取已有
            existing = set()
            if path.exists():
                for line in path.read_text(encoding="utf-8").splitlines():
                    existing.add(line.strip())
            
            # 追加新的
            if url not in existing:
                with open(path, "a", encoding="utf-8") as f:
                    f.write(url + "\n")
        except Exception as e:
            logger.log(f"回写失败: {e}", "DEBUG", self.window_id)


# 🔥 保持向后兼容：旧代码可能引用 LinkScraper
LinkScraper = ReactionHunter
# ========================================================================
# 📋 十三、🔥 升级版Excel导出
# ========================================================================

def export_excel(db, path):
    rows = db.get_all()
    if not rows:
        print("⚠️ 数据库为空")
        return
    
    wb = Workbook()
    ws = wb.active
    ws.title = "精准客户库"
    
    # 🔥 升级表头
    headers = [
        "URL", "姓名", "职位", "地点", "关键词", "来源", "窗口",
        "粉丝数", "连接数",
        "头像", "性别", "置信度",
        "当前公司", "经历数", "工作经历",
        "毕业学校", "毕业年份", "教育背景",
        "质量评分",
        # 🔥 阶段A新增列
        "近7天发帖", "近7天点赞", "最近发帖天数",
        "种子URL", "来源帖子",
        "采集时间"
    ]
    
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.font = Font(bold=True, color="FFFFFF", size=11)
        cell.fill = PatternFill("solid", fgColor="4472C4")
        cell.alignment = Alignment(horizontal="center", vertical="center")
    
    # 写入数据
    for ri, row in enumerate(rows, 2):
        for ci, val in enumerate(row, 1):
            cell = ws.cell(row=ri, column=ci, value=val)
            
            # 🔥 高质量行标红
            if ci == 19:  # 质量评分列
                try:
                    score = int(val) if val else 0
                    if score >= 80:
                        for c in range(1, 21):
                            ws.cell(row=ri, column=c).fill = PatternFill("solid", fgColor="FFD966")
                except:
                    pass
    
    # 列宽
    # 列宽
    widths = [50, 20, 40, 25, 20, 10, 6,
              10, 10, 50, 10, 10,
              30, 8, 60, 30, 10, 60, 10,
              # 🔥 阶段A新增列的宽度
              12, 12, 14, 50, 50,
              20]
    for i, w in enumerate(widths, 1):
        if i <= 26:
            ws.column_dimensions[chr(64+i)].width = w
    
    # 冻结首行
    ws.freeze_panes = "A2"
    
    wb.save(path)
    print(f"\n📊 Excel导出成功: {path} ({len(rows)}条)")
    print(f"💡 提示：黄色行为高质量客户(评分≥80)\n")


# ========================================================================
# 📋 十四、单窗口工作线程
# ========================================================================

def window_worker(window_id, ws_info, mode, config, db, dashboard):
    """🔥 单窗口工作线程 V2 - 增加重试+错误处理"""
    dashboard.set_task(window_id, "🔐 连接浏览器...")
    
    # 🔥 重试连接 3 次
    browser = None
    for retry in range(3):
        try:
            with sync_playwright() as p:
                try:
                    browser = p.chromium.connect_over_cdp(
                        ws_info["ws"], 
                        timeout=30000
                    )
                    break  # 连接成功
                except Exception as e:
                    if retry < 2:
                        logger.log(f"连接失败，重试 {retry+1}/3: {e}", "WARNING", window_id)
                        time.sleep(5)
                        continue
                    else:
                        raise
                
                # 以下逻辑不变
                context = browser.contexts[0] if browser.contexts else browser.new_context()
                page = context.pages[0] if context.pages else context.new_page()
                page.set_default_timeout(60000)
                
                dashboard.set_task(window_id, "🔐 登录中...")
                login_result = smart_login(page, config, window_id, dashboard)
                
                if login_result == "closed":
                    dashboard.set_task(window_id, "❌ 窗口已关闭")
                    return {"window_id": window_id, "status": "窗口已关闭", "saved": 0}
                elif login_result == "timeout":
                    dashboard.set_task(window_id, "❌ 登录超时")
                    return {"window_id": window_id, "status": "登录超时", "saved": 0}
                elif login_result != "logged_in":
                    dashboard.set_task(window_id, "❌ 登录失败")
                    return {"window_id": window_id, "status": "登录失败", "saved": 0}
                
                # 🔥 登录成功后额外等5秒，确保页面完全稳定
                logger.log("⏸️ 登录后等待页面稳定...", "INFO", window_id)
                time.sleep(5)
                
                total_saved = 0
                
                if mode in ["search", "hybrid"] and config["search_mode"]["enabled"]:
                    scraper = SearchScraper(page, config, db, dashboard, window_id)
                    total_saved += scraper.run()
                
                if mode in ["link", "hybrid"] and config["link_mode"]["enabled"]:
                    if config.get("reaction_mode", {}).get("enabled", True) and HAS_REACTION_ENGINE:
                        scraper = ReactionHunter(page, config, db, dashboard, window_id)
                        logger.log("🎯 启动反挖引擎", "SUCCESS", window_id)
                    else:
                        scraper = LinkScraper(page, config, db, dashboard, window_id)
                    total_saved += scraper.run()
                
                dashboard.set_task(window_id, "✅ 完成")
                return {"window_id": window_id, "status": "成功", "saved": total_saved}
        except Exception as e:
            if retry < 2:
                logger.log(f"窗口异常重试 {retry+1}/3: {e}", "WARNING", window_id)
                time.sleep(5)
                continue
            else:
                dashboard.set_task(window_id, "❌ 异常")
                logger.log(f"异常: {e}", "ERROR", window_id)
                import traceback
                traceback.print_exc()
                return {"window_id": window_id, "status": f"错误: {str(e)[:30]}", "saved": 0}
    
    return {"window_id": window_id, "status": "连接失败", "saved": 0}
# ========================================================================
# 📋 十五、主程序
# ========================================================================

def show_menu():
    C = TC
    R = C.RESET
    
    print()
    print(f"{C.CYAN}╔══════════════════════════════════════════════════════════════════════╗{R}")
    print(f"{C.CYAN}║{R}  {C.BOLD}{C.MAGENTA}🚀 阿鹤LinkedIn采集系统{R}  {C.DIM}│{R}  {C.GOLD}V2.0 精准获客版{R}" + " " * 22 + f"{C.CYAN}║{R}")
    print(f"{C.CYAN}╠══════════════════════════════════════════════════════════════════════╣{R}")
    print(f"{C.CYAN}║{R}  {C.BOLD}{C.CYAN}[1]{R} 🔍 搜索模式       {C.DIM}(深度采集+AI性别识别){R}" + " " * 21 + f"{C.CYAN}║{R}")
    print(f"{C.CYAN}║{R}  {C.BOLD}{C.CYAN}[2]{R} 🔗 链接库模式     {C.DIM}(任务队列+多窗口抢占){R}" + " " * 21 + f"{C.CYAN}║{R}")
    print(f"{C.CYAN}║{R}  {C.BOLD}{C.CYAN}[3]{R} 🎯 混合模式       {C.DIM}(搜索+链接库一起跑){R}" + " " * 23 + f"{C.CYAN}║{R}")
    print(f"{C.CYAN}║{R}  {C.BOLD}{C.YELLOW}[4]{R} 📊 查看数据统计" + " " * 46 + f"{C.CYAN}║{R}")
    print(f"{C.CYAN}║{R}  {C.BOLD}{C.YELLOW}[5]{R} 📈 导出Excel      {C.DIM}(完整字段+质量评分){R}" + " " * 23 + f"{C.CYAN}║{R}")
    print(f"{C.CYAN}║{R}  {C.BOLD}{C.YELLOW}[6]{R} ⚙️  查看配置" + " " * 51 + f"{C.CYAN}║{R}")
    print(f"{C.CYAN}║{R}  {C.BOLD}{C.RED}[0]{R} 退出程序" + " " * 54 + f"{C.CYAN}║{R}")
    print(f"{C.CYAN}╚══════════════════════════════════════════════════════════════════════╝{R}")
    return input(f"{C.BOLD}请选择 {C.CYAN}[0-6]{R}: ").strip()

def run_scraper(mode):
    C = TC  # 简写
    R = C.RESET
    
    # ========== 启动标题 ==========
    print()
    print(f"{C.CYAN}╔══════════════════════════════════════════════════════════════════════╗{R}")
    print(f"{C.CYAN}║{R}  {C.BOLD}{C.MAGENTA}🚀 启动模式: {C.GOLD}{mode.upper()}{R}{' ' * (68 - 14 - len(mode))}{C.CYAN}║{R}")
    print(f"{C.CYAN}╚══════════════════════════════════════════════════════════════════════╝{R}")
    print()
    
    dashboard = Dashboard(CONFIG)
    db = Database(CONFIG["files"]["database"])
    proxy = ProxyClient(CONFIG["proxy"])
    
    # ========== Proxy 检查 ==========
    print(f"{C.CYAN}┌─ {C.BOLD}环境检查{R}{C.CYAN} ───────────────────────────────────────────────────────┐{R}")
    print(f"{C.CYAN}│{R}  🔍 检查Proxy服务...", end="")
    if not proxy.health_check():
        print(f" {C.RED}❌ 未启动{R}")
        print(f"{C.CYAN}└──────────────────────────────────────────────────────────────────────┘{R}")
        input("按回车返回...")
        return
    print(f" {C.GREEN}✅ 正常{R}")
    
    wid = proxy.get_workspace_id()
    if not wid:
        print(f"{C.CYAN}│{R}  {C.RED}❌ 获取workspace失败{R}")
        print(f"{C.CYAN}└──────────────────────────────────────────────────────────────────────┘{R}")
        input("按回车返回...")
        return
    print(f"{C.CYAN}│{R}  🔑 Workspace ID: {C.BOLD}{C.GREEN}{wid}{R}")
    print(f"{C.CYAN}└──────────────────────────────────────────────────────────────────────┘{R}")
    print()
    
    # ========== 窗口识别 ==========
    windows = proxy.browser_list()
    total_available = len(windows)
    
    cfg_count = CONFIG["proxy"].get("window_count", 0)
    max_count = CONFIG["proxy"].get("max_windows", 10)
    min_count = CONFIG["proxy"].get("min_windows", 1)
    
    if cfg_count == 0:
        target_count = min(total_available, max_count)
    else:
        target_count = min(cfg_count, total_available, max_count)
    
    if target_count < min_count:
        print(f"{C.RED}❌ 可用窗口不足（发现{total_available}个，最少需要{min_count}个）{R}")
        input("按回车返回...")
        return
    
    print(f"{C.CYAN}┌─ {C.BOLD}窗口启动{R}{C.CYAN} ───────────────────────────────────────────────────────┐{R}")
    print(f"{C.CYAN}│{R}  🔍 发现 {C.BOLD}{C.GOLD}{total_available}{R} 个窗口配置")
    print(f"{C.CYAN}│{R}  🚀 准备启动 {C.BOLD}{C.GREEN}{target_count}{R} 个窗口...")
    print(f"{C.CYAN}├──────────────────────────────────────────────────────────────────────┤{R}")
    
    ws_list = []
    for i, win in enumerate(windows[:target_count], 1):
        dir_id = win.get("dirId")
        name = win.get("name", f"窗口{i}")
        print(f"{C.CYAN}│{R}  {C.DIM}[{i}/{target_count}]{R} 启动窗口: {C.BOLD}{name}{R}", end="")
        
        result = proxy.browser_open(dir_id)
        if result and result.get("ws"):
            ws_list.append({
                "window_id": i,
                "dir_id": dir_id,
                "name": name,
                "ws": result["ws"]
            })
            print(f"  {C.GREEN}✅{R}")
        else:
            print(f"  {C.RED}❌ 失败{R}")
        
        time.sleep(CONFIG["proxy"]["launch_interval"])
    
    print(f"{C.CYAN}├──────────────────────────────────────────────────────────────────────┤{R}")
    print(f"{C.CYAN}│{R}  {C.BOLD}{C.GREEN}✅ 成功启动 {len(ws_list)} 个窗口{R}")
    print(f"{C.CYAN}└──────────────────────────────────────────────────────────────────────┘{R}")
    print()
    
    if not ws_list:
        print(f"{C.RED}❌ 没有可用窗口{R}")
        input("按回车返回...")
        return
    
    dashboard.update("total_windows", value=len(ws_list))
    dashboard.update("active_windows", value=len(ws_list))
    
    login_timeout = CONFIG["linkedin"]["login_timeout"]
    for ws in ws_list:
        dashboard.start_login_countdown(ws["window_id"], login_timeout)
        dashboard.set_task(ws["window_id"], "🔐 等待登录...")
    
    dashboard.start()
    time.sleep(2)
    
    results = []
    with ThreadPoolExecutor(max_workers=len(ws_list)) as executor:
        futures = []
        for ws in ws_list:
            future = executor.submit(window_worker, ws["window_id"], ws, mode, CONFIG, db, dashboard)
            futures.append(future)
            time.sleep(CONFIG["proxy"]["launch_interval"])
        for future in as_completed(futures):
            try:
                results.append(future.result())
            except Exception as e:
                logger.log(f"线程异常: {e}", "ERROR")
    
    export_excel(db, CONFIG["files"]["excel"])
    
    if HAS_ADDONS:
        try:
            from addons import AdvancedExporter
            exporter = AdvancedExporter(CONFIG["files"]["database"])
            grouped_excel = CONFIG["files"]["excel"].replace(".xlsx", "_grouped.xlsx")
            exporter.export_grouped(grouped_excel)
        except Exception as e:
            print(f"{C.YELLOW}⚠️ 分级导出失败: {e}{R}")
        
        try:
            if CONFIG.get("backup", {}).get("enabled"):
                from addons import BackupManager
                backup = BackupManager(
                    CONFIG["backup"]["backup_dir"],
                    CONFIG["backup"]["keep_days"]
                )
                backup.backup([
                    CONFIG["files"]["database"],
                    CONFIG["files"]["excel"],
                ])
        except Exception as e:
            print(f"{C.YELLOW}⚠️ 备份失败: {e}{R}")
        
        try:
            if CONFIG.get("email", {}).get("enabled"):
                from addons import EmailNotifier
                mailer = EmailNotifier(CONFIG["email"])
                mailer.notify_completed({
                    "total_saved": dashboard.stats["total_saved"],
                    "total_visited": dashboard.stats["total_visited"],
                    "female_found": dashboard.stats["female_found"],
                    "small_v_found": dashboard.stats["small_v_found"],
                    "high_quality": dashboard.stats["high_quality"]
                })
        except Exception as e:
            print(f"{C.YELLOW}⚠️ 邮件发送失败: {e}{R}")
    
    dashboard.final_report(results)
    input(f"\n{C.DIM}按回车返回主菜单...{R}")


def view_stats():
    C = TC
    R = C.RESET
    
    db = Database(CONFIG["files"]["database"])
    stats = db.stats()
    
    print()
    print(f"{C.CYAN}╔══════════════════════════════════════════════════════════════════════╗{R}")
    print(f"{C.CYAN}║{R}  {C.BOLD}{C.GOLD}📊 精准获客数据统计{R}" + " " * 48 + f"{C.CYAN}║{R}")
    print(f"{C.CYAN}╠══════════════════════════════════════════════════════════════════════╣{R}")
    print(f"{C.CYAN}║{R}  📦 总记录数:         {C.BOLD}{C.CYAN}{stats['total']}{R}" + " " * 44 + f"{C.CYAN}║{R}")
    print(f"{C.CYAN}║{R}  📅 今日新增:         {C.BOLD}{C.GREEN}{stats['today']}{R}" + " " * 44 + f"{C.CYAN}║{R}")
    print(f"{C.CYAN}║{R}  👩 女性客户:         {C.BOLD}{C.PINK}{stats['female_count']}{R}" + " " * 44 + f"{C.CYAN}║{R}")
    print(f"{C.CYAN}║{R}  🎯 精准小V(50-1k):   {C.BOLD}{C.LIME}{stats['small_v']}{R}" + " " * 44 + f"{C.CYAN}║{R}")
    print(f"{C.CYAN}║{R}  ⭐ 高质量(80+):      {C.BOLD}{C.GOLD}{stats['high_quality']}{R}" + " " * 44 + f"{C.CYAN}║{R}")
    print(f"{C.CYAN}║{R}  📂 来源分布:         {C.DIM}{stats['by_source']}{R}")
    print(f"{C.CYAN}╚══════════════════════════════════════════════════════════════════════╝{R}")
    input(f"\n{C.DIM}按回车返回...{R}")


def view_config():
    C = TC
    R = C.RESET
    
    print()
    print(f"{C.CYAN}╔══════════════════════════════════════════════════════════════════════╗{R}")
    print(f"{C.CYAN}║{R}  {C.BOLD}{C.GOLD}⚙️  当前配置{R}" + " " * 55 + f"{C.CYAN}║{R}")
    print(f"{C.CYAN}╚══════════════════════════════════════════════════════════════════════╝{R}")
    print()
    print(json.dumps(CONFIG, indent=2, ensure_ascii=False))
    input(f"\n{C.DIM}按回车返回...{R}")


def main():
    C = TC
    R = C.RESET
    
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["search", "link", "hybrid", "menu"], default="menu")
    args = parser.parse_args()
    
    # 启动Web控制台
    if HAS_ADDONS and CONFIG.get("web_console", {}).get("enabled"):
        try:
            from addons import WebConsole
            console = WebConsole(
                CONFIG, 
                CONFIG["files"]["database"],
                port=CONFIG["web_console"]["port"]
            )
            console.start(background=True)
            print(...)
        except Exception as e:
            print(f"⚠️ Web控制台启动失败: {e}")
    
    if args.mode != "menu":
        run_scraper(args.mode)
        return
    
    while True:
        choice = show_menu()
        if choice == "1": run_scraper("search")
        elif choice == "2": run_scraper("link")
        elif choice == "3": run_scraper("hybrid")
        elif choice == "4": view_stats()
        elif choice == "5":
            db = Database(CONFIG["files"]["database"])
            export_excel(db, CONFIG["files"]["excel"])
            input(f"\n{C.DIM}按回车返回...{R}")
        elif choice == "6": view_config()
        elif choice == "0":
            print(f"\n{C.CYAN}{C.BOLD}👋 再见！{R}\n")
            break


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n\n{TC.CYAN}{TC.BOLD}👋 再见！{TC.RESET}\n")
    except Exception as e:
        print(f"\n{TC.RED}❌ 异常: {e}{TC.RESET}")
        import traceback
        traceback.print_exc()
        input("按回车退出...")