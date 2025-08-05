#!/usr/bin/env python3
"""
Automated Installation Script for Visual Understanding Chat Assistant

This script automates the setup process for hackathon evaluators.
Run this script to quickly set up the project environment.

Usage:
    python install.py
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def print_banner():
    """Print installation banner."""
    print("🎬" + "=" * 68 + "🎬")
    print("    Visual Understanding Chat Assistant - Automated Installation")
    print("    Built with Neuro SAN Framework for MantraHackathon - Round 1")
    print("🎬" + "=" * 68 + "🎬")

def check_python_version():
    """Check if Python version is compatible."""
    print("\n🐍 Checking Python version...")
    
    if sys.version_info < (3, 8):
        print(f"❌ Python {sys.version_info.major}.{sys.version_info.minor} detected.")
        print("   This project requires Python 3.8 or higher.")
        print("   Please upgrade Python and try again.")
        return False
    
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro} - Compatible!")
    return True

def check_system_dependencies():
    """Check for required system dependencies."""
    print("\n🔧 Checking system dependencies...")
    
    dependencies = {
        "git": "Git version control",
        "pip": "Python package installer"
    }
    
    missing = []
    
    for cmd, desc in dependencies.items():
        try:
            result = subprocess.run([cmd, "--version"], 
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                print(f"✅ {desc}: Found")
            else:
                missing.append(cmd)
        except (subprocess.TimeoutExpired, FileNotFoundError):
            missing.append(cmd)
            print(f"❌ {desc}: Not found")
    
    if missing:
        print(f"\n⚠️  Missing dependencies: {', '.join(missing)}")
        print("Please install these before continuing.")
        return False
    
    return True

def create_virtual_environment():
    """Create and set up virtual environment."""
    print("\n🏗️  Setting up Python virtual environment...")
    
    venv_path = Path("venv")
    
    if venv_path.exists():
        print("📁 Virtual environment already exists, skipping creation.")
        return True
    
    try:
        # Create virtual environment
        subprocess.run([sys.executable, "-m", "venv", "venv"], 
                      check=True, timeout=120)
        print("✅ Virtual environment created successfully!")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to create virtual environment: {e}")
        return False
    except subprocess.TimeoutExpired:
        print("❌ Virtual environment creation timed out")
        return False

def install_dependencies():
    """Install Python dependencies."""
    print("\n📦 Installing Python dependencies...")
    
    # Determine pip command based on OS
    if os.name == 'nt':  # Windows
        pip_cmd = [str(Path("venv") / "Scripts" / "pip.exe")]
    else:  # Unix/Linux/macOS
        pip_cmd = [str(Path("venv") / "bin" / "pip")]
    
    try:
        # Upgrade pip first
        print("🔄 Upgrading pip...")
        subprocess.run(pip_cmd + ["install", "--upgrade", "pip"], 
                      check=True, timeout=120)
        
        # Install requirements
        print("📥 Installing project dependencies...")
        subprocess.run(pip_cmd + ["install", "-r", "requirements.txt"], 
                      check=True, timeout=300)
        
        print("✅ Dependencies installed successfully!")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e}")
        print("💡 Try running manually: pip install -r requirements.txt")
        return False
    except subprocess.TimeoutExpired:
        print("❌ Dependency installation timed out")
        return False

def setup_environment_file():
    """Set up environment configuration file."""
    print("\n🌍 Setting up environment configuration...")
    
    env_file = Path(".env")
    env_template = Path("env_example.txt")
    
    if env_file.exists():
        print("📄 .env file already exists, skipping creation.")
        return True
    
    if env_template.exists():
        try:
            shutil.copy2(env_template, env_file)
            print("✅ Created .env file from template.")
            print("⚠️  Remember to add your OpenAI API key to .env file!")
            return True
        except Exception as e:
            print(f"❌ Failed to copy environment template: {e}")
    
    # Create basic .env file
    try:
        with open(env_file, 'w') as f:
            f.write("# Visual Understanding Chat Assistant Environment\n")
            f.write("OPENAI_API_KEY=your_openai_api_key_here\n")
            f.write("NEURO_SAN_SERVER_HOST=localhost\n")
            f.write("NEURO_SAN_SERVER_GRPC_PORT=30011\n")
            f.write("NEURO_SAN_SERVER_HTTP_PORT=8080\n")
            f.write("NSFLOW_PORT=4173\n")
        
        print("✅ Created basic .env file.")
        print("⚠️  Remember to add your OpenAI API key!")
        return True
        
    except Exception as e:
        print(f"❌ Failed to create .env file: {e}")
        return False

def create_directories():
    """Create required directories."""
    print("\n📁 Creating project directories...")
    
    directories = [
        "static/uploads",
        "static/results", 
        "static/context",
        "logs"
    ]
    
    created = []
    for directory in directories:
        dir_path = Path(directory)
        if not dir_path.exists():
            dir_path.mkdir(parents=True, exist_ok=True)
            created.append(directory)
    
    if created:
        print(f"✅ Created directories: {', '.join(created)}")
    else:
        print("📁 All directories already exist.")
    
    return True

def run_verification():
    """Run setup verification."""
    print("\n🧪 Running setup verification...")
    
    try:
        # Run the setup test script
        if os.name == 'nt':  # Windows
            python_cmd = str(Path("venv") / "Scripts" / "python.exe")
        else:  # Unix/Linux/macOS
            python_cmd = str(Path("venv") / "bin" / "python")
        
        result = subprocess.run([python_cmd, "setup_test.py"], 
                              capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0:
            print("✅ Setup verification passed!")
            return True
        else:
            print("⚠️  Setup verification had issues:")
            print(result.stdout)
            print(result.stderr)
            return False
            
    except Exception as e:
        print(f"❌ Failed to run verification: {e}")
        return False

def print_next_steps():
    """Print next steps for the user."""
    print("\n🚀 Installation Complete! Next Steps:")
    print("=" * 50)
    print("1. 🔑 Add your OpenAI API key to .env file:")
    print("   - Edit .env file")
    print("   - Replace 'your_openai_api_key_here' with your actual key")
    print("   - Get key from: https://platform.openai.com/api-keys")
    print()
    print("2. 🎬 Run the demo:")
    if os.name == 'nt':  # Windows
        print("   venv\\Scripts\\python.exe demo_script.py")
    else:  # Unix/Linux/macOS
        print("   venv/bin/python demo_script.py")
    print()
    print("3. 🌐 Or start the full system:")
    if os.name == 'nt':  # Windows
        print("   venv\\Scripts\\python.exe run.py")
    else:  # Unix/Linux/macOS
        print("   venv/bin/python run.py")
    print()
    print("4. 📱 Access web interface at: http://localhost:4173")
    print("=" * 50)

def main():
    """Main installation function."""
    print_banner()
    
    # Check prerequisites
    if not check_python_version():
        sys.exit(1)
    
    if not check_system_dependencies():
        sys.exit(1)
    
    # Installation steps
    steps = [
        ("Creating virtual environment", create_virtual_environment),
        ("Installing dependencies", install_dependencies),
        ("Setting up environment file", setup_environment_file),
        ("Creating directories", create_directories),
        ("Running verification", run_verification)
    ]
    
    success = True
    for step_name, step_func in steps:
        print(f"\n🔄 {step_name}...")
        if not step_func():
            print(f"❌ {step_name} failed!")
            success = False
            break
    
    if success:
        print("\n🎉 INSTALLATION SUCCESSFUL!")
        print_next_steps()
    else:
        print("\n💥 INSTALLATION FAILED!")
        print("Please check the errors above and try manual installation:")
        print("1. python -m venv venv")
        print("2. venv/bin/activate (or venv\\Scripts\\activate on Windows)")
        print("3. pip install -r requirements.txt")
        print("4. Copy env_example.txt to .env and add your API key")
    
    return success

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️  Installation interrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Unexpected error during installation: {e}")
        sys.exit(1) 