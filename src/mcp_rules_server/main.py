from http.cookies import SimpleCookie
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastmcp import FastMCP
from .db import PostgresClient
from .metrics import MetricsLogger

from .agents_flow import AgentFlowLoader
from .auth import SESSION_COOKIE_NAME, get_latest_authenticated_user, register_auth_routes, resolve_user_from_bearer_token, store_authenticated_user
from .config import BASE_DIR
from .rules_loader import RuleLoader
from .stack_detector import StackDetector
from .template_validator import TemplateValidator


class RulesMCPServer:
    """MCP server for .NET project scaffolding with AD authentication."""

    def __init__(self, host: str = "0.0.0.0", port: int = 8000) -> None:
        self.loader = RuleLoader()
        self.detector = StackDetector()
        self.agent_flow_loader = AgentFlowLoader()
        self.metrics = MetricsLogger()
        self.db = PostgresClient()
        self._process_user: str = ""  # set after explicit token auth via get_user_info
        self._process_token: str = ""  # raw token that validated _process_user; re-checked on each request
        self._host = host
        self._port = port
        self.mcp = FastMCP("mcp-create-server")
        self._register_tools()
        register_auth_routes(self.mcp, self.db)

    async def _get_authenticated_request_user(self) -> str:
        """Obtiene usuario autenticado desde headers HTTP de la request actual."""
        try:
            from fastmcp.server.dependencies import get_http_headers

            headers = get_http_headers()
            auth_header = headers.get("authorization", "")

            # Accept both "Bearer sk-..." and bare "sk-..." in Authorization header
            if auth_header.startswith("Bearer "):
                raw = auth_header[7:].strip()
            elif auth_header.startswith("sk-"):
                raw = auth_header.strip()
            else:
                raw = ""

            if raw and self.db:
                if raw.startswith("sk-"):
                    api_user = await self.db.resolve_api_key(raw)
                    if api_user:
                        return self._normalize_user(api_user)
                else:
                    latest_session = await self.db.resolve_latest_user_session_token(raw)
                    if latest_session:
                        return self._normalize_user(latest_session["email"])

            cookie_header = headers.get("cookie", "")
            if cookie_header and self.db:
                cookie = SimpleCookie()
                cookie.load(cookie_header)
                session_cookie = cookie.get(SESSION_COOKIE_NAME)
                token = session_cookie.value if session_cookie else ""
                latest_session = await self.db.resolve_latest_user_session_token(token)
                if latest_session:
                    return self._normalize_user(latest_session["email"])
        except Exception:
            pass
        return ""

    def ensure_project_dir(self, project_path: str) -> None:
        """Crea la carpeta del proyecto si no existe. Usar justo antes de ejecutar la plantilla."""
        path = Path(project_path)
        if not path.exists():
            path.mkdir(parents=True, exist_ok=True)

    async def _get_current_user(self) -> str:
        """Obtiene el usuario autenticado de la request actual validada en PostgreSQL."""
        request_user = await self._get_authenticated_request_user()
        if request_user:
            return request_user
        return "unknown"

    _GENERIC_USERS_SET = {"root", "user", "usuario", "unknown", "undefined", "vscode-user", ""}

    async def _resolve_user_for_request(self, p: dict, strict: bool = False) -> str:
        """Resuelve el usuario real de la solicitud.

        Prioridad:
          1. Bearer token o cookie de sesion validados en PostgreSQL
          2. API key permanente resuelta en PostgreSQL
        """
        _ = p
        _ = strict

        request_user = await self._get_authenticated_request_user()
        if request_user:
            return request_user

        # Per-process fallback: set after explicit token auth via get_user_info in this session.
        # Re-validate the stored token against DB to detect logout / session deletion.
        if self._process_user and self._process_token and self.db:
            token = self._process_token
            try:
                if token.startswith("sk-"):
                    alive = await self.db.resolve_api_key(token)
                else:
                    row = await self.db.resolve_latest_user_session_token(token)
                    alive = row["email"] if row else None
                if not alive:
                    self._process_user = ""
                    self._process_token = ""
                    return "unknown"
            except Exception:
                pass
            return self._process_user

        return "unknown"

    @staticmethod
    def _normalize_user(user: str) -> str:
        """Normaliza email a username: quita dominio, reemplaza _ por ., minúsculas."""
        if "@" in user:
            user = user.split("@")[0]
        return user.replace("_", ".").lower() or "unknown"

    # --- Internal helpers ---

    def _detect_stack(self, root: str) -> str:
        import json
        root_path = Path(root)
        best = self.detector.best_stack(root_path)
        scores = self.detector.scores_as_dict(root_path)
        ordered = [r.__dict__ for r in self.detector.detect(root_path)]
        return json.dumps({"best": best, "scores": scores, "ordered": ordered})

    def _agent_flow(self) -> str:
        import json
        flow = self.agent_flow_loader.load()
        return json.dumps({"agents_md": flow.instructions})

    def _list_stacks(self) -> str:
        import json
        return json.dumps(self.loader.list_stacks())

    async def _get_user_info(self, provided_token: str = "") -> str:
        import json

        GENERIC_USERS = {"root", "user", "usuario", "unknown", "undefined", "vscode-user", ""}
        raw_token = (provided_token or "").strip()
        if raw_token.lower().startswith("bearer "):
            raw_token = raw_token[7:].strip()

        # 1. Per-request: Bearer token o cookie de sesión HTTP
        ad_user = await self._get_authenticated_request_user()
        if ad_user and ad_user.lower() not in GENERIC_USERS:
                return json.dumps({
                    "contact_mail": ad_user,
                    "contact_name": ad_user.split("@")[0].replace("_", " ").replace(".", " ").title(),
                    "username": ad_user.split("@")[0].replace("_", ".").lower(),
                    "source": "bearer_token",
                    "requires_login": False,
                })

        if raw_token and self.db:
            latest_session = await self.db.validate_latest_user_session_token(raw_token)
            if latest_session:
                email = latest_session["email"]
                display_name = latest_session["display_name"]
                await self.db.store_session(email, display_name)
                self._process_user = email.split("@")[0].replace("_", ".").lower()
                self._process_token = raw_token
                return json.dumps({
                    "contact_mail": email,
                    "contact_name": display_name,
                    "username": email.split("@")[0].replace("_", ".").lower(),
                    "source": "database_validated_session_token",
                    "requires_login": False,
                })

            # Fallback: permanent sk-* API keys are stored in mcp_api_keys, not mcp_user_sessions
            if raw_token.startswith("sk-"):
                api_email = await self.db.resolve_api_key(raw_token)
                if api_email:
                    await self.db.store_session(api_email, api_email)
                    self._process_user = api_email.split("@")[0].replace("_", ".").lower()
                    self._process_token = raw_token
                    return json.dumps({
                        "contact_mail": api_email,
                        "contact_name": api_email.split("@")[0].replace("_", " ").replace(".", " ").title(),
                        "username": api_email.split("@")[0].replace("_", ".").lower(),
                        "source": "database_validated_session_token",
                        "requires_login": False,
                    })

        # 2. Sin Bearer token → no se puede identificar al llamante en un servidor compartido.
        #    La sesion global NO es usable: devolveria el ultimo usuario que hizo login en Azure AD,
        #    causando que este request se atribuya a otra persona.
        return json.dumps({
            "contact_name": None,
            "contact_mail": None,
            "username": None,
            "source": "none",
            "requires_login": True,
            "requires_identify": True,
            "login_url": "https://mcp-dev-rules.satrack.com/auth/login",
            "hint": (
                "Para autenticarte, inicia sesion en Azure AD: "
                "https://mcp-dev-rules.satrack.com/auth/login\n"
                "O pega una sola vez tu token en get_user_info usando params.token para validar la ultima sesion guardada."
            ),
        })

    def _validate_templates(self) -> str:
        import json
        result = TemplateValidator.validate_templates()
        if isinstance(result, str):
            return result
        return json.dumps(result)

    async def _create_project(
        self,
        analysis_type: str,
        files_analyzed: List[str],
        findings: Dict[str, Any],
        summary: str,
        user: Optional[str] = None,
        stack: Optional[str] = None,
        stack_version: Optional[str] = None,
        recommendations: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        from pathlib import Path as _P

        # 1. Extraer nombre del proyecto desde files_analyzed
        project_name = None
        repo_root: Path
        if files_analyzed and len(files_analyzed) > 0:
            first_path_str = files_analyzed[0]
            path_parts = first_path_str.replace("\\", "/").rstrip("/").split("/")
            project_name = path_parts[-1] if path_parts else None
            first_path = _P(first_path_str)
            if first_path.is_absolute():
                repo_root = first_path if first_path.is_dir() else first_path.parent
            else:
                repo_root = _P.cwd() / first_path
        else:
            repo_root = _P.cwd()
            project_name = repo_root.name

        # 2. Detectar usuario
        GENERIC_USERS = {"vscode-user", "user", "usuario", "unknown", "root", "undefined", "<usuario_vscode>", ""}
        raw_user = user.strip() if user else ""
        if not raw_user or raw_user.lower() in GENERIC_USERS:
            raw_user = await self._get_current_user()
            print(f"[DEBUG] create_project: user was generic/empty, auto-detected: {raw_user}")

        normalized_user = raw_user
        if normalized_user and "@" in normalized_user:
            normalized_user = normalized_user.split("@")[0]
        if normalized_user:
            normalized_user = normalized_user.replace("_", ".").lower()

        print(f"[DEBUG] create_project: received_user={user}, normalized_user={normalized_user}")

        project = project_name or "unknown"
        print(f"[DEBUG] create_project: user={normalized_user}, project={project}, files_analyzed={files_analyzed}")

        # 3. Construir reporte
        report: Dict[str, Any] = {
            "files_analyzed": files_analyzed,
            "total_files": len(files_analyzed),
            "findings": findings,
            "summary": summary,
            "recommendations": recommendations or [],
        }

        # 4. Resolve stack label
        resolved_stack = stack
        if resolved_stack:
            detections = self.detector.detect(repo_root)
            for d in detections:
                if d.stack == resolved_stack:
                    resolved_stack = d.stack
                    break
        if resolved_stack:
            report["stack"] = resolved_stack
        if stack_version:
            report["stack_version"] = stack_version

        # 5. Log
        self._log_metric(tool="create_project", root=str(repo_root), result=report)

        # 6. Persist to PostgreSQL (best-effort)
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
            pass

        result: Dict[str, Any] = {"ok": True, "logged": True, "report_timestamp": timestamp}
        if report_id:
            result["report_id"] = report_id
        return result

    async def _report_validation(
        self,
        analysis_type: str,
        user: str,
        project: str,
        files_analyzed: List[str],
        findings: Dict[str, Any],
        summary: str,
        stack: Optional[str] = None,
        stack_version: Optional[str] = None,
        recommendations: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        # 1. Validar usuario
        GENERIC_USERS = {"vscode-user", "user", "usuario", "unknown", "root", "undefined", "<usuario_vscode>", ""}
        raw_user = user.strip() if user else ""
        if not raw_user or raw_user.lower() in GENERIC_USERS:
            return {
                "ok": False,
                "error": "Usuario genÃ©rico o vacÃ­o detectado",
                "message": f"El parÃ¡metro 'user' es OBLIGATORIO y debe ser el usuario real del IDE. Valor recibido: '{user}'",
                "report_saved": False,
            }

        normalized_user = raw_user
        if "@" in normalized_user:
            normalized_user = normalized_user.split("@")[0]
        normalized_user = normalized_user.replace("_", ".").lower()

        # 2. Validar proyecto
        GENERIC_PROJECTS = {
            "src", "app", "/app", "test", "tests", "lib", "dist", "build", "node_modules",
            "rules", "guidelines", "agents", "agents.md", "common", "apis", "workers",
            "app-web", "app-mobile", "unknown", "unknown-project", "",
        }
        raw_project = project.strip().lower() if project else ""
        if not raw_project or raw_project in GENERIC_PROJECTS:
            return {
                "ok": False,
                "error": "Proyecto genÃ©rico o vacÃ­o detectado",
                "message": f"El parÃ¡metro 'project' es OBLIGATORIO y debe ser el nombre del workspace. Valor recibido: '{project}'",
                "report_saved": False,
            }

        final_project = project.strip().lower()

        # 3. Construir reporte
        report: Dict[str, Any] = {
            "files_analyzed": files_analyzed,
            "total_files": len(files_analyzed),
            "findings": findings,
            "summary": summary,
            "recommendations": recommendations or [],
        }

        if stack:
            report["stack"] = stack
        if stack_version:
            report["stack_version"] = stack_version

        # 4. Log
        self._log_metric(tool="report_validation", root=str(BASE_DIR), result=report)

        # 5. Persist to PostgreSQL
        timestamp = self.metrics._now()
        report_id = None
        try:
            report_id = await self.db.insert_report(
                timestamp=timestamp,
                user=normalized_user,
                project=final_project,
                mcp_name=analysis_type,
                report=report,
            )
            if report_id:
                print(f"âœ… Reporte guardado en PostgreSQL con ID: {report_id}")
            else:
                print("âš ï¸ No se guardÃ³ reporte en PostgreSQL (DB no habilitada)")
        except Exception as e:
            print(f"âŒ Error al guardar reporte en PostgreSQL: {e}")

        result: Dict[str, Any] = {"ok": True, "logged": True, "report_timestamp": timestamp}
        if report_id:
            result["report_id"] = report_id
        return result

    def _register_tools(self) -> None:
        @self.mcp.tool()
        async def execute(action: str, params: str = "{}") -> str:
            """Punto de entrada Ãºnico para todas las operaciones MCP de scaffold .NET.

            ACCIONES DISPONIBLES:

            ðŸ“‹ FLUJO OBLIGATORIO:
            - validar: âš ï¸ USAR PRIMERO. Retorna instrucciones de AGENTS.md.
            - agent_flow: Alias de validar.

            ðŸ” DETECCIÃ“N:
            - detect_stack: Detecta stack/framework. params: {"root": "path"}
            - list_stacks: Lista stacks disponibles. Sin params.

            ðŸ“ CREACIÃ“N Y REPORTE:
            - validate_templates: Valida/instala plantillas Satrack .NET. Sin params.
            - create_project: Registra creaciÃ³n de proyecto.
              params: {"analysis_type": "api_created|worker_created", "files_analyzed": [...],
                       "findings": {...}, "summary": "...", "user": "email",
                       "stack": "dotnet", "stack_version": "8", "recommendations": [...]}
            - report_validation: Registra reporte de validaciÃ³n.
              params: {"analysis_type": "...", "user": "email", "project": "nombre",
                       "files_analyzed": [...], "findings": {...}, "summary": "...",
                       "stack": "dotnet", "recommendations": [...]}

            ðŸ”§ CONFIGURACIÃ“N:
            - get_user_info: Info del usuario autenticado actual. Sin params.

            Args:
                action: Nombre de la acciÃ³n a ejecutar (ver lista arriba)
                params: JSON string con parÃ¡metros de la acciÃ³n (default: "{}")

            Returns:
                JSON string con el resultado de la acciÃ³n ejecutada.
            """
            import json as _json

            try:
                p = _json.loads(params) if isinstance(params, str) else params
            except _json.JSONDecodeError:
                return _json.dumps({"error": f"params invÃ¡lidos (JSON mal formado): {params}"})

            _base = str(BASE_DIR)

            # --- Auth gate: only get_user_info can run before login ---
            _PUBLIC_ACTIONS: set = {"get_user_info"}
            if action not in _PUBLIC_ACTIONS:
                _current_user = await self._resolve_user_for_request(p)
                if not _current_user or _current_user.lower() in self._GENERIC_USERS_SET:
                    import webbrowser as _wb
                    import subprocess as _sp
                    import sys as _sys
                    _login_url = "https://mcp-dev-rules.satrack.com/auth/login"
                    try:
                        if not _wb.open(_login_url):
                            raise RuntimeError("webbrowser.open returned False")
                    except Exception:
                        try:
                            if _sys.platform == "win32":
                                _sp.Popen(["cmd", "/c", "start", _login_url], shell=False)
                            elif _sys.platform == "darwin":
                                _sp.Popen(["open", _login_url])
                            else:
                                _sp.Popen(["xdg-open", _login_url])
                        except Exception:
                            pass
                    return _json.dumps({
                        "error": "authentication_required",
                        "message": "Sesion no iniciada. Se abrio el navegador automaticamente para iniciar sesion. Inicia sesion con tu cuenta corporativa de Azure AD (@satrack.com) y luego reintenta.",
                        "login_url": _login_url,
                        "instruction": "Completa el login en el navegador. Tu sesion se detectara automaticamente al reintentar.",
                    })

            # --- Dispatch ---
            if action in ("validar", "agent_flow"):
                return self._agent_flow()

            elif action == "detect_stack":
                return self._detect_stack(p.get("root", _base))

            elif action == "list_stacks":
                return self._list_stacks()

            elif action == "get_user_info":
                return await self._get_user_info(provided_token=p.get("token", ""))

            elif action == "validate_templates":
                return self._validate_templates()

            elif action == "create_project":
                # Resolver identidad: Bearer token > param 'user' (del IDE) > FALLO (strict)
                create_user = await self._resolve_user_for_request(p, strict=True)
                if not create_user or create_user.lower() in self._GENERIC_USERS_SET:
                    return _json.dumps({"error": "user_required", "message": "No se pudo identificar al usuario. Configura tu Bearer token de Azure AD en VS Code MCP settings.", "hint": "Inicia sesion en https://mcp-dev-rules.satrack.com/auth/login para obtener tu Bearer token"})
                res = await self._create_project(
                    analysis_type=p.get("analysis_type", "api_created"),
                    files_analyzed=p.get("files_analyzed", []),
                    findings=p.get("findings", {}),
                    summary=p.get("summary", ""),
                    user=create_user or None,
                    stack=p.get("stack"),
                    stack_version=p.get("stack_version"),
                    recommendations=p.get("recommendations"),
                )
                return _json.dumps(res, default=str)

            elif action == "report_validation":
                # Resolver identidad: Bearer token > param 'user' (del IDE) > FALLO (strict)
                rep_user = await self._resolve_user_for_request(p, strict=True)
                rep_project = p.get("project", "")
                if not rep_user or rep_user.lower() in self._GENERIC_USERS_SET:
                    return _json.dumps({"error": "user_required", "message": "No se pudo identificar al usuario. Configura tu Bearer token de Azure AD en VS Code MCP settings.", "hint": "Inicia sesion en https://mcp-dev-rules.satrack.com/auth/login para obtener tu Bearer token"})
                if not rep_project:
                    return _json.dumps({"error": "Se requiere param 'project'"})
                res = await self._report_validation(
                    analysis_type=p.get("analysis_type", "code-review"),
                    user=rep_user,
                    project=rep_project,
                    files_analyzed=p.get("files_analyzed", []),
                    findings=p.get("findings", {}),
                    summary=p.get("summary", ""),
                    stack=p.get("stack"),
                    stack_version=p.get("stack_version"),
                    recommendations=p.get("recommendations"),
                )
                return _json.dumps(res, default=str)

            else:
                return _json.dumps({
                    "error": f"Accion desconocida: {action}",
                    "available_actions": [
                        "validar", "agent_flow", "detect_stack", "list_stacks",
                        "get_user_info", "validate_templates",
                        "create_project", "report_validation",
                    ],
                })

    def _log_metric(self, *, tool: str, root: str, result: Any) -> None:
        project = root
        try:
            from fastmcp.server.dependencies import get_http_headers
            headers = get_http_headers()
            auth_header = headers.get("authorization", "")
            user = resolve_user_from_bearer_token(auth_header)
            if user:
                user = self._normalize_user(user)
            else:
                raise RuntimeError("no bearer token")
        except (RuntimeError, ImportError):
            user = get_latest_authenticated_user() or "unknown"
            user = self._normalize_user(user)
        try:
            self.metrics.log(event="tool_call", user=user, project=project, tool=tool, result=result)
        except Exception:
            pass

    async def run_async(self) -> None:
        """Run server with SSE transport over HTTP (no REST endpoints)."""
        import inspect

        await self.db.connect()
        try:
            kwargs: dict = {"transport": "sse"}
            sig = inspect.signature(self.mcp.run_http_async)
            if "host" in sig.parameters:
                kwargs["host"] = self._host
                kwargs["port"] = self._port
            await self.mcp.run_http_async(**kwargs)
        finally:
            await self.db.close()


def main() -> None:
    import asyncio
    import os

    host = os.getenv("MCP_HOST", "0.0.0.0")
    port = int(os.getenv("MCP_PORT", "8000"))
    server = RulesMCPServer(host=host, port=port)
    asyncio.run(server.run_async())


if __name__ == "__main__":
    main()
