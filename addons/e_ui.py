# -*- coding: utf-8 -*-
"""
E1+E2+E6: 界面优化
"""
import time
import threading
from datetime import datetime
from collections import deque

try:
    from rich.console import Console
    from rich.progress import Progress, BarColumn, TextColumn, TimeRemainingColumn
    from rich.table import Table
    from rich.live import Live
    from rich.panel import Panel
    HAS_RICH = True
except ImportError:
    HAS_RICH = False
    print("⚠️ rich未安装，将使用基础界面。运行: pip install rich")


class ProgressBar:
    """E2: 炫酷进度条"""
    
    def __init__(self, total, desc="处理中"):
        self.total = total
        self.current = 0
        self.desc = desc
        self.start_time = time.time()
        
        if HAS_RICH:
            self.console = Console()
            self.progress = Progress(
                TextColumn("[bold blue]{task.description}"),
                BarColumn(bar_width=40),
                TextColumn("[progress.percentage]{task.percentage:>3.1f}%"),
                TextColumn("•"),
                TextColumn("[cyan]{task.completed}/{task.total}"),
                TextColumn("•"),
                TimeRemainingColumn(),
            )
            self.task_id = None
    
    def start(self):
        if HAS_RICH:
            self.progress.start()
            self.task_id = self.progress.add_task(self.desc, total=self.total)
    
    def update(self, n=1):
        self.current += n
        if HAS_RICH and self.task_id is not None:
            self.progress.update(self.task_id, advance=n)
        else:
            # 基础进度条
            pct = self.current / self.total * 100
            bar = "█" * int(pct/2) + "░" * (50 - int(pct/2))
            print(f"\r{self.desc} [{bar}] {pct:.1f}% ({self.current}/{self.total})", end="")
    
    def finish(self):
        if HAS_RICH:
            self.progress.stop()
        else:
            elapsed = time.time() - self.start_time
            print(f"\n✅ 完成 - 耗时{elapsed:.1f}秒")


class LogViewer:
    """E6: 分窗口日志查看器"""
    
    def __init__(self, max_lines=50):
        self.max_lines = max_lines
        self.logs = {}  # {window_id: deque}
        self.lock = threading.Lock()
        
        if HAS_RICH:
            self.console = Console()
    
    def log(self, window_id, message, level="INFO"):
        with self.lock:
            if window_id not in self.logs:
                self.logs[window_id] = deque(maxlen=self.max_lines)
            
            ts = datetime.now().strftime("%H:%M:%S")
            self.logs[window_id].append({
                "time": ts,
                "level": level,
                "message": message
            })
    
    def display_window(self, window_id):
        """显示指定窗口日志"""
        if window_id not in self.logs:
            print(f"窗口{window_id}: 无日志")
            return
        
        if HAS_RICH:
            table = Table(title=f"窗口 {window_id} 日志")
            table.add_column("时间", style="cyan")
            table.add_column("级别", style="magenta")
            table.add_column("消息")
            
            for log in list(self.logs[window_id])[-20:]:
                color = {"ERROR": "red", "WARNING": "yellow", 
                        "SUCCESS": "green"}.get(log["level"], "white")
                table.add_row(log["time"], 
                             f"[{color}]{log['level']}[/{color}]",
                             log["message"][:80])
            self.console.print(table)
        else:
            print(f"\n=== 窗口{window_id}日志 ===")
            for log in list(self.logs[window_id])[-20:]:
                print(f"[{log['time']}] [{log['level']}] {log['message']}")
    
    def display_all(self):
        """显示所有窗口日志"""
        for wid in sorted(self.logs.keys()):
            self.display_window(wid)
    
    def export(self, filepath):
        """导出日志"""
        with open(filepath, "w", encoding="utf-8") as f:
            for wid, logs in self.logs.items():
                f.write(f"\n=== 窗口 {wid} ===\n")
                for log in logs:
                    f.write(f"[{log['time']}] [{log['level']}] {log['message']}\n")