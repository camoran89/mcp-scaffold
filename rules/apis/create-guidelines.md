# Guía de creación - API .NET (st-api)

## Prerrequisitos
- .NET SDK instalado y actualizado.
- Git (opcional pero recomendado).
- Plantillas instaladas y actualizadas siguiendo la sección de Configuración de templates. **La plantilla st-api es OBLIGATORIA para crear el proyecto.**

## Comando base

```bash
dotnet new st-api [opciones] [opciones de plantilla]
```

> **IMPORTANTE:** El comando de creación SIEMPRE debe incluir la plantilla `st-api`. No es opcional ni puede omitirse.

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
- `-hck, --healthcheck`: Habilita healthchecks (predeterminado: true).
- `-t, --tests`: Agrega proyectos de pruebas (predeterminado: true).
- `-demo`: Incluye archivos de ejemplo (predeterminado: false).
- `-imgn, --image-name`: Nombre de la imagen para el pipeline.
- `-cn, --contact-name`: Nombre de contacto para Swagger UI.
- `-cm, --contact-mail`: Correo de contacto para Swagger UI.
- `-maks, --master-aks`: Nombre que se le asigna al AKS.

## Ejemplos de uso
- Proyecto básico:
  ```bash
  dotnet new st-api -n MiProyectoAPI
  ```
- Proyecto con opciones personalizadas:
  ```bash
  dotnet new st-api -n MiProyectoAPI -o ./MiCarpeta --contact-name "Juan Pérez" --contact-mail "juan@empresa.com" --image-name "mi-api-image" -demo
  ```
- Proyecto sin algunas características:
  ```bash
  dotnet new st-api -n MiProyectoAPI --dockerfile false --azure-pipelines false
  ```

## Pasos recomendados para agentes
1. Confirmar con el usuario: nombre del proyecto, ruta de salida, si desea demo, contacto (nombre y correo), nombre de imagen, y si desea desactivar Dockerfile/Azure Pipelines/healthchecks/tests.
2. Construir el comando `dotnet new st-api` con las opciones solicitadas. **La plantilla st-api es obligatoria.**
3. Sugerir ejecutar primero con `--dry-run` si el usuario quiere validar sin generar archivos.
4. Ejecutar el comando solo con confirmación explícita del usuario y compartir la salida.
5. Tras la ejecución exitosa, el agente debe registrar el reporte de creación automáticamente usando `create_project` (sin requerir confirmación adicional).
