#!/usr/bin/env python3
"""
Setup script for BDC Web Application.

This script automatically sets up the development environment when the project
is pulled from Gerrit. It handles virtual environment creation, dependency
installation, and environment configuration.
"""

import os
import sys
import subprocess
import platform
from pathlib import Path

def run_command(command, cwd=None):
    """Run a command and return the result."""
    try:
        result = subprocess.run(
            command, 
            shell=True, 
            cwd=cwd, 
            capture_output=True, 
            text=True, 
            check=True
        )
        print(f"✅ {command}")
        return result.stdout
    except subprocess.CalledProcessError as e:
        print(f"❌ Error running: {command}")
        print(f"Error: {e.stderr}")
        return None

def check_python_version():
    """Check if Python version is compatible."""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        sys.exit(1)
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detected")

def create_virtual_environment():
    """Create virtual environment if it doesn't exist."""
    venv_path = Path("backend/venv")
    if not venv_path.exists():
        print("📦 Creating virtual environment...")
        result = run_command("python -m venv backend/venv")
        if result is None:
            sys.exit(1)
    else:
        print("✅ Virtual environment already exists")

def get_activate_command():
    """Get the appropriate activate command for the platform."""
    if platform.system() == "Windows":
        return "backend\\venv\\Scripts\\activate"
    else:
        return "source backend/venv/bin/activate"

def install_dependencies():
    """Install Python dependencies."""
    print("📦 Installing dependencies...")
    
    # Get the activate command
    activate_cmd = get_activate_command()
    
    # Upgrade pip first
    if platform.system() == "Windows":
        pip_upgrade = f"{activate_cmd} && python -m pip install --upgrade pip"
    else:
        pip_upgrade = f"{activate_cmd} && pip install --upgrade pip"
    
    run_command(pip_upgrade)
    
    # Install requirements
    if platform.system() == "Windows":
        install_cmd = f"{activate_cmd} && pip install -r backend/requirements.txt"
    else:
        install_cmd = f"{activate_cmd} && pip install -r backend/requirements.txt"
    
    result = run_command(install_cmd)
    if result is None:
        sys.exit(1)

def setup_environment_file():
    """Set up the environment file."""
    config_env = Path("config.env")
    env_file = Path("backend/.env")
    
    if config_env.exists() and not env_file.exists():
        print("📝 Setting up environment file...")
        if platform.system() == "Windows":
            run_command(f"copy config.env backend\\.env")
        else:
            run_command(f"cp config.env backend/.env")
        print("✅ Environment file created")
    elif env_file.exists():
        print("✅ Environment file already exists")
    else:
        print("⚠️  Warning: No config.env found. Please create backend/.env manually")

def create_run_scripts():
    """Create platform-specific run scripts."""
    print("📝 Creating run scripts...")
    
    # Windows batch file
    windows_script = """@echo off
cd backend
if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
)
call venv\\Scripts\\activate
if not exist .env (
    if exist ..\\config.env (
        copy ..\\config.env .env
    ) else (
        echo Warning: No config.env found. Please create .env manually
    )
)
pip install -r requirements.txt
python start.py
pause
"""
    
    with open("run_backend.bat", "w") as f:
        f.write(windows_script)
    
    # Unix shell script
    unix_script = """#!/bin/bash
cd backend
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi
source venv/bin/activate
if [ ! -f ".env" ]; then
    if [ -f "../config.env" ]; then
        cp ../config.env .env
    else
        echo "Warning: No config.env found. Please create .env manually"
    fi
fi
pip install -r requirements.txt
python start.py
"""
    
    with open("run_backend.sh", "w") as f:
        f.write(unix_script)
    
    # Make shell script executable on Unix
    if platform.system() != "Windows":
        run_command("chmod +x run_backend.sh")
    
    print("✅ Run scripts created")

def main():
    """Main setup function."""
    print("🚀 BDC Web Application Setup")
    print("=" * 40)
    
    # Check Python version
    check_python_version()
    
    # Create virtual environment
    create_virtual_environment()
    
    # Install dependencies
    install_dependencies()
    
    # Setup environment file
    setup_environment_file()
    
    # Create run scripts
    create_run_scripts()
    
    print("\n🎉 Setup completed successfully!")
    print("\nTo run the backend:")
    if platform.system() == "Windows":
        print("  Double-click: run_backend.bat")
        print("  Or run: cd backend && venv\\Scripts\\activate && python start.py")
    else:
        print("  Run: ./run_backend.sh")
        print("  Or run: cd backend && source venv/bin/activate && python start.py")
    
    print("\nAPI will be available at:")
    print("  - API: http://localhost:8000")
    print("  - Docs: http://localhost:8000/docs")
    print("  - Health: http://localhost:8000/healthz")

if __name__ == "__main__":
    main()
