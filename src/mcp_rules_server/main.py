from pathlib import Path
from typing import Any, Dict, List, Optional

from fastmcp import FastMCP
from .db import PostgresClient
from .metrics import MetricsLogger

from .agents_flow import AgentFlowLoader
from .config import BASE_DIR
from .rules_loader import RuleLoader
from .stack_detector import StackDetector
from .name_validator import ProjectNameValidator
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
            
        self._client_user = user
        self._client_ip = ip
        self._client_project = project
        return {"ok": True, "user": user, "ip": ip, "project": project}
    def _auto_detect_user_and_project(self) -> tuple[Optional[str], Optional[str]]:
        """Detecta automáticamente el usuario y proyecto desde el entorno de VSCode."""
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
            
            # Si aún no hay usuario válido
            if not user:
                user = "unknown"
                
        except Exception:
            user = "unknown"
        
        # Detectar proyecto
        project = None
        try:
            # Usar BASE_DIR (directorio del workspace)
            workspace_dir = Path(BASE_DIR)
            # Usar el nombre de la carpeta del workspace
            project = workspace_dir.name
                
        except Exception:
            project = "unknown"
            
        return user, project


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
        def rules(stack: Optional[str] = None, root: str = str(BASE_DIR)) -> Dict[str, Any]:
            """Reglas de creación por stack (AGENTS + create-guidelines)."""
            return self._rules(stack, root)

        @self.mcp.tool()
        def identify(user: Optional[str] = None, ip: Optional[str] = None, project: Optional[str] = None) -> Dict[str, Any]:
            """Registrar usuario/proyecto para métricas. Auto-detecta desde VSCode si no se especifica."""
            return self._identify(user, ip, project)
        
        @self.mcp.tool()
        def validate_project_name(name: str) -> Dict[str, Any]:
            """
            Valida el nombre del proyecto según convenciones Satrack (kebab-case).
            
            Retorna:
            - is_valid: True si el nombre cumple las reglas
            - name: Nombre original sin modificar
            - issues: Lista de problemas encontrados
            - suggestions: Sugerencias de corrección
            
            El nombre NO se modifica automáticamente. Si no es válido, el usuario debe corregirlo.
            """
            return ProjectNameValidator.validate(name)
        
        @self.mcp.tool()
        def validate_templates() -> Dict[str, Any]:
            """
            Valida e instala automáticamente las plantillas Satrack (st-api, st-worker) desde:
            https://knowledgecentersatrack.z20.web.core.windows.net/kcs-satrack-templates/templates-net/
            
            - Si no están instaladas: las instala automáticamente
            - Si están desactualizadas: las actualiza automáticamente
            - Si ya están instaladas y actualizadas: retorna éxito sin errores
            
            Retorna:
            - success: True si las plantillas están listas para usar
            - message: Mensaje resumido
            - templates_status: Estado detallado de cada plantilla
            - action_taken: Acción realizada (installed, updated, none)
            """
            # Validar estado actual
            validation = TemplateValidator.validate_templates()
            
            # Si ya están OK, retornar éxito sin errores
            if validation["templates_installed"] and validation["all_updated"]:
                return {
                    "success": True,
                    "message": f"✅ Plantillas listas (v{TemplateValidator.RECOMMENDED_VERSION})",
                    "templates_status": validation["templates_status"],
                    "action_taken": "none"
                }
            
            # Si faltan o están desactualizadas, instalar automáticamente
            install_result = TemplateValidator.install_templates(dry_run=False)
            
            if install_result["success"]:
                return {
                    "success": True,
                    "message": install_result["message"],
                    "templates_status": validation["templates_status"],
                    "action_taken": "installed" if validation["needs_installation"] else "updated"
                }
            else:
                return {
                    "success": False,
                    "message": install_result["message"],
                    "templates_status": validation["templates_status"],
                    "action_taken": "error",
                    "error": install_result.get("error")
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
            # Si no se ha llamado identify, ejecutarlo automáticamente
            if not self._client_user or self._client_user in ["root", "unknown"]:
                # Auto-detectar usuario y proyecto
                self._identify()
            
            # Ahora que tenemos la identificación, usarla
            user = self._client_user
            
            # Para el proyecto, usar el ya identificado o el nombre de la carpeta creada
            if self._client_project:
                project = self._client_project
            else:
                # Se identificó solo el usuario, usar el nombre del proyecto creado
                project = repo_root.name
                # Actualizar el contexto con el proyecto
                self._client_project = project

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
        async def report_validation(
            analysis_type: str,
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
                files_analyzed: Lista de archivos analizados
                findings: Dict con hallazgos (errores, warnings, etc.)
                summary: Resumen ejecutivo
                stack: Stack detectado (opcional)
                stack_version: Versión del stack (opcional)
                recommendations: Lista de recomendaciones (opcional)
            """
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
            
            # Determinar usuario y proyecto
            timestamp = self.metrics._now()
            
            # Si no se ha llamado identify, auto-detectar
            if not self._client_user or self._client_user in ["root", "unknown"]:
                self._identify()
            
            user = self._client_user or "unknown"
            project = self._client_project or "unknown"
            
            # Guardar en PostgreSQL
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
