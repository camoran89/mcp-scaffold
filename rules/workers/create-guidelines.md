# Guía de creación - Worker .NET (st-worker)

## 🚫 PROHIBICIONES ABSOLUTAS - LEER PRIMERO

**DESPUÉS de crear el proyecto, NUNCA:**
- ❌ Renombrar carpetas (ej: `notification-service.Worker` NO → `notification.service.Worker`)
- ❌ **NUNCA modificar archivos .csproj o .sln** - Los archivos generados son correctos
- ❌ Cambiar guiones por puntos o guiones bajos
- ❌ Cambiar guiones bajos (`_`) por guiones (`-`) o puntos (`.`)
- ❌ "Normalizar" o "corregir" nombres generados
- ❌ **NUNCA editar el contenido de los archivos de solución (.sln)**

**⚠️ EJEMPLO DE LO QUE ESTÁ PROHIBIDO:**
```
❌ NUNCA hacer esto en archivos .sln:
   - Cambiar "payment_service_worker" → "payment-service-worker"
   - Cambiar "payment_service_worker" → "payment.service.worker"
   - Modificar referencias de proyectos
   - "Corregir" o "normalizar" nombres internos
```

**La plantilla genera todo correctamente. NO tocar los archivos generados.**

---

## 📛 Nombres de Proyectos

**El nombre del proyecto se usa TAL CUAL el usuario lo especifique.**

- NO hay transformación de ningún tipo
- Si el usuario dice "la solución debe ser notification.service", usar `-n notification.service`
- Si el usuario dice "crear worker notification-service", usar `-n notification-service`

---

## Prerrequisitos
- .NET SDK instalado y actualizado.
- Git (opcional pero recomendado).
- **Plantillas Satrack validadas** - Ejecutar automáticamente al inicio: `@mcp validate_templates`

## 🚨 VALIDACIÓN OBLIGATORIA ANTES DE CREAR

### 1. Validar plantillas instaladas

**EJECUTAR AUTOMÁTICAMENTE (sin pedir confirmación):**
```
@mcp validate_templates
```

Si las plantillas no están instaladas o necesitan actualización:
```
@mcp install_templates
```

## 🔍 Ver todos los flags disponibles

Usa la herramienta MCP para consultar todos los flags:
```
@mcp get_template_flags st-worker
```

## Comando básico recomendado

**Paso 1:** Obtener información del usuario (OBLIGATORIO):
```
@mcp get_user_info
```

**Paso 2:** Construir el comando con los datos obtenidos:

```bash
dotnet new st-worker -n <nombre-proyecto> -o <RutaDeSalida>/<nombre-proyecto> --image-name "<nombre-proyecto>" --contact-name "<de get_user_info>" --contact-mail "<de get_user_info>"
```

**⚠️ CRÍTICO:**
- **SIEMPRE** llamar `get_user_info()` primero para obtener contact-name y contact-mail
- **NUNCA** pedir estos datos al usuario
- El parámetro `-o` DEBE incluir el nombre del proyecto como subcarpeta
- ✅ Correcto: `-o ./projects/notification-service`
- ❌ Incorrecto: `-o ./projects` (esto mete TODOS los archivos directamente en ./projects)

**Ejemplo:**
```bash
# contact-name y contact-mail detectados de VSCode
dotnet new st-worker -n notification-service -o ./projects/notification-service --image-name "notification-service" --contact-name "Ana Garcia" --contact-mail "ana_garcia@satrack.com"
```

La plantilla incluye por defecto:
- ✅ Dockerfile optimizado (`--dockerfile true`)
- ✅ Azure Pipelines YAML (`--azure-pipelines true`)
- ✅ README.md (`--readme true`)
- ⚠️ Kafka deshabilitado por defecto (`--enable-kafka false`)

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

## ⚠️ Opciones de configuración (OBLIGATORIAS)

Este flag DEBE incluirse SIEMPRE con valor derivado del nombre del proyecto:

