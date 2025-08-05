"""
Compliance Check Tool for Visual Understanding Chat Assistant

This tool validates events against guidelines and detects violations including:
- Traffic violation detection (red light running, speeding, illegal turns)
- Safety compliance checking in workplace or public settings
- Rule adherence validation with severity assessment
- Automated violation reporting with evidence
"""

import json
import logging
from typing import Any, Dict, List, Union, Set
from datetime import datetime
from neuro_san.interfaces.coded_tool import CodedTool

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ComplianceCheckTool(CodedTool):
    """
    CodedTool for validating events against guidelines and detecting violations.
    
    Analyzes detected events and activities to identify potential violations
    of traffic rules, safety guidelines, or other specified compliance requirements.
    """
    
    def __init__(self):
        """Initialize the Compliance Check Tool."""
        super().__init__()
        self.violation_rules = self._load_violation_rules()
        logger.info("ComplianceCheckTool initialized")
    
    def _load_violation_rules(self) -> Dict[str, Dict]:
        """Load predefined violation detection rules."""
        return {
            "traffic": {
                "red_light_running": {
                    "keywords": ["red_light", "red signal", "stop signal"],
                    "vehicle_keywords": ["car", "truck", "vehicle", "motorcycle"],
                    "severity": "high",
                    "description": "Vehicle proceeding through red light or stop signal"
                },
                "speeding": {
                    "keywords": ["speed", "fast", "rapid movement"],
                    "vehicle_keywords": ["car", "truck", "vehicle", "motorcycle"],
                    "severity": "medium",
                    "description": "Vehicle potentially exceeding speed limits"
                },
                "illegal_turn": {
                    "keywords": ["illegal turn", "wrong turn", "prohibited turn"],
                    "vehicle_keywords": ["car", "truck", "vehicle"],
                    "severity": "medium",
                    "description": "Vehicle making illegal or prohibited turn"
                },
                "pedestrian_violation": {
                    "keywords": ["pedestrian", "person crossing", "jaywalking"],
                    "violation_keywords": ["against signal", "illegal crossing"],
                    "severity": "medium",
                    "description": "Pedestrian crossing against traffic signals"
                },
                "no_stop": {
                    "keywords": ["failed to stop", "rolling stop", "no stop"],
                    "vehicle_keywords": ["car", "truck", "vehicle"],
                    "severity": "medium",
                    "description": "Vehicle failing to come to complete stop"
                }
            },
            "workplace_safety": {
                "no_ppe": {
                    "keywords": ["no helmet", "no safety gear", "missing ppe"],
                    "person_keywords": ["person", "worker", "employee"],
                    "severity": "high",
                    "description": "Person not wearing required safety equipment"
                },
                "unsafe_behavior": {
                    "keywords": ["unsafe", "dangerous", "risky behavior"],
                    "severity": "high",
                    "description": "Unsafe behavior or actions observed"
                },
                "restricted_area": {
                    "keywords": ["restricted", "unauthorized", "prohibited area"],
                    "severity": "medium",
                    "description": "Person in restricted or unauthorized area"
                }
            },
            "general": {
                "suspicious_activity": {
                    "keywords": ["suspicious", "unusual", "concerning"],
                    "severity": "medium",
                    "description": "Suspicious or unusual activity detected"
                },
                "safety_concern": {
                    "keywords": ["safety", "danger", "hazard"],
                    "severity": "medium",
                    "description": "General safety concern identified"
                }
            }
        }
    
    def invoke(self, args: Dict[str, Any], sly_data: Dict[str, Any]) -> Union[Dict[str, Any], str]:
        """
        Check events for guideline compliance and detect violations.
        
        Args:
            args: Dictionary containing:
                - guidelines: Type of guidelines (traffic, workplace_safety, general)
                - severity_filter: Filter violations by severity (all, critical, minor)
            sly_data: Contains vision_analysis_results from VisionAnalysisTool
            
        Returns:
            Dictionary with compliance check results or error message
        """
        logger.info("********** ComplianceCheckTool started **********")
        
        try:
            # Get parameters
            guidelines_type = args.get("guidelines", "traffic")
            severity_filter = args.get("severity_filter", "all")
            
            # Get analysis data
            vision_results = sly_data.get("vision_analysis_results")
            video_data = sly_data.get("video_analysis_data")
            
            if not vision_results:
                return {"error": "No vision analysis results found. Please run vision analysis first."}
            
            events = vision_results.get("all_events", [])
            frame_analyses = vision_results.get("frame_analyses", [])
            
            # Perform compliance checking
            violations = self._check_violations(events, frame_analyses, guidelines_type)
            
            # Filter by severity if specified
            if severity_filter != "all":
                violations = self._filter_by_severity(violations, severity_filter)
            
            # Generate compliance report
            compliance_report = self._generate_compliance_report(
                violations, events, guidelines_type, video_data
            )
            
            # Store results in sly_data
            compliance_results = {
                "guidelines_type": guidelines_type,
                "total_violations": len(violations),
                "violations": violations,
                "compliance_report": compliance_report,
                "check_timestamp": datetime.now().isoformat(),
                "severity_distribution": self._calculate_severity_distribution(violations)
            }
            
            sly_data["compliance_results"] = compliance_results
            
            logger.info(f"Compliance check completed: {len(violations)} violations detected")
            logger.info("********** ComplianceCheckTool completed **********")
            
            return {
                "status": "success",
                "message": "Compliance check completed successfully",
                "violations_detected": len(violations),
                "guidelines_type": guidelines_type,
                "high_severity_violations": len([v for v in violations if v.get("severity") == "high"]),
                "compliance_score": compliance_report.get("compliance_score", 0.0)
            }
            
        except Exception as e:
            logger.error(f"Error in ComplianceCheckTool: {str(e)}")
            return {"error": f"Compliance check failed: {str(e)}"}
    
    def _check_violations(self, events: List[Dict], frame_analyses: List[Dict], guidelines_type: str) -> List[Dict]:
        """Check events and frame analyses for violations."""
        violations = []
        
        # Get relevant rules for the guidelines type
        rules = self.violation_rules.get(guidelines_type, {})
        if not rules:
            # Fall back to general rules
            rules = self.violation_rules.get("general", {})
        
        # Check each event against violation rules
        for event in events:
            detected_violations = self._check_event_against_rules(event, rules, guidelines_type)
            violations.extend(detected_violations)
        
        # Check for pattern-based violations across frames
        pattern_violations = self._check_pattern_violations(frame_analyses, guidelines_type)
        violations.extend(pattern_violations)
        
        # Check for context-specific violations
        context_violations = self._check_context_violations(events, frame_analyses, guidelines_type)
        violations.extend(context_violations)
        
        # Remove duplicates and sort by severity
        violations = self._deduplicate_violations(violations)
        violations.sort(key=lambda x: {"high": 3, "medium": 2, "low": 1}.get(x.get("severity", "low"), 1), reverse=True)
        
        return violations
    
    def _check_event_against_rules(self, event: Dict, rules: Dict, guidelines_type: str) -> List[Dict]:
        """Check a single event against violation rules."""
        violations = []
        
        event_description = event.get("description", "").lower()
        event_type = event.get("type", "").lower()
        
        for rule_name, rule in rules.items():
            if self._matches_rule(event_description, event_type, rule):
                violation = {
                    "id": f"{rule_name}_{event.get('timestamp', 0):.1f}",
                    "type": rule_name,
                    "description": rule["description"],
                    "evidence": event_description,
                    "timestamp": event.get("timestamp", 0),
                    "severity": rule["severity"],
                    "confidence": event.get("confidence", 0.7),
                    "guidelines_type": guidelines_type,
                    "source_event": event,
                    "recommendation": self._get_violation_recommendation(rule_name, guidelines_type)
                }
                violations.append(violation)
        
        return violations
    
    def _matches_rule(self, description: str, event_type: str, rule: Dict) -> bool:
        """Check if an event matches a violation rule."""
        # Check main keywords
        keywords = rule.get("keywords", [])
        keyword_match = any(keyword in description or keyword in event_type for keyword in keywords)
        
        if not keyword_match:
            return False
        
        # Check additional required keywords
        vehicle_keywords = rule.get("vehicle_keywords", [])
        if vehicle_keywords:
            vehicle_match = any(keyword in description for keyword in vehicle_keywords)
            if not vehicle_match:
                return False
        
        person_keywords = rule.get("person_keywords", [])
        if person_keywords:
            person_match = any(keyword in description for keyword in person_keywords)
            if not person_match:
                return False
        
        violation_keywords = rule.get("violation_keywords", [])
        if violation_keywords:
            violation_match = any(keyword in description for keyword in violation_keywords)
            if not violation_match:
                return False
        
        return True
    
    def _check_pattern_violations(self, frame_analyses: List[Dict], guidelines_type: str) -> List[Dict]:
        """Check for violations based on patterns across multiple frames."""
        violations = []
        
        if guidelines_type == "traffic":
            violations.extend(self._check_traffic_patterns(frame_analyses))
        elif guidelines_type == "workplace_safety":
            violations.extend(self._check_workplace_patterns(frame_analyses))
        
        return violations
    
    def _check_traffic_patterns(self, frame_analyses: List[Dict]) -> List[Dict]:
        """Check for traffic-specific violation patterns."""
        violations = []
        
        # Check for vehicles consistently present near red lights
        red_light_frames = []
        vehicle_frames = []
        
        for i, analysis in enumerate(frame_analyses):
            timestamp = analysis.get("timestamp", 0)
            
            # Check for red light indicators
            events = analysis.get("events", [])
            for event in events:
                if "red" in event.get("type", "").lower() and "light" in event.get("type", "").lower():
                    red_light_frames.append((i, timestamp))
            
            # Check for vehicles
            objects = analysis.get("objects", [])
            vehicles = [obj for obj in objects if obj["class"] in ["car", "truck", "bus", "motorcycle"]]
            if vehicles:
                vehicle_frames.append((i, timestamp, vehicles))
        
        # If red lights and vehicles detected simultaneously, potential violation
        for red_frame_idx, red_timestamp in red_light_frames:
            for vehicle_frame_idx, vehicle_timestamp, vehicles in vehicle_frames:
                if abs(red_frame_idx - vehicle_frame_idx) <= 2:  # Within 2 frames
                    violations.append({
                        "id": f"red_light_violation_{red_timestamp:.1f}",
                        "type": "red_light_running",
                        "description": "Vehicle detected proceeding during red light signal",
                        "evidence": f"Red light signal active while {len(vehicles)} vehicle(s) present",
                        "timestamp": red_timestamp,
                        "severity": "high",
                        "confidence": 0.8,
                        "guidelines_type": "traffic",
                        "recommendation": "Review footage for traffic light compliance violation"
                    })
        
        return violations
    
    def _check_workplace_patterns(self, frame_analyses: List[Dict]) -> List[Dict]:
        """Check for workplace safety violation patterns."""
        violations = []
        
        # Check for people in frames without safety equipment
        person_frames = []
        
        for analysis in frame_analyses:
            timestamp = analysis.get("timestamp", 0)
            objects = analysis.get("objects", [])
            
            people = [obj for obj in objects if obj["class"] == "person"]
            if people:
                person_frames.append((timestamp, len(people)))
        
        # If many people detected but no safety events, potential PPE violation
        if len(person_frames) > 5:  # People present in multiple frames
            avg_people = sum(count for _, count in person_frames) / len(person_frames)
            if avg_people >= 1:
                violations.append({
                    "id": f"potential_ppe_violation_{person_frames[0][0]:.1f}",
                    "type": "no_ppe",
                    "description": "People detected in workplace without visible safety equipment",
                    "evidence": f"Average {avg_people:.1f} people present across {len(person_frames)} frames",
                    "timestamp": person_frames[0][0],
                    "severity": "medium",
                    "confidence": 0.6,
                    "guidelines_type": "workplace_safety",
                    "recommendation": "Verify that all personnel are wearing required PPE"
                })
        
        return violations
    
    def _check_context_violations(self, events: List[Dict], frame_analyses: List[Dict], guidelines_type: str) -> List[Dict]:
        """Check for context-specific violations."""
        violations = []
        
        # Check for temporal violations (events that should not occur together)
        if guidelines_type == "traffic":
            violations.extend(self._check_temporal_traffic_violations(events))
        
        return violations
    
    def _check_temporal_traffic_violations(self, events: List[Dict]) -> List[Dict]:
        """Check for traffic violations based on temporal relationships."""
        violations = []
        
        # Group events by timestamp ranges
        time_groups = {}
        for event in events:
            timestamp = event.get("timestamp", 0)
            time_key = int(timestamp // 5) * 5  # 5-second groupings
            
            if time_key not in time_groups:
                time_groups[time_key] = []
            time_groups[time_key].append(event)
        
        # Check each time group for conflicting events
        for time_key, group_events in time_groups.items():
            if len(group_events) >= 2:
                # Check for red light + vehicle movement combinations
                red_events = [e for e in group_events if "red" in e.get("type", "").lower()]
                movement_events = [e for e in group_events if "movement" in e.get("type", "").lower()]
                
                if red_events and movement_events:
                    violations.append({
                        "id": f"temporal_violation_{time_key}",
                        "type": "traffic_signal_violation",
                        "description": "Vehicle movement detected during red light period",
                        "evidence": f"Red signal and vehicle movement events within same time window",
                        "timestamp": time_key,
                        "severity": "high",
                        "confidence": 0.9,
                        "guidelines_type": "traffic",
                        "recommendation": "Review for potential red light running violation"
                    })
        
        return violations
    
    def _filter_by_severity(self, violations: List[Dict], severity_filter: str) -> List[Dict]:
        """Filter violations by severity level."""
        if severity_filter == "critical":
            return [v for v in violations if v.get("severity") == "high"]
        elif severity_filter == "minor":
            return [v for v in violations if v.get("severity") in ["low", "medium"]]
        else:
            return violations
    
    def _deduplicate_violations(self, violations: List[Dict]) -> List[Dict]:
        """Remove duplicate violations based on type and timestamp proximity."""
        if not violations:
            return []
        
        unique_violations = []
        used_ids = set()
        
        for violation in violations:
            violation_id = violation.get("id", "")
            if violation_id in used_ids:
                continue
            
            # Check for similar violations (same type within 5 seconds)
            is_duplicate = False
            for existing in unique_violations:
                if (violation.get("type") == existing.get("type") and
                    abs(violation.get("timestamp", 0) - existing.get("timestamp", 0)) < 5.0):
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                unique_violations.append(violation)
                used_ids.add(violation_id)
        
        return unique_violations
    
    def _generate_compliance_report(self, violations: List[Dict], all_events: List[Dict], 
                                  guidelines_type: str, video_data: Dict) -> Dict[str, Any]:
        """Generate a comprehensive compliance report."""
        metadata = video_data.get("metadata", {}) if video_data else {}
        duration = metadata.get("duration", 0)
        
        # Calculate compliance score
        total_checkpoints = len(all_events) if all_events else 1
        violation_rate = len(violations) / total_checkpoints
        compliance_score = max(0, 100 - (violation_rate * 100))
        
        report = {
            "compliance_score": compliance_score,
            "total_violations": len(violations),
            "violation_rate": violation_rate,
            "guidelines_checked": guidelines_type,
            "video_duration": duration,
            "severity_breakdown": self._calculate_severity_distribution(violations),
            "top_violations": self._get_top_violations(violations),
            "recommendations": self._generate_recommendations(violations, guidelines_type),
            "compliance_status": self._determine_compliance_status(compliance_score, violations),
            "risk_assessment": self._assess_risk_level(violations)
        }
        
        return report
    
    def _calculate_severity_distribution(self, violations: List[Dict]) -> Dict[str, int]:
        """Calculate distribution of violations by severity."""
        distribution = {"high": 0, "medium": 0, "low": 0}
        
        for violation in violations:
            severity = violation.get("severity", "low")
            if severity in distribution:
                distribution[severity] += 1
        
        return distribution
    
    def _get_top_violations(self, violations: List[Dict], limit: int = 5) -> List[Dict]:
        """Get the most significant violations."""
        # Sort by severity and confidence
        sorted_violations = sorted(
            violations,
            key=lambda x: (
                {"high": 3, "medium": 2, "low": 1}.get(x.get("severity", "low"), 1),
                x.get("confidence", 0.0)
            ),
            reverse=True
        )
        
        return sorted_violations[:limit]
    
    def _generate_recommendations(self, violations: List[Dict], guidelines_type: str) -> List[str]:
        """Generate recommendations based on detected violations."""
        recommendations = []
        
        if not violations:
            recommendations.append("No violations detected. Continue maintaining current safety standards.")
            return recommendations
        
        high_severity_count = len([v for v in violations if v.get("severity") == "high"])
        if high_severity_count > 0:
            recommendations.append(f"Immediate attention required: {high_severity_count} high-severity violations detected")
        
        # Type-specific recommendations
        violation_types = set(v.get("type", "") for v in violations)
        
        if guidelines_type == "traffic":
            if "red_light_running" in violation_types:
                recommendations.append("Review traffic signal compliance procedures")
            if "speeding" in violation_types:
                recommendations.append("Consider speed monitoring and enforcement measures")
            if "pedestrian_violation" in violation_types:
                recommendations.append("Improve pedestrian safety awareness and signage")
        
        elif guidelines_type == "workplace_safety":
            if "no_ppe" in violation_types:
                recommendations.append("Reinforce PPE requirements and provide additional training")
            if "unsafe_behavior" in violation_types:
                recommendations.append("Conduct safety refresher training for all personnel")
        
        # General recommendations
        if len(violations) > 5:
            recommendations.append("Consider implementing additional monitoring and training measures")
        
        recommendations.append("Document all violations for trend analysis and improvement planning")
        
        return recommendations[:5]  # Limit to 5 recommendations
    
    def _determine_compliance_status(self, compliance_score: float, violations: List[Dict]) -> str:
        """Determine overall compliance status."""
        high_severity_violations = [v for v in violations if v.get("severity") == "high"]
        
        if high_severity_violations:
            return "NON_COMPLIANT"
        elif compliance_score >= 90:
            return "FULLY_COMPLIANT"
        elif compliance_score >= 75:
            return "MOSTLY_COMPLIANT"
        elif compliance_score >= 50:
            return "PARTIALLY_COMPLIANT"
        else:
            return "NON_COMPLIANT"
    
    def _assess_risk_level(self, violations: List[Dict]) -> str:
        """Assess overall risk level based on violations."""
        if not violations:
            return "LOW"
        
        high_severity_count = len([v for v in violations if v.get("severity") == "high"])
        medium_severity_count = len([v for v in violations if v.get("severity") == "medium"])
        
        if high_severity_count >= 3:
            return "CRITICAL"
        elif high_severity_count >= 1:
            return "HIGH"
        elif medium_severity_count >= 3:
            return "MEDIUM"
        else:
            return "LOW"
    
    def _get_violation_recommendation(self, rule_name: str, guidelines_type: str) -> str:
        """Get specific recommendation for a violation type."""
        recommendations = {
            "red_light_running": "Issue citation and review intersection safety measures",
            "speeding": "Verify speed limit compliance and consider traffic calming measures",
            "illegal_turn": "Review signage clarity and intersection design",
            "pedestrian_violation": "Improve pedestrian crossing signals and education",
            "no_ppe": "Ensure all personnel receive proper safety equipment and training",
            "unsafe_behavior": "Provide immediate safety intervention and additional training",
            "restricted_area": "Review access controls and security measures"
        }
        
        return recommendations.get(rule_name, "Review incident and implement appropriate corrective measures") 