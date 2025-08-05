"""
Video Processing Tool for Visual Understanding Chat Assistant

This tool handles video processing tasks including:
- Video file validation and metadata extraction
- Frame extraction at specified intervals
- Video format conversion and optimization
- Storage of processed data for downstream analysis
"""

import os
import json
import logging
import base64
from io import BytesIO
from pathlib import Path
from typing import Any, Dict, List, Union
import cv2
import ffmpeg
from PIL import Image
from neuro_san.interfaces.coded_tool import CodedTool

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class VideoProcessingTool(CodedTool):
    """
    CodedTool for processing video files and extracting frames for analysis.
    
    This tool provides comprehensive video processing capabilities including
    frame extraction, metadata generation, and video validation.
    """
    
    def __init__(self):
        """Initialize the Video Processing Tool."""
        super().__init__()
        self.max_duration = 120  # 2 minutes max
        self.default_frame_interval = 1.0  # Extract frame every second
        self.max_frame_size = 1024  # Max dimension for extracted frames
        logger.info("VideoProcessingTool initialized")
    
    def invoke(self, args: Dict[str, Any], sly_data: Dict[str, Any]) -> Union[Dict[str, Any], str]:
        """
        Process video file and extract frames and metadata.
        
        Args:
            args: Dictionary containing:
                - video_path: Path to the video file
                - frame_interval: Seconds between extracted frames (optional)
                - max_frames: Maximum number of frames to extract (optional)
            sly_data: Secure data storage for sharing between agents
            
        Returns:
            Dictionary with processing results or error message
        """
        logger.info("********** VideoProcessingTool started **********")
        
        try:
            video_path = args.get("video_path")
            frame_interval = args.get("frame_interval", self.default_frame_interval)
            max_frames = args.get("max_frames", None)
            
            if not video_path:
                return {"error": "No video path provided"}
            
            if not os.path.exists(video_path):
                return {"error": f"Video file not found: {video_path}"}
            
            # Validate video file
            validation_result = self._validate_video(video_path)
            if validation_result.get("error"):
                return validation_result
            
            # Extract metadata
            metadata = self._extract_metadata(video_path)
            
            # Check duration limit
            if metadata["duration"] > self.max_duration:
                return {
                    "error": f"Video duration ({metadata['duration']:.1f}s) exceeds maximum allowed ({self.max_duration}s)"
                }
            
            # Extract frames
            frames_data = self._extract_frames(video_path, frame_interval, max_frames)
            
            # Store data in sly_data for other agents
            video_analysis_data = {
                "video_path": video_path,
                "metadata": metadata,
                "frames": frames_data,
                "processing_config": {
                    "frame_interval": frame_interval,
                    "max_frames": max_frames,
                    "frame_size": self.max_frame_size
                }
            }
            
            sly_data["video_analysis_data"] = video_analysis_data
            
            logger.info(f"Video processing completed: {len(frames_data)} frames extracted")
            logger.info("********** VideoProcessingTool completed **********")
            
            return {
                "status": "success",
                "message": f"Video processed successfully",
                "metadata": metadata,
                "frames_extracted": len(frames_data),
                "frame_interval": frame_interval,
                "total_duration": metadata["duration"]
            }
            
        except Exception as e:
            logger.error(f"Error in VideoProcessingTool: {str(e)}")
            return {"error": f"Video processing failed: {str(e)}"}
    
    def _validate_video(self, video_path: str) -> Dict[str, Any]:
        """Validate video file format and basic properties."""
        try:
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                return {"error": "Cannot open video file. Unsupported format or corrupted file."}
            
            # Check if video has frames
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            if frame_count == 0:
                return {"error": "Video file appears to be empty or corrupted."}
            
            cap.release()
            return {"status": "valid"}
            
        except Exception as e:
            return {"error": f"Video validation failed: {str(e)}"}
    
    def _extract_metadata(self, video_path: str) -> Dict[str, Any]:
        """Extract comprehensive metadata from video file."""
        try:
            # Use OpenCV for basic properties
            cap = cv2.VideoCapture(video_path)
            
            metadata = {
                "filename": os.path.basename(video_path),
                "file_size": os.path.getsize(video_path),
                "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
                "fps": cap.get(cv2.CAP_PROP_FPS),
                "frame_count": int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
                "duration": 0.0,
                "codec": "",
                "format": ""
            }
            
            # Calculate duration
            if metadata["fps"] > 0:
                metadata["duration"] = metadata["frame_count"] / metadata["fps"]
            
            cap.release()
            
            # Try to get additional metadata using ffmpeg
            try:
                probe = ffmpeg.probe(video_path)
                video_stream = next((stream for stream in probe['streams'] if stream['codec_type'] == 'video'), None)
                
                if video_stream:
                    metadata["codec"] = video_stream.get('codec_name', 'unknown')
                    metadata["format"] = probe.get('format', {}).get('format_name', 'unknown')
                    
                    # More accurate duration from ffmpeg
                    if 'duration' in video_stream:
                        metadata["duration"] = float(video_stream['duration'])
                    elif 'duration' in probe.get('format', {}):
                        metadata["duration"] = float(probe['format']['duration'])
                        
            except Exception as e:
                logger.warning(f"Could not extract extended metadata with ffmpeg: {e}")
            
            return metadata
            
        except Exception as e:
            logger.error(f"Metadata extraction failed: {e}")
            return {
                "filename": os.path.basename(video_path),
                "error": f"Could not extract metadata: {str(e)}"
            }
    
    def _extract_frames(self, video_path: str, frame_interval: float, max_frames: int = None) -> List[Dict[str, Any]]:
        """Extract frames from video at specified intervals."""
        frames_data = []
        
        try:
            cap = cv2.VideoCapture(video_path)
            fps = cap.get(cv2.CAP_PROP_FPS)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            if fps <= 0:
                logger.error("Invalid FPS value")
                return frames_data
            
            # Calculate frame step based on interval
            frame_step = int(fps * frame_interval)
            if frame_step < 1:
                frame_step = 1
            
            frame_index = 0
            extracted_count = 0
            
            while True:
                cap.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
                ret, frame = cap.read()
                
                if not ret or frame_index >= total_frames:
                    break
                
                if max_frames and extracted_count >= max_frames:
                    break
                
                # Resize frame if needed
                frame = self._resize_frame(frame)
                
                # Convert to base64 for storage
                frame_base64 = self._frame_to_base64(frame)
                
                timestamp = frame_index / fps
                
                frame_data = {
                    "frame_index": frame_index,
                    "timestamp": timestamp,
                    "image_data": frame_base64,
                    "width": frame.shape[1],
                    "height": frame.shape[0]
                }
                
                frames_data.append(frame_data)
                extracted_count += 1
                
                frame_index += frame_step
            
            cap.release()
            logger.info(f"Extracted {len(frames_data)} frames from video")
            return frames_data
            
        except Exception as e:
            logger.error(f"Frame extraction failed: {e}")
            return []
    
    def _resize_frame(self, frame):
        """Resize frame if it exceeds maximum dimensions."""
        height, width = frame.shape[:2]
        
        if max(height, width) <= self.max_frame_size:
            return frame
        
        # Calculate scaling factor
        scale = self.max_frame_size / max(height, width)
        new_width = int(width * scale)
        new_height = int(height * scale)
        
        resized_frame = cv2.resize(frame, (new_width, new_height), interpolation=cv2.INTER_AREA)
        return resized_frame
    
    def _frame_to_base64(self, frame) -> str:
        """Convert OpenCV frame to base64 string."""
        try:
            # Convert BGR to RGB
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Convert to PIL Image
            pil_image = Image.fromarray(frame_rgb)
            
            # Save to bytes buffer
            buffer = BytesIO()
            pil_image.save(buffer, format='JPEG', quality=85)
            
            # Encode to base64
            img_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
            return f"data:image/jpeg;base64,{img_base64}"
            
        except Exception as e:
            logger.error(f"Frame conversion failed: {e}")
            return "" 