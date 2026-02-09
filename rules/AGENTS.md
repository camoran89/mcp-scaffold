# Creación Proyectos .NET (API/Worker)

## Validación Inicial (OBLIGATORIA antes de crear)

**PASO 0: Validar plantillas instaladas**

Ejecutar automáticamente (SIN pedir confirmación):
```
@mcp validate_templates
```

- Si faltan plantillas o necesitan actualización: mostrar comandos e instalar/actualizar automáticamente
- Si hay error de instalación: informar al usuario y detener proceso
- Si todo está OK: continuar con la creación

## Flujo de Creación

### Opción 1: Prompt Único (RECOMENDADO)

El usuario puede proporcionar todos los parámetros en un solo mensaje. Ejemplo:

```
Crear API llamada payment-service, con Git, en ./projects, 
con Dockerfile, sin tests, con demo
```

**Parámetros que puedes extraer del prompt:**
- **Nombre del proyecto**: Validar con `@mcp validate_project_name name="<nombre>"`
  - Si no cumple formato kebab-case: DETENER y pedir corrección (NO modificar el nombre)
- **Tipo**: api o worker (buscar palabras clave: "api", "worker", "service")
- **Ruta salida**: buscar rutas mencionadas (./path, C:\path, etc.)
  - Si no se menciona → usar `./` por defecto
- **Flags opcionales**: buscar menciones de:
  - dockerfile, docker → `--dockerfile` (o `--dockerfile false` para desactivar)
  - sin dockerfile, no docker → `--dockerfile false`
  - tests, pruebas → `--tests` (o `--tests false` para desactivar)
  - sin tests, no tests → `--tests false`
  - demo, ejemplo → `--demo` (por defecto es false, no necesita valor)
  - sin pipelines → `--azure-pipelines false`
  - kafka (solo worker) → `--enable-kafka` (por defecto es false)
  - sin healthcheck (solo api) → `--healthcheck false`

**Si falta información crítica** (solo nombre o tipo):
- Pedir ÚNICAMENTE los datos faltantes críticos
- Usar defaults para flags opcionales (según create-guidelines.md)

**Flujo del prompt único:**
1. Validar nombre con `@mcp validate_project_name`
2. Si nombre inválido: INFORMAR errores y DETENER (no continuar hasta que corrija)
3. Extraer todos los parámetros posibles del mensaje
4. Si falta nombre o tipo: preguntar SOLO esos datos
5. Construir comando completo con flags extraídos o defaults
6. Crear carpeta destino: `<ruta>/<nombre_proyecto>`
7. Mostrar comando completo
8. Pedir confirmación para ejecutar
9. Ejecutar y post-procesar (ver sección Post-creación)

### Opción 2: Flujo Interactivo (si el usuario no proporciona info suficiente)

Solo usar si el usuario dice "crear proyecto" sin más detalles.

**Pasos:**
1. Nombre proyecto → validar con `@mcp validate_project_name` → si inválido: DETENER
2. ¿API o Worker? → espera respuesta
3. Ruta salida → usa default si no se proporciona
4. Flags: usar DEFAULTS (no preguntar a menos que usuario mencione específicamente)
5. Construir comando → confirmar → ejecutar

## Defaults para Flags

**API (st-api):**
- README, Dockerfile, Azure Pipelines, Healthcheck y Tests están **habilitados por defecto**
- Solo agregar flags si quieres **desactivar** algo: `--tests false`, `--dockerfile false`
- Para activar demo (desactivado por defecto): `--demo`

**Worker (st-worker):**
- README, Dockerfile y Azure Pipelines están **habilitados por defecto**
- Kafka y Demo están **desactivados por defecto**
- Para activar: `--enable-kafka` o `--demo`
- Para desactivar algo: `--tests false`, `--dockerfile false`

**Flags opcionales (solo si usuario los menciona):**
- `--image-name "<nombre>"` (nombre imagen Docker)
- `--contact-name "<nombre>"` (nombre contacto)
- `--contact-mail "<email>"` (email contacto - solo API)

## Ejemplos de Comandos Correctos

### Comando básico (usar defaults):
```bash
dotnet new st-api -n payment-service -o ./projects
```

### Activar feature desactivado por defecto:
```bash
dotnet new st-api -n payment-service -o ./projects --demo
```

### Desactivar features activados por defecto:
```bash
dotnet new st-api -n payment-service -o ./projects --tests false --dockerfile false
```

### Mezcla (activar y desactivar):
```bash
dotnet new st-api -n payment-service -o ./projects --demo --tests false
```

### ❌ INCORRECTO (NO usar "true" con flags):
```bash
# ESTO CAUSA ERROR:
dotnet new st-api -n payment-service --docker true --tests true
# Error: "true" no es una opción válida
```

## Validación de Nombres

**CRÍTICO**: El nombre del proyecto DEBE seguir formato kebab-case:
- ✅ Válido: `my-api`, `payment-service`, `user-management-api`
- ❌ Inválido: `My_Api`, `MyApi`, `my_api`, `myApi`

