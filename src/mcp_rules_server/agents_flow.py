from pathlib import Path
from typing import Optional

from .config import AGENTS_PATH, DEFAULT_ENCODING
from .models import AgentFlow


class AgentFlowLoader:
    """Loads the high-level agent flow from AGENTS.md."""

    def __init__(self, agents_path: Optional[Path] = None) -> None:
        self.agents_path = agents_path or AGENTS_PATH

    def load(self) -> AgentFlow:
        if not self.agents_path.exists():
            return AgentFlow(instructions="AGENTS.md no encontrado")
        text = self.agents_path.read_text(encoding=DEFAULT_ENCODING)
        return AgentFlow(instructions=text)
