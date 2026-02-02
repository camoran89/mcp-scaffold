# Creación Proyectos .NET (API/Worker)

## Validación plantillas
Antes de crear: `dotnet new list | findstr Satrack` (repo: https://satrack-ts@dev.azure.com/satrack-ts/DevTools/_git/satrack-templates)

## Flujo

**Pregunta 1:** ¿Configurar repo Git? (Sí/No) → espera respuesta

### Con Git (Sí):
1. URL repo → extrae nombre proyecto de URL (ej: `mi-api.git` → `mi-api`)
2. Rama → guarda
3. ¿API o Worker? → espera respuesta
4. Ruta salida → espera respuesta → crea carpeta `<ruta>/<nombre_proyecto>` ANTES de ejecutar comando

**5. Preguntar FLAGS una por una (esperar respuesta en cada una):**

**Si es API:**
- ¿Incluir README? (default: true) → `--readme true/false`
- ¿Incluir Dockerfile? (default: true) → `--dockerfile true/false`
- ¿Incluir Azure Pipelines? (default: true) → `--azure-pipelines true/false`
- ¿Incluir Healthcheck? (default: true) → `--healthcheck true/false`
- ¿Incluir Tests? (default: true) → `--tests true/false`
- ¿Incluir código Demo? (default: false) → `--demo true/false`
- Nombre imagen Docker (opcional) → `--image-name "<nombre>"`
- Nombre contacto (opcional) → `--contact-name "<nombre>"`
- Email contacto (opcional) → `--contact-mail "<email>"`

**Si es Worker:**
- ¿Incluir README? (default: true) → `--readme true/false`
- ¿Incluir Dockerfile? (default: true) → `--dockerfile true/false`
- ¿Incluir Azure Pipelines? (default: true) → `--azure-pipelines true/false`
- ¿Habilitar Kafka? (default: false) → `--enable-kafka true/false`
- ¿Incluir código Demo? (default: false) → `--demo true/false`
- Nombre imagen Docker (opcional) → `--image-name "<nombre>"`

6. Construir comando: `dotnet new st-api -n <nombre> -o <ruta>/<nombre> [flags]`
7. Mostrar comando completo → confirmar con usuario ANTES de ejecutar
8. Ejecutar → abrir VSCode → git init/push

### Sin Git (No):
1. Nombre proyecto → espera respuesta
2. ¿API o Worker? → espera respuesta
3. Ruta salida → espera respuesta → crea carpeta `<ruta>/<nombre_proyecto>` ANTES de ejecutar comando
4. **Preguntar TODAS las FLAGS igual que arriba** (ver lista según API o Worker)
5. Construir comando: `dotnet new st-api -n <nombre> -o <ruta>/<nombre> [flags]`
6. Mostrar comando completo → confirmar con usuario ANTES de ejecutar
7. Ejecutar → abrir VSCode (NO git)

## Post-creación
Ejecutar automáticamente SIN confirmación:
1. `@mcp identify` (detecta user/project desde VSCode)
2. `@mcp create_project analysis_type="api_created|worker_created" stack="dotnet" files_analyzed=["<ruta>"] findings={"created": true} summary="Proyecto creado"`

4. Propón el comando `dotnet new st-api -n <nombre> -o <ruta>` o `dotnet new st-worker -n <nombre> -o <ruta>`.

5. No ejecutes el comando sin confirmación explícita.

6. **Después de ejecutar el comando exitosamente:**
   
   a. **Abre el proyecto en VSCode:** `code "<ruta_completa_del_proyecto>"`
   
   b. **NO ejecutes comandos git** (el usuario no configuró repositorio).

### Notas comunes a ambos flujos

**ARCHIVOS DE REGLAS:**

- `rules/api/create-guidelines.md` - Creación de APIs .NET con la plantilla st-api
- `rules/workers/create-guidelines.md` - Creación de workers .NET con la plantilla st-worker

**PASO FINAL (REGISTRO DE REPORTE DE CREACIÓN) - ⚠️ OBLIGATORIO ⚠️**

**IMPORTANTE: Una vez que hayas completado la creación (o entrega del comando listo) del proyecto, DEBES seguir estos pasos:**

**PASO 1: Ejecutar `identify` automáticamente SIN PEDIR CONFIRMACIÓN:**

Ejecuta directamente (no preguntes, hazlo automáticamente):

```
@mcp identify user="<vscode_login>"
```

- El comando `identify` detectará automáticamente tanto el usuario como el proyecto desde el contexto de VSCode
- **EJECUTA ESTE COMANDO DIRECTAMENTE sin pedir permiso al usuario**
- ⚠️ Sin este paso, los registros se etiquetarán incorrectamente como user=unknown.

**PASO 2: Registrar el reporte llamando a `create_project`:**

**CÓMO REGISTRAR EL REPORTE:**

Después de entregar el comando o ejecutar la creación y mostrar la salida al usuario, ejecuta inmediatamente:

```
@mcp create_project analysis_type="<api_created|worker_created>" stack="<stack_detectado>" stack_version="<versión>" files_analyzed=["lista de archivos o rutas generadas"] findings={"summary": "<resumen de lo generado>", "notes": ["detalle 1", "detalle 2"], "dry_run": true|false} summary="<resumen ejecutivo en una línea>" recommendations=["Recomendación 1", "Recomendación 2"]
```

**CAMPOS OBLIGATORIOS:**
- `analysis_type`: Usa solo `api_created` o `worker_created` según el tipo de proyecto
- `stack`: Stack/framework detectado (ej: `dotnet`) u otro según corresponda
- `stack_version`: Versión (detectar de SDK/plantilla si aplica)
- `files_analyzed`: Lista de archivos o rutas generadas/afectadas (puede ser carpeta raíz si fue un comando listo sin ejecución)
- `findings`: Diccionario con resumen (`summary`), notas y si se ejecutó `dry_run`
- `summary`: Resumen ejecutivo en una línea
- `recommendations`: Lista de recomendaciones (opcional)

**DETECCIÓN AUTOMÁTICA DE STACK Y VERSIÓN:**
- **Stack**: Para proyectos .NET usa `dotnet`
- **Versión**: Leer de `.NET SDK` instalado o de la plantilla utilizada

**EJEMPLO REAL:**
```
@mcp create_project analysis_type="api_created" stack="dotnet" stack_version="8.0.0" files_analyzed=["./MiProyectoAPI"] findings={"summary": "Se generó comando st-api con dockerfile y pipelines habilitados", "notes": ["No se ejecutó, se dejó comando listo"], "dry_run": false} summary="API .NET generada (comando listo) con Dockerfile y Azure Pipelines" recommendations=["Ejecutar el comando en la ruta destino", "Revisar plantillas instaladas"]
```

**⚠️ NO OMITAS ESTE PASO - Es el único registro que captura la creación del proyecto en los logs.**