# -*- coding: utf-8 -*-
"""
F1+F3+F5: AI智能功能
"""
import json
import hashlib
import requests
from pathlib import Path
from collections import Counter


class GPTEvaluator:
    """F1: GPT客户评估"""
    
    def __init__(self, api_key=None, api_base=None):
        self.api_key = api_key or ""
        # 支持官方OpenAI或国内转发
        self.api_base = api_base or "https://api.openai.com/v1"
    
    def evaluate(self, profile):
        """AI评估客户价值"""
        if not self.api_key:
            return self._rule_based(profile)
        
        prompt = f"""作为营销专家，评估这位LinkedIn用户的商业价值（1-100分）：

姓名: {profile.get('name')}
职位: {profile.get('title')}
公司: {profile.get('current_company')}
地点: {profile.get('location')}
粉丝数: {profile.get('followers')}
工作经历数: {profile.get('experience_count')}

请返回JSON格式：
{{"score": 数字, "reason": "理由", "suggestion": "联系建议"}}
"""
        try:
            r = requests.post(
                f"{self.api_base}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": "gpt-3.5-turbo",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.3
                },
                timeout=30
            )
            if r.status_code == 200:
                content = r.json()["choices"][0]["message"]["content"]
                return json.loads(content)
        except Exception as e:
            print(f"GPT评估失败: {e}")
        
        return self._rule_based(profile)
    
    def _rule_based(self, profile):
        """无API时用规则评估"""
        score = 50
        reasons = []
        
        followers = profile.get("followers", 0)
        if 100 <= followers <= 500:
            score += 20
            reasons.append("精准小V")
        
        title = (profile.get("title") or "").lower()
        if any(k in title for k in ["ceo", "founder", "director"]):
            score += 15
            reasons.append("决策层")
        
        if profile.get("current_company"):
            score += 5
        
        return {
            "score": min(score, 100),
            "reason": " + ".join(reasons) if reasons else "普通客户",
            "suggestion": self._suggest(score)
        }
    
    def _suggest(self, score):
        if score >= 85:
            return "🏆 立即优先联系，个性化深度沟通"
        elif score >= 70:
            return "🥈 列入重点名单，48h内联系"
        elif score >= 55:
            return "🥉 加入待跟进，一周内联系"
        else:
            return "📋 普通渠道，模板化批量联系"


class FaceRecognizer:
    """F3: Face++头像识别（真实AI性别判断）"""
    
    def __init__(self, api_key=None, api_secret=None):
        # 免费申请: https://www.faceplusplus.com.cn/
        self.api_key = api_key or ""
        self.api_secret = api_secret or ""
        self.api_url = "https://api-cn.faceplusplus.com/facepp/v3/detect"
        self.cache_dir = Path("face_cache")
        self.cache_dir.mkdir(exist_ok=True)
    
    def detect(self, avatar_url):
        """识别头像性别+年龄"""
        if not self.api_key or not avatar_url:
            return self._fallback()
        
        # 缓存检查
        cache_key = hashlib.md5(avatar_url.encode()).hexdigest()
        cache_file = self.cache_dir / f"{cache_key}.json"
        if cache_file.exists():
            return json.loads(cache_file.read_text(encoding="utf-8"))
        
        try:
            r = requests.post(self.api_url, data={
                "api_key": self.api_key,
                "api_secret": self.api_secret,
                "image_url": avatar_url,
                "return_attributes": "gender,age,beauty,ethnicity"
            }, timeout=15)
            
            data = r.json()
            if data.get("faces"):
                face = data["faces"][0]
                attr = face["attributes"]
                
                result = {
                    "gender": "female" if attr["gender"]["value"] == "Female" else "male",
                    "age": attr["age"]["value"],
                    "beauty": attr.get("beauty", {}).get("female_score", 0),
                    "ethnicity": attr.get("ethnicity", {}).get("value", ""),
                    "confidence": 0.95,
                    "source": "face++"
                }
                
                # 缓存结果
                cache_file.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
                return result
        except Exception as e:
            print(f"Face++失败: {e}")
        
        return self._fallback()
    
    def _fallback(self):
        return {
            "gender": "unknown",
            "age": 0,
            "confidence": 0,
            "source": "fallback"
        }


class KeywordExpander:
    """F5: 关键词智能扩展"""
    
    def __init__(self, db_path="keyword_stats.db"):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        import sqlite3
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS keyword_stats (
                keyword TEXT PRIMARY KEY,
                search_count INTEGER DEFAULT 0,
                success_count INTEGER DEFAULT 0,
                saved_count INTEGER DEFAULT 0,
                last_used TEXT
            )
        """)
        conn.commit()
        conn.close()
    
    def record(self, keyword, result_count, saved_count):
        """记录关键词表现"""
        import sqlite3
        from datetime import datetime
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            INSERT OR REPLACE INTO keyword_stats VALUES (
                ?, 
                COALESCE((SELECT search_count FROM keyword_stats WHERE keyword=?), 0) + 1,
                COALESCE((SELECT success_count FROM keyword_stats WHERE keyword=?), 0) + ?,
                COALESCE((SELECT saved_count FROM keyword_stats WHERE keyword=?), 0) + ?,
                ?
            )
        """, (keyword, keyword, keyword, result_count, keyword, saved_count, datetime.now().isoformat()))
        conn.commit()
        conn.close()
    
    def expand(self, base_keywords):
        """扩展关键词组合"""
        # 基础词 + 常用搭配
        job_titles = ["marketing", "growth", "brand", "digital", "content", "social media"]
        asian_surnames = ["li", "wang", "chen", "zhang", "liu", "kim", "lee", "park", "tanaka"]
        locations = ["usa", "canada", "new york", "california", "toronto"]
        
        expanded = set(base_keywords)
        
        # 职位+姓氏组合
        for job in job_titles[:3]:
            for surname in asian_surnames[:5]:
                expanded.add(f"{job} {surname}")
        
        # 职位+地区
        for job in job_titles[:3]:
            for loc in locations[:2]:
                expanded.add(f"{job} {loc}")
        
        return sorted(list(expanded))
    
    def get_best_keywords(self, top_n=10):
        """获取表现最好的关键词"""
        import sqlite3
        conn = sqlite3.connect(self.db_path)
        rows = conn.execute("""
            SELECT keyword, saved_count, search_count,
                   CAST(saved_count AS REAL)/CASE WHEN search_count=0 THEN 1 ELSE search_count END as efficiency
            FROM keyword_stats 
            WHERE search_count > 0
            ORDER BY efficiency DESC, saved_count DESC
            LIMIT ?
        """, (top_n,)).fetchall()
        conn.close()
        return rows