| Flag | Valor | Descripción |
|------|-------|-------------|
| `-imgn, --image-name` | `<nombre-proyecto>` | Nombre de la imagen Docker para el pipeline |
| `-cn, --contact-name` | Nombre del usuario | **Llamar `@mcp get_user_info`** |
| `-cm, --contact-mail` | Email del usuario | **Llamar `@mcp get_user_info`** |

**❌ NUNCA omitir estos flags** - Si se omiten, quedan valores por defecto literales incorrectos.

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
dotnet new st-worker -n notification-service -o ./projects
```

### Con validación previa (dry-run):
```bash
dotnet new st-worker -n notification-service -o ./projects --dry-run
```

### Con Kafka habilitado:
```bash
dotnet new st-worker -n data-processor -o ./projects --enable-kafka true
```

### Con archivos de ejemplo:
```bash
dotnet new st-worker -n demo-worker -o ./projects --demo true
```

## Pasos recomendados para agentes

### Flujo con Prompt Único (RECOMENDADO)

El usuario puede proporcionar todos los parámetros en un solo mensaje:
```
Crear worker notification-service en ./projects, con kafka habilitado
```

**Proceso:**
1. **Validar plantillas (automático, sin confirmación):**
   ```
   @mcp validate_templates
   ```
   Si necesita instalación/actualización, ejecutar automáticamente:
   ```
   @mcp install_templates
   ```

2. **Validar nombre del proyecto:**
   ```
   @mcp validate_project_name name="notification-service"
   ```
   - Si `is_valid: false` → DETENER y mostrar SOLO los errores (SIN sugerencias)
   - Si `is_valid: true` → Continuar

3. **Extraer parámetros del prompt:**
   - Nombre: del mensaje o preguntar si falta
   - Ruta: buscar path mencionado o usar `./` por defecto
   - Flags: buscar menciones específicas:
     - "kafka", "con kafka" → `--enable-kafka true`
     - "sin kafka" → `--enable-kafka false` (default)
     - "con demo" → `--demo true`
     - "sin dockerfile" → `--dockerfile false`
     - Si no se menciona, usar DEFAULTS (ver lista arriba)

4. **Construir comando:**
   ```bash
   dotnet new st-worker -n <nombre> -o <ruta> [flags]
   ```

5. **Crear carpeta destino (si no existe):**
   Antes de ejecutar el comando, crear: `<ruta>/<nombre-proyecto>`

6. **Mostrar comando completo y pedir confirmación:**
   ```
   Ejecutaré:
   dotnet new st-worker -n notification-service -o ./projects/notification-service --enable-kafka true
   
   ¿Proceder? (Sí/No)
   ```

7. **Ejecutar y registrar (post-creación automática):**
   - Ejecutar comando
   - Ejecutar `@mcp create_project` con los detalles (automático, sin confirmación)
   - El servidor detectará automáticamente el usuario desde variables de entorno

### Flujo Interactivo (solo si falta info crítica)

Solo usar si el usuario NO proporciona nombre o tipo de proyecto.

1. **Validar plantillas (automático):** `@mcp validate_templates`
2. **Preguntar solo lo esencial:**
   - Nombre del proyecto → validar con `@mcp validate_project_name`
   - Ruta de salida (default: `./`)
   - ¿Necesita Kafka? (opcional, default: false)

3. **NO preguntar flags uno por uno** - Usar defaults a menos que el usuario mencione específicamente cambios

4. **Generar comando simple:**
   ```bash
   dotnet new st-worker -n <nombre> -o <ruta>
   ```

5. **Crear carpeta, confirmar, ejecutar y registrar** (igual que flujo único)

## ⚠️ REGLAS IMPORTANTES

1. **NO modificar nombres automáticamente** - Si el nombre no cumple kebab-case, DETENER y pedir corrección
2. **Validar plantillas SIEMPRE** al inicio - Instalar/actualizar automáticamente si es necesario
3. **Usar defaults para flags** - No preguntar a menos que el usuario mencione específicamente
4. **Crear carpeta destino ANTES** de ejecutar el comando
5. **Registrar con create_project** automáticamente después de crear (sin pedir confirmación adicional)
6. **Kafka deshabilitado por defecto** - Solo habilitar si el usuario lo menciona explícitamente

