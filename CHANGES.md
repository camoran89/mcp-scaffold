# Cambios Implementados - Mejoras en la Creación de Proyectos

## Resumen

Se han implementado tres mejoras importantes en el sistema de creación de proyectos MCP:

1. ✅ **Validación de nombres de proyectos** (sin modificaciones automáticas)
2. ✅ **Validación e instalación automática de plantillas** desde Knowledge Center
3. ✅ **Soporte para prompt único** con todos los parámetros

---

## 1. Validación de Nombres de Proyectos

### Archivo creado
- [`src/mcp_rules_server/name_validator.py`](src/mcp_rules_server/name_validator.py)

### Funcionalidad
Valida que los nombres de proyectos sigan el formato **kebab-case**:
- ✅ Válido: `my-api`, `payment-service`, `user-management-api`
- ❌ Inválido: `My_Api`, `MyApi`, `my_api`, `myApi`

### Características importantes
- **NO modifica** el nombre automáticamente
- Proporciona lista detallada de errores encontrados
- Sugiere correcciones al usuario
- El proceso se **DETIENE** si el nombre no es válido

### Herramientas MCP expuestas
```python
@mcp validate_project_name name="<nombre>"
@mcp get_naming_rules
```

### Ejemplo de uso
```python
# Validar nombre
result = validate_project_name(name="My_Api")
# Retorna:
{
    "is_valid": False,
    "name": "My_Api",
    "issues": [
        "Contiene letras mayúsculas (debe ser todo minúsculas)",
        "Contiene guiones bajos '_' (debe usar guiones '-')"
    ],
    "suggestions": ["my-api"]
}
```

---

## 2. Validación e Instalación de Plantillas

### Archivo creado
- [`src/mcp_rules_server/template_validator.py`](src/mcp_rules_server/template_validator.py)

### Funcionalidad
Valida que las plantillas Satrack (`st-api`, `st-worker`) estén:
- ✅ Instaladas en el sistema
- ✅ Actualizadas a la versión recomendada (v0.4.2)

### Características importantes
- Verifica instalación de .NET SDK
- Detecta plantillas instaladas con `dotnet new list`
- Compara versiones con la versión recomendada
- Proporciona comandos para instalar/actualizar
- Puede instalar/actualizar automáticamente con confirmación

### Herramientas MCP expuestas
```python
@mcp validate_templates
@mcp install_templates dry_run=False
```

### Ejemplo de uso
```python
# Validar plantillas
result = validate_templates()
# Retorna:
{
    "dotnet_installed": True,
    "dotnet_version": "8.0.0",
    "templates_installed": True,
    "all_updated": False,
    "templates_status": {
        "st-api": {
            "installed": True,
            "version": "0.4.1",
            "recommended_version": "0.4.2",
            "needs_update": True
        },
        "st-worker": {...}
    },
    "needs_update": ["st-api"],
    "install_commands": [
        "dotnet new install Satrack.Templates::0.4.2",
        "dotnet new list | findstr Satrack"
    ],
    "message": "⚠️ Plantillas instaladas pero desactualizadas...",
    "knowledge_center_url": "https://knowledgecentersatrack.z20.web.core.windows.net/kcs-satrack-templates/"
}

# Instalar/actualizar automáticamente
install_result = install_templates()
# O en modo dry-run para ver qué se ejecutaría
install_result = install_templates(dry_run=True)
```

---

## 3. Soporte para Prompt Único

### Archivos modificados
- [`rules/AGENTS.md`](rules/AGENTS.md)
- [`rules/apis/create-guidelines.md`](rules/apis/create-guidelines.md)
- [`rules/workers/create-guidelines.md`](rules/workers/create-guidelines.md)

### Funcionalidad
Ahora el usuario puede proporcionar **todos los parámetros en un solo mensaje**:

```
Crear API payment-service en ./projects, con dockerfile, sin tests, con demo
```

### Parámetros extraíbles del prompt
- **Nombre del proyecto**: extraído y validado
- **Tipo**: api o worker (busca palabras clave)
- **Git**: si menciona "git", "repo", "repositorio"
- **Ruta**: busca paths mencionados (default: `./`)
- **Flags opcionales**:
  - dockerfile, docker → `--dockerfile true`
  - sin dockerfile → `--dockerfile false`
  - tests, pruebas → `--tests true`
  - sin tests → `--tests false`
  - demo, ejemplo → `--demo true`
  - kafka (worker) → `--enable-kafka true`
  - etc.

### Flujo actualizado

**Opción 1: Prompt Único (RECOMENDADO)**
1. Validar plantillas automáticamente (sin confirmación)
2. Validar nombre del proyecto
3. Extraer todos los parámetros del mensaje
4. Usar defaults para flags no mencionados
5. Construir comando completo
6. Pedir confirmación y ejecutar

