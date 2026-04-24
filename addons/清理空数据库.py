#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🗑️ 自动清理无数据的 asian_clients*.db 文件
规则：
  - 有数据（clients 表有记录）→ 保留
  - 无数据 / 空表 / 损坏 → 删除
"""

import os
import sqlite3
from pathlib import Path

# ==================== 配置 ====================
TARGET_DIR = r"C:\Users\Administrator\Desktop"
FILE_PATTERN = "asian_clients"  # 文件名包含这个就算目标
# ==============================================

# ANSI 颜色
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
BOLD = "\033[1m"
RESET = "\033[0m"


def check_db_has_data(db_path):
    """检查数据库是否有数据"""
    try:
        conn = sqlite3.connect(db_path, timeout=3)
        cursor = conn.cursor()
        
        # 检查表是否存在
        tables = cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='clients'"
        ).fetchone()
        
        if not tables:
            conn.close()
            return False, 0  # 没有 clients 表
        
        # 统计记录数
        count = cursor.execute("SELECT COUNT(*) FROM clients").fetchone()[0]
        conn.close()
        return count > 0, count
    except Exception as e:
        return False, -1  # 损坏的文件


def main():
    print()
    print(f"{CYAN}╔══════════════════════════════════════════════════════════════════╗{RESET}")
    print(f"{CYAN}║{RESET}  {BOLD}🗑️  数据库清理工具 - 删除空数据库{RESET}" + " " * 29 + f"{CYAN}║{RESET}")
    print(f"{CYAN}╚══════════════════════════════════════════════════════════════════╝{RESET}")
    print()
    
    target_path = Path(TARGET_DIR)
    if not target_path.exists():
        print(f"{RED}❌ 目录不存在: {TARGET_DIR}{RESET}")
        return
    
    # 查找所有 asian_clients*.db 文件
    db_files = list(target_path.glob(f"*{FILE_PATTERN}*.db"))
    # 也包括可能的复制文件 (1).db, (2).db 等
    db_files += list(target_path.glob(f"{FILE_PATTERN}*"))
    db_files = list(set(db_files))  # 去重
    
    if not db_files:
        print(f"{YELLOW}⚠️ 没找到匹配的数据库文件{RESET}")
        input(f"\n{CYAN}按回车退出...{RESET}")
        return
    
    print(f"{CYAN}🔍 找到 {BOLD}{len(db_files)}{RESET}{CYAN} 个数据库文件{RESET}\n")
    
    keep_list = []
    delete_list = []
    corrupted_list = []
    
    # 扫描每个文件
    for db_file in db_files:
        has_data, count = check_db_has_data(db_file)
        
        size_kb = db_file.stat().st_size / 1024
        name = db_file.name
        
        if count == -1:
            # 损坏文件
            corrupted_list.append(db_file)
            print(f"  {RED}💥 损坏{RESET}   {name:50s} ({size_kb:.1f} KB)")
        elif has_data:
            keep_list.append((db_file, count))
            print(f"  {GREEN}✅ 保留{RESET}   {name:50s} ({size_kb:.1f} KB, {count} 条记录)")
        else:
            delete_list.append(db_file)
            print(f"  {YELLOW}⭕ 空数据{RESET} {name:50s} ({size_kb:.1f} KB)")
    
    print()
    print(f"{CYAN}═══════════════════════════════════════════════════════════════════{RESET}")
    print(f"  ✅ 保留: {BOLD}{GREEN}{len(keep_list)}{RESET} 个")
    print(f"  ⭕ 将删除（空）: {BOLD}{YELLOW}{len(delete_list)}{RESET} 个")
    print(f"  💥 将删除（损坏）: {BOLD}{RED}{len(corrupted_list)}{RESET} 个")
    print(f"{CYAN}═══════════════════════════════════════════════════════════════════{RESET}")
    print()
    
    to_delete = delete_list + corrupted_list
    
    if not to_delete:
        print(f"{GREEN}🎉 所有文件都有数据，无需清理！{RESET}")
        input(f"\n{CYAN}按回车退出...{RESET}")
        return
    
    # 确认删除
    print(f"{YELLOW}⚠️  即将删除 {len(to_delete)} 个空/损坏的文件{RESET}")
    confirm = input(f"{BOLD}确认删除？(y/n): {RESET}").strip().lower()
    
    if confirm not in ("y", "yes", "是"):
        print(f"{CYAN}已取消{RESET}")
        return
    
    # 执行删除
    print()
    print(f"{CYAN}🗑️  开始删除...{RESET}")
    deleted = 0
    failed = 0
    
    for f in to_delete:
        try:
            f.unlink()
            deleted += 1
            print(f"  {GREEN}✓{RESET} 已删除: {f.name}")
        except Exception as e:
            failed += 1
            print(f"  {RED}✗{RESET} 失败: {f.name} - {e}")
    
    print()
    print(f"{CYAN}╔══════════════════════════════════════════════════════════════════╗{RESET}")
    print(f"{CYAN}║{RESET}  {BOLD}{GREEN}🎉 清理完成！{RESET}" + " " * 49 + f"{CYAN}║{RESET}")
    print(f"{CYAN}╠══════════════════════════════════════════════════════════════════╣{RESET}")
    print(f"{CYAN}║{RESET}  ✅ 成功删除: {GREEN}{deleted}{RESET} 个" + " " * (50 - len(str(deleted))) + f"{CYAN}║{RESET}")
    if failed > 0:
        print(f"{CYAN}║{RESET}  ❌ 删除失败: {RED}{failed}{RESET} 个" + " " * (50 - len(str(failed))) + f"{CYAN}║{RESET}")
    print(f"{CYAN}║{RESET}  📦 保留有效: {GREEN}{len(keep_list)}{RESET} 个" + " " * (50 - len(str(len(keep_list)))) + f"{CYAN}║{RESET}")
    print(f"{CYAN}╚══════════════════════════════════════════════════════════════════╝{RESET}")
    
    # 如果有多个保留文件，提示合并
    if len(keep_list) > 1:
        print()
        print(f"{YELLOW}💡 提示：你有 {len(keep_list)} 个有数据的数据库，建议保留最大的那个：{RESET}")
        keep_list.sort(key=lambda x: x[1], reverse=True)
        for i, (f, c) in enumerate(keep_list, 1):
            marker = "👑 最多" if i == 1 else ""
            print(f"  {i}. {f.name} - {c} 条记录 {marker}")
    
    input(f"\n{CYAN}按回车退出...{RESET}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n\n{CYAN}👋 已取消{RESET}\n")
    except Exception as e:
        print(f"\n{RED}❌ 错误: {e}{RESET}")
        import traceback
        traceback.print_exc()
        input("按回车退出...")