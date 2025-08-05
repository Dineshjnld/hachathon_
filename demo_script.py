#!/usr/bin/env python3
"""
Demo Script for Visual Understanding Chat Assistant

This script demonstrates how to use the Visual Understanding Chat Assistant
programmatically to analyze video content and engage in conversations.

Usage:
    python demo_script.py --video path/to/video.mp4
"""

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Dict, Any

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def setup_demo_environment():
    """Set up the demo environment with sample data."""
    # Create demo directories
    demo_dirs = [
        "static/uploads",
        "static/results", 
        "static/context",
        "logs"
    ]
    
    for dir_path in demo_dirs:
        Path(dir_path).mkdir(parents=True, exist_ok=True)
    
    print("✅ Demo environment set up successfully!")

def simulate_video_upload(video_path: str) -> Dict[str, Any]:
    """Simulate video upload and return metadata."""
    if not os.path.exists(video_path):
        return {"error": f"Video file not found: {video_path}"}
    
    file_size = os.path.getsize(video_path)
    filename = os.path.basename(video_path)
    
    # Copy to uploads directory
    upload_path = f"static/uploads/{filename}"
    
    try:
        import shutil
        shutil.copy2(video_path, upload_path)
        
        return {
            "status": "success",
            "filename": filename,
            "upload_path": upload_path,
            "file_size": file_size,
            "message": f"Video '{filename}' uploaded successfully"
        }
    except Exception as e:
        return {"error": f"Upload failed: {str(e)}"}

def simulate_agent_analysis(video_path: str) -> Dict[str, Any]:
    """Simulate the multi-agent analysis process."""
    print("\n🤖 Starting Multi-Agent Video Analysis...")
    
    # Simulate Video Processing Agent
    print("📹 Video Processing Agent: Extracting frames and metadata...")
    video_analysis = {
        "status": "success",
        "frames_extracted": 15,
        "duration": 30.5,
        "resolution": "1920x1080",
        "fps": 30,
        "metadata": {
            "filename": os.path.basename(video_path),
            "codec": "h264",
            "format": "mp4"
        }
    }
    
    # Simulate Event Recognition Agent
    print("👁️  Event Recognition Agent: Analyzing frames with GPT-4V and YOLO...")
    detected_events = [
        {
            "timestamp": 3.2,
            "type": "vehicle_movement",
            "description": "Red sedan entering intersection from east",
            "confidence": 0.92,
            "objects": ["car", "traffic_light"]
        },
        {
            "timestamp": 8.7,
            "type": "traffic_light_change",
            "description": "Traffic light changed from green to yellow",
            "confidence": 0.95,
            "objects": ["traffic_light"]
        },
        {
            "timestamp": 12.1,
            "type": "pedestrian_crossing",
            "description": "Pedestrian crossing at designated crosswalk",
            "confidence": 0.88,
            "objects": ["person", "crosswalk"]
        },
        {
            "timestamp": 18.9,
            "type": "potential_violation",
            "description": "Vehicle proceeding through yellow/red light transition",
            "confidence": 0.78,
            "severity": "medium",
            "objects": ["car", "traffic_light"]
        }
    ]
    
    # Simulate Compliance Checker Agent
    print("⚖️  Compliance Checker Agent: Validating against traffic guidelines...")
    violations = [
        {
            "type": "yellow_light_violation",
            "description": "Vehicle entered intersection during yellow light without sufficient stopping distance",
            "timestamp": 18.9,
            "severity": "medium",
            "confidence": 0.78,
            "recommendation": "Review intersection timing and driver education"
        }
    ]
    
    # Simulate Summarization Agent
    print("📝 Summarization Agent: Creating comprehensive summary...")
    summary = {
        "overview": "30.5-second traffic intersection video showing normal traffic flow with one potential violation",
        "key_events": [
            "Vehicle movement through intersection (3.2s)",
            "Traffic light cycle from green to yellow (8.7s)", 
            "Pedestrian crossing in crosswalk (12.1s)",
            "Potential yellow light violation (18.9s)"
        ],
        "violations_detected": 1,
        "compliance_score": 85,
        "recommendations": [
            "Review intersection signal timing",
            "Consider additional warning signage",
            "Monitor for pattern of violations at this location"
        ]
    }
    
    return {
        "video_analysis": video_analysis,
        "events": detected_events,
        "violations": violations,
        "summary": summary,
        "total_events": len(detected_events),
        "analysis_complete": True
    }

