# 🚀 Transcript Summarizer

A professional-grade Flask web application that uses AI to generate, edit, and share transcript summaries via email.

## ✨ Features

- **🤖 AI-Powered Summarization**: Uses Cohere's Command model for intelligent transcript analysis
- **✏️ Editable Summaries**: Advanced text editor with auto-save, word count, and formatting
- **📧 Professional Email**: Send summaries to multiple recipients with beautiful formatting
- **📁 File Upload Support**: Upload .txt files or paste text directly
- **🛡️ Enterprise Security**: Industry-standard security features and input validation
- **📱 Responsive Design**: Modern, mobile-friendly interface
- **🔧 Production Ready**: Configured for deployment on Render, Heroku, and other platforms

## 🚀 Quick Start

### 1. Clone the Repository
```bash
git clone https://github.com/ayushbhm/transcript_summary.git
cd transcript_summary
```

### 2. Set Up Environment
```bash
# Copy environment template
cp env_template.txt .env

# Edit .env with your credentials
nano .env
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the Application
```bash
python app.py
```

Visit `http://localhost:5000` to use the application!

## 🔐 Environment Variables

Create a `.env` file with these variables:

```bash
# Required: Your Cohere API key
COHERE_API_KEY=your_cohere_api_key_here

# Required: Email credentials
EMAIL_USER=your_email@gmail.com
EMAIL_PASSWORD=your_app_password

# Optional: Flask settings
FLASK_SECRET_KEY=your_secret_key_here
FLASK_ENV=production
FLASK_DEBUG=False

# Optional: Email server (defaults to Gmail)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
```

## 🌐 Deployment

### Render (Recommended)

1. **Connect GitHub Repository**
   - Fork or connect this repository to Render
   - Render will automatically detect the `render.yaml` configuration

2. **Set Environment Variables**
   - `COHERE_API_KEY`: Your Cohere API key
   - `EMAIL_USER`: Your Gmail address
   - `EMAIL_PASSWORD`: Your Gmail app password
   - `FLASK_SECRET_KEY`: Generate a secure random key

3. **Deploy**
   - Render will automatically build and deploy your application
   - Your app will be available at `https://your-app-name.onrender.com`

### Other Platforms

- **Heroku**: Use `Procfile` and `runtime.txt`
- **DigitalOcean**: Use `gunicorn` with `app:app`
- **AWS**: Use Elastic Beanstalk or EC2 with `gunicorn`

## 🛠️ Development

### Project Structure
```
transcript_summary/
├── app.py                 # Main Flask application
├── config.py             # Configuration management
├── templates/            # HTML templates
│   ├── index.html       # Homepage with upload form
│   ├── summary.html     # Summary display and editing
│   └── 404.html         # Error page
├── requirements.txt      # Python dependencies
├── render.yaml          # Render deployment config
├── .gitignore           # Git ignore rules
└── README.md            # This file
```

### Running Tests
```bash
# Run comprehensive test suite
python test_app.py

# Test email configuration
python test_email.py

# Test setup verification
python test_setup.py
```

### Security Features
- ✅ XSS Protection
- ✅ Input Validation
- ✅ Secure Session Management
- ✅ File Upload Security
- ✅ Email Validation
- ✅ Rate Limiting Ready
- ✅ Security Headers

## 📧 Email Configuration

### Gmail Setup
1. Enable 2-Factor Authentication
2. Generate App Password
3. Use App Password in `.env` file

### Email Features
- Multiple recipient support (up to 10)
- Professional HTML formatting
- Preserves bullet points and formatting
- Includes transcript metadata
- Secure SMTP with TLS

## 🔒 Security

This application follows industry security standards:

- **No hardcoded credentials** - All secrets are environment variables
- **Input sanitization** - Prevents XSS and injection attacks
- **File validation** - Only allows safe file types
- **Secure headers** - Protects against common web vulnerabilities
- **Session security** - Secure cookies and session management

## 📊 API Endpoints

- `GET /` - Homepage with upload form
- `POST /generate` - Generate AI summary
- `POST /send_email` - Send summary via email
- `GET /health` - Health check endpoint

## 🧪 Testing

Comprehensive test coverage including:
- Unit tests for all functions
- Integration tests for API endpoints
- Security vulnerability testing
- Email functionality testing
- Input validation testing

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

- **Documentation**: See `DEPLOYMENT_SECURITY_GUIDE.md` for detailed setup
- **Email Setup**: See `EMAIL_SETUP_GUIDE.md` for email configuration
- **Issues**: Report bugs and feature requests on GitHub
- **Security**: Report security vulnerabilities privately

## 🎯 Roadmap

- [ ] User authentication and accounts
- [ ] Summary history and management
- [ ] Advanced AI models support
- [ ] PDF upload support
- [ ] Team collaboration features
- [ ] API rate limiting
- [ ] Advanced analytics

## 🙏 Acknowledgments

- **Cohere** for providing the AI summarization API
- **Flask** community for the excellent web framework
- **Open Source** contributors for security and best practices

---

**Made with ❤️ by [Ayush BHM](https://github.com/ayushbhm)**

⭐ **Star this repository if you find it helpful!**
