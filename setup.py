#!/usr/bin/env python3
"""
DFA Pipeline Setup Script
Helps install dependencies and set up the environment
"""

import subprocess
import sys
import os
import platform
from pathlib import Path

def run_command(command, description):
    """Run a command and return success status"""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ {description} completed successfully")
            return True
        else:
            print(f"❌ {description} failed:")
            print(f"   Error: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ {description} failed with exception: {e}")
        return False

def check_python_version():
    """Check Python version compatibility"""
    version = sys.version_info
    print(f"🐍 Python version: {version.major}.{version.minor}.{version.micro}")
    
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ Python 3.8+ is required")
        return False
    
    if version.major == 3 and version.minor >= 12:
        print("⚠️  Python 3.12+ detected - will use regular Selenium instead of undetected-chromedriver")
        return "use_selenium"
    
    print("✅ Python version is compatible")
    return True

def install_requirements(use_selenium_only=False):
    """Install Python requirements"""
    
    if use_selenium_only:
        # Create simplified requirements for Python 3.12+
        requirements = [
            "selenium>=4.15.0",
            "pandas>=2.0.0",
            "numpy>=1.24.0",
            "openpyxl>=3.1.0",
            "requests>=2.31.0",
            "tqdm>=4.66.0"
        ]
        
        print("📦 Installing simplified requirements for Python 3.12+")
        for req in requirements:
            success = run_command(f"pip install '{req}'", f"Installing {req.split('>=')[0]}")
            if not success:
                print(f"⚠️  Failed to install {req}, continuing...")
    else:
        # Install from requirements.txt
        print("📦 Installing requirements from requirements.txt")
        success = run_command("pip install -r requirements.txt", "Installing requirements")
        
        if not success:
            print("⚠️  Some requirements failed, trying simplified installation...")
            return install_requirements(use_selenium_only=True)
    
    return True

def check_chrome():
    """Check if Chrome is installed"""
    print("🔍 Checking Chrome installation...")
    
    # Common Chrome paths
    chrome_paths = [
        "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
        "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
        "/usr/bin/google-chrome",
        "/usr/bin/google-chrome-stable",
        "/usr/bin/chromium-browser",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    ]
    
    for path in chrome_paths:
        if os.path.exists(path):
            print(f"✅ Chrome found at: {path}")
            return True
    
    # Try command line
    try:
        subprocess.run(["chrome", "--version"], capture_output=True, check=True)
        print("✅ Chrome found in PATH")
        return True
    except:
        pass
    
    try:
        subprocess.run(["google-chrome", "--version"], capture_output=True, check=True)
        print("✅ Chrome found in PATH")
        return True
    except:
        pass
    
    print("❌ Chrome browser not found")
    print("   Please install Google Chrome from: https://www.google.com/chrome/")
    return False

def test_selenium():
    """Test Selenium WebDriver setup"""
    print("🧪 Testing Selenium WebDriver...")
    
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        
        # Test Chrome options
        chrome_options = Options()
        chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        
        # Try to create driver
        driver = webdriver.Chrome(options=chrome_options)
        driver.get("https://www.google.com")
        print(f"✅ WebDriver test successful - Page title: {driver.title}")
        driver.quit()
        return True
        
    except Exception as e:
        print(f"❌ WebDriver test failed: {e}")
        print("   You may need to install ChromeDriver separately")
        print("   Download from: https://chromedriver.chromium.org/")
        return False

def create_directories():
    """Create necessary directories"""
    directories = ["dfa_downloads", "output_dfa"]
    
    for dir_name in directories:
        dir_path = Path(dir_name)
        dir_path.mkdir(exist_ok=True)
        print(f"📁 Created directory: {dir_path.absolute()}")

def main():
    """Main setup function"""
    print("🚀 DFA Pipeline Setup")
    print("=" * 40)
    
    # Check Python version
    python_check = check_python_version()
    if python_check == False:
        sys.exit(1)
    
    use_selenium_only = (python_check == "use_selenium")
    
    # Install requirements
    install_success = install_requirements(use_selenium_only)
    if not install_success:
        print("⚠️  Some installation issues occurred, but continuing...")
    
    # Check Chrome
    chrome_ok = check_chrome()
    if not chrome_ok:
        print("⚠️  Chrome not found - please install it manually")
    
    # Test Selenium (optional)
    if chrome_ok:
        selenium_ok = test_selenium()
        if not selenium_ok:
            print("⚠️  Selenium test failed - you may need to install ChromeDriver manually")
    
    # Create directories
    create_directories()
    
    # Final instructions
    print("\n🎉 Setup completed!")
    print("\n📋 Next steps:")
    
    if use_selenium_only:
        print("   1. Use main_selenium.py instead of main.py")
        print("   2. Make sure ChromeDriver is in your PATH")
    else:
        print("   1. You can use either main.py or main_selenium.py")
    
    print("   2. Run: python orchestrator.py")
    print("   3. Or run individual scripts:")
    print("      - python main.py (or main_selenium.py)")
    print("      - python map.py")
    
    if not chrome_ok:
        print("\n⚠️  IMPORTANT: Install Google Chrome before running the scripts")
    
    print(f"\n📁 Working directory: {Path.cwd().absolute()}")

if __name__ == "__main__":
    main()