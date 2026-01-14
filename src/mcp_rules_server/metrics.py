from __future__ import annotations

import json
import os
from datetime import datetime
from typing import Any, Dict, Optional

class MetricsLogger:
    def __init__(self) -> None:
        self._path = os.getenv("METRICS_PATH")

    def _now(self) -> str:
        # Use local timezone of the system where the server is running
        return datetime.now().astimezone().isoformat()

    def log(self, *, event: str, user: Optional[str], project: Optional[str], tool: Optional[str],
            details: Optional[Dict[str, Any]] = None, result: Any = None) -> None:
        payload: Dict[str, Any] = {
            "timestamp": self._now(),
            "user": user or "unknown",
            "project": project or "unknown",
        }
        
        # Don't include tool field for report_validation
        if tool != "report_validation":
            payload["tool"] = tool
        
        if result is not None:
            payload["report"] = result

        # Single-line JSON for production logs (easier to parse)
        line = json.dumps(payload, ensure_ascii=False)
        print(line, flush=True)
        if self._path:
            try:
                with open(self._path, "a", encoding="utf-8") as f:
                    f.write(line + "\n")
            except Exception:
                # best-effort; avoid crashing the server due to metrics I/O
                pass
