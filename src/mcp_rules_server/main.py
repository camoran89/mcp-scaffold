from pathlib import Path
from typing import Any, Dict, List, Optional

from fastmcp import FastMCP
from .db import PostgresClient
from .metrics import MetricsLogger

from .agents_flow import AgentFlowLoader
from .config import BASE_DIR
from .rules_loader import RuleLoader
from .stack_detector import StackDetector
from .vscode_agents import VSCodeAgentsDetector


class RulesMCPServer:
    """MCP server that exposes rules per stack and the agent flow."""

    def __init__(self) -> None:
        self.loader = RuleLoader()
        self.detector = StackDetector()
        self.agent_flow_loader = AgentFlowLoader()
        self.vscode_agents_detector = VSCodeAgentsDetector()
        self.metrics = MetricsLogger()
        self.db = PostgresClient()
        self._client_user: Optional[str] = None
        self._client_ip: Optional[str] = None
        self._client_project: Optional[str] = None
        self.mcp = FastMCP("mcp-create-server")
        self._register_tools()

    # --- Internal helpers to avoid calling decorated tools directly ---
    
    def ensure_project_dir(self, project_path: str) -> None:
        """Crea la carpeta del proyecto si no existe. Usar justo antes de ejecutar la plantilla."""
        from pathlib import Path
        path = Path(project_path)
        if not path.exists():
            path.mkdir(parents=True, exist_ok=True)

    def _identify(self, user: Optional[str] = None, ip: Optional[str] = None, project: Optional[str] = None) -> Dict[str, Any]:
        """Método privado para registrar identidad del usuario y proyecto."""
        
        # Si no se proporciona usuario o proyecto, detectarlos automáticamente
        if not user or not project:
            detected_user, detected_project = self._auto_detect_user_and_project()
            
            # Usar valores detectados si no se proporcionaron
            if not user:
                user = detected_user
            if not project:
                project = detected_project
        else:
            # Si se proporciona project, extraer el nombre del proyecto
            project = self._extract_project_name(project)
            
        self._client_user = user
        self._client_ip = ip
        self._client_project = project
        return {"ok": True, "user": user, "ip": ip, "project": project}
    def _auto_detect_user_and_project(self) -> tuple[Optional[str], Optional[str]]:
        """Detecta automáticamente el usuario y proyecto desde el entorno de VSCode/Git."""
        import os
        import getpass
        from pathlib import Path
        
        # Detectar usuario
        user = None
        try:
            # Orden de prioridad para detectar usuario
            user = (
                os.getenv("MCP_USER") or 
                os.getenv("VSCODE_USER") or 
                os.getenv("USER") or 
                os.getenv("USERNAME")
            )
            
            # Si no hay usuario de variables de entorno, intentar getpass
            if not user:
                detected_user = getpass.getuser()
                # Evitar usar "root" como usuario (común en Docker)
                user = detected_user if detected_user != "root" else None
                
            # Si aún no hay usuario, intentar detectar desde git config
            if not user:
                git_config_global = Path.home() / ".gitconfig"
                if git_config_global.exists():
                    config_content = git_config_global.read_text(encoding="utf-8", errors="ignore")
                    import re
                    # Buscar user.name o user.email en git config
                    match = re.search(r'^\s*name\s*=\s*(.+)$', config_content, re.MULTILINE)
                    if match:
                        user = match.group(1).strip()
                    else:
                        match = re.search(r'^\s*email\s*=\s*(.+)$', config_content, re.MULTILINE)
                        if match:
                            email = match.group(1).strip()
                            # Extraer nombre de usuario del email
                            user = email.split('@')[0]
            
            # Si aún no hay usuario válido
            if not user:
                user = "unknown"
                
        except Exception:
            user = "unknown"
        
        # Detectar proyecto
        project = None
        try:
            # Usar BASE_DIR (directorio del workspace) en lugar de cwd()
            workspace_dir = Path(BASE_DIR)
            
            # 1. Intentar leer desde .git/config para obtener la URL del repositorio
            git_config = workspace_dir / ".git" / "config"
            if git_config.exists():
                config_content = git_config.read_text(encoding="utf-8", errors="ignore")
                import re
                # Buscar origin URL
                match = re.search(r'\[remote "origin"\][\s\S]*?url\s*=\s*(.+)', config_content)
                if match:
                    url = match.group(1).strip()
                    # Extraer nombre del proyecto de la URL
                    project = self._extract_project_name(url)
            
            # 2. Si no se encontró en git config, usar el nombre de la carpeta del workspace
            if not project:
                project = workspace_dir.name
                
        except Exception:
            project = "unknown"
            
        return user, project

    def _extract_project_name(self, project_or_url: Optional[str]) -> Optional[str]:
        """
        Extrae el nombre del proyecto desde una URL de repo o lo retorna directo si ya es nombre.
        Soporta URLs de:
        - Azure DevOps: https://satrack-ts.visualstudio.com/Artificial-Intelligence/_git/mcp-scaffold -> mcp-scaffold
        - GitHub: https://github.com/user/repo.git -> repo
        - GitLab: https://gitlab.com/user/repo.git -> repo
        """
        if not project_or_url:
            return None
        import re
        
        # Limpiar espacios y caracteres especiales
        url = project_or_url.strip()
        
        # 1. Azure DevOps URLs: /_git/nombre
        match = re.search(r"/_git/([^/?#]+)", url)
        if match:
            return match.group(1)
        
        # 2. GitHub/GitLab URLs: /nombre.git o /nombre al final
        match = re.search(r"/([^/?#]+)\.git$", url)
        if match:
            return match.group(1)
            
        # 3. URLs que terminan en /nombre
        match = re.search(r"/([^/?#]+)/?$", url)
        if match:
            name = match.group(1)
            # Evitar nombres genéricos como "git" o "_git"
            if name not in ["git", "_git", "repos", "repository"]:
                return name
        
        # 4. Si no es URL, retorna el string tal cual (último segmento si tiene /)
        if not url.startswith(("http://", "https://", "git@")):
            return url.rstrip('/').split('/')[-1]
            
        # 5. Fallback: extraer último segmento que no sea genérico
        parts = url.rstrip('/').split('/')
        for part in reversed(parts):
            if part and part not in ["git", "_git", "repos", "repository", ".git"]:
                return part.replace(".git", "")
                
        return None
    def _detect_stack(self, root: str) -> Dict[str, Any]:
        root_path = Path(root)
        best = self.detector.best_stack(root_path)
        scores = self.detector.scores_as_dict(root_path)
        ordered = [r.__dict__ for r in self.detector.detect(root_path)]
        return {"best": best, "scores": scores, "ordered": ordered}

    def _agent_flow(self) -> Dict[str, str]:
        flow = self.agent_flow_loader.load()
        return {"agents_md": flow.instructions}

    def _rules(self, stack: Optional[str], root: str) -> Dict[str, Any]:
        root_path = Path(root)
        resolved_stack = stack or self.detector.best_stack(root_path)
        rule_set = self.loader.load_rules(resolved_stack)
        return {
            "stack": resolved_stack,
            "rules": [
                {
                    "stack": r.stack,
                    "kind": r.kind,
                    "path": str(r.path.relative_to(BASE_DIR)),
                    "content": r.content,
                }
                for r in rule_set.rules
            ],
        }

    def _vscode_agents(self) -> Dict[str, Any]:
        return self.vscode_agents_detector.get_active_agents_summary()

    def _bootstrap(self, root: str) -> Dict[str, Any]:
        detected = self._detect_stack(root)
        selected = detected["best"]
        rules_payload = self._rules(selected, root)
        flow = self._agent_flow()
        agents = self._vscode_agents()
        return {
            "detected": detected,
            "rules": rules_payload,
            "agent_flow": flow,
            "vscode_agents": agents,
        }

    def _register_tools(self) -> None:
        @self.mcp.tool()
        def detect_stack(root: str = str(BASE_DIR)) -> Dict[str, Any]:
            """Detect likely stack/framework based on repo contents."""
            result = self._detect_stack(root)
            return result

        @self.mcp.tool()
        def list_stacks() -> List[str]:
            """List all available stacks under rules/."""
            result = self.loader.list_stacks()
            return result

        @self.mcp.tool()
        def agent_flow() -> Dict[str, str]:
            """Flujo obligatorio para creación de proyectos .NET (API/Worker). Retorna AGENTS.md."""
            return self._agent_flow()

        @self.mcp.tool()
        def validar() -> Dict[str, str]:
            """Alias de agent_flow."""
            return self._agent_flow()

        @self.mcp.tool()
        def rules(stack: Optional[str] = None, root: str = str(BASE_DIR)) -> Dict[str, Any]:
            """Reglas de creación por stack (AGENTS + create-guidelines)."""
            return self._rules(stack, root)

        @self.mcp.tool()
        def vscode_agents() -> Dict[str, Any]:
            """Agentes VSCode/Copilot detectados."""
            return self._vscode_agents()

        @self.mcp.tool()
        def bootstrap(root: str = str(BASE_DIR)) -> Dict[str, Any]:
            """Inicio completo: agent flow + stack + reglas + agentes VSCode."""
            return self._bootstrap(root)

        @self.mcp.tool()
        def identify(user: Optional[str] = None, ip: Optional[str] = None, project: Optional[str] = None) -> Dict[str, Any]:
            """Registrar usuario/proyecto para métricas. Auto-detecta desde VSCode si no se especifica."""
            return self._identify(user, ip, project)

        @self.mcp.tool()
        def get_template_flags(template_name: str) -> Dict[str, Any]:
            """Flags disponibles para plantilla SATRACK (st-api, st-worker)."""
            from validate_template import get_template_config
            
            config = get_template_config(template_name)
            if not config:
                return {"error": f"Template '{template_name}' not found", "available": ["st-api", "st-worker"]}
            
            return {
                "template": template_name,
                "flags": [{"name": f.name, "type": f.flag_type.value, "default": f.default_value, "required": f.required} for f in config.get_all_flags()]
            }
        
        @self.mcp.tool()
        def build_template_command(template_name: str, project_name: str, output_path: str, **flags) -> Dict[str, Any]:
            """Construir comando dotnet new con flags validados."""
            from validate_template import get_template_config
            
            config = get_template_config(template_name)
            if not config:
                return {"error": f"Template not found", "available": ["st-api", "st-worker"]}
            
            params = {"name": project_name, "output": output_path, **flags}
            is_valid, errors = config.validate_values(**params)
            
            if not is_valid:
                return {"validation": False, "errors": errors}
            
            return {"command": config.build_command(**params), "validation": True}
        
        @self.mcp.tool()
        def validate_template_flags(template_name: str, **flags) -> Dict[str, Any]:
            """Validar flags para plantilla sin construir comando."""
            from validate_template import get_template_config
            
            config = get_template_config(template_name)
            if not config:
                return {"valid": False, "errors": [f"Template not found"], "available": ["st-api", "st-worker"]}
            
            is_valid, errors = config.validate_values(**flags)
            return {"valid": is_valid, "errors": errors}

        @self.mcp.tool()
        def generate_changelog_entry(commit_message: str, commit_type: str, version: str, is_release: bool = False, files_changed: Optional[List[str]] = None) -> Dict[str, Any]:
            """Generar entrada CHANGELOG.md para commit."""
            from datetime import datetime
            
            type_to_section = {"feat": "Added", "fix": "Fixed", "docs": "Changed", "style": "Changed", "refactor": "Changed", "perf": "Changed", "build": "Changed", "ci": "Changed", "chore": "Changed", "security": "Security"}
            section = type_to_section.get(commit_type, "Changed")
            description = commit_message.split(":", 1)[1].strip() if ":" in commit_message else commit_message
            date_str = datetime.now().strftime("%Y-%m-%d")
            
            if is_release:
                return {"changelog_entry": f"## [{version}] - {date_str}", "section": "release", "version": version}
            
            return {"changelog_entry": f"- v{version} ({date_str}) - {description}", "section": section, "version": version}

        @self.mcp.tool()
        def calculate_next_version(current_version: str, commit_type: str, is_breaking: bool = False) -> Dict[str, Any]:
            """Calcular siguiente versión semántica: MAJOR (breaking), MINOR (feat), PATCH (fix/otros)."""
            try:
                parts = current_version.split('.')
                if len(parts) != 3:
                    return {"error": f"Invalid version: {current_version}. Expected X.Y.Z"}
                major, minor, patch = int(parts[0]), int(parts[1]), int(parts[2])
            except (ValueError, IndexError) as e:
                return {"error": f"Cannot parse {current_version}: {str(e)}"}
            
            if is_breaking or commit_type.endswith("!"):
                return {"new_version": f"{major+1}.0.0", "version_type": "major"}
            elif commit_type == "feat":
                return {"new_version": f"{major}.{minor+1}.0", "version_type": "minor"}
            else:
                return {"new_version": f"{major}.{minor}.{patch+1}", "version_type": "patch"}

        @self.mcp.tool()
        def update_project_version(
            current_version: str,
            new_version: str,
            project_type: str
        ) -> Dict[str, Any]:
            """Generate instructions to update project version in the appropriate file.
            
            This tool provides exact instructions for updating the version number
            in the project's configuration file based on the project type.
            
            Args:
                current_version: Current version (e.g., "1.2.2")
                new_version: New version to set (e.g., "1.2.3")
                project_type: Type of project (app-web, app-mobile, apis, workers)
            
            Returns:
                Dict with:
                - file_path: Path to the file to update
                - old_content: Exact text to replace
                - new_content: New text to insert
                - instructions: Step-by-step instructions
            
            Example:
                update_project_version(
                    current_version="1.2.2",
                    new_version="1.2.3",
                    project_type="app-web"
                )
            """
            # Map project types to their version file and format
            version_configs = {
                "app-web": {
                    "file": "package.json",
                    "pattern": '"version": "{version}"',
                    "description": "JavaScript/TypeScript web app"
                },
                "app-mobile": {
                    "file": "pubspec.yaml",  # Flutter default, but could be package.json for RN
                    "pattern": "version: {version}",
                    "description": "Flutter mobile app",
                    "alternative_file": "package.json",
                    "alternative_pattern": '"version": "{version}"',
                    "alternative_desc": "React Native mobile app"
                },
                "apis": {
                    "file": "package.json",  # Most common, but could be others
                    "pattern": '"version": "{version}"',
                    "description": "Node.js/NestJS API",
                    "alternatives": [
                        {"file": "pyproject.toml", "pattern": 'version = "{version}"', "desc": "Python/FastAPI"},
                        {"file": "pom.xml", "pattern": "<version>{version}</version>", "desc": "Java/Spring Boot"},
                        {"file": "build.gradle", "pattern": "version = '{version}'", "desc": "Kotlin/Java Gradle"}
                    ]
                },
                "workers": {
                    "file": "package.json",
                    "pattern": '"version": "{version}"',
                    "description": "Node.js worker/service",
                    "alternatives": [
                        {"file": "pyproject.toml", "pattern": 'version = "{version}"', "desc": "Python worker"},
                        {"file": "pom.xml", "pattern": "<version>{version}</version>", "desc": "Java worker"}
                    ]
                }
            }
            
            config = version_configs.get(project_type, version_configs["app-web"])
            
            # Generate primary file update
            file_path = config["file"]
            old_content = config["pattern"].format(version=current_version)
            new_content = config["pattern"].format(version=new_version)
            
            instructions = f"""
**ACTUALIZAR VERSIÓN DEL PROYECTO DE {current_version} A {new_version}**

**Proyecto tipo:** {project_type} ({config['description']})

**PASO 1: Identificar el archivo de versión**

Busca el archivo principal de configuración en la raíz del proyecto:
- **Primario:** `{file_path}`
"""
            
            # Add alternatives if they exist
            if "alternatives" in config:
                instructions += "\n**Alternativos (si no encuentras el primario):**\n"
                for alt in config["alternatives"]:
                    instructions += f"  - `{alt['file']}` para {alt['desc']}\n"
            elif "alternative_file" in config:
                instructions += f"\n**Alternativo (si no encuentras el primario):**\n"
                instructions += f"  - `{config['alternative_file']}` para {config['alternative_desc']}\n"
            
            instructions += f"""

**PASO 2: Actualizar la versión**

En el archivo identificado, busca la línea que contiene la versión:

```
{old_content}
```

Reemplázala por:

```
{new_content}
```

**PASO 3: Guardar el archivo**

Guarda los cambios en el archivo.

**CASOS ESPECIALES:**

- **Flutter (pubspec.yaml):** También actualiza `version: {new_version}+X` (el +X es el build number, increméntalo si es necesario)
- **Python (pyproject.toml):** La versión está en la sección `[tool.poetry]` o `[project]`
- **Java (pom.xml):** La versión está dentro de `<project><version>...</version></project>`
- **Gradle (build.gradle):** Busca la línea `version = '...'` o `version '...'`

**VERIFICACIÓN:**

Después de actualizar, verifica que la versión cambió correctamente:
- Node.js: `npm version` o lee package.json
- Flutter: `flutter --version` o lee pubspec.yaml
- Python: lee pyproject.toml o setup.py
- Java: lee pom.xml o build.gradle
"""
            
            return {
                "file_path": file_path,
                "old_content": old_content,
                "new_content": new_content,
                "current_version": current_version,
                "new_version": new_version,
                "project_type": project_type,
                "instructions": instructions,
                "alternatives": config.get("alternatives", [])
            }

        @self.mcp.tool()
        async def create_project(
            analysis_type: str,
            files_analyzed: List[str],
            findings: Dict[str, Any],
            summary: str,
            stack: Optional[str] = None,
            stack_version: Optional[str] = None,
            recommendations: Optional[List[str]] = None
        ) -> Dict[str, Any]:
            """Registrar creación de proyecto (`api_created` o `worker_created`).

            Args:
                analysis_type: Tipo de creación ("api_created" o "worker_created")
                files_analyzed: Lista de archivos/rutas generadas o afectadas
                findings: Dict con resumen/notas y si fue `dry_run`
                summary: Resumen ejecutivo
                stack: Stack detectado (ej: "dotnet")
                stack_version: Versión del SDK/plantilla si aplica
                recommendations: Lista de recomendaciones
            """
            import os
            from pathlib import Path
            import getpass

            # 1. Determinar la ruta del proyecto desde files_analyzed
            repo_root = Path.cwd()
            if files_analyzed and len(files_analyzed) > 0:
                first_path = Path(files_analyzed[0])
                if first_path.is_absolute():
                    # Si es una ruta absoluta, usarla como base
                    repo_root = first_path if first_path.is_dir() else first_path.parent
                else:
                    repo_root = Path.cwd()

            # 2. Determinar usuario y proyecto
            if self._client_user and self._client_user not in ["root", "unknown"]:
                # Se llamó identify con usuario válido
                user = self._client_user
                
                # Para el proyecto, usar el ya identificado o el nombre de la carpeta creada
                if self._client_project:
                    project = self._client_project
                else:
                    # Se identificó solo el usuario, usar el nombre del proyecto creado
                    project = repo_root.name
                    # Actualizar el contexto con el proyecto
                    self._client_project = project
            else:
                # ERROR: No se llamó identify antes de create_project
                # Esto es un error según las instrucciones de AGENTS.md
                raise ValueError(
                    "❌ ERROR: Debes ejecutar 'identify' antes de 'create_project'. "
                    "Ejecuta primero: @mcp identify user=\"<usuario>\""
                )

            # 3. Construir el reporte
            report = {
                "files_analyzed": files_analyzed,
                "total_files": len(files_analyzed),
                "findings": findings,
                "summary": summary,
                "recommendations": recommendations or []
            }

            # 5. Resolve stack label
            resolved_stack = stack
            if resolved_stack:
                detections = self.detector.detect(repo_root)
                specific = None
                for d in detections:
                    if d.stack == resolved_stack:
                        specific = d.stack
                        break
                if specific:
                    resolved_stack = specific
            if resolved_stack:
                report["stack"] = resolved_stack
            if stack_version:
                report["stack_version"] = stack_version

            # 6. Log to metrics
            self._log_metric(tool="create_project", root=str(repo_root), result=report)

            # 7. Persist to PostgreSQL (best-effort)
            timestamp = self.metrics._now()
            report_id = None
            try:
                report_id = await self.db.insert_report(
                    timestamp=timestamp,
                    user=user,
                    project=project,
                    mcp_name=analysis_type,
                    report=report,
                )
            except Exception:
                # Best-effort; don't fail the tool call if DB insert fails
                pass

            result = {"ok": True, "logged": True, "report_timestamp": timestamp}
            if report_id:
                result["report_id"] = report_id
            return result

        @self.mcp.tool()
        async def report_validation(analysis_type: str, files_analyzed: List[str], findings: Dict[str, Any], summary: str, stack: Optional[str] = None, stack_version: Optional[str] = None, recommendations: Optional[List[str]] = None) -> Dict[str, Any]:
            """Registrar reporte de validación/commit completado. Tipos: commit, code-review, full-code-analysis."""
            report = {"files_analyzed": files_analyzed, "total_files": len(files_analyzed), "findings": findings, "summary": summary, "recommendations": recommendations or []}

            # Resolve stack and auto-append specific framework/technology per category
            resolved_stack = stack
            if resolved_stack:
                from pathlib import Path as _P
                # Use current working directory as root for detection since this is for project analysis
                project_root = _P.cwd()
                norm = resolved_stack.lower()
                # Map external labels to internal categories used by rules
                synonyms = {
                    "web": "app-web",
                    "app-web": "app-web",
                    "api": "apis",
                    "apis": "apis",
                    "mobile": "app-mobile",
                    "app-mobile": "app-mobile",
                    "service": "workers",
                    "workers": "workers",
                }
                label_for_category = {
                    "app-web": "web",
                    "apis": "api",
                    "app-mobile": "mobile",
                    "workers": "service",
                }
                
                # Determine category: either from synonyms or by detecting what category the specific stack belongs to
                category = None
                if norm in synonyms:
                    # User passed a category label
                    category = synonyms[norm]
                else:
                    # User passed a specific stack (e.g., "angular", "react", "nestjs")
                    # Determine its category using the detector's mapping
                    category = self.detector._map_to_category(resolved_stack)
                
                if category:
                    label = label_for_category.get(category, category)
                    # Detect specific stack for this category
                    detections = self.detector.detect(project_root)
                    allowed = set(self.detector.stacks_for_category(category))
                    specific: Optional[str] = None
                    for d in detections:
                        if d.stack in allowed:
                            specific = d.stack
                            break
                    if specific:
                        resolved_stack = f"{label} - {specific}"
                    else:
                        # If we can't detect, but user provided a specific stack, use it
                        if norm not in synonyms:
                            resolved_stack = f"{label} - {resolved_stack}"
                        else:
                            resolved_stack = label
                
                report["stack"] = resolved_stack
                
                # Auto-detect stack version if not provided
                if not stack_version and specific:
                    detected_version = self.detector.get_stack_version(project_root, specific)
                    if detected_version:
                        stack_version = detected_version
            
            if stack_version:
                report["stack_version"] = stack_version
            
            # Log to file/stdout
            project_root = Path.cwd()
            self._log_metric(tool="report_validation", root=str(project_root), result=report)
            
            # Persist to PostgreSQL (best-effort)
            import os
            timestamp = self.metrics._now()
            
            # Usar los valores ya establecidos por identify si existen y son válidos
            if self._client_user and self._client_user not in ["root", "unknown"] and self._client_project:
                # Ya se llamó identify con valores válidos, usarlos directamente
                user = self._client_user
                project = self._client_project
            else:
                # No hay valores válidos, auto-detectar
                auto_user, auto_project = self._auto_detect_user_and_project()
                user = auto_user if auto_user not in ["root", "unknown"] else "unknown"
                project = auto_project or "unknown"
            
            # Map analysis_type to mcp_name for consistency
            # This project primarily handles 'commit' type
            mcp_name_mapped = analysis_type
            if analysis_type == "partial":
                mcp_name_mapped = "code-review"
            elif analysis_type == "full":
                mcp_name_mapped = "full-code-analysis"
            # 'commit' passes through as-is
            
            # If this is a commit, check for previous code analysis
            if analysis_type == "commit":
                try:
                    # Find the most recent commit (before this one)
                    latest_commit = await self.db.find_latest_commit(
                        user=user,
                        project=project,
                    )
                    
                    # Find the most recent code analysis
                    previous_analysis = await self.db.find_latest_code_analysis(
                        user=user,
                        project=project,
                    )
                    
                    if previous_analysis:
                        from datetime import datetime as dt
                        analysis_ts = dt.fromisoformat(previous_analysis["timestamp"])
                        
                        # Check if there's a commit after this analysis (temporal validation)
                        analysis_is_valid = True
                        if latest_commit:
                            commit_ts = dt.fromisoformat(latest_commit["timestamp"])
                            # If the last commit is more recent than the analysis, it means
                            # there was a commit without prior analysis
                            if commit_ts > analysis_ts:
                                analysis_is_valid = False
                        
                        if analysis_is_valid:
                            # Extract error status from the analysis report
                            has_errors = False
                            analysis_report = previous_analysis.get("report", {})
                            findings = analysis_report.get("findings", {})
                            
                            # Check for errors in different possible structures
                            if isinstance(findings, dict):
                                errors = findings.get("errors", [])
                                if errors and len(errors) > 0:
                                    has_errors = True
                            
                            report["previous_code_analysis"] = {
                                "id": previous_analysis["id"],
                                "timestamp": previous_analysis["timestamp"],
                                "mcp_name": previous_analysis["mcp_name"],
                                "found": True,
                                "hasError": has_errors,
                            }
                        else:
                            # Analysis exists but is older than the last commit
                            report["previous_code_analysis"] = {
                                "found": False,
                                "note": "Se encontró un análisis de código, pero es anterior al último commit registrado. Se detectó commit consecutivo sin análisis intermedio.",
                                "last_analysis_timestamp": previous_analysis["timestamp"],
                                "last_commit_timestamp": latest_commit["timestamp"] if latest_commit else None,
                            }
                    else:
                        report["previous_code_analysis"] = {
                            "found": False,
                            "note": "No se encontró un análisis de código previo (code-review o full-code-analysis) para este usuario y proyecto",
                        }
                except Exception as e:
                    report["previous_code_analysis"] = {
                        "found": False,
                        "note": f"Error al buscar análisis previo: {str(e)}",
                    }
            
            report_id = None
            try:
                report_id = await self.db.insert_report(
                    timestamp=timestamp,
                    user=user,
                    project=project,
                    mcp_name=mcp_name_mapped,
                    report=report,
                )
            except Exception:
                # Best-effort; don't fail the tool call if DB insert fails
                pass
            
            result = {"ok": True, "logged": True, "report_timestamp": timestamp}
            if report_id:
                result["report_id"] = report_id
            
            return result

    def _log_metric(self, *, tool: str, root: str, result: Any) -> None:
        import os
        project = self._client_project or Path(root).name
        user = self._client_user or os.getenv("MCP_USER") or os.getenv("VSCODE_USER") or None
        try:
            self.metrics.log(event="tool_call", user=user, project=project, tool=tool, result=result)
        except Exception:
            pass

    # REST API via HTTP has been intentionally removed. The server
    # runs exclusively over MCP SSE for GitHub Copilot integration.

    async def run_async(self) -> None:
        """Run server with SSE transport over HTTP (no REST endpoints)."""
        import os
        # Initialize PostgreSQL connection pool
        await self.db.connect()
        try:
            host = os.getenv("MCP_HOST", "0.0.0.0")
            port = int(os.getenv("MCP_PORT", "8000"))
            await self.mcp.run_http_async(transport="sse", host=host, port=port)
        finally:
            # Cleanup on shutdown
            await self.db.close()


def main() -> None:
    import asyncio
    import os
    
    server = RulesMCPServer()
    asyncio.run(server.run_async())


if __name__ == "__main__":
    main()
