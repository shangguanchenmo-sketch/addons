#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🔥 强力清理工具 - 所有 asian_clients 相关文件
"""
import os
import sqlite3
import time
from pathlib import Path

TARGET_DIR = r"C:\Users\Administrator\Desktop"

CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
BOLD = "\033[1m"
RESET = "\033[0m"


def get_file_info(db_path):
    """获取数据库文件信息"""
    try:
        size = db_path.stat().st_size
        size_kb = size / 1024
        
        # 尝试读取数据
        conn = sqlite3.connect(db_path, timeout=2)
        cursor = conn.cursor()
        
        tables = cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='clients'"
        ).fetchone()
        
        if not tables:
            conn.close()
            return {"status": "no_table", "size_kb": size_kb, "count": 0}
        
        count = cursor.execute("SELECT COUNT(*) FROM clients").fetchone()[0]
        conn.close()
        
        return {"status": "ok", "size_kb": size_kb, "count": count}
    except Exception as e:
        return {"status": "corrupted", "size_kb": size_kb, "count": -1, "error": str(e)}


def main():
    print()
    print(f"{CYAN}╔═══════════════════════════════════════════════════════════════╗{RESET}")
    print(f"{CYAN}║{RESET}  {BOLD}🔥 强力清理工具{RESET}" + " " * 43 + f"{CYAN}║{RESET}")
    print(f"{CYAN}╚═══════════════════════════════════════════════════════════════╝{RESET}")
    print()
    
    target = Path(TARGET_DIR)
    
    # 🔥 匹配所有 asian_clients 开头的文件
    all_files = []
    for pattern in ["asian_clients*", "*asian_clients*"]:
        all_files.extend(target.glob(pattern))
    
    # 去重
    all_files = list(set(all_files))
    # 只保留文件（不含目录）
    all_files = [f for f in all_files if f.is_file()]
    
    if not all_files:
        print(f"{YELLOW}⚠️ 没找到任何 asian_clients 相关文件{RESET}")
        input("\n按回车退出...")
        return
    
    print(f"{CYAN}📊 扫描结果 (共 {BOLD}{len(all_files)}{RESET}{CYAN} 个文件):{RESET}\n")
    
    # 分类
    keep_list = []       # 有数据
    empty_list = []      # 空数据库
    corrupted_list = []  # 损坏
    other_list = []      # 其他（如 .log, .db-journal 等）
    
    for f in all_files:
        name = f.name.lower()
        
        # 非 .db 文件直接归为其他
        if not name.endswith('.db'):
            other_list.append(f)
            continue
        
        info = get_file_info(f)
        
        if info["status"] == "ok":
            if info["count"] > 0:
                keep_list.append((f, info))
            else:
                empty_list.append((f, info))
        elif info["status"] == "no_table":
            empty_list.append((f, info))
        else:
            corrupted_list.append((f, info))
    
    # 打印分类结果
    if keep_list:
        print(f"{GREEN}✅ 有数据的文件（保留）:{RESET}")
        for f, info in keep_list:
            print(f"   📦 {f.name:40s}  {info['count']} 条  ({info['size_kb']:.1f} KB)")
        print()
    
    if empty_list:
        print(f"{YELLOW}⭕ 空数据库（将删除）:{RESET}")
        for f, info in empty_list:
            print(f"   📄 {f.name:40s}  空表  ({info['size_kb']:.1f} KB)")
        print()
    
    if corrupted_list:
        print(f"{RED}💥 损坏文件（将删除）:{RESET}")
        for f, info in corrupted_list:
            print(f"   ❌ {f.name:40s}  损坏  ({info['size_kb']:.1f} KB)")
        print()
    
    if other_list:
        print(f"{CYAN}📋 其他相关文件:{RESET}")
        for f in other_list:
            size_kb = f.stat().st_size / 1024
            print(f"   📄 {f.name:40s}  ({size_kb:.1f} KB)")
        print()
    
    # 汇总
    to_delete = [f for f, _ in empty_list] + [f for f, _ in corrupted_list]
    
    print(f"{CYAN}═══════════════════════════════════════════════════════════════{RESET}")
    print(f"  {GREEN}✅ 保留: {len(keep_list)} 个{RESET}")
    print(f"  {YELLOW}⭕ 删除空: {len(empty_list)} 个{RESET}")
    print(f"  {RED}💥 删除损坏: {len(corrupted_list)} 个{RESET}")
    print(f"  {CYAN}📋 其他: {len(other_list)} 个 (不动){RESET}")
    print(f"{CYAN}═══════════════════════════════════════════════════════════════{RESET}")
    print()
    
    if not to_delete:
        print(f"{GREEN}🎉 没有需要删除的文件！{RESET}")
        input("\n按回车退出...")
        return
    
    print(f"{YELLOW}⚠️  即将删除 {BOLD}{len(to_delete)}{RESET}{YELLOW} 个文件{RESET}")
    
    # 🔥 处理"其他文件"
    if other_list:
        print()
        del_others = input(f"{CYAN}是否也删除其他 asian_clients 相关文件（.log/.db-journal等）？(y/n): {RESET}").strip().lower()
        if del_others in ("y", "yes"):
            to_delete.extend(other_list)
            print(f"{YELLOW}   已加入删除列表{RESET}")
    
    print()
    confirm = input(f"{BOLD}{RED}最终确认删除 {len(to_delete)} 个文件？(yes/n): {RESET}").strip().lower()
    
    if confirm != "yes":
        print(f"{CYAN}❌ 已取消{RESET}")
        input("\n按回车退出...")
        return
    
    # 执行删除
    print()
    print(f"{CYAN}🗑️  开始删除...{RESET}")
    deleted = 0
    failed = 0
    
    for f in to_delete:
        for retry in range(3):  # 重试3次（防止占用）
            try:
                f.unlink()
                deleted += 1
                print(f"  {GREEN}✓{RESET} {f.name}")
                break
            except PermissionError:
                if retry < 2:
                    time.sleep(1)
                    continue
                failed += 1
                print(f"  {RED}✗{RESET} {f.name} - 文件被占用")
            except Exception as e:
                failed += 1
                print(f"  {RED}✗{RESET} {f.name} - {e}")
                break
    
    print()
    print(f"{CYAN}╔═══════════════════════════════════════════════════════════════╗{RESET}")
    print(f"{CYAN}║{RESET}  {GREEN}{BOLD}🎉 清理完成！{RESET}" + " " * 46 + f"{CYAN}║{RESET}")
    print(f"{CYAN}║{RESET}  ✓ 成功删除: {GREEN}{deleted}{RESET} 个" + " " * (47 - len(str(deleted))) + f"{CYAN}║{RESET}")
    if failed:
        print(f"{CYAN}║{RESET}  ✗ 删除失败: {RED}{failed}{RESET} 个" + " " * (47 - len(str(failed))) + f"{CYAN}║{RESET}")
    print(f"{CYAN}╚═══════════════════════════════════════════════════════════════╝{RESET}")
    
    if keep_list:
        print()
        print(f"{GREEN}📦 保留的数据库：{RESET}")
        for f, info in keep_list:
            print(f"   {f.name} ({info['count']} 条记录)")
    
    input("\n按回车退出...")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{CYAN}👋 已取消{RESET}")
    except Exception as e:
        print(f"\n{RED}❌ 错误: {e}{RESET}")
        import traceback
        traceback.print_exc()
        input("\n按回车退出...")