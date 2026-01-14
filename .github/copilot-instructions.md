# Instrucciones para GitHub Copilot

## Arquitectura del Proyecto

Este es un **MCP (Model Context Protocol) Server** que ayuda a generar commits con formato SemVer/conventional commits via HTTP+SSE. Componentes clave:

- **FastMCP Server** ([src/mcp_rules_server/main.py](src/mcp_rules_server/main.py)): Servidor principal con herramientas MCP para generación de commits (agent_flow, validar, rules, bootstrap, detect_stack, report_validation)
- **Stack Detector** ([src/mcp_rules_server/stack_detector.py](src/mcp_rules_server/stack_detector.py)): Detección de frameworks para contexto en reportes (Angular, React, Python-FastAPI, etc.)
- **Rules Loader** ([src/mcp_rules_server/rules_loader.py](src/mcp_rules_server/rules_loader.py)): Carga reglas de commits desde `rules/` (commit-guidelines.md, AGENTS.md)
- **Deployment K8s** ([k8s/mcp-server.yaml](k8s/mcp-server.yaml)): Deployment con initContainer que descomprime `rules.tar.gz` del ConfigMap a `/app/rules` (emptyDir)

## Workflow de Desarrollo

### Actualizar reglas y desplegar
```bash
# 1. Modificar reglas en rules/*.md (commit-guidelines.md, AGENTS.md)
# 2. Empaquetar rules
tar -czf rules.tar.gz -C rules .

# 3. Actualizar ConfigMap
kubectl create configmap mcp-commit-rules --from-file=rules.tar.gz --dry-run=client -o yaml | kubectl apply -f -

# 4. Rebuild imagen
docker build -t mcp-commit-server:latest .
kind load docker-image mcp-commit-server:latest  # o minikube image load

# 5. Restart deployment
kubectl rollout restart deployment mcp-commit-server
kubectl rollout status deployment mcp-commit-server
```

### Testing local
```bash
python -m mcp_rules_server.main  # Servidor en http://localhost:8000
```

### Acceso desde VSCode
```bash
kubectl port-forward svc/mcp-commit-server 8000:8000
# Luego usar @mcp-commit-server validar o @mcp-commit-server agent_flow en Copilot Chat
```

## Convenciones Críticas

### Estructura de Rules
Las reglas de commits viven directamente en `rules/`:
- `commit-guidelines.md`: Formato SemVer y conventional commits
- `AGENTS.md`: Flujo obligatorio para generación de commits
- `README.md`: Documentación de la estructura

### Flujo Obligatorio de Commits
Cuando el usuario pide "generar commit":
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
- **VSCode Settings**: Configurar `mcpServers.mcp-commit-server` con transport SSE y url `http://localhost:8000`
- **FastMCP**: Usa `.tool()` decorator para exponer funciones como herramientas MCP vía SSE
- **PostgreSQL**: Guarda reportes de commits generados con stack/versión detectados automáticamente

## Herramientas MCP Disponibles

- `validar()` - Alias corto de agent_flow, retorna AGENTS.md
- `agent_flow()` - **USAR PRIMERO** al generar commits
- `bootstrap(root)` - Kickstart completo: detecta stack + carga reglas de commits + agentes
- `rules(stack, root)` - Carga commit-guidelines.md y AGENTS.md
- `detect_stack(root)` - Detecta framework del proyecto (para contexto en reportes)
- `report_validation()` - Registra commit generado con stack/versión
- `identify(user, project)` - Registra usuario para métricas
- `vscode_agents()` - Detecta agentes VSCode configurados

## Regla de Oro

🚨 Al generar commits: **SIEMPRE** llama `agent_flow()` o `validar()` primero y sigue instrucciones de AGENTS.md antes de generar el mensaje de commit

## Detección de Stack/Versión

El servidor detecta automáticamente el framework y su versión para incluirlo en los reportes:
- **Angular/React/Vue**: Lee package.json
- **Python**: Lee requirements.txt o pyproject.toml
- **Flutter**: Lee pubspec.yaml
- **Java**: Lee pom.xml o build.gradle

Esto permite reportes como: `"stack": "angular", "stack_version": "17.3.0"` para contexto del commit.
