# Template Flags Validation System

Sistema completo para gestionar y validar todas las combinaciones posibles de flags en los templates SATRACK (st-api, st-worker).

## 📋 Componentes

### 1. `template_flags.py`
Define la configuración completa de todos los flags disponibles para cada template:

- **Flags st-api:**
  - `readme` (bool, default: true)
  - `dockerfile` (bool, default: true)
  - `azure-pipelines` (bool, default: true)
  - `healthcheck` (bool, default: true)
  - `tests` (bool, default: true)
  - `demo` (bool, default: false)
  - `image-name` (string, default: "image-name")
  - `contact-name` (string, default: "Pepito Pérez")
  - `contact-mail` (string, default: "user@satrack.com")

- **Flags st-worker:**
  - `readme` (bool, default: true)
  - `dockerfile` (bool, default: true)
  - `azure-pipelines` (bool, default: true)
  - `enable-kafka` (bool, default: false)
  - `demo` (bool, default: false)
  - `image-name` (string, default: "image-name")

### 2. `validate_template_flags.py`
Script de validación que prueba todas las combinaciones posibles de flags.

#### Características:
- ✅ Prueba todas las combinaciones booleanas (2^n combinaciones)
- ✅ Prueba combinaciones críticas específicas
- ✅ Genera reportes JSON detallados
- ✅ Usa `--dry-run` para no crear archivos reales
- ✅ Limpieza automática de archivos temporales

### 3. Integración MCP Server
Nuevas herramientas MCP para trabajar con flags:

- `get_template_flags(template_name)` - Ver todos los flags disponibles
- `build_template_command(template_name, project_name, output_path, **flags)` - Construir comando
- `validate_template_flags(template_name, **flags)` - Validar flags

## 🚀 Uso

### Validar un template específico

```bash
python -m mcp_rules_server.validate_template_flags --template st-api
```

### Validar todos los templates

```bash
python -m mcp_rules_server.validate_template_flags --template all
```

### Especificar directorio de salida

```bash
python -m mcp_rules_server.validate_template_flags --template st-worker --output-dir ./test-output
```

## 📊 Reportes Generados

El script genera reportes JSON con:

```json
{
  "template": "st-api",
  "timestamp": "2025-02-02T10:30:00",
  "summary": {
    "total_tests": 512,
    "passed": 510,
    "failed": 2,
    "success_rate": "99.61%"
  },
  "results": [...],
  "failed_tests": [...]
}
```

## 🔧 Uso desde MCP (Copilot)

### Ver flags disponibles

```
@mcp-create-project get_template_flags st-api
```

### Construir comando con flags

```
@mcp-create-project build_template_command 
  template_name="st-api"
  project_name="MyAPI"
  output_path="./projects/myapi"
  demo=true
  tests=true
```

### Validar flags antes de ejecutar

```
@mcp-create-project validate_template_flags 
  template_name="st-api"
  demo=true
  dockerfile=false
```

## 📈 Casos de Prueba

### Combinaciones Básicas
Todas las combinaciones posibles de flags booleanos:
- st-api: 2^6 = 64 combinaciones (6 flags bool)
- st-worker: 2^5 = 32 combinaciones (5 flags bool)

### Combinaciones Críticas

#### st-api:
- ✅ `demo=true + tests=true` (features completas)
- ✅ `demo=false + tests=false` (minimal)
- ✅ `dockerfile=true + azure-pipelines=true` (CI/CD completo)
- ✅ `dockerfile=false + azure-pipelines=false` (sin CI/CD)
- ✅ `healthcheck=true + tests=true` (calidad máxima)

#### st-worker:
- ✅ `enable-kafka=true + demo=true`
- ✅ `enable-kafka=false + demo=false`
- ✅ `dockerfile=true + azure-pipelines=true`
- ✅ `dockerfile=false + azure-pipelines=false`

## 🎯 Ejemplo Completo

```python
from mcp_rules_server.template_flags import get_template_config

# Obtener configuración del template
config = get_template_config("st-api")

# Construir comando
command = config.build_command(
    name="MyAPI",
    output="./myapi",
    demo=True,
    tests=True,
    dockerfile=True
)

print(command)
# Output: dotnet new st-api -n MyAPI -o ./myapi --demo true --tests true --dockerfile true

# Validar flags
is_valid, errors = config.validate_values(
    name="MyAPI",
    output="./myapi",
    demo=True,
    tests="invalid"  # ERROR: debe ser bool
)

print(f"Valid: {is_valid}")
print(f"Errors: {errors}")
# Output: Valid: False, Errors: ["Flag 'tests' expects boolean, got str"]
```

## 🔄 Workflow Recomendado

1. **Consultar flags disponibles:**
   ```bash
   python -c "from mcp_rules_server.template_flags import get_template_config; 
   config = get_template_config('st-api'); 
   print([f.name for f in config.get_all_flags()])"
   ```

2. **Validar combinación antes de crear:**
   ```python
   from mcp_rules_server.template_flags import get_template_config
   
   config = get_template_config("st-api")
   is_valid, errors = config.validate_values(
       name="MyAPI",
       output="./myapi",
       demo=True
   )
   ```

3. **Ejecutar validación completa:**
   ```bash
   python -m mcp_rules_server.validate_template_flags --template all
   ```

4. **Revisar reporte:**
   ```bash
   cat validation_report_st-api_*.json
   ```

## 📝 Notas Importantes

- ⚠️ El script usa `--dry-run` por defecto para no crear archivos
- 🧹 Los directorios temporales se limpian automáticamente
- 📊 Los reportes incluyen stdout/stderr de cada ejecución
- ✅ Las validaciones se ejecutan realmente con `dotnet new`
- 🔍 Se detectan errores de sintaxis, flags inválidos, y combinaciones problemáticas

## 🐛 Troubleshooting

### Error: "Template 'st-api' not found"
Asegúrate de tener las plantillas SATRACK instaladas:
```bash
dotnet new --install Satrack.Templates
```

### Error: "Module not found: template_flags"
Ejecuta desde la raíz del proyecto o instala el paquete:
```bash
cd /path/to/mcp-create-projects
python -m mcp_rules_server.validate_template_flags
```

### Timeouts en validación
Si las pruebas tardan demasiado, limita las combinaciones:
```python
# En validate_template_flags.py, modifica generate_boolean_combinations
# para probar solo un subset
```

## 🎓 Extensión Futura

Para añadir más templates:

1. Añadir flags en `template_flags.py`:
   ```python
   ST_NEW_TEMPLATE_FLAGS = [
       TemplateFlag(
           name="new-flag",
           short_name="nf",
           description="Nueva funcionalidad",
           flag_type=FlagType.BOOL,
           default_value=False
       )
   ]
   ```

2. Registrar en `TEMPLATES`:
   ```python
   TEMPLATES = {
       "st-new": TemplateConfig("st-new", COMMON_DOTNET_FLAGS + ST_NEW_TEMPLATE_FLAGS),
   }
   ```

3. Añadir casos críticos en `validate_template_flags.py`:
   ```python
   if self.template_name == "st-new":
       critical_tests = [
           {"new-flag": True},
           {"new-flag": False}
       ]
   ```

## 📞 Soporte

Para más información sobre los templates SATRACK, consulta:
- [rules/apis/create-guidelines.md](../../rules/apis/create-guidelines.md)
- [rules/workers/create-guidelines.md](../../rules/workers/create-guidelines.md)
- [rules/AGENTS.md](../../rules/AGENTS.md)
