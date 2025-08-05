"""
Summarization Tool for Visual Understanding Chat Assistant

This tool creates comprehensive summaries and timelines from video analysis including:
- Chronological event timelines with timestamps
- Narrative summaries highlighting key activities
- Structured reports with detailed descriptions
- Context-aware content organization
"""

import json
import logging
from typing import Any, Dict, List, Union
from datetime import datetime, timedelta
from neuro_san.interfaces.coded_tool import CodedTool

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SummarizationTool(CodedTool):
    """
    CodedTool for creating intelligent summaries of video analysis results.
    
    Generates comprehensive reports, timelines, and structured summaries
    from video content analysis and event detection results.
    """
    
    def __init__(self):
        """Initialize the Summarization Tool."""
        super().__init__()
        logger.info("SummarizationTool initialized")
    
    def invoke(self, args: Dict[str, Any], sly_data: Dict[str, Any]) -> Union[Dict[str, Any], str]:
        """
        Create comprehensive summaries from video analysis results.
        
        Args:
            args: Dictionary containing:
                - summary_style: detailed, brief, timeline, or narrative
                - include_timestamps: Whether to include detailed timestamps
            sly_data: Contains vision_analysis_results from VisionAnalysisTool
            
        Returns:
            Dictionary with summary results or error message
        """
        logger.info("********** SummarizationTool started **********")
        
        try:
            # Get parameters
            summary_style = args.get("summary_style", "detailed")
            include_timestamps = args.get("include_timestamps", True)
            
            # Get analysis data
            video_data = sly_data.get("video_analysis_data")
            vision_results = sly_data.get("vision_analysis_results")
            
            if not video_data or not vision_results:
                return {"error": "No analysis data found. Please run video and vision analysis first."}
            
            # Generate different types of summaries
            summaries = {}
            
            if summary_style in ["detailed", "all"]:
                summaries["detailed"] = self._create_detailed_summary(
                    video_data, vision_results, include_timestamps
                )
            
            if summary_style in ["brief", "all"]:
                summaries["brief"] = self._create_brief_summary(
                    video_data, vision_results
                )
            
            if summary_style in ["timeline", "all"]:
                summaries["timeline"] = self._create_timeline_summary(
                    video_data, vision_results, include_timestamps
                )
            
            if summary_style in ["narrative", "all"]:
                summaries["narrative"] = self._create_narrative_summary(
                    video_data, vision_results
                )
            
            # Generate statistics
            statistics = self._generate_statistics(vision_results)
            
            # Create final summary package
            summary_package = {
                "video_info": {
                    "filename": video_data["metadata"].get("filename", "unknown"),
                    "duration": video_data["metadata"].get("duration", 0),
                    "resolution": f"{video_data['metadata'].get('width', 0)}x{video_data['metadata'].get('height', 0)}",
                    "fps": video_data["metadata"].get("fps", 0)
                },
                "analysis_info": {
                    "frames_analyzed": vision_results.get("total_frames_analyzed", 0),
                    "events_detected": len(vision_results.get("all_events", [])),
                    "analysis_type": vision_results.get("analysis_type", "unknown"),
                    "analysis_timestamp": vision_results.get("analysis_timestamp", "")
                },
                "summaries": summaries,
                "statistics": statistics,
                "key_insights": self._extract_key_insights(vision_results)
            }
            
            # Store in sly_data
            sly_data["summary_results"] = summary_package
            
            logger.info(f"Summarization completed: {len(summaries)} summary types generated")
            logger.info("********** SummarizationTool completed **********")
            
            return {
                "status": "success",
                "message": "Summarization completed successfully",
                "summary_types": list(summaries.keys()),
                "total_events": len(vision_results.get("all_events", [])),
                "key_insights_count": len(summary_package["key_insights"])
            }
            
        except Exception as e:
            logger.error(f"Error in SummarizationTool: {str(e)}")
            return {"error": f"Summarization failed: {str(e)}"}
    
    def _create_detailed_summary(self, video_data: Dict, vision_results: Dict, include_timestamps: bool) -> Dict[str, Any]:
        """Create a comprehensive detailed summary."""
        events = vision_results.get("all_events", [])
        metadata = video_data.get("metadata", {})
        
        # Sort events by timestamp
        sorted_events = sorted(events, key=lambda x: x.get("timestamp", 0))
        
        summary = {
            "type": "detailed",
            "overview": self._generate_overview(metadata, vision_results),
            "chronological_events": [],
            "event_categories": self._categorize_events(sorted_events),
            "temporal_analysis": self._analyze_temporal_distribution(sorted_events),
            "confidence_analysis": self._analyze_confidence_levels(sorted_events)
        }
        
        # Create chronological event list
        for event in sorted_events:
            event_entry = {
                "timestamp": event.get("timestamp", 0),
                "type": event.get("type", "unknown"),
                "description": event.get("description", "No description"),
                "severity": event.get("severity", "low"),
                "confidence": event.get("confidence", 0.0)
            }
            
            if include_timestamps:
                event_entry["formatted_time"] = self._format_timestamp(event.get("timestamp", 0))
            
            summary["chronological_events"].append(event_entry)
        
        return summary
    
    def _create_brief_summary(self, video_data: Dict, vision_results: Dict) -> Dict[str, Any]:
        """Create a concise brief summary."""
        events = vision_results.get("all_events", [])
        metadata = video_data.get("metadata", {})
        
        # Get most significant events
        significant_events = [e for e in events if e.get("severity") in ["medium", "high"]]
        
        summary = {
            "type": "brief",
            "video_duration": f"{metadata.get('duration', 0):.1f} seconds",
            "total_events": len(events),
            "significant_events": len(significant_events),
            "key_findings": self._get_key_findings(events, limit=5),
            "overall_assessment": self._generate_overall_assessment(events)
        }
        
        return summary
    
    def _create_timeline_summary(self, video_data: Dict, vision_results: Dict, include_timestamps: bool) -> Dict[str, Any]:
        """Create a timeline-based summary."""
        events = vision_results.get("all_events", [])
        metadata = video_data.get("metadata", {})
        duration = metadata.get("duration", 0)
        
        # Create time segments
        segments = self._create_time_segments(events, duration)
        
        summary = {
            "type": "timeline",
            "total_duration": duration,
            "time_segments": segments,
            "event_density": self._calculate_event_density(events, duration),
            "peak_activity_periods": self._find_peak_activity_periods(events, duration)
        }
        
        return summary
    
    def _create_narrative_summary(self, video_data: Dict, vision_results: Dict) -> Dict[str, Any]:
        """Create a narrative story-like summary."""
        events = vision_results.get("all_events", [])
        metadata = video_data.get("metadata", {})
        
        # Sort events chronologically
        sorted_events = sorted(events, key=lambda x: x.get("timestamp", 0))
        
        # Generate narrative text
        narrative_text = self._generate_narrative_text(sorted_events, metadata)
        
        summary = {
            "type": "narrative",
            "story": narrative_text,
            "main_characters": self._identify_main_objects(vision_results),
            "plot_points": self._identify_plot_points(sorted_events),
            "conclusion": self._generate_conclusion(sorted_events, metadata)
        }
        
        return summary
    
    def _generate_overview(self, metadata: Dict, vision_results: Dict) -> str:
        """Generate an overview description of the video analysis."""
        duration = metadata.get("duration", 0)
        total_events = len(vision_results.get("all_events", []))
        frames_analyzed = vision_results.get("total_frames_analyzed", 0)
        
        overview = f"Analyzed a {duration:.1f}-second video with {frames_analyzed} frames. "
        overview += f"Detected {total_events} events and activities throughout the video. "
        
        # Add context-specific information
        event_types = set(event.get("type", "") for event in vision_results.get("all_events", []))
        if "violation" in str(event_types).lower():
            overview += "Several potential violations or concerning activities were identified. "
        
        if "movement" in str(event_types).lower():
            overview += "Significant movement and activity patterns were observed. "
        
        return overview
    
    def _categorize_events(self, events: List[Dict]) -> Dict[str, List[Dict]]:
        """Categorize events by type."""
        categories = {}
        
        for event in events:
            event_type = event.get("type", "unknown")
            category = self._get_event_category(event_type)
            
            if category not in categories:
                categories[category] = []
            
            categories[category].append(event)
        
        return categories
    
    def _get_event_category(self, event_type: str) -> str:
        """Map event type to category."""
        event_type_lower = event_type.lower()
        
        if any(word in event_type_lower for word in ["violation", "illegal", "dangerous"]):
            return "violations"
        elif any(word in event_type_lower for word in ["movement", "tracking", "appeared", "disappeared"]):
            return "movements"
        elif any(word in event_type_lower for word in ["activity", "action", "behavior"]):
            return "activities"
        elif any(word in event_type_lower for word in ["light", "signal", "sign"]):
            return "traffic_signals"
        else:
            return "general"
    
    def _analyze_temporal_distribution(self, events: List[Dict]) -> Dict[str, Any]:
        """Analyze how events are distributed over time."""
        if not events:
            return {"distribution": "No events detected"}
        
        timestamps = [event.get("timestamp", 0) for event in events]
        
        analysis = {
            "first_event": min(timestamps),
            "last_event": max(timestamps),
            "event_spread": max(timestamps) - min(timestamps),
            "average_interval": 0.0,
            "distribution_pattern": "uniform"
        }
        
        # Calculate average interval between events
        if len(timestamps) > 1:
            intervals = [timestamps[i] - timestamps[i-1] for i in range(1, len(timestamps))]
            analysis["average_interval"] = sum(intervals) / len(intervals)
        
        # Determine distribution pattern
        if analysis["event_spread"] < 10:  # Events clustered in first 10 seconds
            analysis["distribution_pattern"] = "early_concentrated"
        elif len(events) > 10 and analysis["average_interval"] < 5:
            analysis["distribution_pattern"] = "frequent"
        else:
            analysis["distribution_pattern"] = "scattered"
        
        return analysis
    
    def _analyze_confidence_levels(self, events: List[Dict]) -> Dict[str, Any]:
        """Analyze confidence levels of detected events."""
        if not events:
            return {"analysis": "No events to analyze"}
        
        confidences = [event.get("confidence", 0.0) for event in events if event.get("confidence", 0.0) > 0]
        
        if not confidences:
            return {"analysis": "No confidence data available"}
        
        analysis = {
            "average_confidence": sum(confidences) / len(confidences),
            "min_confidence": min(confidences),
            "max_confidence": max(confidences),
            "high_confidence_events": len([c for c in confidences if c >= 0.8]),
            "low_confidence_events": len([c for c in confidences if c < 0.5]),
            "reliability_assessment": "good"
        }
        
        # Assess overall reliability
        if analysis["average_confidence"] >= 0.7:
            analysis["reliability_assessment"] = "high"
        elif analysis["average_confidence"] >= 0.5:
            analysis["reliability_assessment"] = "moderate"
        else:
            analysis["reliability_assessment"] = "low"
        
        return analysis
    
    def _get_key_findings(self, events: List[Dict], limit: int = 5) -> List[str]:
        """Extract key findings from events."""
        findings = []
        
        # Sort by severity and confidence
        sorted_events = sorted(
            events, 
            key=lambda x: (
                {"high": 3, "medium": 2, "low": 1}.get(x.get("severity", "low"), 1),
                x.get("confidence", 0.0)
            ),
            reverse=True
        )
        
        for event in sorted_events[:limit]:
            finding = f"{event.get('description', 'Unknown event')}"
            if event.get("timestamp"):
                finding += f" (at {self._format_timestamp(event['timestamp'])})"
            findings.append(finding)
        
        return findings
    
    def _generate_overall_assessment(self, events: List[Dict]) -> str:
        """Generate an overall assessment of the video content."""
        if not events:
            return "No significant events detected in the video."
        
        violation_count = len([e for e in events if "violation" in e.get("type", "").lower()])
        high_severity_count = len([e for e in events if e.get("severity") == "high"])
        
        if high_severity_count > 0:
            return f"Video contains {high_severity_count} high-severity events requiring attention."
        elif violation_count > 0:
            return f"Video contains {violation_count} potential violations or concerning activities."
        elif len(events) > 10:
            return "Video shows high activity levels with numerous events detected."
        else:
            return "Video shows normal activity levels with routine events."
    
    def _create_time_segments(self, events: List[Dict], duration: float, segment_length: float = 10.0) -> List[Dict]:
        """Divide video into time segments with event summaries."""
        segments = []
        num_segments = int(duration / segment_length) + 1
        
        for i in range(num_segments):
            start_time = i * segment_length
            end_time = min((i + 1) * segment_length, duration)
            
            # Find events in this segment
            segment_events = [
                e for e in events 
                if start_time <= e.get("timestamp", 0) < end_time
            ]
            
            segment = {
                "segment_id": i + 1,
                "start_time": start_time,
                "end_time": end_time,
                "duration": end_time - start_time,
                "event_count": len(segment_events),
                "events": segment_events,
                "summary": self._summarize_segment_events(segment_events)
            }
            
            segments.append(segment)
        
        return segments
    
    def _summarize_segment_events(self, events: List[Dict]) -> str:
        """Create a summary for events in a time segment."""
        if not events:
            return "No significant activity"
        
        if len(events) == 1:
            return events[0].get("description", "Activity detected")
        
        event_types = [e.get("type", "unknown") for e in events]
        unique_types = list(set(event_types))
        
        if len(unique_types) == 1:
            return f"{len(events)} {unique_types[0]} events"
        else:
            return f"Multiple activities: {', '.join(unique_types[:3])}"
    
    def _calculate_event_density(self, events: List[Dict], duration: float) -> Dict[str, float]:
        """Calculate event density metrics."""
        if duration == 0:
            return {"events_per_second": 0.0, "events_per_minute": 0.0}
        
        return {
            "events_per_second": len(events) / duration,
            "events_per_minute": len(events) / (duration / 60)
        }
    
    def _find_peak_activity_periods(self, events: List[Dict], duration: float) -> List[Dict]:
        """Find periods of peak activity."""
        if not events:
            return []
        
        # Use 5-second windows to find peak activity
        window_size = 5.0
        windows = []
        
        for start in range(0, int(duration), int(window_size)):
            end = start + window_size
            window_events = [
                e for e in events 
                if start <= e.get("timestamp", 0) < end
            ]
            
            if len(window_events) >= 2:  # Consider 2+ events as peak activity
                windows.append({
                    "start_time": start,
                    "end_time": end,
                    "event_count": len(window_events),
                    "events": window_events
                })
        
        # Sort by event count
        return sorted(windows, key=lambda x: x["event_count"], reverse=True)[:3]
    
    def _generate_narrative_text(self, events: List[Dict], metadata: Dict) -> str:
        """Generate narrative text describing the video content."""
        if not events:
            return "The video shows a quiet scene with no significant events detected."
        
        narrative_parts = []
        
        # Opening
        duration = metadata.get("duration", 0)
        narrative_parts.append(f"This {duration:.1f}-second video captures a sequence of events.")
        
        # Group events by time periods
        early_events = [e for e in events if e.get("timestamp", 0) < duration * 0.33]
        middle_events = [e for e in events if duration * 0.33 <= e.get("timestamp", 0) < duration * 0.66]
        late_events = [e for e in events if e.get("timestamp", 0) >= duration * 0.66]
        
        # Describe each period
        if early_events:
            narrative_parts.append(f"Early in the video, {self._describe_event_group(early_events)}.")
        
        if middle_events:
            narrative_parts.append(f"During the middle portion, {self._describe_event_group(middle_events)}.")
        
        if late_events:
            narrative_parts.append(f"Towards the end, {self._describe_event_group(late_events)}.")
        
        return " ".join(narrative_parts)
    
    def _describe_event_group(self, events: List[Dict]) -> str:
        """Describe a group of events in narrative form."""
        if not events:
            return "no significant activity occurs"
        
        if len(events) == 1:
            return events[0].get("description", "an event occurs").lower()
        
        # Group by type
        event_types = {}
        for event in events:
            event_type = event.get("type", "unknown")
            if event_type not in event_types:
                event_types[event_type] = 0
            event_types[event_type] += 1
        
        descriptions = []
        for event_type, count in event_types.items():
            if count == 1:
                descriptions.append(f"a {event_type.replace('_', ' ')}")
            else:
                descriptions.append(f"{count} {event_type.replace('_', ' ')} events")
        
        return "we observe " + ", ".join(descriptions)
    
    def _identify_main_objects(self, vision_results: Dict) -> List[str]:
        """Identify main objects/characters in the video."""
        frame_analyses = vision_results.get("frame_analyses", [])
        object_counts = {}
        
        for analysis in frame_analyses:
            for obj in analysis.get("objects", []):
                obj_class = obj["class"]
                if obj_class not in object_counts:
                    object_counts[obj_class] = 0
                object_counts[obj_class] += 1
        
        # Return objects that appear in at least 25% of frames
        min_appearances = len(frame_analyses) * 0.25
        main_objects = [
            obj for obj, count in object_counts.items() 
            if count >= min_appearances
        ]
        
        return sorted(main_objects, key=lambda x: object_counts[x], reverse=True)[:5]
    
    def _identify_plot_points(self, events: List[Dict]) -> List[Dict]:
        """Identify key plot points in the narrative."""
        plot_points = []
        
        # Find events with high severity or confidence
        significant_events = [
            e for e in events 
            if e.get("severity") in ["medium", "high"] or e.get("confidence", 0) >= 0.8
        ]
        
        for event in significant_events[:5]:  # Limit to 5 plot points
            plot_points.append({
                "timestamp": event.get("timestamp", 0),
                "description": event.get("description", "Significant event"),
                "importance": event.get("severity", "medium")
            })
        
        return plot_points
    
    def _generate_conclusion(self, events: List[Dict], metadata: Dict) -> str:
        """Generate a conclusion for the narrative summary."""
        if not events:
            return "The video concludes with no notable incidents recorded."
        
        violation_events = [e for e in events if "violation" in e.get("type", "").lower()]
        
        if violation_events:
            return f"The video concludes with {len(violation_events)} potential violations identified that may require further review."
        elif len(events) > 10:
            return "The video shows a high level of activity with numerous events throughout the duration."
        else:
            return "The video concludes with routine activities and normal patterns observed."
    
    def _generate_statistics(self, vision_results: Dict) -> Dict[str, Any]:
        """Generate comprehensive statistics."""
        events = vision_results.get("all_events", [])
        stats = vision_results.get("summary_stats", {})
        
        return {
            "event_statistics": stats,
            "analysis_coverage": {
                "frames_with_events": len([a for a in vision_results.get("frame_analyses", []) if a.get("events")]),
                "frames_with_objects": len([a for a in vision_results.get("frame_analyses", []) if a.get("objects")]),
                "total_frames": vision_results.get("total_frames_analyzed", 0)
            },
            "temporal_statistics": self._calculate_temporal_stats(events)
        }
    
    def _calculate_temporal_stats(self, events: List[Dict]) -> Dict[str, Any]:
        """Calculate temporal statistics for events."""
        if not events:
            return {"message": "No events for temporal analysis"}
        
        timestamps = [e.get("timestamp", 0) for e in events]
        
        return {
            "first_event_time": min(timestamps),
            "last_event_time": max(timestamps),
            "time_span": max(timestamps) - min(timestamps),
            "events_in_first_half": len([t for t in timestamps if t <= max(timestamps) / 2]),
            "events_in_second_half": len([t for t in timestamps if t > max(timestamps) / 2])
        }
    
    def _extract_key_insights(self, vision_results: Dict) -> List[str]:
        """Extract key insights from the analysis."""
        insights = []
        events = vision_results.get("all_events", [])
        
        # Analysis insights
        if len(events) == 0:
            insights.append("No significant events detected - video appears to show routine activity")
        elif len(events) > 20:
            insights.append("High activity level detected with numerous events throughout the video")
        
        # Violation insights
        violations = [e for e in events if "violation" in e.get("type", "").lower()]
        if violations:
            insights.append(f"Detected {len(violations)} potential violations requiring attention")
        
        # Object insights
        frame_analyses = vision_results.get("frame_analyses", [])
        all_objects = []
        for analysis in frame_analyses:
            all_objects.extend([obj["class"] for obj in analysis.get("objects", [])])
        
        if all_objects:
            unique_objects = list(set(all_objects))
            insights.append(f"Identified {len(unique_objects)} different types of objects: {', '.join(unique_objects[:5])}")
        
        # Confidence insights
        high_confidence_events = [e for e in events if e.get("confidence", 0) >= 0.8]
        if high_confidence_events:
            insights.append(f"{len(high_confidence_events)} events detected with high confidence (≥80%)")
        
        return insights[:5]  # Limit to 5 key insights
    
    def _format_timestamp(self, timestamp: float) -> str:
        """Format timestamp as MM:SS or HH:MM:SS."""
        minutes = int(timestamp // 60)
        seconds = int(timestamp % 60)
        
        if minutes >= 60:
            hours = minutes // 60
            minutes = minutes % 60
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        else:
            return f"{minutes:02d}:{seconds:02d}" 