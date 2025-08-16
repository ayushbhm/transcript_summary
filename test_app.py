#!/usr/bin/env python3
"""
Comprehensive test suite for Transcript Summarizer
Tests all major functionality including error handling
"""

import unittest
import os
import tempfile
import shutil
from unittest.mock import patch, MagicMock
from io import BytesIO

# Set test environment
os.environ['FLASK_ENV'] = 'testing'
os.environ['COHERE_API_KEY'] = 'test-key'

from app import app, validate_transcript_text, validate_custom_instruction, validate_file_upload, sanitize_text, validate_email

class TranscriptSummarizerTestCase(unittest.TestCase):
    """Test case for Transcript Summarizer application"""
    
    def setUp(self):
        """Set up test environment"""
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        self.client = app.test_client()
        self.app_context = app.app_context()
        self.app_context.push()
        
        # Create temporary directory for test files
        self.test_dir = tempfile.mkdtemp()
        
    def tearDown(self):
        """Clean up test environment"""
        self.app_context.pop()
        shutil.rmtree(self.test_dir)
    
    def test_index_page(self):
        """Test homepage loads correctly"""
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Transcript Summarizer', response.data)
    
    def test_health_check(self):
        """Test health check endpoint"""
        response = self.client.get('/health')
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn('status', data)
        self.assertIn('timestamp', data)
    
    def test_404_error(self):
        """Test 404 error handling"""
        response = self.client.get('/nonexistent')
        self.assertEqual(response.status_code, 404)
    
    def test_validate_transcript_text(self):
        """Test transcript text validation"""
        # Valid text
        is_valid, error_msg = validate_transcript_text("This is a valid transcript with enough content.")
        self.assertTrue(is_valid)
        self.assertEqual(error_msg, "")
        
        # Empty text
        is_valid, error_msg = validate_transcript_text("")
        self.assertFalse(is_valid)
        self.assertIn("empty", error_msg)
        
        # Too short
        is_valid, error_msg = validate_transcript_text("Short")
        self.assertFalse(is_valid)
        self.assertIn("10 characters", error_msg)
        
        # Too long
        long_text = "A" * 50001
        is_valid, error_msg = validate_transcript_text(long_text)
        self.assertFalse(is_valid)
        self.assertIn("50,000 characters", error_msg)
    
    def test_validate_custom_instruction(self):
        """Test custom instruction validation"""
        # Valid instruction
        is_valid, error_msg = validate_custom_instruction("Summarize in bullet points")
        self.assertTrue(is_valid)
        self.assertEqual(error_msg, "")
        
        # Too long
        long_instruction = "A" * 501
        is_valid, error_msg = validate_custom_instruction(long_instruction)
        self.assertFalse(is_valid)
        self.assertIn("500 characters", error_msg)
    
    def test_validate_file_upload(self):
        """Test file upload validation"""
        # Valid file
        valid_file = MagicMock()
        valid_file.filename = "test.txt"
        valid_file.seek = MagicMock()
        valid_file.tell = MagicMock(side_effect=[0, 100])
        
        is_valid, error_msg = validate_file_upload(valid_file)
        self.assertTrue(is_valid)
        self.assertEqual(error_msg, "")
        
        # Invalid extension
        invalid_file = MagicMock()
        invalid_file.filename = "test.pdf"
        is_valid, error_msg = validate_file_upload(invalid_file)
        self.assertFalse(is_valid)
        self.assertIn(".txt files", error_msg)
        
        # Empty filename
        empty_file = MagicMock()
        empty_file.filename = ""
        is_valid, error_msg = validate_file_upload(empty_file)
        self.assertFalse(is_valid)
        self.assertIn("No file selected", error_msg)
    
    def test_sanitize_text(self):
        """Test text sanitization"""
        # Test XSS prevention
        malicious_text = "<script>alert('xss')</script>Hello"
        sanitized = sanitize_text(malicious_text)
        self.assertNotIn("<script>", sanitized)
        self.assertIn("&lt;script", sanitized)
        
        # Test whitespace normalization
        whitespace_text = "  Multiple    spaces  "
        sanitized = sanitize_text(whitespace_text)
        self.assertEqual(sanitized, "Multiple spaces")
    
    def test_validate_email(self):
        """Test email validation"""
        # Valid emails
        valid_emails = [
            "test@example.com",
            "user.name@domain.co.uk",
            "user+tag@example.org"
        ]
        for email in valid_emails:
            self.assertTrue(validate_email(email))
        
        # Invalid emails
        invalid_emails = [
            "invalid-email",
            "@example.com",
            "user@",
            "user@.com"
        ]
        for email in invalid_emails:
            self.assertFalse(validate_email(email))
    
    @patch('app.co')
    def test_generate_summary_success(self, mock_co):
        """Test successful summary generation"""
        # Mock Cohere response
        mock_response = MagicMock()
        mock_response.generations = [MagicMock()]
        mock_response.generations[0].text = "This is a test summary."
        mock_co.generate.return_value = mock_response
        
        response = self.client.post('/generate', data={
            'transcript_text': 'This is a test transcript with enough content to generate a summary.',
            'custom_instruction': 'Summarize in bullet points'
        })
        
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Generated Summary', response.data)
    
    @patch('app.co')
    def test_generate_summary_no_cohere(self, mock_co):
        """Test summary generation when Cohere is unavailable"""
        mock_co.generate.side_effect = Exception("API Error")
        
        response = self.client.post('/generate', data={
            'transcript_text': 'This is a test transcript with enough content to generate a summary.'
        })
        
        self.assertEqual(response.status_code, 302)  # Redirect
    
    def test_generate_summary_invalid_input(self):
        """Test summary generation with invalid input"""
        # Empty transcript
        response = self.client.post('/generate', data={
            'transcript_text': '',
            'custom_instruction': 'Summarize in bullet points'
        })
        
        self.assertEqual(response.status_code, 302)  # Redirect
        
        # Too short transcript
        response = self.client.post('/generate', data={
            'transcript_text': 'Short',
            'custom_instruction': 'Summarize in bullet points'
        })
        
        self.assertEqual(response.status_code, 302)  # Redirect
    
    def test_generate_summary_file_upload(self):
        """Test summary generation with file upload"""
        # Create test file
        test_file_path = os.path.join(self.test_dir, 'test.txt')
        with open(test_file_path, 'w', encoding='utf-8') as f:
            f.write("This is a test transcript file with enough content to generate a summary.")
        
        with open(test_file_path, 'rb') as f:
            with patch('app.co') as mock_co:
                mock_response = MagicMock()
                mock_response.generations = [MagicMock()]
                mock_response.generations[0].text = "This is a test summary from file."
                mock_co.generate.return_value = mock_response
                
                response = self.client.post('/generate', data={
                    'custom_instruction': 'Summarize in bullet points'
                }, files={'transcript_file': (f, 'test.txt')})
                
                self.assertEqual(response.status_code, 200)
                self.assertIn(b'Generated Summary', response.data)
    
    def test_send_email_no_config(self):
        """Test email sending without email configuration"""
        response = self.client.post('/send_email', data={
            'summary': 'Test summary',
            'recipient_emails': 'test@example.com'
        })
        
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'email service is not configured', response.data)
    
    def test_send_email_invalid_emails(self):
        """Test email sending with invalid email addresses"""
        response = self.client.post('/send_email', data={
            'summary': 'Test summary',
            'recipient_emails': 'invalid-email, another@example.com'
        })
        
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Invalid email format', response.data)
    
    def test_send_email_duplicate_emails(self):
        """Test email sending with duplicate email addresses"""
        response = self.client.post('/send_email', data={
            'summary': 'Test summary',
            'recipient_emails': 'test@example.com, test@example.com'
        })
        
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Duplicate email addresses', response.data)
    
    def test_send_email_too_many_recipients(self):
        """Test email sending with too many recipients"""
        emails = ','.join([f'user{i}@example.com' for i in range(11)])
        response = self.client.post('/send_email', data={
            'summary': 'Test summary',
            'recipient_emails': emails
        })
        
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Too many recipients', response.data)
    
    def test_error_handlers(self):
        """Test error handlers"""
        # Test 413 (file too large)
        response = self.client.get('/generate')
        self.assertEqual(response.status_code, 405)  # Method not allowed
        
        # Test 400 (bad request)
        response = self.client.post('/generate', data={})
        self.assertEqual(response.status_code, 302)  # Redirect
    
    def test_session_management(self):
        """Test session management"""
        with self.client.session_transaction() as sess:
            sess['test_key'] = 'test_value'
        
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)

def run_tests():
    """Run all tests"""
    print("🧪 Running Transcript Summarizer Tests...")
    print("=" * 50)
    
    # Create test suite
    suite = unittest.TestLoader().loadTestsFromTestCase(TranscriptSummarizerTestCase)
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print("=" * 50)
    if result.wasSuccessful():
        print("🎉 All tests passed!")
        return True
    else:
        print(f"❌ {len(result.failures)} tests failed, {len(result.errors)} tests had errors")
        return False

if __name__ == '__main__':
    success = run_tests()
    exit(0 if success else 1)
