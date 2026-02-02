# Guía de creación - API .NET (st-api)

## Prerrequisitos
- .NET SDK instalado y actualizado.
- Git (opcional pero recomendado).
- Plantillas instaladas y actualizadas siguiendo la sección de Configuración de templates. **La plantilla st-api es OBLIGATORIA para crear el proyecto.**

## 🔍 Ver todos los flags disponibles

Usa la herramienta MCP para consultar todos los flags:
```
@mcp-create-project get_template_flags st-api
```

## Comando básico recomendado

Para la mayoría de los casos, usa el comando simple:

```bash
dotnet new st-api -n <NombreDelProyecto> -o <RutaDeSalida>
```

**Ejemplo:**
```bash
dotnet new st-api -n MiProyectoAPI -o ./MiCarpeta
```

La plantilla incluye por defecto:
- ✅ Dockerfile optimizado (`--dockerfile true`)
- ✅ Azure Pipelines YAML (`--azure-pipelines true`)
- ✅ Proyectos de pruebas (`--tests true`)
- ✅ README.md (`--readme true`)
- ✅ Healthchecks (`--healthcheck true`)

Solo agrega opciones adicionales si necesitas cambiar estos valores por defecto.

## Opciones adicionales (solo si es necesario)

### Opciones básicas del comando dotnet
- `-n, --name <name>`: Nombre del proyecto a crear.
- `-o, --output <output>`: Ruta de salida.
- `--dry-run`: Muestra un resumen sin crear el proyecto.
- `--force`: Fuerza la generación si existen archivos.
- `--no-update-check`: Deshabilita la comprobación de actualizaciones.
- `--project <project>`: Proyecto para evaluación de contexto.
- `-lang, --language <C#>`: Lenguaje de la plantilla (predeterminado: C#).
- `--type <solution>`: Tipo de plantilla (predeterminado: solution).

## Opciones de plantilla
- `-r, --readme`: Agrega README.md (predeterminado: true).
- `-p:d, --dockerfile`: Agrega Dockerfile optimizado (predeterminado: true).
- `-ap, --azure-pipelines`: Agrega pipeline YAML (predeterminado: true).
- `-t, --tests`: Agrega proyectos de pruebas (predeterminado: true).
- `-demo`: Incluye archivos de ejemplo (predeterminado: false).
- `-imgn, --image-name`: Nombre de la imagen para el pipeline.
- `-cn, --contact-name`: Nombre de contacto para Swagger UI.
- `-cm, --contact-mail`: Correo de contacto para Swagger UI.
- `-maks, --master-aks`: Nombre que se le asigna al AKS.

## 🛠️ Construir comando con validación

Usa la herramienta MCP para construir y validar el comando automáticamente:

```
@mcp-create-project build_template_command 
  template_name="st-api"
  project_name="MiProyectoAPI"
  output_path="./MiCarpeta"
  demo=True
  tests=True
```

Esto generará el comando completo con validación de flags.

## Ejemplos de uso

### Caso básico (recomendado):
```bash
dotnet new st-api -n MiProyectoAPI -o ./MiCarpeta
```

### Con validación previa (dry-run):
```bash
dotnet new st-api -n MiProyectoAPI -o ./MiCarpeta --dry-run
```

### Con archivos de ejemplo/demo:
```bash
dotnet new st-api -n MiProyectoAPI -o ./MiCarpeta -demo
```

### Desactivando características específicas:
```bash
dotnet new st-api -n MiProyectoAPI --dockerfile false --azure-pipelines false
```

## Pasos recomendados para agentes

1. **Preguntar solo lo esencial:**
   - Nombre del proyecto (o usar nombre del repositorio)
   - Ruta de salida
   - Si desea `--dry-run` para validar
   - Si desea `-demo` para incluir ejemplos (opcional, solo si el usuario lo menciona)

2. **Generar comando simple:**
   ```bash
   dotnet new st-api -n <nombre> -o <ruta>
   ```

3. **NO incluir opciones por defecto:** Las plantillas ya tienen valores apropiados para `--dockerfile`, `--azure-pipelines`, `--tests`, `--image-name`, etc. Solo agrégalas si el usuario explícitamente quiere cambiarlas.

4. Sugerir ejecutar primero con `--dry-run` si el usuario quiere validar sin generar archivos.
5. Tras la ejecución exitosa, el agente debe registrar el reporte de creación automáticamente usando `create_project` (sin requerir confirmación adicional).
