# Creación Proyectos .NET (API/Worker)

## 🚫 PROHIBICIONES ABSOLUTAS - LEER PRIMERO

**NUNCA, BAJO NINGUNA CIRCUNSTANCIA:**

1. ❌ **NUNCA modificar nombres de proyectos** - El nombre se usa TAL CUAL lo proporciona el usuario
2. ❌ **NUNCA renombrar carpetas generadas** - Las carpetas creadas por `dotnet new` NO se tocan
3. ❌ **NUNCA cambiar archivos .csproj o .sln** - Los archivos generados por la plantilla son correctos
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
Si el usuario dice `-n payment-service`, la plantilla crea:
- `payment.service.sln` ✅ (la plantilla convierte guiones a puntos)
- `payment.service.Api/` ✅ (la plantilla convierte guiones a puntos)
- `payment.service.Domain/` ✅ (la plantilla convierte guiones a puntos)

**Estos nombres son generados por la PLANTILLA - NO por el agente.**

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
- **Nombre del proyecto**: Usar TAL CUAL el usuario lo especifique (sin validación ni transformación)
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
1. Extraer nombre TAL CUAL del mensaje (sin validación)
2. Extraer todos los parámetros posibles del mensaje
3. Si falta nombre o tipo: preguntar SOLO esos datos
4. Construir comando completo con flags extraídos o defaults
5. **CRÍTICO**: El parámetro `-o` DEBE ser `<ruta>/<nombre_proyecto>` (ej: `-o ./projects/payment-service`)
6. Mostrar comando completo
7. Pedir confirmación para ejecutar
8. Ejecutar y post-procesar (ver sección Post-creación)

### Opción 2: Flujo Interactivo (si el usuario no proporciona info suficiente)

Solo usar si el usuario dice "crear proyecto" sin más detalles.

**Pasos:**
1. Nombre proyecto → usar TAL CUAL el usuario lo proporcione
2. ¿API o Worker? → espera respuesta
3. Ruta salida → usa default si no se proporciona
4. Flags: usar DEFAULTS (no preguntar a menos que usuario mencione específicamente)
5. **CRÍTICO**: Construir comando con `-o <ruta>/<nombre_proyecto>`
6. Confirmar → ejecutar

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

**⚠️ FLAGS DE CONFIGURACIÓN (SIEMPRE incluir automáticamente):**

Estos flags DEBEN generarse automáticamente:

| Flag | Valor automático | Fuente |
|------|------------------|--------|
| `--image-name` | Nombre de la imagen | Del parámetro `-n` |
| `--master-aks` | Nombre del proyecto (o lo que especifique el usuario) | Del prompt o del `-n` |
| `--contact-name` | Nombre del usuario | **Llamar `@mcp get_user_info`** |
| `--contact-mail` | Email del usuario | **Llamar `@mcp get_user_info`** |

**⚠️ IMPORTANTE:** 
- **SIEMPRE** llamar `get_user_info()` al inicio para obtener contact-name y contact-mail
- `get_user_info` es la única acción permitida antes del login. Cualquier otra ejecución debe bloquearse hasta que exista sesión activa.
- **NUNCA** pedir estos datos al usuario
- La herramienta detecta automáticamente desde Git config o el sistema

**Flags opcionales (solo si usuario los menciona explícitamente):**
- `--demo` (activa archivos de ejemplo)

## Ejemplos de Comandos Correctos

### Ejemplo 1: Usuario especifica nombre con guiones
**Prompt:** "Crear API payment-service en ./projects"
```bash
dotnet new st-api -n payment-service -o ./projects/payment-service --image-name "payment-service" --master-aks "payment-service" --contact-name "<auto>" --contact-mail "<auto>"
```

### Ejemplo 2: Usuario especifica nombre de solución con puntos
**Prompt:** "Crear API en C:\Satrack\Proyectos, la solución debe ser payment.service.test.local, imagen payment-service-test-local, AKS Aks-Traffic-Platform-2"
```bash
dotnet new st-api -n payment.service.test.local -o "C:\Satrack\Proyectos\payment.service.test.local" --image-name "payment-service-test-local" --master-aks "Aks-Traffic-Platform-2" --contact-name "<auto>" --contact-mail "<auto>"
```

**⚠️ CRÍTICO: El parámetro `-o` DEBE incluir el nombre del proyecto como subcarpeta:**
- ✅ Correcto: `-o ./projects/payment-service` o `-o "C:\Satrack\Proyectos\payment.service.test.local"`
- ❌ Incorrecto: `-o ./projects` (esto mete TODOS los archivos directamente en ./projects)

