# Guía de creación - Worker .NET (st-worker)

## Prerrequisitos
- .NET SDK instalado y actualizado.
- Git (opcional pero recomendado).
- Plantillas instaladas y actualizadas siguiendo la sección de Configuración de templates. **La plantilla st-worker es OBLIGATORIA para crear el proyecto.**

## 🔍 Ver todos los flags disponibles

Usa la herramienta MCP para consultar todos los flags:
```
@mcp-create-project get_template_flags st-worker
```

## Comando básico recomendado

Para la mayoría de los casos, usa el comando simple:

```bash
dotnet new st-worker -n <NombreDelProyecto> -o <RutaDeSalida>
```

**Ejemplo:**
```bash
dotnet new st-worker -n MiWorkerService -o ./MiCarpeta
```

La plantilla incluye por defecto:
- ✅ Dockerfile optimizado
- ✅ Azure Pipelines YAML
- ✅ Configuración básica de Worker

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

- `-p:d, --dockerfile`: Agrega Dockerfile optimizado (predeterminado: true).
- `-ap, --azure-pipelines`: Agrega pipeline YAML (predeterminado: true).
- `-ekafka, --enable-kafka`: Habilita configuración para Kafka (predeterminado: false).
- `-demo`: Incluye archivos de ejemplo (predeterminado: false).
- `-imgn, --image-name`: Nombre de la imagen para el pipeline (predeterminado: image-name).

## 🛠️ Construir comando con validación

Usa la herramienta MCP para construir y validar el comando automáticamente:

```
@mcp-create-project build_template_command 
  template_name="st-worker"
  project_name="MiWorkerService"
  output_path="./MiCarpeta"
  enable-kafka=True
```

Esto generará el comando completo con validación de flags.

## Ejemplos de uso

### Caso básico (recomendado):
```bash
dotnet new st-worker -n MiWorkerService -o ./MiCarpeta
```

### Con validación previa (dry-run):
```bash
dotnet new st-worker -n MiWorkerService -o ./MiCarpeta --dry-run
```

### Con Kafka habilitado:
```bash
dotnet new st-worker -n MiWorkerService -o ./MiCarpeta --enable-kafka true
```

### Con archivos de ejemplo (NO recomendado para workers):
```bash
dotnet new st-worker -n MiWorkerService -o ./MiCarpeta -demo
```

## Pasos recomendados para agentes

1. **Preguntar solo lo esencial:**
   - Nombre del proyecto (o usar nombre del repositorio)
   - Ruta de salida
   - Si desea `--dry-run` para validar
   - Si necesita Kafka: `--enable-kafka true` (opcional, solo si el usuario lo menciona)

2. **Generar comando simple:**
   ```bash
   dotnet new st-worker -n <nombre> -o <ruta>
   ```

3. **NO incluir opciones por defecto:** Las plantillas ya tienen valores apropiados para `--dockerfile`, `--azure-pipelines`, `--image-name`, etc. Solo agrégalas si el usuario explícitamente quiere cambiarlas.

4. **NO incluir `-demo`**: Para workers, no se recomienda usar demo. Solo inclúyelo si el usuario explícitamente lo solicita.

5. Sugerir ejecutar primero con `--dry-run` si el usuario quiere validar sin generar archivos.
3. Sugerir ejecutar primero con `--dry-run` si el usuario quiere validar sin generar archivos.
4. Ejecutar el comando solo con confirmación explícita del usuario y compartir la salida.
5. Tras la ejecución exitosa, el agente debe registrar el reporte de creación automáticamente usando `create_project` (sin requerir confirmación adicional).
