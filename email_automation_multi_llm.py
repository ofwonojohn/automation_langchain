import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import openai
import requests
import os
import json
import time
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def generate_email_openai(prompt, context="", max_tokens=300):
    """Generate email content using OpenAI"""
    try:
        client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        
        system_prompt = """You are a professional email writer. Write clear, concise, and professional emails. 
        Keep the tone friendly but business-appropriate. Include proper email structure with greeting, body, and closing.
        Sign off with placeholder text like 'Best regards, [Your Name]' that the user can customize."""
        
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
        print(f"OpenAI Error: {e}")
        return None

def generate_email_huggingface(prompt, context="", model="microsoft/DialoGPT-medium"):
    """Generate email content using Hugging Face"""
    try:
        hf_token = os.getenv("HUGGINGFACE_API_KEY")
        if not hf_token:
            print("Hugging Face API key not found")
            return None
        
        # Better models for text generation
        models = {
            "flan-t5": "google/flan-t5-large",
            "gpt2": "gpt2-medium",
            "bloom": "bigscience/bloom-1b1",
            "dialogpt": "microsoft/DialoGPT-medium"
        }
        
        API_URL = f"https://api-inference.huggingface.co/models/{models.get(model, model)}"
        headers = {"Authorization": f"Bearer {hf_token}"}
        
        # Format prompt for better email generation
        formatted_prompt = f"""Write a professional business email.

Task: {prompt}
Context: {context}

Email:
Dear"""
        
        payload = {
            "inputs": formatted_prompt,
            "parameters": {
                "max_length": 300,
                "temperature": 0.7,
                "do_sample": True,
                "top_p": 0.9
            }
        }
        
        response = requests.post(API_URL, headers=headers, json=payload)
        
        if response.status_code == 503:
            print("Model is loading, waiting 20 seconds...")
            time.sleep(20)
            response = requests.post(API_URL, headers=headers, json=payload)
        
        if response.status_code == 200:
            result = response.json()
            if isinstance(result, list) and len(result) > 0:
                generated_text = result[0].get('generated_text', '')
                # Extract the email part after "Email:"
                if "Email:" in generated_text:
                    email_content = generated_text.split("Email:")[1].strip()
                    if not email_content.startswith("Dear"):
                        email_content = "Dear" + email_content
                    return email_content
                else:
                    return generated_text
            else:
                print(f"Unexpected response format: {result}")
                return None
        else:
            print(f"HuggingFace API error: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        print(f"Hugging Face Error: {e}")
        return None

def generate_email_local_template(prompt, context=""):
    """Fallback template generator"""
    templates = {
        "project_update": """Dear Client,

I hope this email finds you well. I wanted to provide you with an update on our ongoing project.

Current Progress:
- We have made significant progress on the development
- All major milestones are on track
- Quality assurance is proceeding as planned

Next Steps:
- Complete the remaining development tasks
- Conduct thorough testing
- Prepare for deployment

Please let me know if you have any questions or would like to discuss any aspect of the project.

Best regards,
[Your Name]
[Your Title]""",
        
        "meeting_request": """Dear Client,

I hope you're doing well. I would like to schedule a meeting to discuss our project progress and next steps.

Purpose of Meeting:
- Review current progress
- Discuss upcoming milestones
- Address any questions or concerns

I'm available at the following times:
- [Date/Time Option 1]
- [Date/Time Option 2]
- [Date/Time Option 3]

Please let me know which time works best for you.

Best regards,
[Your Name]"""
    }
    
    # Try to match the prompt to a template
    for template_type, template_content in templates.items():
        if any(keyword in prompt.lower() for keyword in template_type.split('_')):
            return template_content
    
    return templates["project_update"]  # Default fallback

def send_email(to_email, subject, body):
    """Send email via SMTP"""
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
        
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(from_email, password)
        
        text = msg.as_string()
        server.sendmail(from_email, to_email, text)
        server.quit()
        
        print(f"✓ Email sent successfully to {to_email}")
        return True
        
    except Exception as e:
        print(f"✗ Failed to send email: {e}")
        return False

def main():
    """Main function with multiple LLM options"""
    
    # Email Configuration
    recipient_email = "ofwonojohn004@gmail.com"
    
    # Choose LLM Provider
    print("Available LLM Providers:")
    print("1. OpenAI GPT-3.5")
    print("2. Hugging Face")
    print("3. Local Template")
    
    llm_choice = input("\nChoose LLM provider (1-3): ").strip()
    
    # Email prompts
    email_prompts = {
        "1": "Write a professional project update email. The project is 75% complete with good progress on all fronts.",
        "2": "Write a meeting request email to discuss project milestones and next steps.",
        "3": "Write a follow-up email after a client meeting, summarizing key decisions and next actions.",
        "4": "Write a status report email highlighting completed work and upcoming tasks."
    }
    
    print("\nAvailable email types:")
    for key, prompt in email_prompts.items():
        print(f"{key}. {prompt.split('.')[0]}")
    
    email_choice = input("\nChoose email type (1-4): ").strip()
    selected_prompt = email_prompts.get(email_choice, email_prompts["1"])
    
    # Get additional context
    context = input("Add any specific context (press Enter to skip): ").strip()
    
    print(f"\nGenerating email content...")
    
    # Generate email based on chosen LLM
    email_body = None
    
    if llm_choice == "1":
        print("Using OpenAI GPT-3.5...")
        email_body = generate_email_openai(selected_prompt, context)
    elif llm_choice == "2":
        print("Using Hugging Face...")
        email_body = generate_email_huggingface(selected_prompt, context, "flan-t5")
    else:
        print("Using local template...")
        email_body = generate_email_local_template(selected_prompt, context)
    
    # Fallback if primary method fails
    if not email_body:
        print("Primary method failed, using template fallback...")
        email_body = generate_email_local_template(selected_prompt, context)
    
    # Create subject line
    subjects = {
        "1": "Project Update - Development Progress",
        "2": "Meeting Request - Project Discussion",
        "3": "Follow-up - Meeting Summary",
        "4": "Weekly Status Report"
    }
    
    subject = subjects.get(email_choice, "Project Communication")
    
    # Display generated content
    print("\nGenerated Email Content:")
    print("=" * 60)
    print(f"To: {recipient_email}")
    print(f"Subject: {subject}")
    print(f"Generated by: {'OpenAI' if llm_choice == '1' else 'Hugging Face' if llm_choice == '2' else 'Template'}")
    print("=" * 60)
    print(email_body)
    print("=" * 60)
    
    # Confirm before sending
    confirm = input("\nDo you want to send this email? (y/N): ").strip().lower()
    
    if confirm in ['y', 'yes']:
        success = send_email(recipient_email, subject, email_body)
        if success:
            print("\nEmail automation completed successfully!")
        else:
            print("\nEmail automation failed!")
    else:
        print("\nEmail sending cancelled.")

if __name__ == "__main__":
    main()