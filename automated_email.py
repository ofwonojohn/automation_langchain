import imaplib
import smtplib
import email
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import time
import os
from datetime import datetime
import logging
from dotenv import load_dotenv
from litellm import completion

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class EmailAutoReply:
    def __init__(self, email_address, email_password, imap_server, smtp_server, smtp_port=587):
        """
        Initialize the email auto-reply system
        
        Args:
            email_address (str): Your email address
            email_password (str): Your email password or app password
            imap_server (str): IMAP server (e.g., 'imap.gmail.com')
            smtp_server (str): SMTP server (e.g., 'smtp.gmail.com')
            smtp_port (int): SMTP port (default: 587)
        """
        self.email_address = email_address
        self.email_password = email_password
        self.imap_server = imap_server
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.processed_emails = set()
        
    def connect_imap(self):
        """Connect to IMAP server"""
        try:
            mail = imaplib.IMAP4_SSL(self.imap_server)
            mail.login(self.email_address, self.email_password)
            return mail
        except Exception as e:
            logger.error(f"Failed to connect to IMAP: {e}")
            return None
    
    def connect_smtp(self):
        """Connect to SMTP server"""
        try:
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(self.email_address, self.email_password)
            return server
        except Exception as e:
            logger.error(f"Failed to connect to SMTP: {e}")
            return None
    
    def generate_reply(self, subject, body, sender_email):
        """
        Generate a reply using LiteLLM with Hugging Face models
        
        Args:
            subject (str): Email subject
            body (str): Email body
            sender_email (str): Sender's email address
            
        Returns:
            str: Generated reply
        """
        try:
            # Create a prompt optimized for conversational models
            prompt = f"""Generate a professional email reply to this message:

From: {sender_email}
Subject: {subject}

Original message:
{body}

Reply professionally and helpfully. Keep the response concise and appropriate for business communication:"""
            
            # Get model configuration from environment
            model = os.getenv("DEFAULT_MODEL", "gpt-3.5-turbo")
            max_tokens = int(os.getenv("MAX_TOKENS", "500"))
            temperature = float(os.getenv("TEMPERATURE", "0.7"))
            top_p = float(os.getenv("TOP_P", "0.9"))
            repetition_penalty = float(os.getenv("REPETITION_PENALTY", "1.1"))
            
            # Use LiteLLM to generate response with Hugging Face
            response = completion(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_tokens,
                temperature=temperature,
                top_p=top_p,
                repetition_penalty=repetition_penalty
            )
            
            reply = response.choices[0].message.content.strip()
            
            # Clean up the response if needed
            if reply.startswith('"') and reply.endswith('"'):
                reply = reply[1:-1]
            
            return reply
            
        except Exception as e:
            logger.error(f"Failed to generate reply with Hugging Face: {e}")
            # Fallback generic reply
            return "Thank you for your email. I've received your message and will get back to you soon."
    
    def send_reply(self, to_email, subject, body, original_message_id=None):
        """
        Send email reply
        
        Args:
            to_email (str): Recipient email
            subject (str): Reply subject
            body (str): Reply body
            original_message_id (str): Original message ID for threading
        """
        try:
            smtp_server = self.connect_smtp()
            if not smtp_server:
                return False
            
            msg = MIMEMultipart()
            msg['From'] = self.email_address
            msg['To'] = to_email
            msg['Subject'] = f"Re: {subject}" if not subject.startswith('Re:') else subject
            
            # Add reference headers for email threading
            if original_message_id:
                msg['In-Reply-To'] = original_message_id
                msg['References'] = original_message_id
            
            msg.attach(MIMEText(body, 'plain'))
            
            smtp_server.send_message(msg)
            smtp_server.quit()
            
            logger.info(f"Reply sent to {to_email}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send reply: {e}")
            return False
    
    def process_email(self, mail, email_id):
        """
        Process individual email
        
        Args:
            mail: IMAP connection
            email_id: Email ID to process
        """
        try:
            # Fetch email
            status, msg_data = mail.fetch(email_id, '(RFC822)')
            if status != 'OK':
                return
            
            # Parse email
            msg = email.message_from_bytes(msg_data[0][1])
            
            # Extract email details
            subject = msg.get('Subject', '')
            sender = msg.get('From', '')
            message_id = msg.get('Message-ID', '')
            
            # Extract sender email from "Name <email@domain.com>" format
            if '<' in sender and '>' in sender:
                sender_email = sender.split('<')[1].split('>')[0]
            else:
                sender_email = sender
            
            # Skip if it's from yourself
            if sender_email == self.email_address:
                return
            
            # Skip if already processed
            if message_id in self.processed_emails:
                return
            
            # Extract email body
            body = ""
            if msg.is_multipart():
                for part in msg.walk():
                    if part.get_content_type() == "text/plain":
                        body = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                        break
            else:
                body = msg.get_payload(decode=True).decode('utf-8', errors='ignore')
            
            # Generate and send reply
            reply_body = self.generate_reply(subject, body, sender_email)
            
            # Add a signature
            reply_body += "\n\n---\nThis is an automated response powered by AI. For urgent matters, please call directly."
            
            # Send reply
            if self.send_reply(sender_email, subject, reply_body, message_id):
                self.processed_emails.add(message_id)
                logger.info(f"Successfully processed email from {sender_email}")
            
        except Exception as e:
            logger.error(f"Error processing email {email_id}: {e}")
    
    def run(self, check_interval=300):
        """
        Run the email auto-reply system
        
        Args:
            check_interval (int): Time in seconds between email checks (default: 5 minutes)
        """
        logger.info("Starting email auto-reply system...")
        
        while True:
            try:
                # Connect to IMAP
                mail = self.connect_imap()
                if not mail:
                    logger.error("Failed to connect to email server")
                    time.sleep(check_interval)
                    continue
                
                # Select inbox
                mail.select('inbox')
                
                # Search for unread emails
                status, messages = mail.search(None, 'UNSEEN')
                
                if status == 'OK' and messages[0]:
                    email_ids = messages[0].split()
                    logger.info(f"Found {len(email_ids)} unread emails")
                    
                    for email_id in email_ids:
                        self.process_email(mail, email_id)
                
                # Close connection
                mail.close()
                mail.logout()
                
                logger.info(f"Email check completed. Next check in {check_interval} seconds.")
                time.sleep(check_interval)
                
            except KeyboardInterrupt:
                logger.info("Email auto-reply system stopped by user")
                break
            except Exception as e:
                logger.error(f"Error in main loop: {e}")
                time.sleep(check_interval)

# Example usage
if __name__ == "__main__":
    # Load credentials from environment variables
    EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS")
    EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
    IMAP_SERVER = os.getenv("IMAP_SERVER", "imap.gmail.com")
    SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    
    # Validate required environment variables
    if not EMAIL_ADDRESS or not EMAIL_PASSWORD:
        logger.error("EMAIL_ADDRESS and EMAIL_PASSWORD must be set in .env file")
        exit(1)
    
    # Check for Hugging Face API key
    if not os.getenv("OPENAI_API_KEY"):
        logger.error("OPENAI_API_KEY must be set in .env file")
        exit(1)
        
    logger.info(f"Using model: {os.getenv('DEFAULT_MODEL', 'gpt-3.5-turbo')}")
    
    # Create and run auto-reply system
    auto_reply = EmailAutoReply(
        email_address=EMAIL_ADDRESS,
        email_password=EMAIL_PASSWORD,
        imap_server=IMAP_SERVER,
        smtp_server=SMTP_SERVER
    )
    
    # Run with configurable interval
    check_interval = int(os.getenv("CHECK_INTERVAL", "300"))
    auto_reply.run(check_interval=check_interval)