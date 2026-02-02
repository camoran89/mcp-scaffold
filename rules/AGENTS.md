# Guía de Agentes - Creación de Proyectos .NET (API / Worker)

Si te piden crear un proyecto .NET API o Worker, sigue este flujo y no ejecutes cambios sin confirmación explícita.

## Validación de plantillas

**Antes de crear cualquier proyecto**, verifica que las plantillas SATRACK estén actualizadas:
1. Repositorio oficial: `https://satrack-ts@dev.azure.com/satrack-ts/DevTools/_git/satrack-templates`
2. Ejecuta: `dotnet new list | findstr Satrack` para ver versión instalada
3. Si hay actualización disponible: `dotnet new install Satrack.Templates::<última-versión>`

## Flujo de creación de proyecto (interactivo pregunta por pregunta)

**Es obligatorio esperar la respuesta del usuario antes de continuar con la siguiente pregunta.**

Si alguna de las preguntas no es contestada, debes recordarle al usuario que es importante responderla para poder continuar con el flujo de creación del proyecto y volver a preguntar hasta que el usuario responda.

### PASO 1: Determinar si habrá repositorio Git

Pregunta al usuario: **"¿Deseas configurar un repositorio Git para este proyecto? (Sí/No)"** → espera respuesta.

**FLUJO A: SI HAY REPOSITORIO GIT (usuario responde Sí)**

1. **Configuración del repositorio Git:**
   - Pregunta la URL del repositorio (ej: `https://github.com/usuario/mi-proyecto.git`) → espera respuesta.
   - **Extrae automáticamente el nombre del proyecto de la URL del repositorio:**
     - Si la URL es `https://github.com/usuario/mi-proyecto.git`, el nombre del proyecto es `mi-proyecto`
     - Si la URL es `https://gitlab.com/empresa/backend/mi-api.git`, el nombre del proyecto es `mi-api`
     - Elimina el `.git` del final si existe
     - Usa la última parte de la ruta como nombre del proyecto
   - Pregunta el nombre de la rama donde se subirá el código (ej: `main`, `develop`, `feature/nueva-api`) → espera respuesta.
   - Guarda estos valores (URL, nombre del proyecto extraído, y rama) para usarlos después.

2. Pregunta al usuario qué desea crear: API o Worker. Espera la respuesta antes de continuar.

3. Según la respuesta, realiza cada pregunta de los datos mínimos uno por uno:
   - **OMITE preguntar el nombre del proyecto (ya fue extraído de la URL en el paso 1).**
   - Pregunta por `-o` ruta de salida → espera respuesta.
   - **Obligatorio:** Antes de crear el proyecto, debes crear una carpeta con el nombre del proyecto dentro de la ruta de salida especificada.
   - **Opciones adicionales (solo si el usuario las menciona explícitamente):**
     - Si es API y el usuario menciona ejemplos: Pregunta si desea `--demo` → espera respuesta.
     - Si es Worker y el usuario menciona Kafka: Pregunta si habilita Kafka → espera respuesta.
   - **NO preguntes ni incluyas en el comando:** `--dockerfile`, `--azure-pipelines`, `--tests`, `--image-name`, contactos.

4. Propón el comando `dotnet new st-api -n <nombre> -o <ruta>` o `dotnet new st-worker -n <nombre> -o <ruta>`.

5. No ejecutes el comando sin confirmación explícita.

6. **Después de ejecutar el comando exitosamente:**
   
   a. **Abre el proyecto en VSCode:** `code "<ruta_completa_del_proyecto>"`
   
   b. **Sube el proyecto al repositorio Git:**
   ```powershell
   cd "<ruta_completa_del_proyecto>"
   git init
   git add .
   git commit -m "feat: [INIT] Proyecto creado con plantilla st-api/st-worker"
   git remote add origin <url_repositorio>
   git branch -M <nombre_rama>
   git push -u origin <nombre_rama>
   ```

**FLUJO B: SIN REPOSITORIO GIT (usuario responde No)**

1. **Pregunta el nombre del proyecto directamente:**
   - Pregunta: "¿Cuál será el nombre del proyecto?" → espera respuesta.
   - Guarda este valor como nombre del proyecto.

2. Pregunta al usuario qué desea crear: API o Worker. Espera la respuesta antes de continuar.

3. Según la respuesta, realiza cada pregunta de los datos mínimos uno por uno:
   - **Ya tienes el nombre del proyecto del paso 1.**
   - Pregunta por `-o` ruta de salida → espera respuesta.
   - **Obligatorio:** Antes de crear el proyecto, debes crear una carpeta con el nombre del proyecto dentro de la ruta de salida especificada.
   - **Opciones adicionales (solo si el usuario las menciona explícitamente):**
     - Si es API y el usuario menciona ejemplos: Pregunta si desea `--demo` → espera respuesta.
     - Si es Worker y el usuario menciona Kafka: Pregunta si habilita Kafka → espera respuesta.
   - **NO preguntes ni incluyas en el comando:** `--dockerfile`, `--azure-pipelines`, `--tests`, `--image-name`, contactos.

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