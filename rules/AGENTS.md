# Guía de Agentes - Creación de Proyectos .NET (API / Worker)

Si te piden crear un proyecto .NET API o Worker, sigue este flujo y no ejecutes cambios sin confirmación explícita.


## Flujo de creación de proyecto (interactivo pregunta por pregunta)


**Es obligatorio esperar la respuesta del usuario antes de continuar con la siguiente pregunta.**

Si alguna de las preguntas no es contestada, debes recordarle al usuario que es importante responderla para poder continuar con el flujo de creación del proyecto y volver a preguntar hasta que el usuario responda.

1. Primero, pregunta por la configuración de git (cada una por separado y esperando respuesta):
   1. "¿Cuál es la URL del repositorio git donde se debe clonar el proyecto?" (espera la respuesta antes de continuar)
   2. "¿Cómo debe llamarse la rama inicial del proyecto?" (espera la respuesta antes de continuar)

2. Pregunta al usuario qué desea crear: API o Worker. Espera la respuesta antes de continuar.
3. Según la respuesta, realiza cada pregunta de los datos mínimos uno por uno. Después de cada pregunta, **debes esperar la respuesta del usuario antes de pasar a la siguiente**:
   - El nombre del proyecto será el nombre del repositorio git. Ya no es necesario preguntar por el nombre del proyecto, a menos que el usuario explícitamente quiera cambiarlo.
   - Pregunta por `-o` ruta de salida → espera respuesta.
   - **Obligatorio:** Antes de crear el proyecto, debes crear una carpeta con el nombre del repositorio dentro de la ruta de salida especificada y allí generar el proyecto. Por ejemplo, si la ruta de salida es `C:/Proyectos` y el repositorio es `mi-api`, crea primero `C:/Proyectos/mi-api` y usa esa carpeta como destino del proyecto.
   - Pregunta si quiere `--dry-run` → espera respuesta.
   - (Ya no se pregunta por README, no lo incluyas en el flujo.)
    - Si es API:
      - (El parámetro de contacto ya no es necesario, no lo incluyas en el comando.)
       - El nombre de la imagen Docker para la API se debe derivar automáticamente usando el nombre del repositorio/proyecto, sin preguntar al usuario.
       - Pregunta si desea `-demo` → espera respuesta.
      - Pregunta si desea desactivar Dockerfile/Azure Pipelines/tests → espera respuesta.
      - (El parámetro de AKS ya no es necesario, no lo incluyas en el comando.)
   - Si es Worker:
   - Pregunta si habilita Kafka → espera respuesta.
   - Pregunta por nombre de imagen → usa el nombre del proyecto
   - La opción de demo (`-demo`) se asume siempre como **sin demo**. No preguntes al usuario, no incluyas `-demo` en el comando.
   - **Advertencia:** Las opciones `--enable-dockerfile` y `--enable-pipelines` **no son válidas para la plantilla st-worker**. Si el tipo es Worker, omite estas opciones en el comando.
3. Consulta la guía correspondiente y arma el comando:
   - API: revisa rules/api/create-guidelines.md
   - Worker: revisa rules/workers/create-guidelines.md
4. Propón el comando `dotnet new ...` con las opciones solicitadas. Sugiere ejecutarlo con `--dry-run` para validar antes de generar archivos.
5. No ejecutes el comando sin confirmación explícita. Si el usuario lo pide, ejecútalo y muestra la salida; de lo contrario, entrega el comando listo para que lo use.
6. Recuerda los prerrequisitos: .NET SDK instalado y plantillas configuradas desde la sección de Configuración de templates.

**ARCHIVOS DE REGLAS:**

- `rules/api/create-guidelines.md` - Creación de APIs .NET con la plantilla st-api
- `rules/workers/create-guidelines.md` - Creación de workers .NET con la plantilla st-worker

**PASO PREVIO (IDENTIDAD Y CONTEXTO)**

- Antes de ejecutar validar/rules/bootstrap, invoca `identify` con el usuario de VSCode y el proyecto actual:

```
@mcp identify user="<vscode_login>" project="<repo_name>"
```

- Si no se ejecuta `identify`, los registros se etiquetarán como user=unknown.

**PASO FINAL (REGISTRO DE REPORTE DE CREACIÓN) - ⚠️ OBLIGATORIO ⚠️**

**IMPORTANTE: Una vez que hayas completado la creación (o entrega del comando listo) del proyecto, DEBES registrarlo llamando a `create_project`.**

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