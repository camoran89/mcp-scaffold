"""
Script de debug para ejecutar un comando de template y ver qué pasa
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from validate_template.validate_template_flags import FlagCombinationValidator

# Crear validator
validator = FlagCombinationValidator(
    "st-api",
    str(Path(__file__).parent / "projects" / "debug_test"),
    use_dry_run=False  # Creación real
)

# Obtener primera combinación
combinations = validator.generate_boolean_combinations()
print(f"Total combinations: {len(combinations)}")
print(f"\nFirst combination:")
first_combo = combinations[0]
for key, value in first_combo.items():
    print(f"  {key}: {value}")

# Ejecutar comando
print(f"\nExecuting command...")
success, stdout, stderr = validator.execute_template_command(first_combo, test_id=1)

print(f"\nSuccess: {success}")
print(f"\nStdout:\n{stdout}")
print(f"\nStderr:\n{stderr}")

# Verificar directorio
test_dir = Path(validator.output_base_dir) / "test_0001"
print(f"\nTest directory exists: {test_dir.exists()}")
if test_dir.exists():
    files = list(test_dir.iterdir())
    print(f"Files in directory: {len(files)}")
    for f in files[:10]:  # Primeros 10
        print(f"  - {f.name}")
