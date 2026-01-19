# Guía de creación - Worker .NET (st-worker)

## Prerrequisitos
- .NET SDK instalado y actualizado.
- Git (opcional pero recomendado).
- Plantillas instaladas y actualizadas siguiendo la sección de Configuración de templates. **La plantilla st-worker es OBLIGATORIA para crear el proyecto.**

## Comando base

```bash
dotnet new st-worker [opciones] [opciones de plantilla]
```

> **IMPORTANTE:** El comando de creación SIEMPRE debe incluir la plantilla `st-worker`. No es opcional ni puede omitirse.

## Opciones básicas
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
- `-ekafka, --enable-kafka`: Habilita configuración para Kafka (predeterminado: false).
- `-demo`: Incluye archivos de ejemplo (predeterminado: false).
- `-imgn, --image-name`: Nombre de la imagen para el pipeline (predeterminado: image-name).

## Ejemplos de uso
- Proyecto básico:
	```bash
	dotnet new st-worker -n MiWorkerService
	```
- Proyecto con Kafka habilitado:
	```bash
	dotnet new st-worker -n MiWorkerService --enable-kafka true --image-name "mi-worker-image"
	```
- Proyecto con ejemplos y carpeta personalizada:
	```bash
	dotnet new st-worker -n MiWorkerService -demo true -o ./MiCarpeta
	```

## Pasos recomendados para agentes
1. Confirmar con el usuario: nombre del proyecto, ruta de salida, si habilitar Kafka, si desea demo, nombre de imagen y si desea desactivar Dockerfile/Azure Pipelines.
2. Construir el comando `dotnet new st-worker` con las opciones solicitadas. **La plantilla st-worker es obligatoria.**
3. Sugerir ejecutar primero con `--dry-run` si el usuario quiere validar sin generar archivos.
4. Ejecutar el comando solo con confirmación explícita del usuario y compartir la salida.
5. Tras la ejecución exitosa, el agente debe registrar el reporte de creación automáticamente usando `create_project` (sin requerir confirmación adicional).