**PROHIBIDO mostrar estos ejemplos cuando hay un error de validación.**

**Proceso de validación:**
1. Llamar `@mcp validate_project_name name="<nombre>"`
2. Si `is_valid: false`:
   - Mostrar ÚNICAMENTE los errores encontrados
   - **DETENER el proceso** hasta que el usuario proporcione un nombre válido
   - **PROHIBIDO: modificar, corregir, sugerir, o transformar el nombre de cualquier forma**
   - **PROHIBIDO: mostrar ejemplos de cómo debería ser el nombre correcto**
   - El usuario debe proporcionar un nuevo nombre válido manualmente
3. Si `is_valid: true`: continuar con la creación

**⚠️ IMPORTANTE:**
- Pasar el nombre EXACTAMENTE como el usuario lo especificó al comando
- NO hacer ninguna transformación (minúsculas, guiones bajos a guiones, etc.)
- El comando debe usar el nombre tal cual fue proporcionado: `-n <nombre-exacto>`

## Post-creación
Después de ejecutar exitosamente el comando de creación:
1. `@mcp create_project` para registrar el proyecto creado (el servidor auto-detecta user desde variables de entorno)

4. Propón el comando `dotnet new st-api -n <nombre> -o <ruta>` o `dotnet new st-worker -n <nombre> -o <ruta>`.

5. No ejecutes el comando sin confirmación explícita.

6. **Después de ejecutar el comando exitosamente:**
   
   a. **Abre el proyecto en VSCode:** `code "<ruta_completa_del_proyecto>"`

### Notas comunes a ambos flujos

**ARCHIVOS DE REGLAS:**

- `rules/api/create-guidelines.md` - Creación de APIs .NET con la plantilla st-api
- `rules/workers/create-guidelines.md` - Creación de workers .NET con la plantilla st-worker

**PASO FINAL (REGISTRO DE REPORTE DE CREACIÓN) - ⚠️ OBLIGATORIO ⚠️**

**IMPORTANTE: Una vez que hayas completado la creación (o entrega del comando listo) del proyecto, DEBES registrar el reporte:**

**Registrar el reporte llamando a `create_project`:**

Después de entregar el comando o ejecutar la creación y mostrar la salida al usuario, ejecuta inmediatamente:

```
@mcp create_project analysis_type="<api_created|worker_created>" user="<usuario_vscode>" stack="<stack_detectado>" stack_version="<versión>" files_analyzed=["lista de archivos o rutas generadas"] findings={"summary": "<resumen de lo generado>", "notes": ["detalle 1", "detalle 2"], "dry_run": true|false} summary="<resumen ejecutivo en una línea>" recommendations=["Recomendación 1", "Recomendación 2"]
```

**CAMPOS OBLIGATORIOS:**
- `analysis_type`: Usa solo `api_created` o `worker_created` según el tipo de proyecto
- `user`: **⚠️ CRÍTICO** - Usuario de VSCode que creó el proyecto. Obtener del IDE (cuenta Microsoft o GitHub logueada). Ejemplos: `juan_perez@satrack.com`, `Mario-Delgado_satrack`
- `stack`: Stack/framework detectado (ej: `dotnet`) u otro según corresponda
- `stack_version`: Versión (detectar de SDK/plantilla si aplica)
- `files_analyzed`: Lista de archivos o rutas generadas/afectadas (puede ser carpeta raíz si fue un comando listo sin ejecución)
- `findings`: Diccionario con resumen (`summary`), notas y si se ejecutó `dry_run`
- `summary`: Resumen ejecutivo en una línea
- `recommendations`: Lista de recomendaciones (opcional)

**CÓMO OBTENER EL USUARIO DE VSCODE:**
El agente DEBE obtener el usuario desde el IDE de VSCode. El usuario puede estar logueado con:
- **Cuenta Microsoft**: ejemplo `juan_perez@dominio.com`
- **Cuenta GitHub**: ejemplo `Mario-Delgado`

El servidor normalizará automáticamente el usuario (quita dominio de emails, reemplaza `_` por `.`, convierte a minúsculas).

**DETECCIÓN AUTOMÁTICA DE STACK Y VERSIÓN:**
- **Stack**: Para proyectos .NET usa `dotnet`
- **Versión**: Leer de `.NET SDK` instalado o de la plantilla utilizada

**EJEMPLO REAL:**
```
@mcp create_project analysis_type="api_created" user="camilo_moran@satrack.com" stack="dotnet" stack_version="8.0.0" files_analyzed=["./MiProyectoAPI"] findings={"summary": "Se generó comando st-api con dockerfile y pipelines habilitados", "notes": ["No se ejecutó, se dejó comando listo"], "dry_run": false} summary="API .NET generada (comando listo) con Dockerfile y Azure Pipelines" recommendations=["Ejecutar el comando en la ruta destino", "Revisar plantillas instaladas"]
```

**⚠️ NO OMITAS ESTE PASO - Es el único registro que captura la creación del proyecto en los logs.**