# Instrucciones para GitHub Copilot

## 🚫 PROHIBICIONES ABSOLUTAS - LEER PRIMERO

**NUNCA, BAJO NINGUNA CIRCUNSTANCIA:**

1. ❌ **NUNCA modificar nombres de proyectos** - Usar TAL CUAL lo proporciona el usuario
2. ❌ **NUNCA renombrar carpetas generadas** - Las carpetas creadas por `dotnet new` NO se tocan
3. ❌ **NUNCA cambiar archivos .csproj o .sln** - Los archivos generados son correctos
4. ❌ **NUNCA "normalizar" o "corregir" nombres** después de la creación
5. ❌ **NUNCA cambiar guiones bajos por guiones o puntos** en archivos generados

**⚠️ EJEMPLOS DE LO QUE ESTÁ PROHIBIDO:**
```
❌ NUNCA hacer esto en archivos .sln o .csproj:
   - Cambiar "payment_service_worker" → "payment-service-worker"
   - Cambiar "payment_service_worker" → "payment.service.worker"
   - Cambiar "payment_.service_.worker" → "payment-.service-.worker"
   - Modificar referencias de proyectos
   - "Corregir" o "normalizar" nombres internos
```

**La plantilla Satrack genera los nombres internos automáticamente.**

---

## 📛 Nombres de Proyectos

**El nombre del proyecto se usa TAL CUAL el usuario lo especifique.**

- NO hay transformación de ningún tipo (ni guiones a puntos, ni puntos a guiones)
- El comando usa el nombre EXACTO: `-n <nombre-tal-cual>`

**Ejemplos:**
| Usuario dice | Parámetro `-n` |
|--------------|----------------|
| "crear API payment-service" | `-n payment-service` |
| "la solución debe ser payment.service.test.local" | `-n payment.service.test.local` |
| "crear My_Service" | `-n My_Service` |

**⚠️ Si el usuario especifica el nombre de la solución con puntos, usar ESE nombre con puntos en `-n`.**

---

## Arquitectura del Proyecto

Este es un **MCP (Model Context Protocol) Server** que ayuda a crear proyectos .NET (API/Worker) con plantillas Satrack via HTTP+SSE. Componentes clave:

- **FastMCP Server** ([src/mcp_rules_server/main.py](src/mcp_rules_server/main.py)): Servidor principal con herramientas MCP para creación de proyectos (agent_flow, validar, rules, bootstrap, detect_stack, validate_templates, create_project)
- **Template Validator** ([src/mcp_rules_server/template_validator.py](src/mcp_rules_server/template_validator.py)): Validación e instalación de plantillas Satrack desde Knowledge Center
- **Stack Detector** ([src/mcp_rules_server/stack_detector.py](src/mcp_rules_server/stack_detector.py)): Detección de frameworks para contexto en reportes (Angular, React, Python-FastAPI, .NET, etc.)
- **Rules Loader** ([src/mcp_rules_server/rules_loader.py](src/mcp_rules_server/rules_loader.py)): Carga reglas de creación de proyectos desde `rules/` (AGENTS.md, create-guidelines.md)
- **Deployment K8s** ([k8s/mcp-server.yaml](k8s/mcp-server.yaml)): Deployment con initContainer que descomprime `rules.tar.gz` del ConfigMap a `/app/rules` (emptyDir)

## Workflow de Desarrollo

### Actualizar reglas y desplegar
```bash
# 1. Modificar reglas en rules/*.md (commit-scaffold.md, AGENTS.md)
# 2. Empaquetar rules
tar -czf rules.tar.gz -C rules .

# 3. Actualizar ConfigMap
kubectl create configmap mcp-scaffold-rules --from-file=rules.tar.gz --dry-run=client -o yaml | kubectl apply -f -

# 4. Rebuild imagen
docker build -t mcp-scaffold-server:latest .
kind load docker-image mcp-scaffold-server:latest  # o minikube image load

# 5. Restart deployment
kubectl rollout restart deployment mcp-scaffold-server
kubectl rollout status deployment mcp-scaffold-server
```

### Testing local
```bash
python -m mcp_rules_server.main  # Servidor en http://localhost:8000
```