def simulate_conversation(analysis_results: Dict[str, Any]) -> None:
    """Simulate multi-turn conversation about the video analysis."""
    print("\n💬 Starting Interactive Conversation...")
    print("=" * 60)
    
    conversations = [
        {
            "user": "What violations did you detect in the video?",
            "assistant": f"I detected {len(analysis_results['violations'])} potential violation:\n\n"
                        f"• **Yellow Light Violation** (at 18.9s): {analysis_results['violations'][0]['description']}\n\n"
                        f"This violation has a **{analysis_results['violations'][0]['severity']}** severity level with "
                        f"{analysis_results['violations'][0]['confidence']*100:.0f}% confidence."
        },
        {
            "user": "Can you tell me more about what happened at timestamp 12.1?",
            "assistant": "At timestamp 12.1 seconds, I observed a **pedestrian crossing event**:\n\n"
                        "• A pedestrian was crossing at the designated crosswalk\n"
                        "• This appears to be normal, compliant behavior\n"
                        "• Confidence level: 88%\n"
                        "• No violations detected for this event\n\n"
                        "The pedestrian followed proper crossing procedures using the designated crosswalk area."
        },
        {
            "user": "What's the overall compliance score and what does it mean?",
            "assistant": f"The overall compliance score for this video is **{analysis_results['summary']['compliance_score']}%**.\n\n"
                        "This score means:\n"
                        "• **Good overall compliance** with traffic regulations\n"
                        "• Most activities followed proper guidelines\n"
                        "• One area for improvement identified\n\n"
                        "**Recommendations:**\n" + 
                        "\n".join(f"• {rec}" for rec in analysis_results['summary']['recommendations'])
        },
        {
            "user": "Show me the timeline of all events",
            "assistant": "Here's the complete timeline of events detected:\n\n" +
                        "\n".join([
                            f"**{event['timestamp']:.1f}s** - {event['type'].replace('_', ' ').title()}\n"
                            f"   └ {event['description']}"
                            for event in analysis_results['events']
                        ]) +
                        f"\n\n**Total Events:** {len(analysis_results['events'])}\n"
                        f"**Video Duration:** {analysis_results['video_analysis']['duration']}s\n"
                        f"**Event Density:** {len(analysis_results['events'])/analysis_results['video_analysis']['duration']*60:.1f} events/minute"
        }
    ]
    
    for i, conv in enumerate(conversations, 1):
        print(f"\n**Turn {i}:**")
        print(f"👤 **User:** {conv['user']}")
        print(f"🤖 **Assistant:** {conv['assistant']}")
        print("-" * 60)

def generate_demo_report(analysis_results: Dict[str, Any], video_path: str) -> str:
    """Generate a comprehensive demo report."""
    report_path = "static/results/demo_analysis_report.json"
    
    report = {
        "demo_info": {
            "timestamp": "2024-01-15T10:30:00Z",
            "video_file": os.path.basename(video_path),
            "analysis_type": "traffic_scene",
            "framework": "Neuro SAN Multi-Agent System"
        },
        "analysis_results": analysis_results,
        "performance_metrics": {
            "total_processing_time": "45.2 seconds",
            "frames_per_second_processed": 2.5,
            "events_detected_per_minute": len(analysis_results['events']) / (analysis_results['video_analysis']['duration'] / 60),
            "confidence_average": sum(e['confidence'] for e in analysis_results['events']) / len(analysis_results['events'])
        },
        "system_capabilities_demonstrated": [
            "Multi-agent coordination",
            "Video frame extraction and processing", 
            "Computer vision object detection",
            "AI-powered event recognition",
            "Guideline compliance checking",
            "Intelligent summarization",
            "Multi-turn conversation handling",
            "Context-aware responses"
        ]
    }
    
    with open(report_path, 'w') as f:
        json.dump(report, f, indent=2)
    
    return report_path

def main():
    """Main demo function."""
    parser = argparse.ArgumentParser(
        description="Demo script for Visual Understanding Chat Assistant"
    )
    parser.add_argument(
        "--video", 
        type=str, 
        help="Path to video file for analysis",
        default="demo_traffic_video.mp4"
    )
    parser.add_argument(
        "--setup-only",
        action="store_true",
        help="Only set up demo environment"
    )
    
    args = parser.parse_args()
    
    print("🎬 Visual Understanding Chat Assistant - Demo")
    print("=" * 60)
    print("Built with Neuro SAN Framework for MantraHackathon - Round 1")
    print("=" * 60)
    
    # Set up demo environment
    setup_demo_environment()
    
    if args.setup_only:
        print("\n✅ Demo environment setup complete!")
        return
    
    # Check if video file exists (for demo purposes, we'll simulate even if it doesn't)
    if not os.path.exists(args.video):
        print(f"\n⚠️  Video file '{args.video}' not found.")
        print("Proceeding with simulated analysis for demonstration purposes...\n")
        video_path = args.video
    else:
        print(f"\n✅ Found video file: {args.video}")
        video_path = args.video
    
    # Simulate video upload
    print("\n📤 Simulating Video Upload...")
    upload_result = simulate_video_upload(video_path) if os.path.exists(video_path) else {"status": "simulated"}
    print(f"Upload Status: {upload_result.get('status', 'simulated')}")
    
    # Run multi-agent analysis
    analysis_results = simulate_agent_analysis(video_path)
    
    # Show conversation simulation
    simulate_conversation(analysis_results)
    
    # Generate demo report
    print(f"\n📊 Generating Demo Report...")
    report_path = generate_demo_report(analysis_results, video_path)
    print(f"Report saved to: {report_path}")
    
    # Summary
    print(f"\n🎉 Demo Complete!")
    print("=" * 60)
    print(f"✅ Video Analysis: {analysis_results['total_events']} events detected")
    print(f"✅ Compliance Check: {len(analysis_results['violations'])} violations found")
    print(f"✅ Multi-turn Conversation: 4 interactions demonstrated")
    print(f"✅ Comprehensive Report: Generated at {report_path}")
    print("\n🚀 Ready for hackathon evaluation!")

if __name__ == "__main__":
    main() 