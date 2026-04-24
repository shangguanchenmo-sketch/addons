# -*- coding: utf-8 -*-
"""🔔 G2升级版：Web推送 + 邮箱推送 双通道通知"""
import time
import threading
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from datetime import datetime
from pathlib import Path
from collections import deque


class DualNotifier:
    """双通道通知器"""
    
    def __init__(self, config, web_console=None):
        self.config = config
        self.email_config = config.get("email", {})
        self.web_console = web_console  # 用于Web推送
        
        self.email_buffer = []
        self.last_email_time = time.time()
    
    def notify_new_client(self, profile):
        """发现新客户"""
        score = profile.get("quality_score", 0)
        name = profile.get("name", "Unknown")
        title = profile.get("title", "")[:30]
        
        # Web推送
        if self.web_console:
            self.web_console.push(
                "new_client",
                f"🎯 新客户: {name}",
                f"评分:{score} | 粉丝:{profile.get('followers',0)} | {title}",
                level="success" if score >= 85 else "info",
                data=profile
            )
        
        # 高分客户发邮件
        if score >= 85 and self.email_config.get("enabled"):
            body = f"""
            <h2 style="color:#e91e63;">🏆 发现高价值客户！</h2>
            <table border="1" cellpadding="10" style="border-collapse:collapse;">
                <tr><td><b>姓名</b></td><td>{name}</td></tr>
                <tr><td><b>职位</b></td><td>{profile.get('title')}</td></tr>
                <tr><td><b>公司</b></td><td>{profile.get('current_company')}</td></tr>
                <tr><td><b>粉丝数</b></td><td>{profile.get('followers')}</td></tr>
                <tr><td><b>质量评分</b></td><td>🏆 {score}</td></tr>
                <tr><td><b>LinkedIn</b></td><td><a href="{profile.get('url')}">查看</a></td></tr>
            </table>
            """
            self._send_email(f"🏆 高价值客户: {name}", body)
    
    def notify_warning(self, title, message):
        """警告"""
        if self.web_console:
            self.web_console.push("warning", title, message, level="warning")
        
        if self.email_config.get("enabled"):
            body = f"<h3>{title}</h3><p>{message}</p><p>时间：{datetime.now()}</p>"
            self._send_email(f"⚠️ {title}", body)
    
    def notify_error(self, title, message):
        """错误"""
        if self.web_console:
            self.web_console.push("error", title, message, level="error")
        
        if self.email_config.get("enabled"):
            body = f"<h3 style='color:red'>{title}</h3><p>{message}</p><p>时间：{datetime.now()}</p>"
            self._send_email(f"❌ {title}", body)
    
    def notify_completed(self, stats):
        """任务完成"""
        if self.web_console:
            self.web_console.push(
                "completed", 
                "🎉 采集完成",
                f"保存{stats.get('total_saved',0)}个客户",
                level="success",
                data=stats
            )
        
        if self.email_config.get("enabled"):
            body = f"""
            <h2>🎉 阿鹤采集任务完成</h2>
            <table border="1" cellpadding="10" style="border-collapse:collapse;">
                <tr><td>💾 总保存</td><td><b>{stats.get('total_saved',0)}</b></td></tr>
                <tr><td>👀 已访问</td><td>{stats.get('total_visited',0)}</td></tr>
                <tr><td>👩 女性客户</td><td>{stats.get('female_found',0)}</td></tr>
                <tr><td>🎯 精准小V</td><td>{stats.get('small_v_found',0)}</td></tr>
                <tr><td>⭐ 高质量</td><td>{stats.get('high_quality',0)}</td></tr>
            </table>
            """
            self._send_email("🎉 阿鹤任务完成", body, immediate=True)
    
    def _send_email(self, subject, body, immediate=False):
        """发送邮件（带缓冲）"""
        if not self.email_config.get("enabled") or not self.email_config.get("sender_email"):
            return False
        
        # 立即发送
        if immediate:
            return self._actually_send(subject, body)
        
        # 缓冲批量发送
        self.email_buffer.append({"subject": subject, "body": body})
        if time.time() - self.last_email_time > 300 or len(self.email_buffer) >= 5:
            self._flush_buffer()
        return True
    
    def _flush_buffer(self):
        """批量发送"""
        if not self.email_buffer:
            return
        
        combined = "<h2>📬 阿鹤批量通知</h2><hr>"
        for item in self.email_buffer:
            combined += f"<div><h3>{item['subject']}</h3>{item['body']}</div><hr>"
        
        count = len(self.email_buffer)
        self._actually_send(f"📬 阿鹤通知 ({count}条)", combined)
        self.email_buffer.clear()
        self.last_email_time = time.time()
    
    def _actually_send(self, subject, body, attachments=None):
        """真正发送邮件"""
        try:
            msg = MIMEMultipart()
            msg["From"] = self.email_config["sender_email"]
            msg["To"] = self.email_config["receiver_email"]
            msg["Subject"] = subject
            msg.attach(MIMEText(body, "html", "utf-8"))
            
            if attachments:
                for f in attachments:
                    try:
                        with open(f, "rb") as fh:
                            part = MIMEApplication(fh.read())
                            part.add_header("Content-Disposition", "attachment", filename=Path(f).name)
                            msg.attach(part)
                    except:
                        pass
            
            server = smtplib.SMTP_SSL(self.email_config["smtp_server"], self.email_config["smtp_port"])
            server.login(self.email_config["sender_email"], self.email_config["sender_password"])
            server.send_message(msg)
            server.quit()
            return True
        except Exception as e:
            print(f"❌ 邮件失败: {e}")
            return False