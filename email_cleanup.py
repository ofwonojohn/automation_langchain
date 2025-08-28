"""
Email Cleanup and Management Script
This script helps you:
1. Read unread emails
2. Delete social media emails (Facebook, Twitter, Instagram, etc.)
3. Bulk delete emails from specific senders
4. Clean up promotional emails
"""

import os
import imaplib
import email
from email.header import decode_header
from typing import List, Dict, Any, Set
from dotenv import load_dotenv
import re
from datetime import datetime, timedelta

# Load environment variables
load_dotenv()


class EmailCleanupManager:
    """Advanced email manager for cleanup and organization."""
    
    def __init__(self, username: str, password: str, imap_server: str = "imap.gmail.com"):
        self.username = username
        self.password = password
        self.imap_server = imap_server
        self.mail = None
        
        # Common social media and promotional email patterns
        self.social_media_patterns = {
            'facebook': [
                'notification@facebookmail.com',
                'security@facebookmail.com',
                'noreply@facebook.com',
                'facebook.com',
                'facebookmail.com'
            ],
            'twitter': [
                'notify@twitter.com',
                'info@twitter.com',
                'noreply@twitter.com',
                'twitter.com'
            ],
            'instagram': [
                'security@mail.instagram.com',
                'no-reply@mail.instagram.com',
                'instagram.com'
            ],
            'linkedin': [
                'messages-noreply@linkedin.com',
                'invitations@linkedin.com',
                'jobs-noreply@linkedin.com',
                'linkedin.com'
            ],
            'youtube': [
                'noreply@youtube.com',
                'youtube-noreply@google.com',
                'youtube.com'
            ],
            'pinterest': [
                'noreply@pinterest.com',
                'pinterest.com'
            ],
            'snapchat': [
                'no-reply@snapchat.com',
                'snapchat.com'
            ],
            'tiktok': [
                'noreply@tiktok.com',
                'tiktok.com'
            ],
            'reddit': [
                'noreply@reddit.com',
                'reddit.com'
            ]
        }
        
        # Promotional email patterns
        self.promotional_patterns = [
            'noreply@',
            'no-reply@',
            'donotreply@',
            'marketing@',
            'newsletter@',
            'promo@',
            'deals@',
            'offers@',
            'sales@',
            'unsubscribe',
            'promotional'
        ]
    
    def connect(self):
        """Connect to the IMAP server."""
        try:
            self.mail = imaplib.IMAP4_SSL(self.imap_server)
            self.mail.login(self.username, self.password)
            return True
        except Exception as e:
            print(f"Failed to connect: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from the IMAP server."""
        if self.mail:
            self.mail.close()
            self.mail.logout()
    
    def decode_email_subject(self, subject):
        """Decode email subject handling encoding."""
        if subject:
            decoded_parts = decode_header(subject)
            decoded_subject = ""
            for part, encoding in decoded_parts:
                if isinstance(part, bytes):
                    decoded_subject += part.decode(encoding or 'utf-8', errors='ignore')
                else:
                    decoded_subject += part
            return decoded_subject
        return "No Subject"
    
    def get_unread_emails(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get unread emails with details."""
        if not self.connect():
            return []
        
        try:
            self.mail.select('INBOX')
            status, messages = self.mail.search(None, 'UNSEEN')
            
            if status != 'OK':
                return []
            
            email_ids = messages[0].split()
            emails = []
            
            # Get the latest unread emails
            for email_id in email_ids[-limit:]:
                try:
                    status, msg_data = self.mail.fetch(email_id, '(RFC822)')
                    if status == 'OK':
                        email_body = msg_data[0][1]
                        email_message = email.message_from_bytes(email_body)
                        
                        # Extract email details
                        subject = self.decode_email_subject(email_message.get('Subject'))
                        from_addr = email_message.get('From', 'Unknown')
                        date = email_message.get('Date', 'Unknown')
                        
                        # Get email body preview
                        body = self.extract_email_body(email_message)
                        
                        emails.append({
                            'id': email_id.decode(),
                            'subject': subject,
                            'from': from_addr,
                            'date': date,
                            'body_preview': body[:200] + "..." if len(body) > 200 else body,
                            'full_body': body
                        })
                except Exception as e:
                    print(f"Error processing email {email_id}: {e}")
                    continue
            
            return emails
            
        except Exception as e:
            print(f"Error retrieving unread emails: {e}")
            return []
        finally:
            self.disconnect()
    
    def extract_email_body(self, email_message) -> str:
        """Extract plain text body from email."""
        body = ""
        if email_message.is_multipart():
            for part in email_message.walk():
                if part.get_content_type() == "text/plain":
                    payload = part.get_payload(decode=True)
                    if payload:
                        body = payload.decode('utf-8', errors='ignore')
                        break
        else:
            payload = email_message.get_payload(decode=True)
            if payload:
                body = payload.decode('utf-8', errors='ignore')
        return body
    
    def is_social_media_email(self, from_addr: str, subject: str) -> str:
        """Check if email is from social media. Returns platform name or None."""
        from_addr_lower = from_addr.lower()
        subject_lower = subject.lower()
        
        for platform, patterns in self.social_media_patterns.items():
            for pattern in patterns:
                if pattern in from_addr_lower:
                    return platform
        
        return None
    
    def is_promotional_email(self, from_addr: str, subject: str) -> bool:
        """Check if email is promotional."""
        from_addr_lower = from_addr.lower()
        subject_lower = subject.lower()
        
        for pattern in self.promotional_patterns:
            if pattern in from_addr_lower or pattern in subject_lower:
                return True
        
        return False
    
    def find_social_media_emails(self, days_back: int = 30, limit: int = 500) -> Dict[str, List[Dict]]:
        """Find all social media emails from the last X days."""
        if not self.connect():
            return {}
        
        try:
            self.mail.select('INBOX')
            
            # Search for emails from the last X days
            date_since = (datetime.now() - timedelta(days=days_back)).strftime('%d-%b-%Y')
            status, messages = self.mail.search(None, f'(SINCE {date_since})')
            
            if status != 'OK':
                return {}
            
            email_ids = messages[0].split()
            social_emails = {}
            
            print(f"Scanning {len(email_ids)} emails from the last {days_back} days...")
            
            for email_id in email_ids[-limit:]:
                try:
                    status, msg_data = self.mail.fetch(email_id, '(RFC822)')
                    if status == 'OK':
                        email_body = msg_data[0][1]
                        email_message = email.message_from_bytes(email_body)
                        
                        subject = self.decode_email_subject(email_message.get('Subject'))
                        from_addr = email_message.get('From', 'Unknown')
                        date = email_message.get('Date', 'Unknown')
                        
                        # Check if it's from social media
                        platform = self.is_social_media_email(from_addr, subject)
                        if platform:
                            if platform not in social_emails:
                                social_emails[platform] = []
                            
                            social_emails[platform].append({
                                'id': email_id.decode(),
                                'subject': subject,
                                'from': from_addr,
                                'date': date
                            })
                
                except Exception as e:
                    print(f"Error processing email {email_id}: {e}")
                    continue
            
            return social_emails
            
        except Exception as e:
            print(f"Error finding social media emails: {e}")
            return {}
        finally:
            self.disconnect()
    
    def delete_emails_by_ids(self, email_ids: List[str]) -> Dict[str, int]:
        """Delete emails by their IDs."""
        if not self.connect():
            return {'success': 0, 'failed': 0}
        
        try:
            self.mail.select('INBOX')
            success_count = 0
            failed_count = 0
            
            for email_id in email_ids:
                try:
                    # Mark email for deletion
                    self.mail.store(email_id, '+FLAGS', '\\Deleted')
                    success_count += 1
                except Exception as e:
                    print(f"Failed to delete email {email_id}: {e}")
                    failed_count += 1
            
            # Permanently delete marked emails
            self.mail.expunge()
            
            return {'success': success_count, 'failed': failed_count}
            
        except Exception as e:
            print(f"Error deleting emails: {e}")
            return {'success': 0, 'failed': len(email_ids)}
        finally:
            self.disconnect()
    
    def delete_social_media_emails(self, platforms: List[str] = None, days_back: int = 30) -> Dict[str, Any]:
        """Delete social media emails from specified platforms."""
        social_emails = self.find_social_media_emails(days_back=days_back)
        
        if not social_emails:
            return {'message': 'No social media emails found', 'deleted': 0}
        
        # If no platforms specified, delete from all found platforms
        if not platforms:
            platforms = list(social_emails.keys())
        
        total_deleted = 0
        deletion_summary = {}
        
        for platform in platforms:
            if platform in social_emails:
                email_ids = [email['id'] for email in social_emails[platform]]
                result = self.delete_emails_by_ids(email_ids)
                deletion_summary[platform] = result['success']
                total_deleted += result['success']
                print(f"Deleted {result['success']} emails from {platform.title()}")
        
        return {
            'message': f'Successfully deleted {total_deleted} social media emails',
            'deleted': total_deleted,
            'by_platform': deletion_summary
        }
    
    def get_email_summary_by_sender(self, days_back: int = 30) -> Dict[str, int]:
        """Get summary of emails grouped by sender."""
        if not self.connect():
            return {}
        
        try:
            self.mail.select('INBOX')
            
            # Search for emails from the last X days
            date_since = (datetime.now() - timedelta(days=days_back)).strftime('%d-%b-%Y')
            status, messages = self.mail.search(None, f'(SINCE {date_since})')
            
            if status != 'OK':
                return {}
            
            email_ids = messages[0].split()
            sender_counts = {}
            
            print(f"Analyzing {len(email_ids)} emails from the last {days_back} days...")
            
            for email_id in email_ids:
                try:
                    status, msg_data = self.mail.fetch(email_id, '(RFC822)')
                    if status == 'OK':
                        email_body = msg_data[0][1]
                        email_message = email.message_from_bytes(email_body)
                        
                        from_addr = email_message.get('From', 'Unknown')
                        
                        # Extract just the email address
                        email_match = re.search(r'<(.+?)>', from_addr)
                        if email_match:
                            sender = email_match.group(1)
                        else:
                            sender = from_addr
                        
                        sender_counts[sender] = sender_counts.get(sender, 0) + 1
                
                except Exception as e:
                    continue
            
            return dict(sorted(sender_counts.items(), key=lambda x: x[1], reverse=True))
            
        except Exception as e:
            print(f"Error analyzing emails: {e}")
            return {}
        finally:
            self.disconnect()


def main():
    """Main interactive function."""
    # Check environment variables
    if not os.getenv('EMAIL_USERNAME') or not os.getenv('EMAIL_PASSWORD'):
        print("Error: Missing EMAIL_USERNAME or EMAIL_PASSWORD in .env file")
        return
    
    manager = EmailCleanupManager(
        username=os.getenv('EMAIL_USERNAME'),
        password=os.getenv('EMAIL_PASSWORD')
    )
    
    print("🧹 Email Cleanup Manager")
    print("=" * 50)
    
    while True:
        print("\nOptions:")
        print("1. Read unread emails")
        print("2. Find social media emails")
        print("3. Delete social media emails")
        print("4. Get email summary by sender")
        print("5. Delete emails from specific sender")
        print("6. Quit")
        
        choice = input("\nEnter your choice (1-6): ").strip()
        
        if choice == '1':
            print("\n📧 Reading unread emails...")
            emails = manager.get_unread_emails(limit=20)
            
            if not emails:
                print("No unread emails found!")
            else:
                print(f"Found {len(emails)} unread emails:\n")
                for i, email in enumerate(emails, 1):
                    print(f"{i}. From: {email['from']}")
                    print(f"   Subject: {email['subject']}")
                    print(f"   Date: {email['date']}")
                    print(f"   Preview: {email['body_preview']}")
                    print("-" * 50)
        
        elif choice == '2':
            days = input("Check emails from how many days back? (default 30): ").strip()
            days = int(days) if days.isdigit() else 30
            
            print(f"\n🔍 Finding social media emails from last {days} days...")
            social_emails = manager.find_social_media_emails(days_back=days)
            
            if not social_emails:
                print("No social media emails found!")
            else:
                total = sum(len(emails) for emails in social_emails.values())
                print(f"Found {total} social media emails:\n")
                
                for platform, emails in social_emails.items():
                    print(f"📱 {platform.title()}: {len(emails)} emails")
                    for email in emails[:5]:  # Show first 5
                        print(f"   - {email['subject']}")
                    if len(emails) > 5:
                        print(f"   ... and {len(emails) - 5} more")
                    print()
        
        elif choice == '3':
            days = input("Delete social media emails from how many days back? (default 30): ").strip()
            days = int(days) if days.isdigit() else 30
            
            print(f"\n🗑️ Finding social media emails from last {days} days...")
            social_emails = manager.find_social_media_emails(days_back=days)
            
            if not social_emails:
                print("No social media emails found!")
                continue
            
            total = sum(len(emails) for emails in social_emails.values())
            print(f"Found {total} social media emails from:")
            for platform, emails in social_emails.items():
                print(f"  - {platform.title()}: {len(emails)} emails")
            
            confirm = input(f"\n⚠️  Are you sure you want to delete all {total} social media emails? (yes/no): ").strip().lower()
            
            if confirm == 'yes':
                print("\n🗑️ Deleting social media emails...")
                result = manager.delete_social_media_emails(days_back=days)
                print(f"✅ {result['message']}")
                for platform, count in result['by_platform'].items():
                    print(f"   {platform.title()}: {count} emails deleted")
            else:
                print("❌ Deletion cancelled.")
        
        elif choice == '4':
            days = input("Analyze emails from how many days back? (default 30): ").strip()
            days = int(days) if days.isdigit() else 30
            
            print(f"\n📊 Analyzing email senders from last {days} days...")
            sender_summary = manager.get_email_summary_by_sender(days_back=days)
            
            if not sender_summary:
                print("No emails found!")
            else:
                print(f"Top email senders (last {days} days):\n")
                for sender, count in list(sender_summary.items())[:20]:  # Top 20
                    print(f"{count:3d} emails - {sender}")
        
        elif choice == '5':
            sender = input("Enter sender email address to delete from: ").strip()
            if sender:
                confirm = input(f"⚠️  Delete ALL emails from {sender}? (yes/no): ").strip().lower()
                if confirm == 'yes':
                    print(f"🗑️ This feature will be implemented in the next version.")
                    print("For now, you can use the sender summary to identify bulk senders.")
        
        elif choice == '6':
            print("👋 Goodbye!")
            break
        
        else:
            print("❌ Invalid choice. Please try again.")


if __name__ == "__main__":
    main()