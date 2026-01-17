"""Email notification sender using aiosmtplib."""

import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import aiosmtplib

from src.core.config import Settings
from src.core.models import Change, Monitor
from src.notifications.base import BaseNotifier

logger = logging.getLogger(__name__)


class EmailNotifier(BaseNotifier):
    """Send notifications via email using SMTP."""

    def __init__(self, settings: Settings):
        self.host = settings.smtp_host
        self.port = settings.smtp_port
        self.user = settings.smtp_user
        self.password = settings.smtp_password
        self.from_email = settings.from_email

    async def send(self, monitor: Monitor, change: Change) -> bool:
        """Send email notification about a detected change."""
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = (
                f"[UpdateScout] {monitor.company_name} {monitor.product_name} - Update Detected"
            )
            msg["From"] = self.from_email
            msg["To"] = monitor.user_email

            # Plain text version
            text = self._render_text(monitor, change)
            msg.attach(MIMEText(text, "plain"))

            # HTML version
            html = self._render_html(monitor, change)
            msg.attach(MIMEText(html, "html"))

            # Send email
            await aiosmtplib.send(
                msg,
                hostname=self.host,
                port=self.port,
                username=self.user,
                password=self.password,
                start_tls=True,
            )

            logger.info(f"Email notification sent to {monitor.user_email}")
            return True

        except Exception as e:
            logger.error(f"Failed to send email notification: {e}")
            return False

    def _render_text(self, monitor: Monitor, change: Change) -> str:
        """Render plain text email content."""
        return f"""UpdateScout - Change Detected

{monitor.company_name} {monitor.product_name}
URL: {monitor.url}

Relevance Score: {change.relevance_score:.0%}

Summary:
{change.summary}

---
You're receiving this because you're monitoring this page.
Your interest: {monitor.interest_description}
"""

    def _render_html(self, monitor: Monitor, change: Change) -> str:
        """Render HTML email content."""
        relevance_color = self._get_relevance_color(change.relevance_score)

        return f"""<!DOCTYPE html>
<html>
<head>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; color: #333; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background: #2563eb; color: white; padding: 20px; border-radius: 8px 8px 0 0; }}
        .content {{ background: #f8fafc; padding: 20px; border: 1px solid #e2e8f0; }}
        .relevance {{ display: inline-block; padding: 4px 12px; border-radius: 4px; font-weight: bold; color: white; background: {relevance_color}; }}
        .summary {{ background: white; padding: 15px; border-radius: 4px; margin: 15px 0; border-left: 4px solid #2563eb; }}
        .footer {{ padding: 15px; font-size: 12px; color: #64748b; border-top: 1px solid #e2e8f0; }}
        a {{ color: #2563eb; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h2 style="margin: 0;">Update Detected</h2>
            <p style="margin: 5px 0 0 0; opacity: 0.9;">{monitor.company_name} {monitor.product_name}</p>
        </div>
        <div class="content">
            <p><strong>URL:</strong> <a href="{monitor.url}">{monitor.url}</a></p>
            <p><strong>Relevance:</strong> <span class="relevance">{change.relevance_score:.0%}</span></p>

            <div class="summary">
                <strong>Summary:</strong>
                <p>{change.summary}</p>
            </div>
        </div>
        <div class="footer">
            <p>You're receiving this because you're monitoring this page.</p>
            <p><strong>Your interest:</strong> {monitor.interest_description}</p>
        </div>
    </div>
</body>
</html>"""

    def _get_relevance_color(self, score: float) -> str:
        """Get color based on relevance score."""
        if score >= 0.8:
            return "#dc2626"  # Red - high relevance
        elif score >= 0.6:
            return "#f59e0b"  # Amber - medium relevance
        else:
            return "#10b981"  # Green - lower relevance