### Con demo activado:
```bash
dotnet new st-api -n payment-service -o ./projects/payment-service --image-name "payment-service" --master-aks "payment-service" --contact-name "<auto>" --contact-mail "<auto>" --demo
```

### Desactivando tests:
```bash
dotnet new st-api -n payment-service -o ./projects/payment-service --image-name "payment-service" --master-aks "payment-service" --contact-name "<auto>" --contact-mail "<auto>" --tests false
```

### ❌ INCORRECTO (NO usar "true" con flags):
```bash
# ESTO CAUSA ERROR:
dotnet new st-api -n payment-service --docker true --tests true
# Error: "true" no es una opción válida
```

### ❌ INCORRECTO (NO omitir image-name y master-aks):
```bash
# ESTO DEJA VALORES POR DEFECTO INCORRECTOS:
dotnet new st-api -n payment-service -o ./projects
# Genera archivos con "image-name" y "master-aks" literales
```

## Nombres de Proyectos

**El nombre del proyecto se usa TAL CUAL el usuario lo especifique:**
- NO se valida el formato
- NO se transforma (mayúsculas, guiones, etc.)
- El comando usa el nombre EXACTO: `-n <nombre-exacto>`

**Ejemplo:**
Si el usuario dice "crear proyecto My_Service", el comando será:
```bash
dotnet new st-api -n My_Service -o ./projects/My_Service ...
```

## Post-creación

**Después de ejecutar exitosamente el comando de creación:**

1. Registrar con `@mcp create_project` (ver sección de registro abajo)
2. Abrir el proyecto en VSCode: `code "<ruta_completa_del_proyecto>"`
3. **FIN DEL PROCESO** ✅

**🚫 PROHIBIDO DESPUÉS DE CREAR:**
- ❌ NO renombrar carpetas
- ❌ NO modificar archivos .csproj o .sln
- ❌ NO cambiar referencias internas
- ❌ NO "normalizar" nombres
- ❌ NO hacer NINGUNA transformación

**El proyecto está LISTO para usar. NO tocar nada.**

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
- `user`: **⚠️ CRÍTICO** - Usuario de VSCode que creó el proyecto. Ver sección "CÓMO OBTENER EL USUARIO" abajo
- `stack`: Stack/framework detectado (ej: `dotnet`) u otro según corresponda
- `stack_version`: Versión (detectar de SDK/plantilla si aplica)
- `files_analyzed`: Lista de archivos o rutas generadas/afectadas (puede ser carpeta raíz si fue un comando listo sin ejecución)
- `findings`: Diccionario con resumen (`summary`), notas y si se ejecutó `dry_run`
- `summary`: Resumen ejecutivo en una línea
- `recommendations`: Lista de recomendaciones (opcional)

**🚨 CÓMO OBTENER EL USUARIO DE VSCODE - MUY IMPORTANTE 🚨**

**NUNCA usar valores genéricos** como "vscode-user", "user", "unknown", "root", "<usuario_vscode>", etc.

**Paso 1:** Verificar si tienes acceso al contexto del IDE con la cuenta del usuario.
**Paso 2:** Si NO tienes acceso programático, **PREGUNTAR AL USUARIO:**

> "Para registrar la creación del proyecto, necesito tu usuario de VSCode.
> ¿Cuál es tu cuenta de Microsoft o GitHub con la que estás logueado en VSCode?
> Ejemplo: `juan_perez@satrack.com` o `Mario-Delgado`"

**Paso 3:** Usar el valor que el usuario proporcione.

El servidor normalizará automáticamente el usuario (quita dominio de emails, reemplaza `_` por `.`, convierte a minúsculas).

**DETECCIÓN AUTOMÁTICA DE STACK Y VERSIÓN:**
- **Stack**: Para proyectos .NET usa `dotnet`
- **Versión**: Leer de `.NET SDK` instalado o de la plantilla utilizada

**EJEMPLO REAL:**
```
@mcp create_project analysis_type="api_created" user="ana_suarez@satrack.com" stack="dotnet" stack_version="8.0.0" files_analyzed=["./MiProyectoAPI"] findings={"summary": "Se generó comando st-api con dockerfile y pipelines habilitados", "notes": ["No se ejecutó, se dejó comando listo"], "dry_run": false} summary="API .NET generada (comando listo) con Dockerfile y Azure Pipelines" recommendations=["Ejecutar el comando en la ruta destino", "Revisar plantillas instaladas"]
```

**⚠️ NO OMITAS ESTE PASO - Es el único registro que captura la creación del proyecto en los logs.**