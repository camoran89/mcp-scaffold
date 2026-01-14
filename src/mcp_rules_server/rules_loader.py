from pathlib import Path
from typing import List, Optional

from .config import DEFAULT_ENCODING, RULES_DIR, AGENTS_PATH
from .models import RuleFile, RuleSet


class RuleLoader:
    """Carga reglas de creación de proyectos desde `rules/` (API/Worker)."""

    def __init__(self, rules_dir: Optional[Path] = None) -> None:
        self.rules_dir = rules_dir or RULES_DIR

    def list_stacks(self) -> List[str]:
        # Categorías soportadas para creación de proyecto
        return ["api", "workers"]

    def load_rules(self, stack: str = "create") -> RuleSet:
        """Carga reglas desde `rules/`.
        
        Siempre incluye AGENTS.md y los `create-guidelines.md` de `rules/api` y `rules/workers` si existen.
        
        Returns:
            RuleSet con AGENTS.md y guías de creación por tipo.
        """
        rule_files: List[RuleFile] = []

        # Siempre incluir AGENTS.md primero para guiar el flujo
        if AGENTS_PATH.exists():
            rule_files.append(
                RuleFile(
                    stack="create",
                    kind="agents",
                    path=AGENTS_PATH,
                    content=AGENTS_PATH.read_text(encoding=DEFAULT_ENCODING),
                )
            )

        # Incluir otros .md en rules/ si aplican (ej: README.md)
        if self.rules_dir.exists():
            for path in sorted(self.rules_dir.glob("*.md")):
                if path.name == "AGENTS.md":
                    continue
                content = path.read_text(encoding=DEFAULT_ENCODING)
                rule_files.append(
                    RuleFile(
                        stack="create",
                        kind=path.stem,
                        path=path,
                        content=content,
                    )
                )

            # Cargar create-guidelines de subcarpetas específicas
            for subdir in ["api", "workers"]:
                subdir_path = self.rules_dir / subdir
                if subdir_path.exists() and subdir_path.is_dir():
                    create_path = subdir_path / "create-guidelines.md"
                    if create_path.exists():
                        content = create_path.read_text(encoding=DEFAULT_ENCODING)
                        rule_files.append(
                            RuleFile(
                                stack="create",
                                kind=f"{subdir}-create-guidelines",
                                path=create_path,
                                content=content,
                            )
                        )

        return RuleSet(stack="create", rules=rule_files)


