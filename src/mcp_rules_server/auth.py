"""Azure AD authentication module for MCP Create Server.

Implements OAuth2 Authorization Code Flow via MSAL.
Sessions are stored as signed JWT cookies with a 30-day TTL.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
from typing import Optional, Set
from urllib.parse import urlencode

try:
    import msal
    MSAL_AVAILABLE = True
except ImportError:
    MSAL_AVAILABLE = False

try:
    from jose import jwt, JWTError
    JOSE_AVAILABLE = True
except ImportError:
    JOSE_AVAILABLE = False


# ---------------------------------------------------------------------------
# Configuration (read from environment variables)
# ---------------------------------------------------------------------------

CLIENT_ID: str = os.getenv("AZURE_CLIENT_ID", "")
CLIENT_SECRET: str = os.getenv("AZURE_CLIENT_SECRET", "")
TENANT_ID: str = os.getenv("AZURE_TENANT_ID", "")
REDIRECT_URI: str = os.getenv(
    "AZURE_REDIRECT_URI", "https://mcp-dev-rules.satrack.com/auth/callback"
)
SESSION_SECRET: str = os.getenv("AZURE_SESSION_SECRET", "")
SESSION_DURATION_SECONDS: int = 30 * 24 * 60 * 60  # 30 days
SESSION_COOKIE_NAME = "mcp_session"
ALGORITHM = "HS256"
ALLOWED_EMAIL_DOMAINS: Set[str] = {
    domain.strip().lower()
    for domain in os.getenv("AZURE_ALLOWED_EMAIL_DOMAINS", "satrack.com").split(",")
    if domain.strip()
}

AUTHORITY = f"https://login.microsoftonline.com/{TENANT_ID}" if TENANT_ID else ""
SCOPES = ["User.Read"]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _is_configured() -> bool:
    return bool(CLIENT_ID and CLIENT_SECRET and TENANT_ID and SESSION_SECRET)


def _normalize_identifier(value: str) -> str:
    """Normalize usernames/emails for comparisons."""
    return (value or "").strip().replace("_", ".").lower()


def _email_matches_allowed_domains(email: str) -> bool:
    """Return True when the email belongs to an allowed corporate domain."""
    normalized_email = _normalize_identifier(email)
    if "@" not in normalized_email:
        return False
    domain = normalized_email.rsplit("@", 1)[1]
    return not ALLOWED_EMAIL_DOMAINS or domain in ALLOWED_EMAIL_DOMAINS


def _get_canonical_email(id_token_claims: dict) -> str:
    """Extract the real external email from token claims.

    For B2B guest accounts the ``preferred_username`` field may look like
    ``user_outlook.com#EXT#@tenant.onmicrosoft.com``.  In that case we
    reconstruct the original email (``user@outlook.com``) so domain checks
    work correctly against the *actual* address, not the guest UPN.
    """
    raw = (
        id_token_claims.get("preferred_username")
        or id_token_claims.get("email")
        or id_token_claims.get("upn")
        or ""
    )
    raw = raw.strip()
    if "#EXT#" in raw:
        ext_part = raw.split("#EXT#")[0]  # e.g. "user_outlook.com"
        if "_" in ext_part:
            idx = ext_part.rfind("_")
            candidate = ext_part[:idx] + "@" + ext_part[idx + 1:]
            if "." in ext_part[idx + 1:]:
                return _normalize_identifier(candidate)
    return _normalize_identifier(raw)


def _is_personal_msa_account(id_token_claims: dict) -> bool:
    """Return True when the token belongs to a personal Microsoft/Outlook account."""
    if str(id_token_claims.get("acct", "")) == "1":
        return True
    _MSA_TENANT = "9188040d-6c67-4c5b-b112-36a304b66dad"
    iss = str(id_token_claims.get("iss", "")).lower()
    if _MSA_TENANT in iss:
        return True
    tid = str(id_token_claims.get("tid", "")).strip().lower()
    return tid == _MSA_TENANT


def _claims_match_expected_tenant(id_token_claims: dict) -> bool:
    """Return True when the token tenant claim matches the configured Azure tenant."""
    if not TENANT_ID:
        return True
    claim_tid = str(
        id_token_claims.get("tid")
        or id_token_claims.get("tenantId")
        or ""
    ).strip().lower()
    return bool(claim_tid) and claim_tid == TENANT_ID.strip().lower()


def _msal_app() -> "msal.ConfidentialClientApplication":
    if not MSAL_AVAILABLE:
        raise RuntimeError("msal not installed. Add 'msal' to requirements.txt")
    return msal.ConfidentialClientApplication(
        client_id=CLIENT_ID,
        client_credential=CLIENT_SECRET,
        authority=AUTHORITY,
    )


def create_session_token(user_email: str, display_name: str) -> str:
    """Create a signed JWT token for the session."""
    if not JOSE_AVAILABLE:
        raise RuntimeError("python-jose not installed. Add 'python-jose[cryptography]' to requirements.txt")
    payload = {
        "sub": user_email,
        "name": display_name,
        "iat": int(time.time()),
        "exp": int(time.time()) + SESSION_DURATION_SECONDS,
    }
    return jwt.encode(payload, SESSION_SECRET, algorithm=ALGORITHM)


def decode_session_token(token: str) -> Optional[dict]:
    """Decode and validate a session JWT. Returns None if invalid/expired."""
    if not JOSE_AVAILABLE or not SESSION_SECRET:
        return None
    try:
        payload = jwt.decode(token, SESSION_SECRET, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None


def get_session_user(cookie_value: Optional[str]) -> Optional[dict]:
    """Extract user info from session cookie. Returns None if not authenticated."""
    if not cookie_value:
        return None
    return decode_session_token(cookie_value)


def is_authenticated_session_user(identifier: str) -> bool:
    """Return True when the provided email/username matches an active authenticated session."""
    _load_session_file()
    normalized_identifier = _normalize_identifier(identifier)
    if not normalized_identifier:
        return False

    cutoff = time.time() - _SESSION_TTL
    for session in _active_sessions.values():
        if session.get("ts", 0) < cutoff:
            continue
        email = _normalize_identifier(session.get("email", ""))
        username = email.split("@", 1)[0] if "@" in email else email
        if normalized_identifier in {email, username}:
            return True
    return False


def resolve_user_from_bearer_token(authorization: str) -> Optional[str]:
    """Extract user email from a Bearer token (JWT session token).

    Args:
        authorization: Value of the Authorization header (e.g. 'Bearer ey...').

    Returns:
        User email if the token is valid, None otherwise.
    """
    if not authorization or not authorization.startswith("Bearer "):
        return None
    token = authorization[7:].strip()
    if not token:
        return None
    payload = decode_session_token(token)
    if not payload:
        return None
    return payload.get("sub")


def _build_state(nonce: str) -> str:
    """Build an HMAC-signed state parameter to prevent CSRF."""
    if not SESSION_SECRET:
        return nonce
    mac = hmac.new(SESSION_SECRET.encode(), nonce.encode(), hashlib.sha256).hexdigest()
    payload = json.dumps({"nonce": nonce, "mac": mac})
    import base64
    return base64.urlsafe_b64encode(payload.encode()).decode()


def _verify_state(state: str) -> bool:
    """Verify the HMAC-signed state returned from Azure AD."""
    if not SESSION_SECRET:
        return True  # Skip verification if secret not configured
    try:
        import base64
        payload = json.loads(base64.urlsafe_b64decode(state.encode()).decode())
        nonce = payload["nonce"]
        expected_mac = hmac.new(SESSION_SECRET.encode(), nonce.encode(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected_mac, payload["mac"])
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Server-side session store (auto-detection after browser AD login)
# Supports cross-MCP session sharing via a shared temp file.
# ---------------------------------------------------------------------------

import os as _os
import tempfile as _tempfile

_active_sessions: dict = {}  # email -> {email, name, ts}
_SESSION_TTL = 12 * 60 * 60  # 12 horas

# Shared session file — readable/writable by all MCP server processes on the same machine
_SHARED_SESSION_FILE = _os.path.join(_tempfile.gettempdir(), "mcp_satrack_session.json")


def _persist_session_file() -> None:
    """Persiste las sesiones activas en archivo compartido entre MCPs."""
    try:
        with open(_SHARED_SESSION_FILE, "w", encoding="utf-8") as _f:
            json.dump(_active_sessions, _f)
    except Exception:
        pass


def _load_session_file() -> None:
    """Carga sesiones desde el archivo compartido (cross-MCP session sharing)."""
    try:
        if _os.path.exists(_SHARED_SESSION_FILE):
            with open(_SHARED_SESSION_FILE, "r", encoding="utf-8") as _f:
                data = json.load(_f)
            cutoff = time.time() - _SESSION_TTL
            for k, v in data.items():
                if v.get("ts", 0) >= cutoff and k not in _active_sessions:
                    _active_sessions[k] = v
    except Exception:
        pass


def store_authenticated_user(email: str, name: str) -> None:
    """Almacena el usuario autenticado via AD para auto-detección en herramientas MCP."""
    _active_sessions[email.lower()] = {
        "email": email,
        "name": name,
        "ts": time.time(),
    }
    # Limpiar sesiones expiradas
    cutoff = time.time() - _SESSION_TTL
    expired = [k for k, v in _active_sessions.items() if v["ts"] < cutoff]
    for k in expired:
        del _active_sessions[k]
    # Persist to shared file for cross-MCP session sharing
    _persist_session_file()


def get_latest_authenticated_user() -> Optional[str]:
    """Retorna el email del usuario autenticado más reciente (dentro del TTL).
    Carga desde archivo compartido para soportar sesiones entre distintos MCPs.
    """
    _load_session_file()
    cutoff = time.time() - _SESSION_TTL
    valid = {k: v for k, v in _active_sessions.items() if v["ts"] >= cutoff}
    if not valid:
        return None
    latest = max(valid.values(), key=lambda x: x["ts"])
    return latest["email"]


async def get_latest_authenticated_user_async(db=None) -> Optional[str]:
    """Retorna el email del usuario autenticado. Intenta primero memoria/tmpfile,
    luego PostgreSQL como fallback para sobrevivir reinicios del pod.
    """
    user = get_latest_authenticated_user()
    if user:
        return user
    if db is not None:
        try:
            user = await db.get_latest_session()
            if user:
                store_authenticated_user(user, user)
        except Exception:
            pass
    return user


# ---------------------------------------------------------------------------
# FastAPI routes (registered via FastMCP custom_route)
# ---------------------------------------------------------------------------

def register_auth_routes(mcp_instance, db=None) -> None:
    """Register /auth/* routes on the FastMCP instance using custom_route."""
    _db = db
    try:
        from starlette.requests import Request
        from starlette.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
    except ImportError:
        print("⚠️  Starlette not available, skipping auth route registration")
        return

    # ------------------------------------------------------------------
    # GET /auth/login  →  renders manual login form
    # ------------------------------------------------------------------
    @mcp_instance.custom_route("/auth/login", methods=["GET"])
    async def auth_login(request: Request) -> Response:
        if not _is_configured():
            return JSONResponse(
                {"error": "Azure AD authentication is not configured on this server."},
                status_code=503,
            )
        return HTMLResponse(_login_page())

    # ------------------------------------------------------------------
    # GET /auth/callback  →  handles code exchange, sets session cookie
    # ------------------------------------------------------------------
    @mcp_instance.custom_route("/auth/callback", methods=["GET"])
    async def auth_callback(request: Request) -> Response:
        if not _is_configured():
            return JSONResponse(
                {"error": "Azure AD authentication is not configured on this server."},
                status_code=503,
            )

        code = request.query_params.get("code")
        state = request.query_params.get("state", "")
        error = request.query_params.get("error")
        error_description = request.query_params.get("error_description", "")

        if error:
            return HTMLResponse(
                _error_page(f"Login failed: {error} — {error_description}"),
                status_code=400,
            )

        if not code:
            return JSONResponse({"error": "Missing authorization code"}, status_code=400)

        if not _verify_state(state):
            return JSONResponse({"error": "Invalid state parameter (CSRF check failed)"}, status_code=400)

        # Exchange code for token
        try:
            app = _msal_app()
            result = app.acquire_token_by_authorization_code(
                code=code,
                scopes=SCOPES,
                redirect_uri=REDIRECT_URI,
            )
        except Exception as exc:
            return HTMLResponse(
                _error_page(f"Token exchange error: {exc}"),
                status_code=500,
            )

        if "error" in result:
            return HTMLResponse(
                _error_page(f"Token exchange failed: {result.get('error_description', result['error'])}"),
                status_code=400,
            )

        id_token_claims = result.get("id_token_claims", {})
        user_email = _get_canonical_email(id_token_claims)
        display_name = (
            id_token_claims.get("name")
            or id_token_claims.get("given_name")
            or (user_email.split("@")[0] if user_email else "unknown")
        )

        if not user_email:
            return HTMLResponse(_error_page("Could not retrieve user email from Azure AD token."), status_code=400)

        if _is_personal_msa_account(id_token_claims):
            return HTMLResponse(
                _error_page("Access denied: personal Microsoft accounts are not allowed. Use your corporate account."),
                status_code=403,
            )

        if not _claims_match_expected_tenant(id_token_claims):
            return HTMLResponse(
                _error_page("Access denied: the account does not belong to the configured Azure AD tenant."),
                status_code=403,
            )

        if not _email_matches_allowed_domains(user_email):
            allowed_domains = ", ".join(sorted(ALLOWED_EMAIL_DOMAINS)) or "the configured corporate domain"
            return HTMLResponse(
                _error_page(
                    f"Access denied: only corporate accounts from {allowed_domains} can sign in."
                ),
                status_code=403,
            )

        session_token = create_session_token(user_email, display_name)
        store_authenticated_user(user_email, display_name)  # en memoria + tmpfile
        # Persistir en PostgreSQL para sobrevivir reinicios del pod
        if _db is not None:
            try:
                await _db.store_session(user_email, display_name)
                await _db.create_user_session(user_email, display_name, session_token)
            except Exception as _e:
                print(f"⚠️  No se pudo persistir sesión en PG: {_e}")

        response = HTMLResponse(_success_page(display_name, user_email, session_token))
        response.set_cookie(
            key=SESSION_COOKIE_NAME,
            value=session_token,
            max_age=SESSION_DURATION_SECONDS,
            httponly=True,
            secure=True,
            samesite="lax",
            path="/",
        )
        return response

    # ------------------------------------------------------------------
    # GET /auth/me  →  returns current session user info (JSON)
    # ------------------------------------------------------------------
    @mcp_instance.custom_route("/auth/me", methods=["GET"])
    async def auth_me(request: Request) -> Response:
        cookie = request.cookies.get(SESSION_COOKIE_NAME)
        user = get_session_user(cookie)
        if not user:
            return JSONResponse({"authenticated": False, "user": None}, status_code=401)
        return JSONResponse({
            "authenticated": True,
            "user": {
                "email": user.get("sub"),
                "name": user.get("name"),
                "session_expires": user.get("exp"),
            },
        })

    # ------------------------------------------------------------------
    # POST /auth/logout  →  clears session cookie and marks logout=1 in DB
    # ------------------------------------------------------------------
    @mcp_instance.custom_route("/auth/logout", methods=["GET", "POST"])
    async def auth_logout(request: Request) -> Response:
        token = request.cookies.get(SESSION_COOKIE_NAME)
        if not token:
            auth_header = request.headers.get("authorization", "")
            if auth_header.startswith("Bearer "):
                token = auth_header[7:].strip()
        if token and _db is not None:
            try:
                await _db.logout_user_session(token)
            except Exception as _e:
                print(f"⚠️  logout_user_session failed: {_e}")
        response = HTMLResponse(_logout_page())
        response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")
        return response

    # ------------------------------------------------------------------
    # POST /auth/login  →  email+password ROPC login via Azure AD
    # ------------------------------------------------------------------
    @mcp_instance.custom_route("/auth/login", methods=["POST"])
    async def auth_login_post(request: Request) -> Response:
        if not _is_configured():
            return JSONResponse(
                {"error": "Azure AD authentication is not configured on this server."},
                status_code=503,
            )
        content_type = (request.headers.get("content-type") or "").lower()
        expects_html = "application/json" not in content_type
        try:
            if "application/json" in content_type:
                body = await request.json()
            else:
                from urllib.parse import parse_qs

                raw_body = (await request.body()).decode("utf-8")
                parsed_body = parse_qs(raw_body, keep_blank_values=True)
                body = {key: values[0] if values else "" for key, values in parsed_body.items()}
        except Exception:
            if expects_html:
                return HTMLResponse(_login_page("Datos de acceso invalidos."), status_code=400)
            return JSONResponse({"error": "Invalid request body"}, status_code=400)

        email = (body.get("email") or "").strip()
        password = (body.get("password") or "").strip()

        if not email or not password:
            if expects_html:
                return HTMLResponse(_login_page("Debes ingresar correo y contrasena."), status_code=400)
            return JSONResponse({"error": "email and password are required"}, status_code=400)

        if not _email_matches_allowed_domains(email):
            allowed = ", ".join(sorted(ALLOWED_EMAIL_DOMAINS)) or "@satrack.com"
            if expects_html:
                return HTMLResponse(_login_page(f"Solo se permiten cuentas corporativas ({allowed})."), status_code=403)
            return JSONResponse(
                {"error": f"Only corporate accounts ({allowed}) are allowed"},
                status_code=403,
            )

        if not MSAL_AVAILABLE:
            if expects_html:
                return HTMLResponse(_login_page("El servidor no tiene MSAL instalado."), status_code=503)
            return JSONResponse(
                {"error": "msal not installed. Add 'msal' to requirements.txt"},
                status_code=503,
            )

        try:
            app = _msal_app()
            result = app.acquire_token_by_username_password(
                username=email,
                password=password,
                scopes=SCOPES,
            )
        except Exception as exc:
            if expects_html:
                return HTMLResponse(_login_page(f"Error autenticando contra Azure AD: {exc}"), status_code=500)
            return JSONResponse({"error": f"Authentication error: {exc}"}, status_code=500)

        if "error" in result:
            if expects_html:
                return HTMLResponse(
                    _login_page(result.get("error_description", result["error"])),
                    status_code=401,
                )
            return JSONResponse(
                {
                    "error": "invalid_credentials",
                    "detail": result.get("error_description", result["error"]),
                },
                status_code=401,
            )

        id_token_claims = result.get("id_token_claims", {})
        user_email = _get_canonical_email(id_token_claims) or email
        display_name = (
            id_token_claims.get("name")
            or id_token_claims.get("given_name")
            or user_email.split("@")[0]
        )

        if _is_personal_msa_account(id_token_claims):
            if expects_html:
                return HTMLResponse(
                    _login_page("Acceso denegado: no se permiten cuentas personales de Microsoft."),
                    status_code=403,
                )
            return JSONResponse(
                {"error": "Access denied: personal Microsoft accounts are not allowed."},
                status_code=403,
            )

        session_token = create_session_token(user_email, display_name)
        store_authenticated_user(user_email, display_name)
        if _db is not None:
            try:
                await _db.store_session(user_email, display_name)
                await _db.create_user_session(user_email, display_name, session_token)
            except Exception as _e:
                print(f"⚠️  No se pudo persistir sesión en PG: {_e}")

        if expects_html:
            response = HTMLResponse(_success_page(display_name, user_email, session_token))
        else:
            response = JSONResponse({
                "ok": True,
                "email": user_email,
                "display_name": display_name,
                "token": session_token,
                "token_type": "Bearer",
                "expires_in": SESSION_DURATION_SECONDS,
            })
        response.set_cookie(
            key=SESSION_COOKIE_NAME,
            value=session_token,
            max_age=SESSION_DURATION_SECONDS,
            httponly=True,
            secure=True,
            samesite="lax",
            path="/",
        )
        return response

    print("✓ Auth routes registered: /auth/login (GET+POST), /auth/callback, /auth/me, /auth/logout")


# ---------------------------------------------------------------------------
# Simple HTML pages (no external template engine)
# ---------------------------------------------------------------------------

def _base_html(title: str, body: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title} — MCP Create Server</title>
  <style>
    body {{
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
      display: flex; align-items: center; justify-content: center;
      min-height: 100vh; margin: 0; background: #f0f2f5;
    }}
    .card {{
      background: #fff; border-radius: 12px; padding: 40px 48px;
      box-shadow: 0 4px 24px rgba(0,0,0,.1); max-width: 440px; width: 100%;
      text-align: center;
    }}
    h1 {{ font-size: 1.5rem; margin-bottom: .5rem; }}
    p {{ color: #555; margin: .75rem 0 1.5rem; }}
    a.btn {{
      display: inline-block; padding: 10px 24px; border-radius: 6px;
      background: #0078d4; color: #fff; text-decoration: none;
      font-weight: 600; font-size: .95rem;
    }}
    a.btn:hover {{ background: #005a9e; }}
    .icon {{ font-size: 3rem; margin-bottom: 1rem; }}
  </style>
</head>
<body><div class="card">{body}</div></body>
</html>"""


def _success_page(name: str, email: str, token: str = "") -> str:
    token_section = ""
    if token:
        token_section = f"""
        <hr style="margin:1.5rem 0;border:none;border-top:1px solid #e0e0e0">
        <h2 style="font-size:1.1rem;margin-bottom:.5rem">Configuración VS Code (OBLIGATORIO)</h2>
        <p style="font-size:.85rem;color:#555;margin-bottom:.75rem">
          Agrega este header a tu configuración MCP en VS Code para que tus reportes
          queden <strong>a tu nombre</strong>:
        </p>
        <div style="background:#f6f8fa;border:1px solid #d0d7de;border-radius:6px;padding:12px;text-align:left;font-family:monospace;font-size:.78rem;overflow-x:auto;word-break:break-all">
          <pre style="margin:0;white-space:pre-wrap">"headers": {{
  "Authorization": "Bearer {token}"
}}</pre>
        </div>
        <p style="font-size:.78rem;color:#888;margin-top:.5rem">
          Token válido por 30 días. Sin este header todos los reportes se asignan al último login global.
        </p>
        <button onclick="navigator.clipboard.writeText('Bearer {token}')" class="btn" style="margin-top:.75rem;font-size:.85rem;padding:8px 16px;cursor:pointer;border:none">
          📋 Copiar Token
        </button>
        """
    body = f"""
    <div class="icon">✅</div>
    <h1>Bienvenido, {name}</h1>
    <p>Sesión iniciada correctamente con <strong>{email}</strong>.<br>
    Tu sesión durará <strong>30 días</strong>.</p>
    {token_section}
    <p style="font-size:.85rem;color:#888;margin-top:1rem">Puedes cerrar esta ventana y volver a VS Code.</p>
    <a class="btn" href="/auth/me">Ver mi sesión</a>
    """
    return _base_html("Inicio de sesión exitoso", body)


def _login_page(error_message: str = "") -> str:
        allowed_domains = ", ".join(sorted(ALLOWED_EMAIL_DOMAINS)) or "@satrack.com"
        error_html = f'<p style="color:#c62828;font-size:.9rem;margin:.5rem 0 1rem">{error_message}</p>' if error_message else ""
        body = f"""
        <div class="icon">🔐</div>
        <h1>Iniciar sesión</h1>
        <p>Ingresa manualmente tu correo corporativo y tu contraseña de Azure AD.</p>
        {error_html}
        <form method="post" action="/auth/login" style="text-align:left;display:flex;flex-direction:column;gap:.75rem">
            <label for="email" style="font-weight:600;color:#333">Correo corporativo</label>
            <input id="email" name="email" type="email" required autocomplete="username"
                placeholder="tu@empresa.com"
                style="padding:10px 12px;border:1px solid #d0d7de;border-radius:6px;font-size:.95rem">
            <label for="password" style="font-weight:600;color:#333">Contraseña</label>
            <input id="password" name="password" type="password" required autocomplete="current-password"
                style="padding:10px 12px;border:1px solid #d0d7de;border-radius:6px;font-size:.95rem">
            <button class="btn" type="submit" style="border:none;cursor:pointer">Iniciar sesión</button>
        </form>
        <p style="font-size:.8rem;color:#666;margin-top:1rem">Solo se permiten cuentas corporativas: <strong>{allowed_domains}</strong>.</p>
        """
        return _base_html("Iniciar sesión", body)


def _error_page(message: str) -> str:
    body = f"""
    <div class="icon">❌</div>
    <h1>Error de autenticación</h1>
    <p>{message}</p>
    <a class="btn" href="/auth/login">Reintentar</a>
    """
    return _base_html("Error", body)


def _logout_page() -> str:
    body = """
    <div class="icon">👋</div>
    <h1>Sesión cerrada</h1>
    <p>Has cerrado sesión correctamente.</p>
    <a class="btn" href="/auth/login">Iniciar sesión</a>
    """
    return _base_html("Sesión cerrada", body)
