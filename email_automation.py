# import smtplib
# from email.mime.text import MIMEText
# from email.mime.multipart import MIMEMultipart
# import os
# from dotenv import load_dotenv
# from datetime import datetime

# # Load environment variables from .env file
# load_dotenv()

# def generate_email_content_template(email_type="follow_up", client_name="Client", project_name="Project"):
#     """Generate email content using templates instead of AI"""
    
#     templates = {
#         "follow_up": f"""Dear {client_name},

# I hope this email finds you well. I wanted to provide you with an update on the {project_name} we've been working on.

# Current Status:
# - Phase 1: Completed successfully
# - Phase 2: Currently in progress (80% complete)
# - Phase 3: Scheduled to begin next week

# We're making excellent progress and remain on track to meet our deadline. The quality of work continues to exceed expectations.

# Next Steps:
# 1. Complete remaining Phase 2 tasks
# 2. Begin Phase 3 implementation
# 3. Schedule review meeting for next week

# Please let me know if you have any questions or would like to discuss any aspects of the project in more detail.

# Best regards,
# Your Name
# Your Title
# Your Company""",
        
#         "reminder": f"""Dear {client_name},

# I hope you're doing well. This is a gentle reminder about our upcoming meeting regarding the {project_name}.

# Meeting Details:
# - Date: [Insert Date]
# - Time: [Insert Time]
# - Location: [Insert Location/Meeting Link]

# We'll be discussing:
# - Project progress review
# - Next phase planning
# - Any questions or concerns

# Please confirm your attendance at your earliest convenience.

# Looking forward to our discussion.

# Best regards,
# Your Name""",
        
#         "update": f"""Dear {client_name},

# I wanted to share some exciting updates about the {project_name}:

# Recent Achievements:
# - Successfully completed milestone deliverables
# - Implemented new features as requested
# - Resolved all outstanding issues

# Current Focus:
# - Optimizing performance
# - Preparing for the next phase
# - Quality assurance testing

# Thank you for your continued trust in our work. Please feel free to reach out with any questions.

# Best regards,
# Your Name"""
#     }
    
#     return templates.get(email_type, templates["follow_up"])

# def send_email(to_email, subject, body):
#     """Send email via SMTP"""
#     from_email = os.getenv("EMAIL_ADDRESS")
#     password = os.getenv("EMAIL_PASSWORD")
    
#     if not from_email or not password:
#         print("Error: Email credentials not found in .env file")
#         return False
    
#     try:
#         msg = MIMEMultipart()
#         msg['From'] = from_email
#         msg['To'] = to_email
#         msg['Subject'] = subject
        
#         msg.attach(MIMEText(body, 'plain'))
        
#         # Gmail SMTP configuration
#         server = smtplib.SMTP('smtp.gmail.com', 587)
#         server.starttls()
#         server.login(from_email, password)
        
#         text = msg.as_string()
#         server.sendmail(from_email, to_email, text)
#         server.quit()
        
#         print(f"✓ Email sent successfully to {to_email}")
#         return True
        
#     except Exception as e:
#         print(f"✗ Failed to send email: {e}")
#         return False

# def main():
#     """Main function to run email automation"""
    
#     # Configuration
#     recipient_email = "ofwonojohn004@gmail.com"  
#     email_type = "follow_up"  # Options: "follow_up", "reminder", "update"
#     client_name = "John Paul"
#     project_name = "Machine Learning"
    
#     # Generate email content using template
#     email_body = generate_email_content_template(
#         email_type=email_type,
#         client_name=client_name,
#         project_name=project_name
#     )
    
#     # Create subject line
#     subject = f"Project Update - {project_name}"
    
#     print("Generated Email Content:")
#     print("-" * 50)
#     print(f"To: {recipient_email}")
#     print(f"Subject: {subject}")
#     print("-" * 50)
#     print(email_body)
#     print("-" * 50)
    
#     # Ask for confirmation before sending
#     confirm = input("\nDo you want to send this email? (y/N): ").strip().lower()
    
#     if confirm in ['y', 'yes']:
#         success = send_email(recipient_email, subject, email_body)
#         if success:
#             print("Email automation completed successfully!")
#         else:
#             print("Email automation failed!")
#     else:
#         print("Email sending cancelled.")

# if __name__ == "__main__":
#     main()

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import openai
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def generate_email_with_llm(prompt, context="", max_tokens=300):
    """Generate email content using OpenAI"""
    try:
        client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        
        system_prompt = """You are a professional email writer. Write clear, concise, and professional emails. 
        Keep the tone friendly but business-appropriate. Include proper email structure with greeting, body, and closing."""
        
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"{prompt}\n\nContext: {context}"}
            ],
            max_tokens=max_tokens,
            temperature=0.7
        )
        
        return response.choices[0].message.content.strip()
    
    except Exception as e:
        print(f"LLM Error: {e}")
        # Fallback to template if LLM fails
        return generate_fallback_email(prompt)

