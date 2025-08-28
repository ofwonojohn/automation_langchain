import os
import smtplib
import imaplib
import email
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, Any, Optional
from dotenv import load_dotenv

# LangChain Imports
from langchain.llms import OpenAI
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain

# Load environment variables from .env file
load_dotenv()


class EmailManager:
    """Simple email manager for sending, receiving, and auto-replying to emails."""

    def __init__(self, username: str, password: str,
                 smtp_server: str = "smtp.gmail.com", smtp_port: int = 587,
                 imap_server: str = "imap.gmail.com"):
        self.username = username
        self.password = password
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.imap_server = imap_server

    def send_email(self, to_email: str, subject: str, body: str, from_email: Optional[str] = None) -> Dict[str, Any]:
        """Send an email."""
        try:
            msg = MIMEMultipart()
            msg['From'] = from_email or self.username
            msg['To'] = to_email
            msg['Subject'] = subject
            msg.attach(MIMEText(body, 'plain'))

            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(self.username, self.password)
            text = msg.as_string()
            server.sendmail(from_email or self.username, to_email, text)
            server.quit()

            return {
                "success": True,
                "message": f"Email sent successfully to {to_email}",
                "details": {
                    "to": to_email,
                    "subject": subject,
                    "from": from_email or self.username
                }
            }

        except Exception as e:
            return {
                "success": False,
                "message": f"Failed to send email: {str(e)}",
                "error": str(e)
            }

    def receive_emails(self, mailbox: str = "INBOX", limit: int = 10, unread_only: bool = True) -> Dict[str, Any]:
        """Retrieve emails from the specified mailbox."""
        try:
            mail = imaplib.IMAP4_SSL(self.imap_server)
            mail.login(self.username, self.password)
            mail.select(mailbox)

            search_criteria = "UNSEEN" if unread_only else "ALL"
            status, messages = mail.search(None, search_criteria)

            if status != 'OK':
                return {"success": False, "message": "Failed to search emails", "emails": []}

            email_ids = messages[0].split()
            emails = []

            for email_id in email_ids[-limit:]:
                status, msg_data = mail.fetch(email_id, '(RFC822)')
                if status == 'OK':
                    email_body = msg_data[0][1]
                    email_message = email.message_from_bytes(email_body)

                    subject = email_message.get('Subject', 'No Subject')
                    from_addr = email_message.get('From', 'Unknown Sender')
                    date = email_message.get('Date', 'Unknown Date')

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

                    emails.append({
                        'id': email_id.decode(),
                        'subject': subject,
                        'from': from_addr,
                        'date': date,
                        'body': body[:500] + "..." if len(body) > 500 else body
                    })

            mail.close()
            mail.logout()

            return {
                "success": True,
                "message": f"Found {len(emails)} email(s)",
                "emails": emails,
                "count": len(emails)
            }

        except Exception as e:
            return {
                "success": False,
                "message": f"Failed to retrieve emails: {str(e)}",
                "error": str(e),
                "emails": []
            }

    def get_email_summary(self, limit: int = 5) -> str:
        """Get a formatted summary of recent emails."""
        result = self.receive_emails(limit=limit)

        if not result["success"]:
            return f"Error retrieving emails: {result['message']}"

        emails = result["emails"]
        if not emails:
            return "No new emails found."

        summary = f"Found {len(emails)} email(s):\n\n"
        for i, email_data in enumerate(emails, 1):
            summary += f"Email {i}:\n"
            summary += f"  From: {email_data['from']}\n"
            summary += f"  Subject: {email_data['subject']}\n"
            summary += f"  Date: {email_data['date']}\n"
            summary += f"  Preview: {email_data['body'][:100]}...\n"
            summary += "-" * 50 + "\n"

        return summary

    def auto_reply_to_unread(self, limit: int = 3) -> None:
        """Auto-reply to unread emails using LangChain LLM."""
        print("Checking unread emails for auto-reply...")

        llm = OpenAI(openai_api_key=os.getenv("OPENAI_API_KEY"), temperature=0.7)
        prompt = PromptTemplate.from_template(
            "You are a helpful email assistant. Write a polite and professional reply to the following email:\n\n{email_body}\n\nReply:"
        )
        chain = LLMChain(llm=llm, prompt=prompt)

        result = self.receive_emails(limit=limit, unread_only=True)
        if not result["success"] or not result["emails"]:
            print("No new unread emails found.")
            return

        for email_data in result["emails"]:
            sender = email_data['from']
            subject = email_data['subject']
            original_body = email_data['body']

            print(f"\n↪ Auto-replying to: {sender} | Subject: {subject}")

            try:
                generated_reply = chain.run({"email_body": original_body})
            except Exception as e:
                print(f"⚠ Failed to generate reply: {e}")
                continue

            send_result = self.send_email(
                to_email=sender,
                subject=f"Re: {subject}",
                body=generated_reply
            )

            if send_result["success"]:
                print(f"✓ Auto-replied to {sender}")
            else:
                print(f"✗ Failed to send reply to {sender}: {send_result['message']}")


def main():
    required_vars = ['EMAIL_USERNAME', 'EMAIL_PASSWORD', 'OPENAI_API_KEY']
    missing_vars = [var for var in required_vars if not os.getenv(var)]

    if missing_vars:
        print(f"Error: Missing required environment variables: {', '.join(missing_vars)}")
        return

    email_manager = EmailManager(
        username=os.getenv('EMAIL_USERNAME'),
        password=os.getenv('EMAIL_PASSWORD')
    )

    print("Email Manager Ready!")
    print("\nAvailable commands:")
    print("1. send - Send an email")
    print("2. receive - Check inbox")
    print("3. summary - Get email summary")
    print("4. autoreply - Auto-reply to unread emails using LangChain")
    print("5. quit - Exit")

    while True:
        command = input("\nEnter command: ").strip().lower()

        if command == 'quit':
            print("Goodbye!")
            break
        elif command == 'send':
            to_email = input("To email: ")
            subject = input("Subject: ")
            body = input("Body: ")
            result = email_manager.send_email(to_email, subject, body)
            print(f"{'✓' if result['success'] else '✗'} {result['message']}")
        elif command == 'receive':
            limit = input("Number of emails to retrieve (default 5): ")
            try:
                limit = int(limit) if limit else 5
            except ValueError:
                limit = 5
            result = email_manager.receive_emails(limit=limit)
            if result["success"]:
                print(f"✓ {result['message']}")
                for email_data in result["emails"]:
                    print(f"\nFrom: {email_data['from']}")
                    print(f"Subject: {email_data['subject']}")
                    print(f"Date: {email_data['date']}")
                    print(f"Body: {email_data['body']}")
                    print("-" * 40)
            else:
                print(f"✗ {result['message']}")
        elif command == 'summary':
            summary = email_manager.get_email_summary()
            print(summary)
        elif command == 'autoreply':
            email_manager.auto_reply_to_unread(limit=3)
        else:
            print("Unknown command. Available: send, receive, summary, autoreply, quit")


if __name__ == "__main__":
    main()
