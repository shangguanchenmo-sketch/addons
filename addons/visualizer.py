# -*- coding: utf-8 -*-
"""🦆 G11: 数据可视化 + 女性客户专属导出"""
import json
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta
from collections import Counter


class DataVisualizer:
    """数据可视化引擎"""
    
    def __init__(self, db_path):
        self.db_path = db_path
    
    def get_charts_data(self):
        """生成所有图表数据"""
        conn = sqlite3.connect(self.db_path)
        charts = {}
        
        # 1. 客户等级分布
        rows = conn.execute("""
            SELECT 
                CASE 
                    WHEN quality_score >= 85 THEN 'A级(黄金)'
                    WHEN quality_score >= 70 THEN 'B级(优质)'
                    WHEN quality_score >= 55 THEN 'C级(潜在)'
                    ELSE 'D级(普通)'
                END as level,
                COUNT(*) as count
            FROM clients GROUP BY level
        """).fetchall()
        charts["level_pie"] = {
            "labels": [r[0] for r in rows],
            "values": [r[1] for r in rows],
            "colors": ["#FFD700", "#C0C0C0", "#CD7F32", "#808080"]
        }
        
        # 2. 性别分布
        rows = conn.execute("""
            SELECT COALESCE(gender, 'unknown') as g, COUNT(*) 
            FROM clients GROUP BY g
        """).fetchall()
        charts["gender_pie"] = {
            "labels": [r[0] for r in rows],
            "values": [r[1] for r in rows],
            "colors": ["#ff69b4", "#4169e1", "#808080"]
        }
        
        # 3. 最近7天采集趋势
        rows = conn.execute("""
            SELECT date(created_at) as d, COUNT(*) 
            FROM clients 
            WHERE date(created_at) >= date('now', '-7 days')
            GROUP BY d ORDER BY d
        """).fetchall()
        charts["trend_line"] = {
            "dates": [r[0] for r in rows],
            "counts": [r[1] for r in rows]
        }
        
        # 4. 粉丝数分布
        rows = conn.execute("""
            SELECT 
                CASE 
                    WHEN followers < 50 THEN '<50'
                    WHEN followers < 100 THEN '50-100'
                    WHEN followers < 500 THEN '100-500'
                    WHEN followers < 1000 THEN '500-1k'
                    WHEN followers < 5000 THEN '1k-5k'
                    ELSE '>5k'
                END as range_label,
                COUNT(*) 
            FROM clients GROUP BY range_label
        """).fetchall()
        charts["followers_bar"] = {
            "ranges": [r[0] for r in rows],
            "counts": [r[1] for r in rows]
        }
        
        # 5. Top 10公司
        rows = conn.execute("""
            SELECT current_company, COUNT(*) as cnt 
            FROM clients 
            WHERE current_company IS NOT NULL AND current_company != ''
            GROUP BY current_company 
            ORDER BY cnt DESC LIMIT 10
        """).fetchall()
        charts["top_companies"] = {
            "names": [r[0][:30] for r in rows],
            "counts": [r[1] for r in rows]
        }
        
        # 6. 地区分布
        rows = conn.execute("""
            SELECT location, COUNT(*) as cnt 
            FROM clients 
            WHERE location IS NOT NULL AND location != ''
            GROUP BY location 
            ORDER BY cnt DESC LIMIT 10
        """).fetchall()
        charts["locations"] = {
            "names": [r[0][:40] for r in rows],
            "counts": [r[1] for r in rows]
        }
        
        # 7. 关键统计
        total = conn.execute("SELECT COUNT(*) FROM clients").fetchone()[0]
        today = conn.execute("SELECT COUNT(*) FROM clients WHERE date(created_at)=date('now')").fetchone()[0]
        female = conn.execute("SELECT COUNT(*) FROM clients WHERE gender='female'").fetchone()[0]
        high_quality = conn.execute("SELECT COUNT(*) FROM clients WHERE quality_score >= 80").fetchone()[0]
        small_v = conn.execute("SELECT COUNT(*) FROM clients WHERE followers BETWEEN 50 AND 1000").fetchone()[0]
        
        charts["kpi"] = {
            "total": total,
            "today": today,
            "female": female,
            "high_quality": high_quality,
            "small_v": small_v,
            "female_rate": round(female/total*100, 1) if total else 0,
            "high_quality_rate": round(high_quality/total*100, 1) if total else 0
        }
        
        conn.close()
        return charts
    
    def export_female_urls(self, output_path="female_clients.txt", only_valid=True):
        """🔥 批量导出所有女性客户URL"""
        conn = sqlite3.connect(self.db_path)
        
        if only_valid:
            rows = conn.execute("""
                SELECT url, name, title, current_company, followers, quality_score
                FROM clients 
                WHERE gender='female' AND quality_score >= 55
                ORDER BY quality_score DESC
            """).fetchall()
        else:
            rows = conn.execute("""
                SELECT url, name, title, current_company, followers, quality_score
                FROM clients 
                WHERE gender='female'
                ORDER BY quality_score DESC
            """).fetchall()
        
        conn.close()
        
        if not rows:
            print("⚠️ 没有女性客户")
            return None
        
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(f"# 🦆 阿鹤系统 - 女性客户专属库\n")
            f.write(f"# 导出时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"# 总数: {len(rows)}\n")
            f.write(f"# 格式: URL | 姓名 | 职位 | 公司 | 粉丝 | 评分\n")
            f.write("#" + "="*80 + "\n\n")
            
            for row in rows:
                url, name, title, company, followers, score = row
                f.write(f"{url}\n")
                f.write(f"# {name} | {(title or '')[:40]} | {company or '-'} | 粉丝:{followers or 0} | 评分:{score or 0}\n\n")
        
        print(f"✅ 女性客户URL导出: {output_path}")
        print(f"📊 总数: {len(rows)}")
        return output_path
    
    def export_female_excel(self, output_path="female_clients.xlsx"):
        """导出女性客户专属Excel"""
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment
        
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        rows = conn.execute("""
            SELECT * FROM clients 
            WHERE gender='female'
            ORDER BY quality_score DESC
        """).fetchall()
        conn.close()
        
        if not rows:
            print("⚠️ 没有女性客户")
            return None
        
        wb = Workbook()
        
        # Sheet 1: 所有女性
        ws1 = wb.active
        ws1.title = "👩全部女性"
        self._fill_female_sheet(ws1, rows)
        
        # Sheet 2: 高质量女性
        ws2 = wb.create_sheet("🏆高质量(80+)")
        high = [r for r in rows if (r["quality_score"] or 0) >= 80]
        self._fill_female_sheet(ws2, high, highlight=True)
        
        # Sheet 3: 精准小V
        ws3 = wb.create_sheet("🎯精准小V")
        small_v = [r for r in rows if 50 <= (r["followers"] or 0) <= 1000]
        self._fill_female_sheet(ws3, small_v)
        
        # Sheet 4: 汇总统计
        ws4 = wb.create_sheet("📊统计", 0)
        self._fill_summary_sheet(ws4, rows)
        
        wb.save(output_path)
        print(f"✅ 女性Excel导出: {output_path}")
        print(f"   总数: {len(rows)}")
        print(f"   高质量: {len(high)}")
        print(f"   精准小V: {len(small_v)}")
        return output_path
    
    def _fill_female_sheet(self, ws, rows, highlight=False):
        from openpyxl.styles import Font, PatternFill, Alignment
        
        headers = ["URL", "姓名", "职位", "地点", "粉丝数", "公司", "学校", 
                   "毕业年份", "评分", "等级", "采集时间"]
        
        for col, h in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=h)
            cell.font = Font(bold=True, color="FFFFFF", size=12)
            cell.fill = PatternFill("solid", fgColor="E91E63")
            cell.alignment = Alignment(horizontal="center")
        
        for ri, row in enumerate(rows, 2):
            score = row["quality_score"] or 0
            level = "🏆A" if score >= 85 else ("🥈B" if score >= 70 else ("🥉C" if score >= 55 else "📋D"))
            
            data = [
                row["url"], row["name"], row["title"], row["location"],
                row["followers"], row["current_company"], row["top_school"],
                row["graduation_year"], score, level, row["created_at"]
            ]
            for ci, val in enumerate(data, 1):
                cell = ws.cell(row=ri, column=ci, value=val)
                if highlight and ci == 9:
                    cell.fill = PatternFill("solid", fgColor="FFD700")
                    cell.font = Font(bold=True)
        
        widths = [50, 20, 35, 20, 10, 25, 25, 10, 10, 8, 18]
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[chr(64+i)].width = w
        ws.freeze_panes = "A2"
    
    def _fill_summary_sheet(self, ws, rows):
        from openpyxl.styles import Font, PatternFill
        
        ws.cell(row=1, column=1, value="👩 女性客户汇总统计").font = Font(size=18, bold=True, color="E91E63")
        ws.cell(row=2, column=1, value=f"导出时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        
        total = len(rows)
        ws.cell(row=4, column=1, value="总数").font = Font(bold=True)
        ws.cell(row=4, column=2, value=total)
        
        scores = [r["quality_score"] or 0 for r in rows]
        avg_score = sum(scores) / len(scores) if scores else 0
        ws.cell(row=5, column=1, value="平均评分").font = Font(bold=True)
        ws.cell(row=5, column=2, value=round(avg_score, 1))
        
        a = sum(1 for s in scores if s >= 85)
        b = sum(1 for s in scores if 70 <= s < 85)
        c = sum(1 for s in scores if 55 <= s < 70)
        d = sum(1 for s in scores if s < 55)
        
        ws.cell(row=7, column=1, value="等级").font = Font(bold=True)
        ws.cell(row=7, column=2, value="数量").font = Font(bold=True)
        ws.cell(row=7, column=3, value="占比").font = Font(bold=True)
        
        levels = [("🏆A级", a, "FFD700"), ("🥈B级", b, "C0C0C0"), 
                  ("🥉C级", c, "CD7F32"), ("📋D级", d, "E0E0E0")]
        for i, (name, count, color) in enumerate(levels, 8):
            ws.cell(row=i, column=1, value=name).fill = PatternFill("solid", fgColor=color)
            ws.cell(row=i, column=2, value=count)
            ws.cell(row=i, column=3, value=f"{count/total*100:.1f}%" if total else "0%")
        
        ws.column_dimensions["A"].width = 15
        ws.column_dimensions["B"].width = 12
        ws.column_dimensions["C"].width = 10