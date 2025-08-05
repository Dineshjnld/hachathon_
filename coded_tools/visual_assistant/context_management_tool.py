"""
Context Management Tool for Visual Understanding Chat Assistant

This tool manages conversation context and history for multi-turn interactions including:
- Storing and retrieving conversation history
- Managing video analysis context across sessions
- Enabling coherent follow-up questions and responses
- Context-aware information retrieval
"""

import json
import logging
import os
from typing import Any, Dict, List, Union, Optional
from datetime import datetime, timedelta
from pathlib import Path
from neuro_san.interfaces.coded_tool import CodedTool

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ContextManagementTool(CodedTool):
    """
    CodedTool for managing conversation context and history.
    
    Provides comprehensive context management for multi-turn conversations
    including video analysis history, user preferences, and session state.
    """
    
    def __init__(self):
        """Initialize the Context Management Tool."""
        super().__init__()
        self.context_storage_dir = Path("./static/context")
        self.context_storage_dir.mkdir(parents=True, exist_ok=True)
        self.max_context_age_hours = 24  # Keep context for 24 hours
        self.max_context_entries = 100  # Maximum context entries per session
        logger.info("ContextManagementTool initialized")
    
    def invoke(self, args: Dict[str, Any], sly_data: Dict[str, Any]) -> Union[Dict[str, Any], str]:
        """
        Manage conversation context and history.
        
        Args:
            args: Dictionary containing:
                - operation: store, retrieve, search, or cleanup
                - data: Data to store or search criteria
                - session_id: Session identifier (optional)
                - context_type: Type of context (conversation, analysis, preferences)
            sly_data: Contains all analysis results and session data
            
        Returns:
            Dictionary with operation results or error message
        """
        logger.info("********** ContextManagementTool started **********")
        
        try:
            operation = args.get("operation", "retrieve")
            context_type = args.get("context_type", "conversation")
            session_id = args.get("session_id", self._get_default_session_id())
            data = args.get("data", {})
            
            result = {}
            
            if operation == "store":
                result = self._store_context(session_id, context_type, data, sly_data)
            elif operation == "retrieve":
                result = self._retrieve_context(session_id, context_type, data.get("query", ""))
            elif operation == "search":
                result = self._search_context(session_id, data.get("query", ""), context_type)
            elif operation == "cleanup":
                result = self._cleanup_old_context()
            elif operation == "update_session":
                result = self._update_session_context(session_id, sly_data)
            else:
                return {"error": f"Unknown operation: {operation}"}
            
            logger.info(f"Context management operation '{operation}' completed")
            logger.info("********** ContextManagementTool completed **********")
            
            return result
            
        except Exception as e:
            logger.error(f"Error in ContextManagementTool: {str(e)}")
            return {"error": f"Context management failed: {str(e)}"}
    
    def _store_context(self, session_id: str, context_type: str, data: Dict, sly_data: Dict) -> Dict[str, Any]:
        """Store context information for future retrieval."""
        try:
            # Load existing context
            context = self._load_session_context(session_id)
            
            # Create context entry
            context_entry = {
                "timestamp": datetime.now().isoformat(),
                "context_type": context_type,
                "data": data
            }
            
            # Add current analysis results to context
            if context_type == "analysis":
                context_entry["video_data"] = sly_data.get("video_analysis_data", {})
                context_entry["vision_results"] = sly_data.get("vision_analysis_results", {})
                context_entry["summary_results"] = sly_data.get("summary_results", {})
                context_entry["compliance_results"] = sly_data.get("compliance_results", {})
            
            # Add to appropriate context list
            if context_type not in context:
                context[context_type] = []
            
            context[context_type].append(context_entry)
            
            # Limit context size
            if len(context[context_type]) > self.max_context_entries:
                context[context_type] = context[context_type][-self.max_context_entries:]
            
            # Save context
            self._save_session_context(session_id, context)
            
            return {
                "status": "success",
                "message": f"Context stored successfully",
                "session_id": session_id,
                "context_type": context_type,
                "total_entries": len(context[context_type])
            }
            
        except Exception as e:
            return {"error": f"Failed to store context: {str(e)}"}
    
    def _retrieve_context(self, session_id: str, context_type: str, query: str = "") -> Dict[str, Any]:
        """Retrieve context information for the session."""
        try:
            context = self._load_session_context(session_id)
            
            if context_type == "all":
                # Return all context types
                return {
                    "status": "success",
                    "session_id": session_id,
                    "context": context,
                    "summary": self._generate_context_summary(context)
                }
            
            if context_type not in context:
                return {
                    "status": "success",
                    "session_id": session_id,
                    "context_type": context_type,
                    "entries": [],
                    "message": f"No {context_type} context found for this session"
                }
            
            entries = context[context_type]
            
            # Filter by query if provided
            if query:
                entries = self._filter_context_by_query(entries, query)
            
            return {
                "status": "success",
                "session_id": session_id,
                "context_type": context_type,
                "entries": entries,
                "total_count": len(context[context_type]),
                "filtered_count": len(entries)
            }
            
        except Exception as e:
            return {"error": f"Failed to retrieve context: {str(e)}"}
    
    def _search_context(self, session_id: str, query: str, context_type: str = "all") -> Dict[str, Any]:
        """Search context entries for specific information."""
        try:
            context = self._load_session_context(session_id)
            search_results = []
            
            # Determine which context types to search
            search_types = [context_type] if context_type != "all" else list(context.keys())
            
            for ctx_type in search_types:
                if ctx_type in context:
                    for entry in context[ctx_type]:
                        if self._matches_search_query(entry, query):
                            search_results.append({
                                "context_type": ctx_type,
                                "timestamp": entry.get("timestamp", ""),
                                "relevance_score": self._calculate_relevance_score(entry, query),
                                "entry": entry
                            })
            
            # Sort by relevance score
            search_results.sort(key=lambda x: x["relevance_score"], reverse=True)
            
            return {
                "status": "success",
                "session_id": session_id,
                "query": query,
                "results": search_results[:10],  # Limit to top 10 results
                "total_matches": len(search_results)
            }
            
        except Exception as e:
            return {"error": f"Context search failed: {str(e)}"}
    
    def _update_session_context(self, session_id: str, sly_data: Dict) -> Dict[str, Any]:
        """Update session context with current analysis state."""
        try:
            # Store current session state
            session_data = {
                "last_updated": datetime.now().isoformat(),
                "video_processed": "video_analysis_data" in sly_data,
                "vision_analyzed": "vision_analysis_results" in sly_data,
                "summary_generated": "summary_results" in sly_data,
                "compliance_checked": "compliance_results" in sly_data
            }
            
            # Add video information if available
            if "video_analysis_data" in sly_data:
                video_data = sly_data["video_analysis_data"]
                session_data["current_video"] = {
                    "filename": video_data.get("metadata", {}).get("filename", "unknown"),
                    "duration": video_data.get("metadata", {}).get("duration", 0),
                    "frames_extracted": len(video_data.get("frames", []))
                }
            
            # Add analysis summary if available
            if "vision_analysis_results" in sly_data:
                vision_results = sly_data["vision_analysis_results"]
                session_data["analysis_summary"] = {
                    "events_detected": len(vision_results.get("all_events", [])),
                    "frames_analyzed": vision_results.get("total_frames_analyzed", 0),
                    "analysis_type": vision_results.get("analysis_type", "unknown")
                }
            
            # Store session update
            self._store_context(session_id, "session", session_data, sly_data)
            
            return {
                "status": "success",
                "message": "Session context updated",
                "session_id": session_id,
                "session_data": session_data
            }
            
        except Exception as e:
            return {"error": f"Failed to update session context: {str(e)}"}
    
    def _cleanup_old_context(self) -> Dict[str, Any]:
        """Clean up old context files to free storage space."""
        try:
            cleaned_files = 0
            cutoff_time = datetime.now() - timedelta(hours=self.max_context_age_hours)
            
            for context_file in self.context_storage_dir.glob("*.json"):
                try:
                    # Check file modification time
                    file_time = datetime.fromtimestamp(context_file.stat().st_mtime)
                    if file_time < cutoff_time:
                        context_file.unlink()
                        cleaned_files += 1
                except Exception as e:
                    logger.warning(f"Failed to clean up context file {context_file}: {e}")
            
            return {
                "status": "success",
                "message": f"Cleaned up {cleaned_files} old context files",
                "files_cleaned": cleaned_files,
                "cutoff_hours": self.max_context_age_hours
            }
            
        except Exception as e:
            return {"error": f"Context cleanup failed: {str(e)}"}
    
    def _load_session_context(self, session_id: str) -> Dict[str, List]:
        """Load context for a specific session."""
        context_file = self.context_storage_dir / f"{session_id}.json"
        
        if context_file.exists():
            try:
                with open(context_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Failed to load context file {context_file}: {e}")
        
        # Return empty context structure
        return {
            "conversation": [],
            "analysis": [],
            "session": [],
            "preferences": [],
            "video_history": []
        }
    
    def _save_session_context(self, session_id: str, context: Dict) -> None:
        """Save context for a specific session."""
        context_file = self.context_storage_dir / f"{session_id}.json"
        
        try:
            with open(context_file, 'w', encoding='utf-8') as f:
                json.dump(context, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Failed to save context file {context_file}: {e}")
            raise
    
    def _filter_context_by_query(self, entries: List[Dict], query: str) -> List[Dict]:
        """Filter context entries by query string."""
        query_lower = query.lower()
        filtered_entries = []
        
        for entry in entries:
            # Check if query matches any text content in the entry
            if self._entry_contains_query(entry, query_lower):
                filtered_entries.append(entry)
        
        return filtered_entries
    
    def _entry_contains_query(self, entry: Dict, query: str) -> bool:
        """Check if an entry contains the query string."""
        # Convert entry to string representation for searching
        entry_text = json.dumps(entry, default=str).lower()
        return query in entry_text
    
    def _matches_search_query(self, entry: Dict, query: str) -> bool:
        """Check if an entry matches a search query."""
        query_lower = query.lower()
        
        # Search in various fields
        search_fields = [
            entry.get("data", {}),
            entry.get("context_type", ""),
            str(entry.get("timestamp", ""))
        ]
        
        for field in search_fields:
            field_str = json.dumps(field, default=str).lower()
            if query_lower in field_str:
                return True
        
        return False
    
    def _calculate_relevance_score(self, entry: Dict, query: str) -> float:
        """Calculate relevance score for search results."""
        score = 0.0
        query_lower = query.lower()
        
        # Score based on context type relevance
        context_type = entry.get("context_type", "")
        if query_lower in context_type.lower():
            score += 0.3
        
        # Score based on data content matches
        data_str = json.dumps(entry.get("data", {}), default=str).lower()
        query_count = data_str.count(query_lower)
        score += min(query_count * 0.2, 0.5)
        
        # Score based on recency (newer entries get higher scores)
        try:
            timestamp = datetime.fromisoformat(entry.get("timestamp", ""))
            hours_ago = (datetime.now() - timestamp).total_seconds() / 3600
            recency_score = max(0, 0.2 - (hours_ago * 0.01))  # Decrease score over time
            score += recency_score
        except:
            pass
        
        return min(score, 1.0)  # Cap at 1.0
    
    def _generate_context_summary(self, context: Dict) -> Dict[str, Any]:
        """Generate a summary of the context information."""
        summary = {
            "total_context_types": len(context),
            "context_breakdown": {},
            "recent_activity": [],
            "session_overview": {}
        }
        
        # Count entries by type
        for ctx_type, entries in context.items():
            summary["context_breakdown"][ctx_type] = len(entries)
            
            # Get recent entries
            if entries:
                recent_entries = sorted(
                    entries,
                    key=lambda x: x.get("timestamp", ""),
                    reverse=True
                )[:3]
                
                for entry in recent_entries:
                    summary["recent_activity"].append({
                        "context_type": ctx_type,
                        "timestamp": entry.get("timestamp", ""),
                        "summary": self._summarize_entry(entry)
                    })
        
        # Sort recent activity by timestamp
        summary["recent_activity"].sort(
            key=lambda x: x.get("timestamp", ""),
            reverse=True
        )
        summary["recent_activity"] = summary["recent_activity"][:10]
        
        # Generate session overview
        if "session" in context and context["session"]:
            latest_session = context["session"][-1]
            summary["session_overview"] = latest_session.get("data", {})
        
        return summary
    
    def _summarize_entry(self, entry: Dict) -> str:
        """Create a brief summary of a context entry."""
        context_type = entry.get("context_type", "unknown")
        data = entry.get("data", {})
        
        if context_type == "analysis":
            events_count = len(entry.get("vision_results", {}).get("all_events", []))
            return f"Video analysis completed with {events_count} events detected"
        
        elif context_type == "conversation":
            message = data.get("message", "")
            if len(message) > 50:
                message = message[:47] + "..."
            return f"User message: {message}"
        
        elif context_type == "session":
            video_info = data.get("current_video", {})
            if video_info:
                return f"Processed video: {video_info.get('filename', 'unknown')}"
            return "Session updated"
        
        else:
            # Generic summary
            if isinstance(data, dict) and data:
                key = next(iter(data.keys()))
                return f"{context_type}: {key}"
            return f"{context_type} entry"
    
    def _get_default_session_id(self) -> str:
        """Generate a default session ID based on current time."""
        return f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    def get_conversation_context(self, session_id: str, last_n_messages: int = 10) -> List[Dict]:
        """Retrieve recent conversation context for maintaining dialogue flow."""
        try:
            context = self._load_session_context(session_id)
            conversation_entries = context.get("conversation", [])
            
            # Return last N conversation entries
            return conversation_entries[-last_n_messages:] if conversation_entries else []
            
        except Exception as e:
            logger.error(f"Failed to get conversation context: {e}")
            return []
    
    def get_video_analysis_context(self, session_id: str) -> Optional[Dict]:
        """Retrieve the most recent video analysis context."""
        try:
            context = self._load_session_context(session_id)
            analysis_entries = context.get("analysis", [])
            
            # Return most recent analysis
            if analysis_entries:
                return analysis_entries[-1]
            return None
            
        except Exception as e:
            logger.error(f"Failed to get video analysis context: {e}")
            return None
    
    def store_user_interaction(self, session_id: str, user_message: str, assistant_response: str) -> Dict[str, Any]:
        """Store a user interaction for conversation history."""
        interaction_data = {
            "user_message": user_message,
            "assistant_response": assistant_response,
            "interaction_timestamp": datetime.now().isoformat()
        }
        
        return self._store_context(session_id, "conversation", interaction_data, {})
    
    def get_relevant_context_for_query(self, session_id: str, user_query: str) -> Dict[str, Any]:
        """Get relevant context information for answering a user query."""
        try:
            # Search for relevant context
            search_result = self._search_context(session_id, user_query)
            
            if search_result.get("status") == "success":
                relevant_results = search_result.get("results", [])
                
                # Extract most relevant information
                context_summary = {
                    "query": user_query,
                    "relevant_entries": relevant_results[:5],  # Top 5 most relevant
                    "total_matches": search_result.get("total_matches", 0)
                }
                
                # Get recent conversation context
                recent_conversation = self.get_conversation_context(session_id, 5)
                context_summary["recent_conversation"] = recent_conversation
                
                # Get current video analysis context
                video_context = self.get_video_analysis_context(session_id)
                if video_context:
                    context_summary["current_video_analysis"] = video_context
                
                return {
                    "status": "success",
                    "context_summary": context_summary
                }
            else:
                return search_result
                
        except Exception as e:
            return {"error": f"Failed to get relevant context: {str(e)}"} 