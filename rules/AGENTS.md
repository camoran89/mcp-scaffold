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
- **Git**: si menciona "git", "repo", "repositorio" → configurar Git
  - Si menciona URL → extraer nombre y rama
  - Si no → preguntar solo URL y rama
- **Ruta salida**: buscar rutas mencionadas (./path, C:\path, etc.)
  - Si no se menciona → usar `./` por defecto
- **Flags opcionales**: buscar menciones de:
  - dockerfile, docker → `--dockerfile true`
  - sin dockerfile, no docker → `--dockerfile false`
  - tests, pruebas → `--tests true`
  - sin tests, no tests → `--tests false`
  - demo, ejemplo → `--demo true`
  - pipelines, azure → `--azure-pipelines true`
  - kafka (solo worker) → `--enable-kafka true`
  - healthcheck (solo api) → `--healthcheck true`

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

**Con Git:**
1. Nombre proyecto → validar con `@mcp validate_project_name` → si inválido: DETENER
2. ¿API o Worker? → espera respuesta
3. URL repo → extrae nombre como verificación
4. Rama → guarda
5. Ruta salida → usa default si no se proporciona
6. Flags: usar DEFAULTS (no preguntar a menos que usuario mencione específicamente)
7. Construir comando → confirmar → ejecutar

**Sin Git:**
1. Nombre proyecto → validar con `@mcp validate_project_name` → si inválido: DETENER
2. ¿API o Worker? → espera respuesta
3. Ruta salida → usa default si no se proporciona
4. Flags: usar DEFAULTS (no preguntar a menos que usuario mencione específicamente)
5. Construir comando → confirmar → ejecutar

## Defaults para Flags

**API (st-api):**
- `--readme true` (incluir README)
- `--dockerfile true` (incluir Dockerfile)
- `--azure-pipelines true` (incluir Azure Pipelines)
- `--healthcheck true` (incluir healthcheck)
- `--tests true` (incluir tests)
- `--demo false` (sin código demo)

**Worker (st-worker):**
- `--readme true` (incluir README)
- `--dockerfile true` (incluir Dockerfile)
- `--azure-pipelines true` (incluir Azure Pipelines)
- `--enable-kafka false` (sin Kafka)
- `--demo false` (sin código demo)

**Flags opcionales (solo si usuario los menciona):**
- `--image-name "<nombre>"` (nombre imagen Docker)
- `--contact-name "<nombre>"` (nombre contacto)
- `--contact-mail "<email>"` (email contacto - solo API)

## Validación de Nombres

**CRÍTICO**: El nombre del proyecto DEBE seguir formato kebab-case:
- ✅ Válido: `my-api`, `payment-service`, `user-management-api`
- ❌ Inválido: `My_Api`, `MyApi`, `my_api`, `myApi`

**Proceso de validación:**
1. Llamar `@mcp validate_project_name name="<nombre>"`
2. Si `is_valid: false`:
   - Mostrar errores encontrados
   - Mostrar sugerencias de corrección
   - **DETENER el proceso** hasta que el usuario proporcione un nombre válido
   - NO modificar ni corregir el nombre automáticamente
3. Si `is_valid: true`: continuar con la creación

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