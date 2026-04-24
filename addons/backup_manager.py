# -*- coding: utf-8 -*-
"""E6: 自动备份 - 只保留最近一周"""
import shutil
import os
from pathlib import Path
from datetime import datetime, timedelta


class BackupManager:
    """数据库自动备份"""
    
    def __init__(self, backup_dir="backups", keep_days=7):
        self.backup_dir = Path(backup_dir)
        self.backup_dir.mkdir(exist_ok=True)
        self.keep_days = keep_days
    
    def backup(self, source_files):
        """备份文件"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        date_dir = self.backup_dir / timestamp
        date_dir.mkdir(exist_ok=True)
        
        backed_up = []
        for src in source_files:
            try:
                src_path = Path(src)
                if src_path.exists():
                    dst = date_dir / src_path.name
                    shutil.copy2(src, dst)
                    backed_up.append(str(dst))
            except Exception as e:
                print(f"备份{src}失败: {e}")
        
        # 清理旧备份
        self.cleanup()
        
        print(f"✅ 备份完成: {date_dir} ({len(backed_up)}个文件)")
        return backed_up
    
    def cleanup(self):
        """清理超过keep_days的备份"""
        cutoff = datetime.now() - timedelta(days=self.keep_days)
        removed = 0
        
        for d in self.backup_dir.iterdir():
            if not d.is_dir():
                continue
            try:
                # 目录名格式：YYYYMMDD_HHMMSS
                dt = datetime.strptime(d.name, "%Y%m%d_%H%M%S")
                if dt < cutoff:
                    shutil.rmtree(d)
                    removed += 1
            except ValueError:
                continue
        
        if removed:
            print(f"🗑️ 清理旧备份: {removed}个")
    
    def list_backups(self):
        """列出所有备份"""
        backups = []
        for d in sorted(self.backup_dir.iterdir(), reverse=True):
            if d.is_dir():
                try:
                    dt = datetime.strptime(d.name, "%Y%m%d_%H%M%S")
                    size = sum(f.stat().st_size for f in d.rglob("*") if f.is_file())
                    backups.append({
                        "name": d.name,
                        "time": dt,
                        "size_kb": size // 1024,
                        "path": str(d)
                    })
                except:
                    continue
        return backups