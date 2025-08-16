@echo off
echo ========================================
echo    Transcript Summarizer
echo ========================================
echo.
echo Starting the application...
echo.
echo Make sure you have:
echo 1. Set your COHERE_API_KEY environment variable
echo 2. Set your EMAIL_USER and EMAIL_PASSWORD (optional)
echo.
echo The app will open at: http://localhost:5000
echo.
echo Press Ctrl+C to stop the application
echo.
pause
python app.py
pause
