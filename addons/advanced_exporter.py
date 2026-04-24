# -*- coding: utf-8 -*-
"""E1: Excel分级导出 + E2: CSV导入"""
import csv
import sqlite3
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side


class AdvancedExporter:
    """高级导出器"""
    
    LEVEL_COLORS = {
        "A": "FFD700",  # 金色
        "B": "C0C0C0",  # 银色
        "C": "CD7F32",  # 铜色
        "D": "E0E0E0",  # 灰色
    }
    
    def __init__(self, db_path):
        self.db_path = db_path
    
    def export_grouped(self, output_path):
        """分级导出 - 每个等级一个sheet"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        
        rows = conn.execute("""
            SELECT * FROM clients 
            ORDER BY quality_score DESC, created_at DESC
        """).fetchall()
        conn.close()
        
        if not rows:
            print("⚠️ 无数据")
            return
        
        wb = Workbook()
        wb.remove(wb.active)
        
        # 按等级分组
        groups = {"A": [], "B": [], "C": [], "D": []}
        for row in rows:
            score = row["quality_score"] or 0
            if score >= 85:
                groups["A"].append(row)
            elif score >= 70:
                groups["B"].append(row)
            elif score >= 55:
                groups["C"].append(row)
            else:
                groups["D"].append(row)
        
        # 创建各sheet
        icons = {"A": "🏆", "B": "🥈", "C": "🥉", "D": "📋"}
        for level in ["A", "B", "C", "D"]:
            sheet_name = f"{icons[level]}{level}级({len(groups[level])})"[:30]
            ws = wb.create_sheet(sheet_name)
            self._fill_sheet(ws, groups[level], level)
        
        # 汇总页
        summary = wb.create_sheet("📊汇总", 0)
        self._fill_summary(summary, groups)
        
        wb.save(output_path)
        print(f"✅ 分级Excel导出: {output_path}")
        return output_path
    
    def _fill_sheet(self, ws, rows, level):
        """填充sheet"""
        headers = [
            "URL", "姓名", "职位", "地点", "粉丝数", "性别",
            "当前公司", "毕业学校", "毕业年份", "质量评分", "采集时间"
        ]
        
        # 表头
        color = self.LEVEL_COLORS[level]
        for col, h in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=h)
            cell.font = Font(bold=True, color="FFFFFF", size=12)
            cell.fill = PatternFill("solid", fgColor="4472C4")
            cell.alignment = Alignment(horizontal="center", vertical="center")
        
        # 数据
        for ri, row in enumerate(rows, 2):
            data = [
                row["url"], row["name"], row["title"], row["location"],
                row["followers"], row["gender"], row["current_company"],
                row["top_school"], row["graduation_year"],
                row["quality_score"], row["created_at"]
            ]
            for ci, val in enumerate(data, 1):
                cell = ws.cell(row=ri, column=ci, value=val)
                if ci == 10:  # 评分列
                    cell.fill = PatternFill("solid", fgColor=color)
                    cell.font = Font(bold=True)
        
        # 列宽
        widths = [50, 20, 35, 20, 10, 10, 25, 25, 10, 12, 18]
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[chr(64+i)].width = w
        
        ws.freeze_panes = "A2"
    
    def _fill_summary(self, ws, groups):
        """汇总sheet"""
        ws.cell(row=1, column=1, value="📊 阿鹤获客系统 - 数据汇总").font = Font(size=16, bold=True)
        
        ws.cell(row=3, column=1, value="等级").font = Font(bold=True)
        ws.cell(row=3, column=2, value="数量").font = Font(bold=True)
        ws.cell(row=3, column=3, value="占比").font = Font(bold=True)
        
        total = sum(len(g) for g in groups.values())
        icons = {"A": "🏆黄金", "B": "🥈优质", "C": "🥉潜在", "D": "📋普通"}
        
        for i, level in enumerate(["A", "B", "C", "D"], 4):
            count = len(groups[level])
            rate = f"{count/total*100:.1f}%" if total else "0%"
            ws.cell(row=i, column=1, value=icons[level])
            ws.cell(row=i, column=2, value=count)
            ws.cell(row=i, column=3, value=rate)
            ws.cell(row=i, column=1).fill = PatternFill("solid", fgColor=self.LEVEL_COLORS[level])
        
        ws.cell(row=8, column=1, value="总计").font = Font(bold=True)
        ws.cell(row=8, column=2, value=total).font = Font(bold=True)
        
        ws.column_dimensions["A"].width = 20
        ws.column_dimensions["B"].width = 12
        ws.column_dimensions["C"].width = 10


class CSVImporter:
    """E2: CSV批量导入"""
    
    @staticmethod
    def import_links(csv_path, target_file="links.txt"):
        """从CSV导入链接到links.txt"""
        count = 0
        try:
            existing = set()
            target = Path(target_file)
            if target.exists():
                for line in target.read_text(encoding="utf-8").splitlines():
                    if "/in/" in line:
                        existing.add(line.strip().split("?")[0])
            
            new_links = []
            with open(csv_path, "r", encoding="utf-8") as f:
                reader = csv.reader(f)
                for row in reader:
                    for cell in row:
                        cell = cell.strip()
                        if "linkedin.com/in/" in cell:
                            clean = cell.split("?")[0]
                            if clean not in existing:
                                new_links.append(clean)
                                existing.add(clean)
                                count += 1
            
            # 追加到target
            with open(target_file, "a", encoding="utf-8") as f:
                f.write("\n# CSV导入 - " + str(len(new_links)) + "条\n")
                for link in new_links:
                    f.write(link + "\n")
            
            print(f"✅ CSV导入完成: 新增{count}个链接")
            return count
        except Exception as e:
            print(f"❌ CSV导入失败: {e}")
            return 0