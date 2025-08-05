#!/usr/bin/env python3
"""
Visual Understanding Chat Assistant - Main Entry Point

A multi-agent chat assistant built with Neuro SAN framework for video analysis,
event recognition, and intelligent conversations about visual content.

Usage:
    python run.py
"""

import argparse
import os
import sys
import subprocess
import signal
import time
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def setup_environment():
    """Set up the environment variables for the Neuro SAN system."""
    root_dir = Path(__file__).parent.absolute()
    
    # Core Neuro SAN environment variables
    os.environ["PYTHONPATH"] = str(root_dir)
    os.environ["AGENT_MANIFEST_FILE"] = str(root_dir / "registries" / "manifest.hocon")
    os.environ["AGENT_TOOL_PATH"] = str(root_dir / "coded_tools")
    
    # Server configuration
    os.environ.setdefault("NEURO_SAN_SERVER_HOST", "localhost")
    os.environ.setdefault("NEURO_SAN_SERVER_GRPC_PORT", "30011")
    os.environ.setdefault("NEURO_SAN_SERVER_HTTP_PORT", "8080")
    os.environ.setdefault("NEURO_SAN_SERVER_CONNECTION", "grpc")
    
    # Client configuration
    os.environ.setdefault("NSFLOW_PORT", "4173")
    os.environ.setdefault("VITE_API_PROTOCOL", "http")
    os.environ.setdefault("VITE_WS_PROTOCOL", "ws")
    
    # Create necessary directories
    (root_dir / "logs").mkdir(exist_ok=True)
    (root_dir / "static" / "uploads").mkdir(parents=True, exist_ok=True)
    (root_dir / "static" / "results").mkdir(parents=True, exist_ok=True)
    
    print("Environment configured successfully!")
    print(f"Project root: {root_dir}")
    print(f"Agent manifest: {os.environ['AGENT_MANIFEST_FILE']}")
    print(f"Agent tools: {os.environ['AGENT_TOOL_PATH']}")

def check_dependencies():
    """Check if required dependencies are installed."""
    required_packages = [
        "neuro_san",
        "openai", 
        "cv2",
        "ffmpeg",
        "ultralytics"
    ]
    
    missing = []
    for package in required_packages:
        try:
            if package == "cv2":
                import cv2
            elif package == "ffmpeg":
                import ffmpeg
            elif package == "ultralytics":
                import ultralytics
            else:
                __import__(package)
        except ImportError:
            missing.append(package)
    
    if missing:
        print(f"❌ Missing required packages: {', '.join(missing)}")
        print("Please run: pip install -r requirements.txt")
        return False
    
    print("✅ All dependencies are installed!")
    return True

def start_neuro_san_server():
    """Start the Neuro SAN server."""
    print("Starting Neuro SAN server...")
    
    grpc_port = os.environ.get("NEURO_SAN_SERVER_GRPC_PORT", "30011")
    http_port = os.environ.get("NEURO_SAN_SERVER_HTTP_PORT", "8080")
    
    cmd = [
        sys.executable,
        "-m",
        "neuro_san.service.main_loop.server_main_loop",
        "--port", grpc_port,
        "--http_port", http_port
    ]
    
    return subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

def start_nsflow_client():
    """Start the NSFlow web client."""
    print("Starting NSFlow web client...")
    
    port = os.environ.get("NSFLOW_PORT", "4173")
    
    cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "nsflow.backend.main:app",
        "--port", port,
        "--reload"
    ]
    
    return subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

def main():
    """Main entry point for the Visual Understanding Chat Assistant."""
    parser = argparse.ArgumentParser(
        description="Visual Understanding Chat Assistant - Neuro SAN Multi-Agent System"
    )
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Only check dependencies and configuration"
    )
    parser.add_argument(
        "--server-only",
        action="store_true",
        help="Start only the Neuro SAN server"
    )
    parser.add_argument(
        "--client-only",
        action="store_true",
        help="Start only the web client"
    )
    
    args = parser.parse_args()
    
    print("🤖 Visual Understanding Chat Assistant")
    print("=" * 50)
    
    # Setup environment
    setup_environment()
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    if args.check_only:
        print("✅ System check completed successfully!")
        return
    
    # Check for OpenAI API key
    if not os.getenv("OPENAI_API_KEY"):
        print("❌ OPENAI_API_KEY environment variable not set!")
        print("Please set your OpenAI API key in the .env file or environment")
        sys.exit(1)
    
    processes = []
    
    try:
        # Start server unless client-only mode
        if not args.client_only:
            server_process = start_neuro_san_server()
            processes.append(("Neuro SAN Server", server_process))
            time.sleep(3)  # Give server time to start
        
        # Start client unless server-only mode
        if not args.server_only:
            client_process = start_nsflow_client()
            processes.append(("NSFlow Client", client_process))
            time.sleep(2)  # Give client time to start
        
        print("\n🚀 System started successfully!")
        print("=" * 50)
        
        if not args.server_only:
            print(f"📱 Web Interface: http://localhost:{os.environ.get('NSFLOW_PORT', '4173')}")
        
        if not args.client_only:
            print(f"🔧 API Documentation: http://localhost:{os.environ.get('NEURO_SAN_SERVER_HTTP_PORT', '8080')}/docs")
        
        print("\n📝 Usage:")
        print("1. Open the web interface in your browser")
        print("2. Upload a video file (max 2 minutes)")
        print("3. Start chatting with the assistant about the video")
        print("\nPress Ctrl+C to stop the system")
        print("=" * 50)
        
        # Wait for processes
        for name, process in processes:
            process.wait()
    
    except KeyboardInterrupt:
        print("\n🛑 Shutting down...")
        
        # Terminate all processes
        for name, process in processes:
            print(f"Stopping {name}...")
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
        
        print("✅ Shutdown complete!")

if __name__ == "__main__":
    main() 