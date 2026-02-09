# Guía de creación - API .NET (st-api)

## 🚫 PROHIBICIONES ABSOLUTAS

**DESPUÉS de crear el proyecto, NUNCA:**
- ❌ Renombrar carpetas (ej: `payment-service.Api` NO → `payment.service.Api`)
- ❌ Modificar archivos .csproj o .sln
- ❌ Cambiar guiones por puntos o guiones bajos
- ❌ "Normalizar" o "corregir" nombres generados

**La plantilla genera todo correctamente. NO tocar.**

---

## 📛 Convención de Nombres - IMPORTANTE

### Parámetro `-n` (nombre del proyecto)
**SIEMPRE en kebab-case:** `payment-service-test-local`

### Conversión Automática de la Plantilla
La plantilla Satrack genera **automáticamente** los nombres internos:
- **Entrada (-n):** `payment-service-test-local` (kebab-case)
- **Solución generada:** `payment.service.test.local.sln` (con puntos)
- **Proyectos generados:** `payment.service.test.local.Api`, `payment.service.test.local.Domain`, etc.

### ⚠️ Si el usuario menciona nombres con puntos
Cuando el usuario dice algo como:
> "la solución debe llamarse payment.service.test.local"

Esto es **SOLO INFORMATIVO** - indica cómo espera que la plantilla genere la solución.
- **NO validar** ese nombre con las reglas de kebab-case
- **NO intentar** usar ese nombre en el parámetro `-n`
- **EXTRAER** el nombre en kebab-case: `payment-service-test-local`
- **USAR** el kebab-case en `-n`, la plantilla generará la solución correctamente

**Ejemplo de prompt del usuario:**
> "Crear API payment-service-test-local, la solución debe ser payment.service.test.local"

**Interpretación correcta:**
- Nombre para `-n`: `payment-service-test-local` ✅
- La plantilla generará: `payment.service.test.local.sln` automáticamente ✅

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

### 2. Validar nombre del proyecto

**FORMATO OBLIGATORIO: kebab-case**
- ✅ Válido: `my-api`, `payment-service`, `user-management-api`
- ❌ Inválido: `My_Api`, `MyApi`, `my_api`, `myApi`

**Validar antes de continuar:**
```
@mcp validate_project_name name="<nombre>"
```

**Si el nombre es inválido:**
- Mostrar ÚNICAMENTE los errores del validador
- **DETENER el proceso** - No continuar hasta que el usuario corrija el nombre
- **PROHIBIDO: modificar, sugerir, o mostrar cómo debería ser el nombre correcto**

## 🔍 Ver todos los flags disponibles

Usa la herramienta MCP para consultar todos los flags:
```
@mcp get_template_flags st-api
```

## Comando básico recomendado

Para la mayoría de los casos, usa el comando con configuración automática:

```bash
dotnet new st-api -n <nombre-proyecto> -o <RutaDeSalida> --image-name "<nombre-proyecto>" --master-aks "<nombre-proyecto>" --contact-name "<nombre-usuario>" --contact-mail "<email-usuario>"
```

**Ejemplo:**
```bash
dotnet new st-api -n payment-service -o ./projects --image-name "payment-service" --master-aks "payment-service" --contact-name "Juan Perez" --contact-mail "juan_perez@satrack.com"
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

## ⚠️ Opciones de configuración (OBLIGATORIAS)

Estos flags DEBEN incluirse SIEMPRE con valores derivados del nombre del proyecto y usuario:

| Flag | Valor | Descripción |
|------|-------|-------------|
| `-imgn, --image-name` | `<nombre-proyecto>` | Nombre de la imagen Docker para el pipeline |
| `-maks, --master-aks` | `<nombre-proyecto>` | Nombre del AKS en el pipeline |
| `-cn, --contact-name` | `<nombre-usuario>` | Nombre de contacto para Swagger UI |
| `-cm, --contact-mail` | `<email-usuario>` | Email de contacto para Swagger UI |

**❌ NUNCA omitir estos flags** - Si se omiten, quedan valores por defecto incorrectos como "image-name" y "master-aks" literales.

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

### Flujo con Prompt Único (RECOMENDADO)

El usuario puede proporcionar todos los parámetros en un solo mensaje:
```
Crear API payment-service en ./projects, con dockerfile, sin tests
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
   @mcp validate_project_name name="payment-service"
   ```
   - Si `is_valid: false` → DETENER y mostrar SOLO los errores (SIN sugerencias)
   - Si `is_valid: true` → Continuar

3. **Extraer parámetros del prompt:**
   - Nombre: del mensaje o preguntar si falta
   - Ruta: buscar path mencionado o usar `./` por defecto
   - Flags: buscar menciones específicas:
     - "sin tests" → `--tests false`
     - "con demo" → `--demo true`
     - "sin dockerfile" → `--dockerfile false`
     - Si no se menciona, usar DEFAULTS (ver lista arriba)

4. **Construir comando:**
   ```bash
   dotnet new st-api -n <nombre> -o <ruta> [flags]
   ```

5. **Crear carpeta destino (si no existe):**
   Antes de ejecutar el comando, crear: `<ruta>/<nombre-proyecto>`

6. **Mostrar comando completo y pedir confirmación:**
   ```
   Ejecutaré:
   dotnet new st-api -n payment-service -o ./projects/payment-service
   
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
   - ¿Cambiar algún flag por defecto? (opcional)

3. **NO preguntar flags uno por uno** - Usar defaults a menos que el usuario mencione específicamente cambios

4. **Generar comando simple:**
   ```bash
   dotnet new st-api -n <nombre> -o <ruta>
   ```

5. **Crear carpeta, confirmar, ejecutar y registrar** (igual que flujo único)

## ⚠️ REGLAS IMPORTANTES

1. **NO modificar nombres automáticamente** - Si el nombre no cumple kebab-case, DETENER y pedir corrección
2. **Validar plantillas SIEMPRE** al inicio - Instalar/actualizar automáticamente si es necesario
3. **Usar defaults para flags** - No preguntar a menos que el usuario mencione específicamente
4. **Crear carpeta destino ANTES** de ejecutar el comando
5. **Registrar con create_project** automáticamente después de crear (sin pedir confirmación adicional)