### Acceso desde VSCode
```bash
# Configura tu settings.json para usar:
# "url": "https://mcp-dev-create-project.satrack.com"
# Ejemplo:
#   "mcpServers": {
#     "mcp-create-project": {
#       "transport": "sse",
#       "url": "https://mcp-dev-create-project.satrack.com"
#     }
#   }
# Luego usa @mcp-create-project validar o @mcp-create-project agent_flow en Copilot Chat
```

## Convenciones Críticas

### Estructura de Rules
Las reglas de scaffold viven directamente en `rules/`:
- `commit-guidelines.md`: Formato SemVer y conventional scaffold
- `AGENTS.md`: Flujo obligatorio para generación de scaffold
- `README.md`: Documentación de la estructura

### Flujo Obligatorio de scaffold
Cuando el usuario pide "generar scaffold":
1. Llama `agent_flow()` o `validar()` para obtener instrucciones de [rules/AGENTS.md](rules/AGENTS.md)
2. Pregunta al usuario: "¿Es un commit para publicar una nueva versión?"
3. Usa `rules()` para cargar commit-guidelines.md
4. Genera commit siguiendo formato SemVer (feat/fix/docs/etc.)
5. Registra con `report_validation(analysis_type="commit", ...)`

### Evitar FunctionTool Errors
Cuando añadas herramientas MCP que llamen otras internamente (como `bootstrap` llama `detect_stack`, `rules`, etc.):
- Define helpers privados `_detect_stack()`, `_rules()`, etc. con la lógica
- Usa `@self.mcp.tool()` solo para wrappers que llamen a los helpers
- Nunca llames directamente a funciones decoradas con `@self.mcp.tool()` desde otras herramientas (causa "FunctionTool object is not callable")

Ejemplo: [src/mcp_rules_server/main.py](src/mcp_rules_server/main.py) líneas 24-70 (helpers) y 72-120 (wrappers).

## Puntos de Integración

- **ConfigMap K8s**: Las reglas se empaquetan en tar.gz y se montan vía initContainer (busybox) extrayendo a `/app/rules`
- **VSCode Settings**: Configurar `mcpServers.mcp-create-project` con transport SSE y url de producción
- **FastMCP**: Usa `.tool()` decorator para exponer funciones como herramientas MCP vía SSE
- **PostgreSQL**: Guarda reportes de proyectos creados con stack/versión detectados automáticamente

## Herramientas MCP Disponibles

### Flujo de Creación
- `validar()` - Alias corto de agent_flow, retorna AGENTS.md
- `agent_flow()` - **USAR PRIMERO** al crear proyectos - retorna flujo obligatorio
- `bootstrap(root)` - Kickstart completo: detecta stack + carga reglas de creación + agentes

### Validación
- `validate_templates()` - **OBLIGATORIO al inicio** - Valida plantillas st-api/st-worker instaladas
- `install_templates(dry_run)` - Instala/actualiza plantillas Satrack automáticamente

### Configuración y Contexto
- `get_user_info()` - **OBLIGATORIO** - Obtiene contact-name y contact-mail automáticamente (desde Git config o sistema)
- `rules(stack, root)` - Carga AGENTS.md y create-guidelines.md por stack
- `detect_stack(root)` - Detecta framework del proyecto (para contexto en reportes)
- `get_template_flags(template_name)` - Lista flags disponibles para st-api/st-worker
- `vscode_agents()` - Detecta agentes VSCode configurados

### Registro
- `identify(user, project)` - Registra usuario para métricas (opcional)
- `create_project(user, ...)` - **OBLIGATORIO post-creación** - Registra proyecto creado. **El parámetro `user` es OBLIGATORIO** - obtener del IDE (cuenta Microsoft o GitHub logueada en VSCode)

## Reglas de Oro

### 0. Información del Usuario (OBLIGATORIO)
🚨 **El parámetro `user` es OBLIGATORIO** en `create_project` — el servidor NO detecta al usuario automáticamente.

El servidor MCP es **compartido entre múltiples usuarios**. En servidor compartido, `get_user_info()` sin Bearer token retorna el último usuario que hizo login en Azure AD — lo que causaba que todos los proyectos quedaran registrados al mismo usuario.

**Obtener usuario (en orden de prioridad):**

**Opción A - git (RECOMENDADO):**
```bash
git config --global user.email
```

**Opción B - Cuenta de VSCode directamente:**
- Cuenta Microsoft logueada en VSCode: `tu_nombre@satrack.com`