**Opción 2: Flujo Interactivo (fallback)**
- Solo si falta información crítica (nombre o tipo)
- Preguntar ÚNICAMENTE los datos faltantes
- Usar defaults para todo lo demás

### Defaults de flags

**API (st-api):**
- `--readme true`
- `--dockerfile true`
- `--azure-pipelines true`
- `--healthcheck true`
- `--tests true`
- `--demo false`

**Worker (st-worker):**
- `--readme true`
- `--dockerfile true`
- `--azure-pipelines true`
- `--enable-kafka false`
- `--demo false`

---

## Integración en main.py

### Nuevas importaciones
```python
from .name_validator import ProjectNameValidator
from .template_validator import TemplateValidator
```

### Nuevas herramientas MCP
```python
@mcp.tool()
def validate_project_name(name: str) -> Dict[str, Any]: ...

@mcp.tool()
def get_naming_rules() -> str: ...

@mcp.tool()
def validate_templates() -> Dict[str, Any]: ...

@mcp.tool()
def install_templates(dry_run: bool = False) -> Dict[str, Any]: ...
```

---

## Flujo Completo de Creación

```mermaid
graph TD
    A[Usuario solicita crear proyecto] --> B[Validar plantillas automáticamente]
    B --> C{¿Plantillas OK?}
    C -->|No| D[Instalar/actualizar automáticamente]
    D --> E[Validar nombre del proyecto]
    C -->|Sí| E
    E --> F{¿Nombre válido?}
    F -->|No| G[Mostrar errores y DETENER]
    G --> H[Usuario corrige nombre]
    H --> E
    F -->|Sí| I[Extraer parámetros del prompt]
    I --> J[Construir comando con defaults]
    J --> K[Crear carpeta destino]
    K --> L[Mostrar comando y confirmar]
    L --> M[Ejecutar comando]
    M --> N[Registrar con identify + create_project]
```

---

## Comandos de Ejemplo

### Validar plantillas
```bash
@mcp validate_templates
```

### Validar nombre
```bash
@mcp validate_project_name name="my-api"
```

### Crear proyecto con prompt único
```
Crear API payment-service en ./projects, con dockerfile, sin tests
```

### Crear worker con Kafka
```
Crear worker notification-service en ./workers, con kafka habilitado
```

---

## Reglas Importantes

1. ⚠️ **NO modificar nombres automáticamente** - Si no cumple kebab-case, DETENER
2. ⚠️ **Validar plantillas SIEMPRE** al inicio
3. ⚠️ **Usar defaults** para flags no mencionados
4. ⚠️ **Crear carpeta destino ANTES** de ejecutar comando
5. ⚠️ **Registrar con create_project** automáticamente después (sin pedir confirmación)

---

## Testing

Para probar los nuevos módulos:

```python
# Probar validador de nombres
from mcp_rules_server.name_validator import ProjectNameValidator

result = ProjectNameValidator.validate("my-api")
print(result)  # {'is_valid': True, ...}

result = ProjectNameValidator.validate("My_Api")
print(result)  # {'is_valid': False, 'issues': [...], 'suggestions': ['my-api']}

# Probar validador de plantillas
from mcp_rules_server.template_validator import TemplateValidator

result = TemplateValidator.validate_templates()
print(result)  # {'templates_installed': True/False, ...}

result = TemplateValidator.install_templates(dry_run=True)
print(result)  # {'commands_to_execute': [...]}
```

---

## Próximos Pasos (Deployment)

1. **Actualizar rules.tar.gz:**
   ```bash
   tar -czf rules.tar.gz -C rules .
   ```

2. **Actualizar ConfigMap en K8s:**
   ```bash
   kubectl create configmap mcp-scaffold-rules --from-file=rules.tar.gz --dry-run=client -o yaml | kubectl apply -f -
   ```

3. **Rebuild imagen Docker:**
   ```bash
   docker build -t mcp-scaffold-server:latest .
   kind load docker-image mcp-scaffold-server:latest
   ```

4. **Restart deployment:**
   ```bash
   kubectl rollout restart deployment mcp-scaffold-server
   kubectl rollout status deployment mcp-scaffold-server
   ```

---

## Referencias

- [Knowledge Center Satrack Templates](https://knowledgecentersatrack.z20.web.core.windows.net/kcs-satrack-templates/)
- [Repo de plantillas](https://satrack-ts@dev.azure.com/satrack-ts/DevTools/_git/satrack-templates)
- Versión recomendada de plantillas: **v0.4.2**
