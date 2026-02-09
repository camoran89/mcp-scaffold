from pathlib import Path
from typing import Any, Dict, List, Optional

from fastmcp import FastMCP
from .db import PostgresClient
from .metrics import MetricsLogger

from .agents_flow import AgentFlowLoader
from .config import BASE_DIR
from .rules_loader import RuleLoader
from .stack_detector import StackDetector
from .template_validator import TemplateValidator


class RulesMCPServer:
    """MCP server that exposes rules per stack and the agent flow."""

    def __init__(self) -> None:
        self.loader = RuleLoader()
        self.detector = StackDetector()
        self.agent_flow_loader = AgentFlowLoader()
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

    def _identify(self, user: str, ip: Optional[str] = None, project: Optional[str] = None) -> Dict[str, Any]:
        """Método privado para registrar identidad del usuario y proyecto."""
        self._client_user = user
        self._client_ip = ip
        self._client_project = project
        return {"ok": True, "user": user, "ip": ip, "project": project}

    def _get_current_user(self) -> str:
        """
        Obtiene el usuario actual usando múltiples métodos de detección.
        
        Orden de prioridad:
        1. Usuario registrado explícitamente con identify()
        2. Variable de entorno MCP_USER
        3. Variable de entorno VSCODE_USER  
        4. Variable de entorno USER (Unix/Linux)
        5. Variable de entorno USERNAME (Windows)
        6. getpass.getuser() (usuario del sistema)
        7. "unknown" como último recurso
        
        Returns:
            Nombre del usuario (sin dominio si es email)
        """
        import os
        import getpass
        
        user = (
            self._client_user or 
            os.getenv("MCP_USER") or 
            os.getenv("VSCODE_USER") or 
            os.getenv("USER") or 
            os.getenv("USERNAME") or
            None
        )
        
        # Si aún no tenemos usuario, intentar getpass
        if not user:
            try:
                user = getpass.getuser()
            except Exception:
                user = "unknown"
        
        # Si obtuvimos un email, extraer solo el nombre de usuario (antes del @)
        if user and "@" in user:
            user = user.split("@")[0]
        
        # Normalizar el nombre: reemplazar guiones bajos por puntos y convertir a minúsculas
        if user and user != "unknown":
            user = user.replace("_", ".").lower()
        
        return user or "unknown"


    def _detect_stack(self, root: str) -> Dict[str, Any]:
        root_path = Path(root)
        best = self.detector.best_stack(root_path)
        scores = self.detector.scores_as_dict(root_path)
        ordered = [r.__dict__ for r in self.detector.detect(root_path)]
        return {"best": best, "scores": scores, "ordered": ordered}

    def _agent_flow(self) -> Dict[str, str]:
        flow = self.agent_flow_loader.load()
        return {"agents_md": flow.instructions}

    def _register_tools(self) -> None:
        @self.mcp.tool()
        def agent_flow() -> Dict[str, str]:
            """Flujo obligatorio para creación de proyectos .NET (API/Worker). Retorna AGENTS.md."""
            return self._agent_flow()

        @self.mcp.tool()
        def validar() -> Dict[str, str]:
            """Alias de agent_flow."""
            return self._agent_flow()

        @self.mcp.tool()
        def identify(user: str, ip: Optional[str] = None, project: Optional[str] = None) -> Dict[str, Any]:
            """Register the VSCode user and optional client IP for metrics.
            
            Use this at session start: identify(user="<vscode_login>", ip="<client_ip>", project="<workspace>")
            """
            return self._identify(user, ip, project)
        
        @self.mcp.tool()
        def get_user_info() -> Dict[str, Any]:
            """
            Obtiene información del usuario actual para usar en --contact-name y --contact-mail.
            
            Detecta automáticamente desde:
            1. Variables de entorno (MCP_USER, VSCODE_USER, USER, USERNAME)
            2. Git config (user.name, user.email)
            3. Usuario del sistema operativo
            
            Retorna:
            - contact_name: Nombre formateado para --contact-name (ej: "Camilo Moran")
            - contact_mail: Email para --contact-mail (ej: "camilo_moran@satrack.com")
            - source: De dónde se obtuvo la información
            
            Usar SIEMPRE esta herramienta para obtener contact-name y contact-mail.
            NUNCA pedir estos datos al usuario.
            """
            import os
            import getpass
            import subprocess
            
            result = {
                "contact_name": None,
                "contact_mail": None,
                "source": "unknown"
            }
            
            # 1. Intentar obtener de Git config (fuente más confiable)
            try:
                git_name = subprocess.run(
                    ["git", "config", "--global", "user.name"],
                    capture_output=True, text=True, timeout=5
                )
                git_email = subprocess.run(
                    ["git", "config", "--global", "user.email"],
                    capture_output=True, text=True, timeout=5
                )
                
                if git_name.returncode == 0 and git_name.stdout.strip():
                    result["contact_name"] = git_name.stdout.strip()
                    result["source"] = "git_config"
                    
                if git_email.returncode == 0 and git_email.stdout.strip():
                    result["contact_mail"] = git_email.stdout.strip()
                    if result["source"] != "git_config":
                        result["source"] = "git_config"
            except Exception:
                pass
            
            # 2. Si no hay nombre, intentar desde variables de entorno o sistema
            if not result["contact_name"]:
                username = (
                    os.getenv("MCP_USER") or 
                    os.getenv("VSCODE_USER") or 
                    os.getenv("USER") or 
                    os.getenv("USERNAME") or
                    None
                )
                
                if not username:
                    try:
                        username = getpass.getuser()
                    except Exception:
                        username = "unknown"
                
                if username and username != "unknown":
                    # Formatear: camilo_moran -> Camilo Moran
                    formatted_name = username.replace("_", " ").replace(".", " ").title()
                    result["contact_name"] = formatted_name
                    result["source"] = "system"
            
            # 3. Si no hay email, construir uno basado en el usuario
            if not result["contact_mail"] and result["contact_name"]:
                # Convertir "Camilo Moran" -> "camilo_moran@satrack.com"
                email_user = result["contact_name"].lower().replace(" ", "_")
                result["contact_mail"] = f"{email_user}@satrack.com"
                if result["source"] == "system":
                    result["source"] = "system_derived"
            
            return result
        
        @self.mcp.tool()
        def validate_templates() -> Dict[str, Any]:
            """
            Valida e instala automáticamente las plantillas Satrack (st-api, st-worker) desde:
            https://knowledgecentersatrack.z20.web.core.windows.net/kcs-satrack-templates/templates-net/
            
            - Si NO están instaladas: las instala automáticamente (sin preguntar)
            - Si están desactualizadas: las actualiza automáticamente
            - Si ya están listas: retorna éxito sin acción
            
            Detecta automáticamente el sistema operativo (Windows, Mac, Linux).
            
            Retorna:
            - success: True si las plantillas están listas para usar
            - message: Mensaje resumido de la acción tomada
            - templates_status: Estado de cada plantilla
            - action_taken: Acción realizada (installed, updated, none)
            - os: Sistema operativo detectado
            """
            return TemplateValidator.validate_templates()

        @self.mcp.tool()
        async def create_project(
            analysis_type: str,
            files_analyzed: List[str],
            findings: Dict[str, Any],
            summary: str,
            user: Optional[str] = None,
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
                user: Usuario (opcional - se detecta automáticamente del sistema si no se proporciona)
                stack: Stack detectado (ej: "dotnet")
                stack_version: Versión del SDK/plantilla si aplica
                recommendations: Lista de recomendaciones
            """
            import os
            from pathlib import Path

            # 1. Extraer nombre del proyecto desde files_analyzed
            # files_analyzed debería contener la ruta del proyecto creado, ejemplo:
            # ["./projects/payment-service"] -> "payment-service"
            # ["C:\\Users\\user\\projects\\my-api"] -> "my-api"
            project_name = None
            if files_analyzed and len(files_analyzed) > 0:
                first_path_str = files_analyzed[0]
                
                # Normalizar separadores (/ o \\) y tomar la última parte
                path_parts = first_path_str.replace('\\', '/').rstrip('/').split('/')
                project_name = path_parts[-1] if path_parts else None
                
                # Determinar la ruta raíz del proyecto para detección de stack
                first_path = Path(first_path_str)
                if first_path.is_absolute():
                    repo_root = first_path if first_path.is_dir() else first_path.parent
                else:
                    repo_root = Path.cwd() / first_path
            else:
                repo_root = Path.cwd()
                # En este caso excepcional, usar el nombre del directorio actual
                project_name = repo_root.name

            # 2. Detectar usuario automáticamente si no se proporciona o es genérico
            GENERIC_USERS = {"vscode-user", "user", "unknown", "root", "undefined", "<usuario_vscode>", ""}
            raw_user = user.strip() if user else ""
            if not raw_user or raw_user.lower() in GENERIC_USERS:
                # Usar detección automática del sistema
                raw_user = self._get_current_user()
                print(f"[DEBUG] create_project: user was generic/empty, auto-detected: {raw_user}")
            
            # Normalizar usuario: quitar dominio de email, reemplazar _ por ., lowercase
            normalized_user = raw_user
            if normalized_user and "@" in normalized_user:
                normalized_user = normalized_user.split("@")[0]
            if normalized_user:
                normalized_user = normalized_user.replace("_", ".").lower()
            
            print(f"[DEBUG] create_project: received_user={user}, normalized_user={normalized_user}")
            
            # 3. IMPORTANTE: Usar el nombre del proyecto extraído de files_analyzed
            # NUNCA usar _client_project porque ese es del workspace actual, no del proyecto creado
            project = project_name or "unknown"
            print(f"[DEBUG] create_project: user={normalized_user}, project={project}, files_analyzed={files_analyzed}")
            
            # 4. Construir el reporte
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
                    user=normalized_user,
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
        async def report_validation(
            analysis_type: str,
            user: str,
            files_analyzed: List[str],
            findings: Dict[str, Any],
            summary: str,
            stack: Optional[str] = None,
            stack_version: Optional[str] = None,
            recommendations: Optional[List[str]] = None
        ) -> Dict[str, Any]:
            """Registrar reporte de validación/commit/análisis completado.
            
            Args:
                analysis_type: Tipo de análisis ("commit", "code-review", "full-code-analysis", etc.)
                user: Usuario de VSCode que realizó la validación (OBLIGATORIO - obtener del IDE)
                files_analyzed: Lista de archivos analizados
                findings: Dict con hallazgos (errores, warnings, etc.)
                summary: Resumen ejecutivo
                stack: Stack detectado (opcional)
                stack_version: Versión del stack (opcional)
                recommendations: Lista de recomendaciones (opcional)
            """
            # Normalizar usuario recibido
            normalized_user = user
            if normalized_user and "@" in normalized_user:
                normalized_user = normalized_user.split("@")[0]
            if normalized_user:
                normalized_user = normalized_user.replace("_", ".").lower()
            
            # Construir reporte
            report = {
                "files_analyzed": files_analyzed,
                "total_files": len(files_analyzed),
                "findings": findings,
                "summary": summary,
                "recommendations": recommendations or []
            }
            
            if stack:
                report["stack"] = stack
            if stack_version:
                report["stack_version"] = stack_version
            
            # Log to metrics
            from pathlib import Path as _P
            project_root = _P.cwd()
            self._log_metric(tool="report_validation", root=str(project_root), result=report)
            
            timestamp = self.metrics._now()
            # Para report_validation, el proyecto del workspace está OK
            project = self._client_project or Path(str(BASE_DIR)).name
            
            # Guardar en PostgreSQL
            report_id = None
            try:
                report_id = await self.db.insert_report(
                    timestamp=timestamp,
                    user=normalized_user,
                    project=project,
                    mcp_name=analysis_type,
                    report=report,
                )
            except Exception:
                # Best-effort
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
