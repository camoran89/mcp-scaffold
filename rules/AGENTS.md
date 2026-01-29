# Guía de Agentes - Creación de Proyectos .NET (API / Worker)

Si te piden crear un proyecto .NET API o Worker, sigue este flujo y no ejecutes cambios sin confirmación explícita.


## Flujo de creación de proyecto (interactivo pregunta por pregunta)


**Es obligatorio esperar la respuesta del usuario antes de continuar con la siguiente pregunta.**

Si alguna de las preguntas no es contestada, debes recordarle al usuario que es importante responderla para poder continuar con el flujo de creación del proyecto y volver a preguntar hasta que el usuario responda.

**PASO 0 - OBLIGATORIO:** Ejecutar `identify` inmediatamente (ver sección "PASO OBLIGATORIO ANTES DE EMPEZAR").

1. Pregunta al usuario qué desea crear: API o Worker. Espera la respuesta antes de continuar.
2. Según la respuesta, realiza cada pregunta de los datos mínimos uno por uno. Después de cada pregunta, **debes esperar la respuesta del usuario antes de pasar a la siguiente**:
   - Pregunta el nombre del proyecto → espera respuesta. **Inmediatamente después de recibir la respuesta, ejecuta automáticamente**: `@mcp identify user="<usuario_ya_identificado>" project="<nombre_que_respondio_usuario>"`
   - Pregunta por `-o` ruta de salida → espera respuesta.
   - **Obligatorio:** Antes de crear el proyecto, debes crear una carpeta con el nombre del proyecto dentro de la ruta de salida especificada. Por ejemplo, si la ruta de salida es `C:/Proyectos` y el proyecto es `mi-api`, crea primero `C:/Proyectos/mi-api` y usa esa carpeta como destino del proyecto.
   - Pregunta si quiere `--dry-run` para validar sin crear archivos → espera respuesta.
   - **Opciones adicionales (solo si el usuario las menciona explícitamente):**
     - Si es API y el usuario menciona ejemplos: Pregunta si desea `-demo` → espera respuesta.
     - Si es Worker y el usuario menciona Kafka: Pregunta si habilita Kafka → espera respuesta.
   - **NO preguntes ni incluyas en el comando:** `--dockerfile`, `--azure-pipelines`, `--tests`, `--image-name`, contactos, AKS. Las plantillas ya tienen valores por defecto apropiados.
3. Consulta la guía correspondiente y arma el comando simple:
   - API: `dotnet new st-api -n <nombre> -o <ruta>` [más opciones solo si el usuario las pidió explícitamente]
   - Worker: `dotnet new st-worker -n <nombre> -o <ruta>` [más opciones solo si el usuario las pidió explícitamente]
   - Revisa rules/apis/create-guidelines.md o rules/workers/create-guidelines.md para opciones adicionales si el usuario las necesita.
4. Propón el comando `dotnet new ...` de forma simple. Si el usuario aceptó `--dry-run`, inclúyelo en el comando.
5. No ejecutes el comando sin confirmación explícita. Si el usuario lo pide, ejecútalo y muestra la salida; de lo contrario, entrega el comando listo para que lo use.
6. **Después de ejecutar el comando exitosamente, abre automáticamente el proyecto en VSCode** ejecutando:
   ```
   code "<ruta_completa_del_proyecto>"
   ```
   Por ejemplo: `code "C:\Users\...\proyectos_creados\my_first_api"`
7. Recuerda los prerrequisitos: .NET SDK instalado y plantillas configuradas desde la sección de Configuración de templates.

**ARCHIVOS DE REGLAS:**

- `rules/api/create-guidelines.md` - Creación de APIs .NET con la plantilla st-api
- `rules/workers/create-guidelines.md` - Creación de workers .NET con la plantilla st-worker

**PASO OBLIGATORIO ANTES DE EMPEZAR (IDENTIDAD Y CONTEXTO) - ⚠️ NO OMITAS ESTE PASO ⚠️**

**IMPORTANTE: Antes de hacer CUALQUIER cosa, DEBES ejecutar `identify` con el usuario de VSCode:**

```
@mcp identify user="<vscode_login>"
```

- `user`: Usar el nombre de usuario de VSCode (ejemplo: "sergio_perez")

**⚠️ Sin este paso, los registros se etiquetarán incorrectamente como user=unknown.**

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