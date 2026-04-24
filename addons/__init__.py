# -*- coding: utf-8 -*-
"""🦆 阿鹤升级包 V3.0"""

from .c1_c2_classifier import ClientClassifier, GlobalDedupe
from .d_security import (
    SmartPacer, MouseSimulator, ProxyMonitor,
    AnomalyDetector, HealthScorer, CookieManager, RateLimiter
)
from .e_ui import ProgressBar, LogViewer
from .f_ai import GPTEvaluator, FaceRecognizer, KeywordExpander

# 可选模块
try:
    from .activity_detector import ActivityDetector
except ImportError:
    ActivityDetector = None

try:
    from .web_console import WebConsole
except ImportError:
    WebConsole = None

try:
    from .email_notifier import EmailNotifier
except ImportError:
    EmailNotifier = None

try:
    from .advanced_exporter import AdvancedExporter, CSVImporter
except ImportError:
    AdvancedExporter = None
    CSVImporter = None

try:
    from .backup_manager import BackupManager
except ImportError:
    BackupManager = None

try:
    from .schedule_manager import ScheduleManager
except ImportError:
    ScheduleManager = None

# 🆕 新增
try:
    from .visualizer import DataVisualizer
except ImportError:
    DataVisualizer = None

try:
    from .risk_monitor import RiskMonitor
except ImportError:
    RiskMonitor = None

try:
    from .notifier_dual import DualNotifier
except ImportError:
    DualNotifier = None


__all__ = [
    "ClientClassifier", "GlobalDedupe",
    "SmartPacer", "MouseSimulator", "ProxyMonitor",
    "AnomalyDetector", "HealthScorer", "CookieManager", "RateLimiter",
    "ProgressBar", "LogViewer",
    "GPTEvaluator", "FaceRecognizer", "KeywordExpander",
    "ActivityDetector", "WebConsole", "EmailNotifier",
    "AdvancedExporter", "CSVImporter", "BackupManager", "ScheduleManager",
    "DataVisualizer", "RiskMonitor", "DualNotifier"
]