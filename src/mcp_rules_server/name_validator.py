"""
Validador de nombres de proyectos para plantillas Satrack.

Los nombres deben seguir el formato kebab-case (palabras separadas por guiones):
- ✅ Válido: my-api, my-first-api, user-service
- ❌ Inválido: my_api, MyFirstApi, myApi, My-Api, my-api-
"""
import re
from typing import Dict, Any


class ProjectNameValidator:
    """Valida nombres de proyectos según convenciones Satrack."""
    
    # Patrón para kebab-case válido: letras minúsculas y números, separados por guiones
    # - Debe comenzar con letra minúscula
    # - Puede contener letras minúsculas, números y guiones
    # - No puede terminar en guión
    # - No puede tener guiones consecutivos
    VALID_PATTERN = re.compile(r'^[a-z][a-z0-9]*(-[a-z0-9]+)*$')
    
    @classmethod
    def validate(cls, project_name: str) -> Dict[str, Any]:
        """
        Valida el nombre del proyecto sin modificarlo.
        
        Args:
            project_name: Nombre del proyecto a validar
            
        Returns:
            Dict con:
            - is_valid (bool): True si el nombre es válido
            - name (str): Nombre original sin modificar
            - issues (list): Lista de problemas encontrados
            
        Examples:
            >>> ProjectNameValidator.validate("my-api")
            {'is_valid': True, 'name': 'my-api', 'issues': []}
            
            >>> ProjectNameValidator.validate("My_Api")
            {'is_valid': False, 'name': 'My_Api', 'issues': [...]}
        """
        issues = []
        
        # Verificar que no esté vacío
        if not project_name or not project_name.strip():
            return {
                "is_valid": False,
                "name": project_name,
                "issues": ["El nombre del proyecto no puede estar vacío"]
            }
        
        original = project_name.strip()
        
        # Verificar patrón válido
        if cls.VALID_PATTERN.match(original):
            return {
                "is_valid": True,
                "name": original,
                "issues": []
            }
        
        # Analizar qué está mal - SOLO para reportar errores, NO para generar sugerencias
        
        # 1. Verificar mayúsculas
        if any(c.isupper() for c in original):
            issues.append("Contiene letras mayúsculas (debe ser todo minúsculas)")
        
        # 2. Verificar guiones bajos
        if '_' in original:
            issues.append("Contiene guiones bajos '_' (debe usar guiones '-')")
        
        # 3. Verificar espacios
        if ' ' in original:
            issues.append("Contiene espacios (debe usar guiones '-')")
        
        # 4. Verificar caracteres no permitidos (excepto guiones y alfanuméricos en minúscula)
        invalid_chars = re.findall(r'[^a-z0-9\-A-Z_ ]', original)
        if invalid_chars:
            unique_chars = sorted(set(invalid_chars))
            issues.append(f"Contiene caracteres no permitidos: {', '.join(repr(c) for c in unique_chars)}")
        
        # 5. Verificar guiones al inicio
        if original.startswith('-'):
            issues.append("No puede comenzar con guión")
        
        # 6. Verificar guiones al final
        if original.endswith('-'):
            issues.append("No puede terminar con guión")
        
        # 7. Verificar guiones consecutivos
        if '--' in original:
            issues.append("No puede contener guiones consecutivos")
        
        # 8. Verificar que comience con letra (minúscula requerida)
        if original and not original[0].islower():
            if original[0].isdigit():
                issues.append("Debe comenzar con una letra (no con número)")
            elif not original[0].isalpha():
                issues.append("Debe comenzar con una letra")
        
        # 9. Verificar longitud mínima
        if len(original) < 2:
            issues.append("El nombre es demasiado corto (mínimo 2 caracteres)")
        
        return {
            "is_valid": False,
            "name": original,
            "issues": issues
        }
    
    @classmethod
    def get_validation_rules(cls) -> str:
        """
        Retorna las reglas de validación en formato legible.
        
        Returns:
            String con las reglas de nombrado
        """
        return """
**REGLAS DE NOMBRADO DE PROYECTOS SATRACK**

Los nombres de proyectos deben seguir el formato kebab-case:

✅ **Formato válido:**
- Solo letras minúsculas (a-z)
- Números permitidos (0-9)
- Palabras separadas por guiones (-)
- Debe comenzar con letra minúscula
- No puede terminar en guión
- No puede tener guiones consecutivos

✅ **Ejemplos válidos:**
- my-api
- user-service
- payment-gateway-v2
- api-customer-management

❌ **Ejemplos inválidos:**
- My_Api (mayúsculas y guiones bajos)
- my_first_api (guiones bajos en lugar de guiones)
- MyFirstApi (PascalCase no permitido)
- myApi (camelCase no permitido)
- my-api- (termina en guión)
- -my-api (comienza con guión)
- my--api (guiones consecutivos)
- my api (espacios no permitidos)

**NOTA:** El validador NO modifica el nombre automáticamente ni proporciona sugerencias.
Si el nombre no cumple las reglas, se informará al usuario con los errores específicos 
encontrados para que corrija el nombre manualmente.
""".strip()
