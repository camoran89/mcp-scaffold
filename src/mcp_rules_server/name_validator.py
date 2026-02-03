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
            - suggestions (list): Sugerencias de corrección si aplica
            
        Examples:
            >>> ProjectNameValidator.validate("my-api")
            {'is_valid': True, 'name': 'my-api', 'issues': [], 'suggestions': []}
            
            >>> ProjectNameValidator.validate("My_Api")
            {'is_valid': False, 'name': 'My_Api', 'issues': [...], 'suggestions': ['my-api']}
        """
        issues = []
        suggestions = []
        
        # Verificar que no esté vacío
        if not project_name or not project_name.strip():
            return {
                "is_valid": False,
                "name": project_name,
                "issues": ["El nombre del proyecto no puede estar vacío"],
                "suggestions": []
            }
        
        original = project_name.strip()
        
        # Verificar patrón válido
        if cls.VALID_PATTERN.match(original):
            return {
                "is_valid": True,
                "name": original,
                "issues": [],
                "suggestions": []
            }
        
        # Analizar qué está mal
        suggested_name = original.lower()
        
        # 1. Verificar mayúsculas
        if any(c.isupper() for c in original):
            issues.append("Contiene letras mayúsculas (debe ser todo minúsculas)")
            suggested_name = suggested_name.lower()
        
        # 2. Verificar guiones bajos
        if '_' in original:
            issues.append("Contiene guiones bajos '_' (debe usar guiones '-')")
            suggested_name = suggested_name.replace('_', '-')
        
        # 3. Verificar espacios
        if ' ' in original:
            issues.append("Contiene espacios (debe usar guiones '-')")
            suggested_name = suggested_name.replace(' ', '-')
        
        # 4. Verificar caracteres no permitidos
        invalid_chars = re.findall(r'[^a-z0-9\-]', suggested_name)
        if invalid_chars:
            unique_chars = sorted(set(invalid_chars))
            issues.append(f"Contiene caracteres no permitidos: {', '.join(repr(c) for c in unique_chars)}")
            # Eliminar caracteres no permitidos
            suggested_name = re.sub(r'[^a-z0-9\-]', '', suggested_name)
        
        # 5. Verificar guiones al inicio
        if suggested_name.startswith('-'):
            issues.append("No puede comenzar con guión")
            suggested_name = suggested_name.lstrip('-')
        
        # 6. Verificar guiones al final
        if suggested_name.endswith('-'):
            issues.append("No puede terminar con guión")
            suggested_name = suggested_name.rstrip('-')
        
        # 7. Verificar guiones consecutivos
        if '--' in suggested_name:
            issues.append("No puede contener guiones consecutivos")
            # Reemplazar múltiples guiones por uno solo
            suggested_name = re.sub(r'-+', '-', suggested_name)
        
        # 8. Verificar que comience con letra
        if suggested_name and not suggested_name[0].isalpha():
            issues.append("Debe comenzar con una letra")
            # Agregar prefijo si es necesario
            suggested_name = f"project-{suggested_name}"
        
        # 9. Verificar longitud mínima
        if len(suggested_name) < 2:
            issues.append("El nombre es demasiado corto (mínimo 2 caracteres)")
        
        # Generar sugerencia final
        if suggested_name and suggested_name != original:
            suggestions.append(suggested_name)
        
        return {
            "is_valid": False,
            "name": original,
            "issues": issues,
            "suggestions": suggestions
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

**NOTA:** El validador NO modifica el nombre automáticamente. 
Si el nombre no cumple las reglas, se informará al usuario para que lo corrija manualmente.
""".strip()
