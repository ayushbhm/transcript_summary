import os
import logging
import re
import traceback
from typing import Optional, List, Dict, Any
from datetime import datetime

from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, session
import cohere
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from werkzeug.utils import secure_filename
from werkzeug.exceptions import RequestEntityTooLarge, BadRequest

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('app.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = os.getenv('FLASK_SECRET_KEY', 'dev-secret-key-change-in-production')

# Production Security Configuration
if os.getenv('FLASK_ENV') == 'production':
    app.config['SESSION_COOKIE_SECURE'] = True
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
    app.config['PERMANENT_SESSION_LIFETIME'] = 3600  # 1 hour
    app.config['SESSION_COOKIE_MAX_AGE'] = 3600

# Configuration
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['UPLOAD_EXTENSIONS'] = ['.txt']
app.config['ALLOWED_EXTENSIONS'] = {'txt'}

# Security Headers
@app.after_request
def add_security_headers(response):
    """Add security headers to all responses"""
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline';"
    
    # Remove server information
    response.headers['Server'] = 'Transcript Summarizer'
    
    return response

# Environment variables with validation
def get_required_env_var(var_name: str) -> str:
    """Get required environment variable or raise error"""
    value = os.getenv(var_name)
    if not value:
        raise ValueError(f"Required environment variable {var_name} not set")
    return value

def get_optional_env_var(var_name: str, default: Any = None) -> Any:
    """Get optional environment variable with default"""
    return os.getenv(var_name, default)

# Initialize Cohere client
try:
    cohere_api_key = get_required_env_var('COHERE_API_KEY')
    co = cohere.Client(cohere_api_key)
    logger.info("Cohere client initialized successfully")
except ValueError as e:
    logger.error(f"Failed to initialize Cohere: {e}")
    co = None

# Email configuration
SMTP_SERVER = get_optional_env_var('SMTP_SERVER', 'smtp.gmail.com')
SMTP_PORT = int(get_optional_env_var('SMTP_PORT', '587'))
EMAIL_USER = get_optional_env_var('EMAIL_USER')
EMAIL_PASSWORD = get_optional_env_var('EMAIL_PASSWORD')

# Input validation functions
def validate_transcript_text(text: str) -> tuple[bool, str]:
    """Validate transcript text input"""
    if not text or not text.strip():
        return False, "Transcript text cannot be empty"
    
    if len(text.strip()) < 10:
        return False, "Transcript text must be at least 10 characters long"
    
    if len(text.strip()) > 50000:
        return False, "Transcript text is too long (maximum 50,000 characters)"
    
    return True, ""

def validate_custom_instruction(instruction: str) -> tuple[bool, str]:
    """Validate custom instruction input"""
    if instruction and len(instruction.strip()) > 500:
        return False, "Custom instruction is too long (maximum 500 characters)"
    
    return True, ""

def validate_file_upload(file) -> tuple[bool, str]:
    """Validate file upload"""
    if not file or file.filename == '':
        return False, "No file selected"
    
    # Check file extension
    if not allowed_file(file.filename):
        return False, "Only .txt files are allowed"
    
    # Check file size (already handled by Flask config, but double-check)
    try:
        file.seek(0, 2)  # Seek to end
        file_size = file.tell()
        file.seek(0)  # Reset to beginning
        
        if file_size > app.config['MAX_CONTENT_LENGTH']:
            return False, f"File size too large (maximum {app.config['MAX_CONTENT_LENGTH'] // (1024*1024)}MB)"
        
        if file_size == 0:
            return False, "File is empty"
            
    except Exception as e:
        logger.error(f"Error checking file size: {e}")
        return False, "Error reading file"
    
    return True, ""

def allowed_file(filename: str) -> bool:
    """Check if file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def sanitize_text(text: str) -> str:
    """Sanitize text input to prevent XSS and other attacks"""
    # Remove potentially dangerous HTML tags
    dangerous_tags = ['<script', '<iframe', '<object', '<embed', '<form']
    for tag in dangerous_tags:
        if tag in text.lower():
            text = text.replace(tag, '&lt;' + tag[1:])
    
    # Limit consecutive whitespace
    text = re.sub(r'\s+', ' ', text)
    
    return text.strip()

def validate_email(email: str) -> bool:
    """Validate email format"""
    email_pattern = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    return bool(email_pattern.match(email))

# Error handlers
@app.errorhandler(413)
def too_large(e):
    """Handle file too large error"""
    flash('File size too large. Please upload a smaller file (maximum 16MB).', 'error')
    return redirect(url_for('index')), 413

@app.errorhandler(400)
def bad_request(e):
    """Handle bad request error"""
    flash('Invalid request. Please check your input and try again.', 'error')
    return redirect(url_for('index')), 400

@app.errorhandler(500)
def internal_error(e):
    """Handle internal server error"""
    logger.error(f"Internal server error: {e}")
    flash('An internal error occurred. Please try again later.', 'error')
    return redirect(url_for('index')), 500

@app.errorhandler(404)
def not_found(e):
    """Handle 404 error"""
    return render_template('404.html'), 404

# Routes
@app.route('/')
def index():
    """Homepage with transcript upload form"""
    try:
        return render_template('index.html')
    except Exception as e:
        logger.error(f"Error rendering index: {e}")
        flash('Error loading page. Please try again.', 'error')
        return "Error loading page", 500

@app.route('/generate', methods=['POST'])
def generate_summary():
    """Generate AI summary from transcript"""
    try:
        # Get form data
        transcript_text = request.form.get('transcript_text', '')
        custom_instruction = request.form.get('custom_instruction', '')
        
        # Handle file upload if provided
        if 'transcript_file' in request.files:
            file = request.files['transcript_file']
            if file and file.filename != '':
                # Validate file
                is_valid, error_msg = validate_file_upload(file)
                if not is_valid:
                    flash(error_msg, 'error')
                    return redirect(url_for('index'))
                
                try:
                    # Read and decode file
                    file_content = file.read()
                    transcript_text = file_content.decode('utf-8')
                except UnicodeDecodeError:
                    flash('File encoding error. Please ensure the file is saved as UTF-8.', 'error')
                    return redirect(url_for('index'))
                except Exception as e:
                    logger.error(f"Error reading file: {e}")
                    flash('Error reading file. Please try again.', 'error')
                    return redirect(url_for('index'))
        
        # Validate transcript text (either from text area or file)
        if not transcript_text.strip():
            flash('Please provide transcript text or upload a file.', 'error')
            return redirect(url_for('index'))
        
        is_valid, error_msg = validate_transcript_text(transcript_text)
        if not is_valid:
            flash(error_msg, 'error')
            return redirect(url_for('index'))
        
        # Validate custom instruction
        is_valid, error_msg = validate_custom_instruction(custom_instruction)
        if not is_valid:
            flash(error_msg, 'error')
            return redirect(url_for('index'))
        
        # Sanitize inputs
        transcript_text = sanitize_text(transcript_text)
        custom_instruction = sanitize_text(custom_instruction)
        
        # Check if Cohere is available
        if not co:
            flash('AI service is currently unavailable. Please try again later.', 'error')
            return redirect(url_for('index'))
        
        # Prepare prompt for Cohere
        prompt = f"""Transcript: {transcript_text}

Instruction: {custom_instruction if custom_instruction else 'Summarize this transcript in a clear, structured format.'}

Please provide a well-structured summary based on the instruction above:"""
        
        # Call Cohere API with error handling
        try:
            response = co.generate(
                model='command',
                prompt=prompt,
                max_tokens=1000,
                temperature=0.7,
                k=0,
                stop_sequences=[],
                return_likelihoods='NONE'
            )
            
            if not response.generations or len(response.generations) == 0:
                raise ValueError("No response generated from AI service")
            
            generated_summary = response.generations[0].text.strip()
            
            if not generated_summary:
                raise ValueError("Generated summary is empty")
            
            # Store in session for editing
            session['original_summary'] = generated_summary
            session['transcript_text'] = transcript_text
            session['custom_instruction'] = custom_instruction
            
            logger.info(f"Successfully generated summary for transcript of length {len(transcript_text)}")
            return render_template('summary.html', summary=generated_summary)
            
        except Exception as e:
            logger.error(f"Cohere API error: {e}")
            if "rate limit" in str(e).lower():
                flash('AI service is experiencing high demand. Please try again in a few minutes.', 'error')
            elif "quota" in str(e).lower():
                flash('AI service quota exceeded. Please try again later.', 'error')
            else:
                flash('Error generating summary. Please try again.', 'error')
            return redirect(url_for('index'))
        
    except RequestEntityTooLarge:
        flash('File size too large. Please upload a smaller file.', 'error')
        return redirect(url_for('index'))
    except BadRequest:
        flash('Invalid request. Please check your input.', 'error')
        return redirect(url_for('index'))
    except Exception as e:
        logger.error(f"Unexpected error in generate_summary: {e}\n{traceback.format_exc()}")
        flash('An unexpected error occurred. Please try again.', 'error')
        return redirect(url_for('index'))

@app.route('/send_email', methods=['POST'])
def send_email():
    """Send summary via email"""
    try:
        final_summary = request.form.get('summary', '')
        recipient_emails = request.form.get('recipient_emails', '')
        
        # Validate inputs
        if not final_summary.strip():
            flash('Summary cannot be empty.', 'error')
            return render_template('summary.html', summary=final_summary)
        
        if not recipient_emails.strip():
            flash('Please provide recipient email addresses.', 'error')
            return render_template('summary.html', summary=final_summary)
        
        # Sanitize inputs
        final_summary = sanitize_text(final_summary)
        recipient_emails = sanitize_text(recipient_emails)
        
        # Parse and validate recipient emails
        email_list = [email.strip() for email in recipient_emails.split(',') if email.strip()]
        
        if not email_list:
            flash('Please provide valid email addresses.', 'error')
            return render_template('summary.html', summary=final_summary)
        
        # Validate email format
        invalid_emails = [email for email in email_list if not validate_email(email)]
        if invalid_emails:
            flash(f'Invalid email format: {", ".join(invalid_emails)}', 'error')
            return render_template('summary.html', summary=final_summary)
        
        # Check for duplicate emails
        if len(email_list) != len(set(email_list)):
            flash('Duplicate email addresses detected. Please remove duplicates.', 'error')
            return render_template('summary.html', summary=final_summary)
        
        # Limit number of recipients
        if len(email_list) > 10:
            flash('Too many recipients. Maximum 10 email addresses allowed.', 'error')
            return render_template('summary.html', summary=final_summary)
        
        # Check email configuration
        if not EMAIL_USER or not EMAIL_PASSWORD:
            flash('Email service is not configured. Please contact administrator.', 'error')
            return render_template('summary.html', summary=final_summary)
        
        # Create and send email
        try:
            msg = MIMEMultipart('alternative')
            msg['From'] = f'Transcript Summarizer <{EMAIL_USER}>'
            msg['To'] = ', '.join(email_list)
            msg['Subject'] = f'Transcript Summary - {datetime.now().strftime("%Y-%m-%d %H:%M")}'
            
            # Get transcript info from session
            original_transcript = session.get('transcript_text', 'N/A')
            custom_instruction = session.get('custom_instruction', 'Standard summary')
            
            # Plain text version (preserves formatting like bullet points)
            text_body = f"""Hello!

Please find the transcript summary below:

{'='*60}
SUMMARY
{'='*60}

{final_summary}

{'='*60}
TRANSCRIPT INFORMATION
{'='*60}
Original transcript length: {len(original_transcript)} characters
Custom instruction: {custom_instruction if custom_instruction != 'Standard summary' else 'Standard summary format'}
Summary length: {len(final_summary)} characters

{'='*60}
METADATA
{'='*60}
Generated by: Transcript Summarizer
Generated on: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
Recipients: {len(email_list)} recipient(s)

---
This email was automatically generated by your Transcript Summarizer application.
For support or questions, please contact the application administrator.

Best regards,
Transcript Summarizer Team"""
            
            # HTML version for better formatting
            html_body = f"""<html>
<head>
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
        .header {{ background-color: #f8f9fa; padding: 20px; border-radius: 8px; margin-bottom: 20px; }}
        .section {{ margin-bottom: 20px; }}
        .section-title {{ background-color: #007bff; color: white; padding: 10px; border-radius: 5px; font-weight: bold; }}
        .content {{ background-color: #ffffff; padding: 15px; border: 1px solid #dee2e6; border-radius: 5px; }}
        .metadata {{ background-color: #e9ecef; padding: 15px; border-radius: 5px; font-size: 14px; }}
        .footer {{ margin-top: 30px; padding-top: 20px; border-top: 1px solid #dee2e6; font-size: 12px; color: #6c757d; }}
    </style>
</head>
<body>
    <div class="header">
        <h2>📋 Transcript Summary</h2>
        <p>Generated on {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
    </div>
    
    <div class="section">
        <div class="section-title">📝 Summary</div>
        <div class="content">
            {final_summary.replace(chr(10), '<br>').replace(chr(13), '<br>')}
        </div>
    </div>
    
    <div class="section">
        <div class="section-title">📄 Transcript Information</div>
        <div class="metadata">
            <p><strong>Original transcript length:</strong> {len(original_transcript)} characters</p>
            <p><strong>Custom instruction:</strong> {custom_instruction if custom_instruction != 'Standard summary' else 'Standard summary format'}</p>
            <p><strong>Summary length:</strong> {len(final_summary)} characters</p>
        </div>
    </div>
    
    <div class="section">
        <div class="section-title">⚙️ Metadata</div>
        <div class="metadata">
            <p><strong>Generated by:</strong> Transcript Summarizer</p>
            <p><strong>Generated on:</strong> {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
            <p><strong>Recipients:</strong> {len(email_list)} recipient(s)</p>
        </div>
    </div>
    
    <div class="footer">
        <p>This email was automatically generated by your Transcript Summarizer application.</p>
        <p>For support or questions, please contact the application administrator.</p>
        <p><strong>Best regards,<br>Transcript Summarizer Team</strong></p>
    </div>
</body>
</html>"""
            
            # Attach both versions
            msg.attach(MIMEText(text_body, 'plain'))
            msg.attach(MIMEText(html_body, 'html'))
            
            # Send email with enhanced error handling
            try:
                server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
                server.starttls()
                
                logger.info(f"Connecting to SMTP server: {SMTP_SERVER}:{SMTP_PORT}")
                server.login(EMAIL_USER, EMAIL_PASSWORD)
                logger.info("SMTP authentication successful")
                
                text = msg.as_string()
                server.sendmail(EMAIL_USER, email_list, text)
                server.quit()
                
                logger.info(f"Email sent successfully to {len(email_list)} recipients: {email_list}")
                flash(f'Summary sent successfully to {len(email_list)} recipient(s)!', 'success')
                
                # Log successful email for audit trail
                audit_log = f"Email sent at {datetime.now().isoformat()} to {email_list} with summary length {len(final_summary)}"
                logger.info(audit_log)
                
                return redirect(url_for('index'))
                
            except smtplib.SMTPAuthenticationError as e:
                logger.error(f"SMTP authentication failed: {e}")
                flash('Email authentication failed. Please check email credentials.', 'error')
                return render_template('summary.html', summary=final_summary)
                
            except smtplib.SMTPRecipientsRefused as e:
                logger.error(f"SMTP recipients refused: {e}")
                rejected_emails = list(e.recipients.keys())
                flash(f'Some email addresses were rejected: {", ".join(rejected_emails)}', 'error')
                return render_template('summary.html', summary=final_summary)
                
            except smtplib.SMTPServerDisconnected as e:
                logger.error(f"SMTP server disconnected: {e}")
                flash('Email server connection lost. Please try again.', 'error')
                return render_template('summary.html', summary=final_summary)
                
            except smtplib.SMTPException as e:
                logger.error(f"SMTP error: {e}")
                flash('Email service error. Please try again later.', 'error')
                return render_template('summary.html', summary=final_summary)
                
            except Exception as e:
                logger.error(f"Unexpected email error: {e}")
                flash('Error sending email. Please try again.', 'error')
                return render_template('summary.html', summary=final_summary)
                
        except Exception as e:
            logger.error(f"Error creating email message: {e}")
            flash('Error preparing email. Please try again.', 'error')
            return render_template('summary.html', summary=final_summary)
            
    except Exception as e:
        logger.error(f"Unexpected error in send_email: {e}\n{traceback.format_exc()}")
        flash('An unexpected error occurred. Please try again.', 'error')
        return redirect(url_for('index'))

@app.route('/health')
def health_check():
    """Health check endpoint for monitoring"""
    try:
        status = {
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'cohere_available': co is not None,
            'email_configured': bool(EMAIL_USER and EMAIL_PASSWORD)
        }
        return jsonify(status), 200
    except Exception as e:
        logger.error(f"Health check error: {e}")
        return jsonify({'status': 'unhealthy', 'error': str(e)}), 500

if __name__ == '__main__':
    # Validate environment before starting
    try:
        if not co:
            logger.error("Cannot start app: Cohere client not initialized")
            exit(1)
        
        logger.info("Starting Transcript Summarizer application...")
        app.run(debug=False, host='0.0.0.0', port=5000)
    except Exception as e:
        logger.error(f"Failed to start application: {e}")
        exit(1)
