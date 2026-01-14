from dataclasses import dataclass
from pathlib import Path
from typing import List


@dataclass
class RuleFile:
    stack: str
    kind: str
    path: Path
    content: str


@dataclass
class RuleSet:
    stack: str
    rules: List[RuleFile]


@dataclass
class AgentFlow:
    instructions: str


@dataclass
class StackDetectionResult:
    stack: str
    reason: str
    score: float
