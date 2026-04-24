# -*- coding: utf-8 -*-
"""C4改版：邮箱推送通知"""
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from datetime import datetime


class EmailNotifier:
    """邮箱推送"""
    
    def __init__(self, config):
        """
        config格式：
        {
            "smtp_server": "smtp.qq.com",
            "smtp_port": 465,
            "sender_email": "xxx@qq.com",
            "sender_password": "授权码",  # 不是邮箱密码！
            "receiver_email": "收件人@邮箱.com"
        }
        """
        self.config = config
    
    def send(self, subject, body, attachments=None):
        """发送邮件"""
        if not self.config.get("sender_email"):
            print("⚠️ 邮箱未配置，跳过通知")
            return False
        
        try:
            msg = MIMEMultipart()
            msg["From"] = self.config["sender_email"]
            msg["To"] = self.config["receiver_email"]
            msg["Subject"] = subject
            
            msg.attach(MIMEText(body, "html", "utf-8"))
            
            # 附件
            if attachments:
                for filepath in attachments:
                    try:
                        with open(filepath, "rb") as f:
                            part = MIMEApplication(f.read())
                            part.add_header("Content-Disposition", "attachment", 
                                          filename=filepath.split("\\")[-1].split("/")[-1])
                            msg.attach(part)
                    except Exception as e:
                        print(f"附件失败: {e}")
            
            server = smtplib.SMTP_SSL(self.config["smtp_server"], self.config["smtp_port"])
            server.login(self.config["sender_email"], self.config["sender_password"])
            server.send_message(msg)
            server.quit()
            print(f"📧 邮件已发送: {subject}")
            return True
        except Exception as e:
            print(f"❌ 邮件发送失败: {e}")
            return False
    
    def notify_completed(self, stats):
        """完成通知"""
        body = f"""
        <html><body style="font-family:Microsoft YaHei;">
        <h2 style="color:#667eea;">🎉 阿鹤采集任务完成</h2>
        <table border="1" cellpadding="10" style="border-collapse:collapse;">
            <tr style="background:#f0f4ff;"><td>💾 总保存</td><td><b>{stats.get('total_saved',0)}</b></td></tr>
            <tr><td>👀 已访问</td><td>{stats.get('total_visited',0)}</td></tr>
            <tr style="background:#f0f4ff;"><td>👩 女性客户</td><td>{stats.get('female_found',0)}</td></tr>
            <tr><td>🎯 精准小V</td><td>{stats.get('small_v_found',0)}</td></tr>
            <tr style="background:#f0f4ff;"><td>⭐ 高质量</td><td>{stats.get('high_quality',0)}</td></tr>
            <tr><td>⏱️ 耗时</td><td>{stats.get('elapsed','')}</td></tr>
        </table>
        <p>时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </body></html>
        """
        return self.send("🎉 阿鹤采集任务完成", body)
    
    def notify_error(self, error_msg, window_id=None):
        """异常通知"""
        body = f"""
        <html><body>
        <h2 style="color:red;">⚠️ 采集异常</h2>
        <p><b>窗口:</b> {window_id or '-'}</p>
        <p><b>错误:</b> {error_msg}</p>
        <p><b>时间:</b> {datetime.now()}</p>
        <p>请尽快检查！</p>
        </body></html>
        """
        return self.send("⚠️ 阿鹤系统异常告警", body)
    
    def send_daily_report(self, stats, excel_path=None):
        """每日报告"""
        body = f"""
        <html><body style="font-family:Microsoft YaHei;">
        <h2>📊 每日采集报告</h2>
        <p>日期：{datetime.now().strftime('%Y-%m-%d')}</p>
        <h3>数据总览</h3>
        <ul>
            <li>今日新增：<b>{stats.get('today',0)}</b></li>
            <li>累计总数：<b>{stats.get('total',0)}</b></li>
            <li>女性占比：<b>{stats.get('female_rate','0%')}</b></li>
        </ul>
        <p>Excel报表请见附件</p>
        </body></html>
        """
        attachments = [excel_path] if excel_path else None
        return self.send(f"📊 阿鹤日报 - {datetime.now().strftime('%Y-%m-%d')}", body, attachments)