def generate_fallback_email(prompt):
    """Fallback email template if LLM fails"""
    return f"""Dear Client,

I hope this email finds you well. I wanted to reach out regarding our ongoing project.

Current Status:
- We are making good progress on all fronts
- All deliverables are on track
- Quality standards are being maintained

Next Steps:
- Continue with the planned timeline
- Regular updates will be provided
- Please let me know if you have any questions

Thank you for your continued trust in our work.

Best regards,
Your Name
Your Title"""

def send_email(to_email, subject, body):
    """Send email via SMTP with better error handling"""
    from_email = os.getenv("EMAIL_ADDRESS")
    password = os.getenv("EMAIL_PASSWORD")
    
    if not from_email or not password:
        print("Error: Email credentials not found in .env file")
        return False
    
    try:
        msg = MIMEMultipart()
        msg['From'] = from_email
        msg['To'] = to_email
        msg['Subject'] = subject
        
        msg.attach(MIMEText(body, 'plain'))
        
        # Try multiple SMTP configurations
        smtp_configs = [
            ('smtp.gmail.com', 587, True),   # Gmail TLS
            ('smtp.gmail.com', 465, False),  # Gmail SSL
        ]
        
        for smtp_server, port, use_tls in smtp_configs:
            try:
                if use_tls:
                    server = smtplib.SMTP(smtp_server, port)
                    server.starttls()
                else:
                    server = smtplib.SMTP_SSL(smtp_server, port)
                
                server.login(from_email, password)
                text = msg.as_string()
                server.sendmail(from_email, to_email, text)
                server.quit()
                
                print(f"✓ Email sent successfully to {to_email}")
                return True
                
            except Exception as e:
                print(f"Failed with {smtp_server}:{port}: {e}")
                continue
        
        print("✗ All SMTP servers failed")
        return False
        
    except Exception as e:
        print(f"✗ Failed to send email: {e}")
        return False

def main():
    """Main function with LLM integration"""
    
    # Email Configuration
    recipient_email = "ofwonojohn004@gmail.com"  # Your email for testing
    
    # LLM Prompt - Customize this for different email types
    email_prompts = {
        "project_update": "Write a professional project update email to a client. The project is a machine learning system and we're 70% complete. Mention that we've completed data preprocessing and model training, and we're now working on deployment.",
        
        "meeting_request": "Write a professional email requesting a meeting with a client to discuss project progress and next steps. Suggest 2-3 time slots for next week.",
        
        "follow_up": "Write a follow-up email to a client after our last meeting. Thank them for their time and summarize the key decisions made. Mention that we'll proceed with the agreed timeline.",
        
        "status_report": "Write a weekly status report email for a web development project. Mention completed tasks, current work, and upcoming milestones."
    }
    
    # Choose email type
    print("Available email types:")
    for i, email_type in enumerate(email_prompts.keys(), 1):
        print(f"{i}. {email_type}")
    
    try:
        choice = int(input("\nChoose email type (1-4): ")) - 1
        email_type = list(email_prompts.keys())[choice]
        selected_prompt = email_prompts[email_type]
    except (ValueError, IndexError):
        print("Invalid choice. Using default project update.")
        email_type = "project_update"
        selected_prompt = email_prompts["project_update"]
    
    # Additional context
    context = input("Add any specific context (press Enter to skip): ").strip()
    
    print(f"\nGenerating {email_type} email...")
    
    # Generate email content with LLM
    email_body = generate_email_with_llm(selected_prompt, context)
    
    # Create subject line
    subject_prompts = {
        "project_update": "Project Update - ML System Development",
        "meeting_request": "Meeting Request - Project Discussion",
        "follow_up": "Follow-up - Project Meeting",
        "status_report": "Weekly Status Report - Web Development"
    }
    
    subject = subject_prompts.get(email_type, "Project Communication")
    
    # Display generated content
    print("\nGenerated Email Content:")
    print("=" * 60)
    print(f"To: {recipient_email}")
    print(f"Subject: {subject}")
    print("=" * 60)
    print(email_body)
    print("=" * 60)
    
    # Confirm before sending
    confirm = input("\nDo you want to send this email? (y/N): ").strip().lower()
    
    if confirm in ['y', 'yes']:
        success = send_email(recipient_email, subject, email_body)
        if success:
            print("\nEmail automation with LLM completed successfully!")
        else:
            print("\n❌ Email automation failed!")
    else:
        print("\nEmail sending cancelled.")

if __name__ == "__main__":
    main()