**Opción C - get_user_info con hint:**
```
execute(action="get_user_info", params='{"user": "tu.email@satrack.com"}')
```
Si retorna `source: "azure_ad_session"` **o** `requires_identify: true`, el valor NO es confiable — usa Opción A obligatoriamente.
Si retorna `requires_login: true`, no hay sesión activa — inicia sesión en `https://mcp-dev-rules.satrack.com/auth/login`.

Usar el email/username obtenido como parámetro `user` en `create_project`.

Para `contact-name` y `contact-mail` en el comando dotnet, usar `get_user_info()` con el hint del usuario.

### 1. Validación de Plantillas (SIEMPRE al inicio)
🚨 **ANTES de cualquier creación**: Ejecutar `validate_templates()` automáticamente (sin pedir confirmación)
- Si faltan plantillas o necesitan actualización: ejecutar `install_templates()` automáticamente
- Knowledge Center: https://knowledgecentersatrack.z20.web.core.windows.net/kcs-satrack-templates/
- Versión recomendada: **v0.4.2**

### 2. Nombres de Proyectos
🚨 **El nombre se usa TAL CUAL el usuario lo especifique**
- NO se valida el formato (kebab-case, PascalCase, etc.)
- NO se transforma ni modifica de ninguna forma
- El comando usa el nombre EXACTO: `-n <nombre-exacto>`

### 3. Flujo de Creación
🚨 **SIEMPRE** llama `agent_flow()` o `validar()` primero y sigue instrucciones de AGENTS.md:
1. Validar plantillas (automático)
2. Extraer parámetros del prompt único (nombre, tipo, ruta, flags)
3. Usar defaults para flags no mencionados
4. **CRÍTICO**: El parámetro `-o` DEBE incluir el nombre del proyecto como subcarpeta: `-o <ruta>/<nombre>`
5. Mostrar comando y pedir confirmación
6. Ejecutar y registrar con `create_project()` — pasar `user` obtenido en el Paso 0

**⚠️ SINTAXIS CORRECTA DE FLAGS BOOLEANOS:**
- Para **activar** algo desactivado por defecto: `--demo`, `--enable-kafka`
- Para **desactivar** algo activado por defecto: `--tests false`, `--dockerfile false`
- **NUNCA usar** `--flag true` (causa error "true no es una opción válida")

### 4. Prompt Único (RECOMENDADO)
Usuario puede dar todos los parámetros en un solo mensaje:
```
Crear API payment-service en ./projects, con dockerfile, sin tests
```
Extraer: nombre, tipo (api/worker), ruta, flags mencionados → usar defaults para el resto

### 5. Flags de Configuración (OBLIGATORIOS)
🚨 **SIEMPRE incluir estos flags automáticamente:**

**Paso 1: Obtener información del usuario**
```bash
git config --global user.email
# o usar tu cuenta Microsoft de VSCode
```
Guarda el resultado para usarlo como `user` en `create_project` y como `--contact-mail` en dotnet.

**Paso 2: Construir el comando**

**Para st-api:**
```bash
dotnet new st-api -n payment-service -o ./projects/payment-service \
  --image-name "payment-service" \
  --master-aks "payment-service" \
  --contact-name "<de get_user_info>" \
  --contact-mail "<de get_user_info>"
```

**Para st-worker:**
```bash
dotnet new st-worker -n notification-service -o ./projects/notification-service \
  --image-name "notification-service"
```

**⚠️ CRÍTICO:** 
- **SIEMPRE** llamar `get_user_info()` para obtener contact-name y contact-mail
- **NUNCA** pedir estos datos al usuario
- El parámetro `-o` DEBE incluir el nombre como subcarpeta
- ✅ Correcto: `-o ./projects/payment-service`
- ❌ Incorrecto: `-o ./projects` (mete TODOS los archivos directamente en ./projects)

**⚠️ NUNCA omitir image-name y master-aks** - Si se omiten, quedan valores literales incorrectos.

## Detección de Stack/Versión

El servidor detecta automáticamente el framework y su versión para incluirlo en los reportes:
- **.NET**: Lee dotnet --version o plantilla utilizada
- **Angular/React/Vue**: Lee package.json
- **Python**: Lee requirements.txt o pyproject.toml
- **Flutter**: Lee pubspec.yaml
- **Java**: Lee pom.xml o build.gradle

Esto permite reportes como: `"stack": "angular", "stack_version": "17.3.0"` para contexto del commit.
