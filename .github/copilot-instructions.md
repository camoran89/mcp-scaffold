# Instrucciones para GitHub Copilot

## 🚫 PROHIBICIONES ABSOLUTAS - LEER PRIMERO

**NUNCA, BAJO NINGUNA CIRCUNSTANCIA:**

1. ❌ **NUNCA modificar nombres de proyectos** - Usar TAL CUAL lo proporciona el usuario
2. ❌ **NUNCA renombrar carpetas generadas** - Las carpetas creadas por `dotnet new` NO se tocan
3. ❌ **NUNCA cambiar archivos .csproj o .sln** - Los archivos generados son correctos
4. ❌ **NUNCA "normalizar" o "corregir" nombres** después de la creación

**La plantilla Satrack genera los nombres internos automáticamente.**

---

## 📛 Convención de Nombres - CRÍTICO

### Parámetro `-n` SIEMPRE en kebab-case
El parámetro `-n` del comando `dotnet new` DEBE ser en kebab-case: `payment-service-test-local`

### La Plantilla Convierte Automáticamente
- **Entrada (-n):** `payment-service-test-local` (kebab-case)
- **Solución generada:** `payment.service.test.local.sln` (con puntos)
- **Proyectos generados:** `payment.service.test.local.Api`, etc.

### ⚠️ Si el usuario menciona nombres con puntos
Cuando el usuario dice:
> "la solución debe llamarse payment.service.test.local"

Esto es **SOLO INFORMATIVO** - NO es el nombre para `-n`
- **NO validar** ese nombre con las reglas de kebab-case
- **NO intentar** usar ese nombre en el parámetro `-n`
- **EXTRAER** el nombre en kebab-case: `payment-service-test-local`
- **USAR** el kebab-case en `-n`

**Ejemplo:**
> "Crear API payment-service-test-local, la solución debe ser payment.service.test.local"

Nombre para `-n`: `payment-service-test-local` ✅
La plantilla generará: `payment.service.test.local.sln` automáticamente ✅

---

## Arquitectura del Proyecto

Este es un **MCP (Model Context Protocol) Server** que ayuda a crear proyectos .NET (API/Worker) con plantillas Satrack via HTTP+SSE. Componentes clave:

- **FastMCP Server** ([src/mcp_rules_server/main.py](src/mcp_rules_server/main.py)): Servidor principal con herramientas MCP para creación de proyectos (agent_flow, validar, rules, bootstrap, detect_stack, validate_project_name, validate_templates, create_project)
- **Name Validator** ([src/mcp_rules_server/name_validator.py](src/mcp_rules_server/name_validator.py)): Validación de nombres en formato kebab-case (sin modificaciones automáticas)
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
- `validate_project_name(name)` - **OBLIGATORIO** - Valida nombre en formato kebab-case (sin modificar)
- `validate_templates()` - **OBLIGATORIO al inicio** - Valida plantillas st-api/st-worker instaladas
- `install_templates(dry_run)` - Instala/actualiza plantillas Satrack automáticamente
- `get_naming_rules()` - Retorna reglas de nombrado de proyectos

### Configuración y Contexto
- `rules(stack, root)` - Carga AGENTS.md y create-guidelines.md por stack
- `detect_stack(root)` - Detecta framework del proyecto (para contexto en reportes)
- `get_template_flags(template_name)` - Lista flags disponibles para st-api/st-worker
- `vscode_agents()` - Detecta agentes VSCode configurados

### Registro
- `identify(user, project)` - Registra usuario para métricas (opcional)
- `create_project(user, ...)` - **OBLIGATORIO post-creación** - Registra proyecto creado. **El parámetro `user` es OBLIGATORIO** - obtener del IDE (cuenta Microsoft o GitHub logueada en VSCode)

## Reglas de Oro

### 0. Usuario de VSCode (OBLIGATORIO para reportes)
🚨 **El parámetro `user` es OBLIGATORIO** en `create_project` y `report_validation`
- Obtener del IDE: cuenta Microsoft (`mario_rodriguez@satrack.com`) o GitHub (`juan-aristizabal`)
- El servidor normaliza automáticamente: quita dominio, reemplaza `_` por `.`, convierte a minúsculas
- **NUNCA usar** "root", "unknown", "undefined" - siempre obtener del IDE

### 1. Validación de Plantillas (SIEMPRE al inicio)
🚨 **ANTES de cualquier creación**: Ejecutar `validate_templates()` automáticamente (sin pedir confirmación)
- Si faltan plantillas o necesitan actualización: ejecutar `install_templates()` automáticamente
- Knowledge Center: https://knowledgecentersatrack.z20.web.core.windows.net/kcs-satrack-templates/
- Versión recomendada: **v0.4.2**

### 2. Validación de Nombres (OBLIGATORIA)
🚨 **Formato obligatorio kebab-case**: `my-api`, `payment-service`, `user-management-api`
- Ejecutar `validate_project_name(name)` ANTES de crear
- **⚠️ Solo validar el nombre kebab-case que irá en `-n`, NO nombres con puntos**
- Si el usuario menciona un nombre con puntos (ej: "la solución debe ser payment.service.test.local"), es SOLO INFORMATIVO - la plantilla lo genera automáticamente
- Si `is_valid: false`: **DETENER el proceso** y mostrar solo los errores
- **NUNCA modificar, corregir o sugerir nombres alternativos automáticamente**
- **NUNCA convertir guiones a guiones bajos o hacer cualquier transformación**
- El usuario DEBE proporcionar un nuevo nombre válido manualmente
- Pasar el nombre EXACTAMENTE como el usuario lo proporcionó al comando

### 3. Flujo de Creación
🚨 **SIEMPRE** llama `agent_flow()` o `validar()` primero y sigue instrucciones de AGENTS.md:
1. Validar plantillas (automático)
2. Validar nombre (obligatorio)
3. Extraer parámetros del prompt único (nombre, tipo, ruta, flags)
4. Usar defaults para flags no mencionados
5. Crear carpeta destino ANTES de ejecutar comando
6. Mostrar comando y pedir confirmación
7. Ejecutar y registrar con `create_project(user="<usuario_vscode>", ...)` - **obtener usuario del IDE**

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
🚨 **SIEMPRE incluir estos flags automáticamente** basados en el nombre del proyecto y usuario:

**Para st-api:**
```bash
dotnet new st-api -n payment-service -o ./projects \
  --image-name "payment-service" \
  --master-aks "payment-service" \
  --contact-name "Nombre Usuario" \
  --contact-mail "usuario@satrack.com"
```

**Para st-worker:**
```bash
dotnet new st-worker -n notification-service -o ./projects \
  --image-name "notification-service"
```

**⚠️ NUNCA omitir estos flags** - Si se omiten, quedan valores por defecto incorrectos como "image-name" y "master-aks" literales.

## Detección de Stack/Versión

El servidor detecta automáticamente el framework y su versión para incluirlo en los reportes:
- **.NET**: Lee dotnet --version o plantilla utilizada
- **Angular/React/Vue**: Lee package.json
- **Python**: Lee requirements.txt o pyproject.toml
- **Flutter**: Lee pubspec.yaml
- **Java**: Lee pom.xml o build.gradle

Esto permite reportes como: `"stack": "angular", "stack_version": "17.3.0"` para contexto del commit.
