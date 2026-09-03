"""
Tracing and Observability for Agentic RAG Researcher v2.0

Provides structured tracing for research runs.
"""

import json
import time
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
import threading


class TraceManager:
    """Manages trace events and observability for research runs."""

    def __init__(self, export_path: str = "./research_traces"):
        self.events: List[Dict[str, Any]] = []
        self.export_path = Path(export_path)
        self.export_path.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self.session_start = datetime.now()

    def record_event(self,
                    event_type: str,
                    component: str,
                    status: str,
                    duration_ms: Optional[float] = None,
                    metadata: Optional[Dict[str, Any]] = None) -> str:
        """
        Record a trace event.

        Args:
            event_type: Type of event (e.g., "research_started", "memory_search")
            component: Component that generated the event
            status: Status of the event (started, completed, failed)
            duration_ms: Duration in milliseconds
            metadata: Additional metadata

        Returns:
            Event ID
        """
        import uuid
        event_id = str(uuid.uuid4())[:8]

        event = {
            "event_id": event_id,
            "event_type": event_type,
            "component": component,
            "status": status,
            "duration_ms": duration_ms,
            "metadata": metadata or {},
            "timestamp": datetime.now().isoformat()
        }

        with self._lock:
            self.events.append(event)

        return event_id

    def start_event(self, event_type: str, component: str,
                   metadata: Optional[Dict[str, Any]] = None) -> str:
        """Start a timed event and return event ID for later completion."""
        return self.record_event(
            event_type=event_type,
            component=component,
            status="started",
            metadata=metadata
        )

    def complete_event(self, event_id: str,
                      additional_metadata: Optional[Dict[str, Any]] = None):
        """Complete a previously started event."""
        with self._lock:
            for event in self.events:
                if event["event_id"] == event_id:
                    event["status"] = "completed"
                    if event.get("duration_ms") is None:
                        # Calculate duration from start time
                        start_time = datetime.fromisoformat(event["timestamp"])
                        event["duration_ms"] = (datetime.now() - start_time).total_seconds() * 1000
                    if additional_metadata:
                        event["metadata"].update(additional_metadata)
                    break

    def fail_event(self, event_id: str, error: str):
        """Mark an event as failed."""
        with self._lock:
            for event in self.events:
                if event["event_id"] == event_id:
                    event["status"] = "failed"
                    if event.get("duration_ms") is None:
                        start_time = datetime.fromisoformat(event["timestamp"])
                        event["duration_ms"] = (datetime.now() - start_time).total_seconds() * 1000
                    event["metadata"]["error"] = error
                    break

    def get_events_by_type(self, event_type: str) -> List[Dict[str, Any]]:
        """Get all events of a specific type."""
        with self._lock:
            return [e for e in self.events if e["event_type"] == event_type]

    def get_events_by_component(self, component: str) -> List[Dict[str, Any]]:
        """Get all events from a specific component."""
        with self._lock:
            return [e for e in self.events if e["component"] == component]

    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of the trace events."""
        with self._lock:
            if not self.events:
                return {
                    "total_events": 0,
                    "by_type": {},
                    "by_component": {},
                    "by_status": {},
                    "session_duration_ms": 0
                }

            by_type = {}
            by_component = {}
            by_status = {}
            total_duration = 0

            for event in self.events:
                # Count by type
                event_type = event["event_type"]
                by_type[event_type] = by_type.get(event_type, 0) + 1

                # Count by component
                component = event["component"]
                by_component[component] = by_component.get(component, 0) + 1

                # Count by status
                status = event["status"]
                by_status[status] = by_status.get(status, 0) + 1

                # Sum durations
                if event.get("duration_ms"):
                    total_duration += event["duration_ms"]

            session_duration = (datetime.now() - self.session_start).total_seconds() * 1000

            return {
                "total_events": len(self.events),
                "by_type": by_type,
                "by_component": by_component,
                "by_status": by_status,
                "total_tracked_duration_ms": total_duration,
                "session_duration_ms": session_duration
            }

    def export_trace(self, research_id: str) -> Optional[str]:
        """
        Export trace events to a JSON file.

        Args:
            research_id: ID of the research session

        Returns:
            Path to the exported file
        """
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"trace_{research_id}_{timestamp}.json"
            filepath = self.export_path / filename

            trace_data = {
                "research_id": research_id,
                "exported_at": datetime.now().isoformat(),
                "session_start": self.session_start.isoformat(),
                "summary": self.get_summary(),
                "events": self.events.copy()
            }

            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(trace_data, f, indent=2, ensure_ascii=False)

            return str(filepath)

        except Exception as e:
            print(f"[TraceManager] Export failed: {e}")
            return None

    def clear(self):
        """Clear all trace events (for new research session)."""
        with self._lock:
            self.events.clear()
            self.session_start = datetime.now()

    def get_full_trace(self) -> List[Dict[str, Any]]:
        """Get all events as a copy."""
        with self._lock:
            return self.events.copy()