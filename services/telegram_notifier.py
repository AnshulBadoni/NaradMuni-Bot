# services/telegram_notifier.py
import requests
import logging
import time
from config import settings
from typing import Dict

logger = logging.getLogger(__name__)

class TelegramNotifier:
    def __init__(self):
        self.token = settings.TELEGRAM_BOT_TOKEN
        self.chat_id = settings.TELEGRAM_CHAT_ID
        self.base_url = f"https://api.telegram.org/bot{self.token}/sendMessage"
    
    def send_notification_sync(self, email_data: Dict) -> bool:
        """Send email notification to Telegram using standard HTTP"""
        try:
            message = self._format_message(email_data)
            
            payload = {
                "chat_id": self.chat_id,
                "text": message,
                "parse_mode": "HTML",
                "disable_web_page_preview": True
            }
            
            # Send request with a 10-second timeout
            response = requests.post(self.base_url, json=payload, timeout=10)
            
            if response.status_code == 200:
                logger.info(f"📱 Telegram notification sent for: {email_data.get('id')}")
                return True
            elif response.status_code == 429:
                # Handle Rate Limiting
                logger.warning("Telegram rate limit hit, sleeping 5s...")
                time.sleep(5)
                return self.send_notification_sync(email_data) # Retry once
            else:
                logger.error(f"Telegram Error {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to send notification: {e}")
            return False
    
    def _format_message(self, email_data: Dict) -> str:
        """Format email data as Telegram message"""
        classification = email_data.get('classification', 'JOB')
        emoji = "💼" if classification == "JOB" else "👔"
        
        subject = self._escape_html(email_data.get('subject', 'No Subject'))
        sender = self._escape_html(email_data.get('from', 'Unknown'))
        
        # Clean up snippet
        snippet_raw = email_data.get('snippet', '')
        snippet = self._escape_html(snippet_raw[:300])
        
        message = f"""
{emoji} <b>New {classification} Email!</b>

📧 <b>From:</b> {sender}

📌 <b>Subject:</b> {subject}

📝 <b>Preview:</b>
{snippet}...

🕐 Received at: {email_data.get('date', 'Unknown')}
        """
        return message.strip()
    
    def _escape_html(self, text: str) -> str:
        """Escape HTML special characters manually"""
        if not text:
            return ""
        return (str(text)
            .replace('&', '&amp;')
            .replace('<', '&lt;')
            .replace('>', '&gt;'))