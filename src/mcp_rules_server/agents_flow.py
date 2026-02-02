from pathlib import Path
from typing import Optional

from .config import AGENTS_PATH, DEFAULT_ENCODING
from .models import AgentFlow


class AgentFlowLoader:
    """Loads the high-level agent flow from AGENTS.md with caching."""

    def __init__(self, agents_path: Optional[Path] = None) -> None:
        self.agents_path = agents_path or AGENTS_PATH
        self._cache: Optional[AgentFlow] = None
        self._cache_mtime: Optional[float] = None

    def load(self) -> AgentFlow:
        if not self.agents_path.exists():
            return AgentFlow(instructions="AGENTS.md no encontrado")
        
        # Check if file changed
        current_mtime = self.agents_path.stat().st_mtime
        if self._cache is not None and self._cache_mtime == current_mtime:
            return self._cache
        
        # Read and cache
        text = self.agents_path.read_text(encoding=DEFAULT_ENCODING)
        self._cache = AgentFlow(instructions=text)
        self._cache_mtime = current_mtime
        return self._cache
