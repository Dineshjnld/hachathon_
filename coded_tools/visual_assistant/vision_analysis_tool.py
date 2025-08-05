"""
Vision Analysis Tool for Visual Understanding Chat Assistant

This tool handles computer vision analysis including:
- Object detection and tracking using YOLO
- Event recognition using GPT-4V
- Activity detection and behavior analysis
- Temporal pattern recognition across video frames
"""

import os
import json
import logging
import base64
from typing import Any, Dict, List, Union, Optional
from datetime import datetime
import openai
from ultralytics import YOLO
import cv2
import numpy as np
from neuro_san.interfaces.coded_tool import CodedTool

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class VisionAnalysisTool(CodedTool):
    """
    CodedTool for analyzing video frames using computer vision and AI models.
    
    Combines YOLO object detection with GPT-4V for comprehensive visual understanding
    and event recognition in video content.
    """
    
    def __init__(self):
        """Initialize the Vision Analysis Tool."""
        super().__init__()
        self.openai_client = None
        self.yolo_model = None
        self._initialize_models()
        logger.info("VisionAnalysisTool initialized")
    
    def _initialize_models(self):
        """Initialize AI models for vision analysis."""
        try:
            # Initialize OpenAI client
            api_key = os.getenv("OPENAI_API_KEY")
            if api_key:
                self.openai_client = openai.OpenAI(api_key=api_key)
                logger.info("OpenAI client initialized")
            else:
                logger.warning("OPENAI_API_KEY not found. GPT-4V analysis will be unavailable.")
            
            # Initialize YOLO model
            try:
                self.yolo_model = YOLO('yolov8n.pt')  # Use nano model for speed
                logger.info("YOLO model loaded successfully")
            except Exception as e:
                logger.warning(f"Could not load YOLO model: {e}")
                
        except Exception as e:
            logger.error(f"Model initialization failed: {e}")
    
    def invoke(self, args: Dict[str, Any], sly_data: Dict[str, Any]) -> Union[Dict[str, Any], str]:
        """
        Analyze video frames to detect events and objects.
        
        Args:
            args: Dictionary containing:
                - analysis_type: Type of analysis (detailed, quick, events_only)
                - context: Scene context for better analysis
            sly_data: Contains video_analysis_data from VideoProcessingTool
            
        Returns:
            Dictionary with analysis results or error message
        """
        logger.info("********** VisionAnalysisTool started **********")
        
        try:
            # Get analysis parameters
            analysis_type = args.get("analysis_type", "detailed")
            context = args.get("context", "general")
            
            # Get video data from sly_data
            video_data = sly_data.get("video_analysis_data")
            if not video_data:
                return {"error": "No video data found. Please run video processing first."}
            
            frames = video_data.get("frames", [])
            if not frames:
                return {"error": "No frames available for analysis"}
            
            metadata = video_data.get("metadata", {})
            
            # Analyze frames
            all_events = []
            frame_analyses = []
            
            for i, frame_data in enumerate(frames):
                logger.info(f"Analyzing frame {i+1}/{len(frames)} at timestamp {frame_data['timestamp']:.1f}s")
                
                frame_analysis = self._analyze_frame(
                    frame_data, 
                    analysis_type, 
                    context,
                    frame_index=i
                )
                
                frame_analyses.append(frame_analysis)
                all_events.extend(frame_analysis.get("events", []))
            
            # Perform temporal analysis across frames
            temporal_events = self._analyze_temporal_patterns(frame_analyses, metadata)
            all_events.extend(temporal_events)
            
            # Store results in sly_data
            analysis_results = {
                "analysis_type": analysis_type,
                "context": context,
                "total_frames_analyzed": len(frames),
                "frame_analyses": frame_analyses,
                "all_events": all_events,
                "temporal_events": temporal_events,
                "analysis_timestamp": datetime.now().isoformat(),
                "summary_stats": self._generate_stats(all_events)
            }
            
            sly_data["vision_analysis_results"] = analysis_results
            
            logger.info(f"Vision analysis completed: {len(all_events)} events detected")
            logger.info("********** VisionAnalysisTool completed **********")
            
            return {
                "status": "success",
                "message": "Vision analysis completed successfully",
                "events_detected": len(all_events),
                "frames_analyzed": len(frames),
                "analysis_type": analysis_type,
                "temporal_events": len(temporal_events)
            }
            
        except Exception as e:
            logger.error(f"Error in VisionAnalysisTool: {str(e)}")
            return {"error": f"Vision analysis failed: {str(e)}"}
    
    def _analyze_frame(self, frame_data: Dict[str, Any], analysis_type: str, context: str, frame_index: int) -> Dict[str, Any]:
        """Analyze a single frame using multiple vision techniques."""
        analysis_result = {
            "frame_index": frame_index,
            "timestamp": frame_data["timestamp"],
            "events": [],
            "objects": [],
            "activities": [],
            "confidence_score": 0.0
        }
        
        try:
            # YOLO object detection
            if self.yolo_model:
                yolo_results = self._yolo_detection(frame_data)
                analysis_result["objects"] = yolo_results
            
            # GPT-4V analysis for events and activities
            if self.openai_client and analysis_type in ["detailed", "events_only"]:
                gpt4v_results = self._gpt4v_analysis(frame_data, context, analysis_result["objects"])
                analysis_result["events"].extend(gpt4v_results.get("events", []))
                analysis_result["activities"].extend(gpt4v_results.get("activities", []))
                analysis_result["confidence_score"] = gpt4v_results.get("confidence", 0.7)
            
            # Basic computer vision analysis as fallback
            if not analysis_result["events"] and not analysis_result["activities"]:
                cv_results = self._basic_cv_analysis(frame_data, context)
                analysis_result["events"].extend(cv_results.get("events", []))
                analysis_result["activities"].extend(cv_results.get("activities", []))
            
        except Exception as e:
            logger.error(f"Frame analysis failed: {e}")
            analysis_result["error"] = str(e)
        
        return analysis_result
    
    def _yolo_detection(self, frame_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Perform YOLO object detection on frame."""
        objects = []
        
        try:
            if not self.yolo_model:
                return objects
            
            # Decode base64 image
            image_data = frame_data["image_data"]
            if image_data.startswith("data:image"):
                image_data = image_data.split(",")[1]
            
            # Convert to OpenCV image
            img_bytes = base64.b64decode(image_data)
            nparr = np.frombuffer(img_bytes, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            # Run YOLO detection
            results = self.yolo_model(frame, verbose=False)
            
            for result in results:
                boxes = result.boxes
                if boxes is not None:
                    for box in boxes:
                        # Extract detection information
                        x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                        confidence = float(box.conf[0].cpu().numpy())
                        class_id = int(box.cls[0].cpu().numpy())
                        class_name = self.yolo_model.names[class_id]
                        
                        if confidence > 0.3:  # Filter low confidence detections
                            objects.append({
                                "class": class_name,
                                "confidence": confidence,
                                "bbox": [float(x1), float(y1), float(x2), float(y2)],
                                "center": [float((x1 + x2) / 2), float((y1 + y2) / 2)]
                            })
            
        except Exception as e:
            logger.error(f"YOLO detection failed: {e}")
        
        return objects
    
    def _gpt4v_analysis(self, frame_data: Dict[str, Any], context: str, objects: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze frame using GPT-4V for detailed event recognition."""
        try:
            if not self.openai_client:
                return {"events": [], "activities": [], "confidence": 0.0}
            
            # Prepare context information
            objects_text = ", ".join([obj["class"] for obj in objects]) if objects else "none detected"
            
            # Create analysis prompt
            prompt = f"""
            Analyze this video frame for events and activities. Context: {context}
            
            Objects detected: {objects_text}
            Timestamp: {frame_data['timestamp']:.1f} seconds
            
            Please identify:
            1. Any significant events happening in the frame
            2. Activities or actions being performed
            3. Potential guideline violations (if context is traffic, workplace, etc.)
            4. Notable interactions between objects/people
            
            Respond in JSON format with:
            {{
                "events": [
                    {{"type": "event_type", "description": "detailed description", "confidence": 0.8, "severity": "low/medium/high"}}
                ],
                "activities": [
                    {{"type": "activity_type", "description": "what is happening", "confidence": 0.7}}
                ],
                "confidence": 0.8
            }}
            """
            
            # Send request to GPT-4V
            response = self.openai_client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {"url": frame_data["image_data"]}
                            }
                        ]
                    }
                ],
                max_tokens=500,
                temperature=0.3
            )
            
            # Parse response
            response_text = response.choices[0].message.content
            
            # Try to extract JSON from response
            try:
                # Find JSON in response
                start_idx = response_text.find('{')
                end_idx = response_text.rfind('}') + 1
                if start_idx != -1 and end_idx != -1:
                    json_text = response_text[start_idx:end_idx]
                    result = json.loads(json_text)
                    
                    # Add timestamp to events
                    for event in result.get("events", []):
                        event["timestamp"] = frame_data["timestamp"]
                    
                    return result
                else:
                    # Fallback parsing
                    return self._parse_gpt4v_fallback(response_text, frame_data["timestamp"])
                    
            except json.JSONDecodeError:
                return self._parse_gpt4v_fallback(response_text, frame_data["timestamp"])
        
        except Exception as e:
            logger.error(f"GPT-4V analysis failed: {e}")
            return {"events": [], "activities": [], "confidence": 0.0}
    
    def _parse_gpt4v_fallback(self, response_text: str, timestamp: float) -> Dict[str, Any]:
        """Fallback parsing for GPT-4V responses that aren't valid JSON."""
        events = []
        activities = []
        
        # Simple text parsing for events and activities
        lines = response_text.split('\n')
        for line in lines:
            line = line.strip().lower()
            if any(keyword in line for keyword in ['violation', 'running red', 'speeding', 'dangerous']):
                events.append({
                    "type": "potential_violation",
                    "description": line,
                    "confidence": 0.6,
                    "timestamp": timestamp,
                    "severity": "medium"
                })
            elif any(keyword in line for keyword in ['walking', 'driving', 'crossing', 'moving']):
                activities.append({
                    "type": "movement",
                    "description": line,
                    "confidence": 0.7
                })
        
        return {
            "events": events,
            "activities": activities,
            "confidence": 0.6
        }
    
    def _basic_cv_analysis(self, frame_data: Dict[str, Any], context: str) -> Dict[str, Any]:
        """Basic computer vision analysis as fallback when AI models aren't available."""
        events = []
        activities = []
        
        try:
            # Decode image
            image_data = frame_data["image_data"]
            if image_data.startswith("data:image"):
                image_data = image_data.split(",")[1]
            
            img_bytes = base64.b64decode(image_data)
            nparr = np.frombuffer(img_bytes, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            # Basic motion detection (simplified)
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Detect edges (can indicate activity)
            edges = cv2.Canny(gray, 100, 200)
            edge_density = np.sum(edges > 0) / (edges.shape[0] * edges.shape[1])
            
            if edge_density > 0.1:  # High edge density suggests activity
                activities.append({
                    "type": "visual_activity",
                    "description": f"Detected visual activity (edge density: {edge_density:.3f})",
                    "confidence": min(edge_density * 5, 1.0)
                })
            
            # Color analysis for traffic lights (basic)
            if context == "traffic":
                red_pixels = self._detect_color_regions(frame, "red")
                green_pixels = self._detect_color_regions(frame, "green")
                
                if red_pixels > 100:
                    events.append({
                        "type": "red_light_detected",
                        "description": "Red traffic light or signal detected",
                        "confidence": 0.5,
                        "timestamp": frame_data["timestamp"],
                        "severity": "low"
                    })
                
                if green_pixels > 100:
                    events.append({
                        "type": "green_light_detected",
                        "description": "Green traffic light or signal detected",
                        "confidence": 0.5,
                        "timestamp": frame_data["timestamp"],
                        "severity": "low"
                    })
        
        except Exception as e:
            logger.error(f"Basic CV analysis failed: {e}")
        
        return {"events": events, "activities": activities}
    
    def _detect_color_regions(self, frame, color: str) -> int:
        """Detect regions of specific colors in frame."""
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        
        if color == "red":
            # Red color range in HSV
            lower_red1 = np.array([0, 50, 50])
            upper_red1 = np.array([10, 255, 255])
            lower_red2 = np.array([170, 50, 50])
            upper_red2 = np.array([180, 255, 255])
            
            mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
            mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
            mask = mask1 + mask2
            
        elif color == "green":
            # Green color range in HSV
            lower_green = np.array([40, 50, 50])
            upper_green = np.array([80, 255, 255])
            mask = cv2.inRange(hsv, lower_green, upper_green)
        
        else:
            return 0
        
        return np.sum(mask > 0)
    
    def _analyze_temporal_patterns(self, frame_analyses: List[Dict[str, Any]], metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Analyze patterns across multiple frames to detect temporal events."""
        temporal_events = []
        
        try:
            # Track object movements
            temporal_events.extend(self._track_object_movements(frame_analyses))
            
            # Detect scene changes
            temporal_events.extend(self._detect_scene_changes(frame_analyses))
            
            # Analyze activity patterns
            temporal_events.extend(self._analyze_activity_patterns(frame_analyses))
            
        except Exception as e:
            logger.error(f"Temporal analysis failed: {e}")
        
        return temporal_events
    
    def _track_object_movements(self, frame_analyses: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Track object movements across frames."""
        movements = []
        
        # Simple tracking based on object positions
        object_tracks = {}
        
        for analysis in frame_analyses:
            timestamp = analysis["timestamp"]
            
            for obj in analysis.get("objects", []):
                obj_type = obj["class"]
                center = obj["center"]
                
                if obj_type not in object_tracks:
                    object_tracks[obj_type] = []
                
                object_tracks[obj_type].append({
                    "timestamp": timestamp,
                    "position": center,
                    "confidence": obj["confidence"]
                })
        
        # Analyze tracks for significant movements
        for obj_type, track in object_tracks.items():
            if len(track) >= 3:  # Need at least 3 points for movement analysis
                # Calculate movement distance
                start_pos = track[0]["position"]
                end_pos = track[-1]["position"]
                distance = ((end_pos[0] - start_pos[0])**2 + (end_pos[1] - start_pos[1])**2)**0.5
                
                if distance > 50:  # Significant movement threshold
                    movements.append({
                        "type": "object_movement",
                        "description": f"{obj_type.title()} moved significantly across the scene",
                        "object_type": obj_type,
                        "start_time": track[0]["timestamp"],
                        "end_time": track[-1]["timestamp"],
                        "distance": distance,
                        "confidence": 0.8,
                        "severity": "low"
                    })
        
        return movements
    
    def _detect_scene_changes(self, frame_analyses: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Detect significant scene changes."""
        changes = []
        
        # Compare object counts between consecutive frames
        for i in range(1, len(frame_analyses)):
            prev_objects = set(obj["class"] for obj in frame_analyses[i-1].get("objects", []))
            curr_objects = set(obj["class"] for obj in frame_analyses[i].get("objects", []))
            
            new_objects = curr_objects - prev_objects
            removed_objects = prev_objects - curr_objects
            
            if new_objects or removed_objects:
                timestamp = frame_analyses[i]["timestamp"]
                
                if new_objects:
                    changes.append({
                        "type": "objects_appeared",
                        "description": f"New objects appeared: {', '.join(new_objects)}",
                        "timestamp": timestamp,
                        "objects": list(new_objects),
                        "confidence": 0.7,
                        "severity": "low"
                    })
                
                if removed_objects:
                    changes.append({
                        "type": "objects_disappeared",
                        "description": f"Objects disappeared: {', '.join(removed_objects)}",
                        "timestamp": timestamp,
                        "objects": list(removed_objects),
                        "confidence": 0.7,
                        "severity": "low"
                    })
        
        return changes
    
    def _analyze_activity_patterns(self, frame_analyses: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Analyze activity patterns across frames."""
        patterns = []
        
        # Count activities by type
        activity_timeline = []
        for analysis in frame_analyses:
            for activity in analysis.get("activities", []):
                activity_timeline.append({
                    "timestamp": analysis["timestamp"],
                    "type": activity["type"],
                    "description": activity["description"]
                })
        
        # Detect sustained activities
        activity_counts = {}
        for activity in activity_timeline:
            activity_type = activity["type"]
            if activity_type not in activity_counts:
                activity_counts[activity_type] = 0
            activity_counts[activity_type] += 1
        
        # Report sustained activities
        for activity_type, count in activity_counts.items():
            if count >= len(frame_analyses) * 0.5:  # Activity in at least 50% of frames
                patterns.append({
                    "type": "sustained_activity",
                    "description": f"Sustained {activity_type} activity throughout video",
                    "activity_type": activity_type,
                    "frequency": count / len(frame_analyses),
                    "confidence": 0.8,
                    "severity": "low"
                })
        
        return patterns
    
    def _generate_stats(self, events: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate summary statistics for detected events."""
        stats = {
            "total_events": len(events),
            "event_types": {},
            "severity_distribution": {"low": 0, "medium": 0, "high": 0},
            "confidence_avg": 0.0
        }
        
        confidences = []
        
        for event in events:
            # Count event types
            event_type = event.get("type", "unknown")
            if event_type not in stats["event_types"]:
                stats["event_types"][event_type] = 0
            stats["event_types"][event_type] += 1
            
            # Count severity levels
            severity = event.get("severity", "low")
            if severity in stats["severity_distribution"]:
                stats["severity_distribution"][severity] += 1
            
            # Collect confidence scores
            confidence = event.get("confidence", 0.0)
            if confidence > 0:
                confidences.append(confidence)
        
        # Calculate average confidence
        if confidences:
            stats["confidence_avg"] = sum(confidences) / len(confidences)
        
        return stats 