"""
Tracing and Observability for Agentic RAG Researcher v2.0

Provides structured tracing for research runs.

Design:
    state.trace_events is the single source of truth for trace events.
    TraceManager wraps that collection and provides export/summary helpers.
    All components add events via state.add_trace_event().
"""

import json
import threading
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional


class TraceManager:
    """Manages trace export and summary for research runs.

    Events are owned by the ResearchState (state.trace_events). This class
    is a thin helper that can export, summarize, and clear the trace.
    """

    def __init__(self, export_path: str = "./research_traces"):
        self.export_path = Path(export_path)
        self.export_path.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self.session_start = datetime.now()

    def _events(self, state) -> List[Dict[str, Any]]:
        """Return the events owned by the given state."""
        if state is None:
            return []
        return [e.to_dict() for e in getattr(state, "trace_events", [])]

    def record_event(self,
                    state,
                    event_type: str,
                    component: str,
                    status: str,
                    duration_ms: Optional[float] = None,
                    metadata: Optional[Dict[str, Any]] = None) -> str:
        """Record a trace event on the state (single source of truth)."""
        if state is None:
            return ""
        event = state.add_trace_event(
            event_type=event_type,
            component=component,
            status=status,
            duration_ms=duration_ms,
            metadata=metadata,
        )
        return event.event_id

    def start_event(self, state, event_type: str, component: str,
                   metadata: Optional[Dict[str, Any]] = None) -> str:
        """Start a timed event and return event ID for later completion."""
        return self.record_event(
            state=state,
            event_type=event_type,
            component=component,
            status="started",
            metadata=metadata,
        )

    def complete_event(self, state, event_id: str,
                      additional_metadata: Optional[Dict[str, Any]] = None):
        """Complete a previously started event."""
        if state is None:
            return
        for event in state.trace_events:
            if event.event_id == event_id:
                event.status = "completed"
                if event.duration_ms is None:
                    event.duration_ms = 0.0
                if additional_metadata:
                    event.metadata.update(additional_metadata)
                break

    def fail_event(self, state, event_id: str, error: str):
        """Mark an event as failed."""
        if state is None:
            return
        for event in state.trace_events:
            if event.event_id == event_id:
                event.status = "failed"
                if event.duration_ms is None:
                    event.duration_ms = 0.0
                event.metadata["error"] = error
                break

    def get_events_by_type(self, state, event_type: str) -> List[Dict[str, Any]]:
        """Get all events of a specific type."""
        return [e for e in self._events(state) if e["event_type"] == event_type]

    def get_events_by_component(self, state, component: str) -> List[Dict[str, Any]]:
        """Get all events from a specific component."""
        return [e for e in self._events(state) if e["component"] == component]

    def get_summary(self, state) -> Dict[str, Any]:
        """Get a summary of the trace events."""
        events = self._events(state)
        if not events:
            return {
                "total_events": 0,
                "by_type": {},
                "by_component": {},
                "by_status": {},
                "session_duration_ms": 0,
            }

        by_type = {}
        by_component = {}
        by_status = {}
        total_duration = 0

        for event in events:
            event_type = event["event_type"]
            by_type[event_type] = by_type.get(event_type, 0) + 1

            component = event["component"]
            by_component[component] = by_component.get(component, 0) + 1

            status = event["status"]
            by_status[status] = by_status.get(status, 0) + 1

            if event.get("duration_ms"):
                total_duration += event["duration_ms"]

        session_duration = (datetime.now() - self.session_start).total_seconds() * 1000

        return {
            "total_events": len(events),
            "by_type": by_type,
            "by_component": by_component,
            "by_status": by_status,
            "total_tracked_duration_ms": total_duration,
            "session_duration_ms": session_duration,
        }

    def export_trace(self, state, research_id: str) -> Optional[str]:
        """
        Export trace events to a JSON file.

        Args:
            state: The research state containing trace events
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
                "summary": self.get_summary(state),
                "events": self._events(state),
            }

            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(trace_data, f, indent=2, ensure_ascii=False)

            return str(filepath)

        except Exception as e:
            print(f"[TraceManager] Export failed: {e}")
            return None

    def clear(self, state=None):
        """Clear all trace events (for new research session)."""
        if state is not None:
            state.trace_events.clear()
        self.session_start = datetime.now()

    def get_full_trace(self, state) -> List[Dict[str, Any]]:
        """Get all events as a copy."""
        return self._events(state)