"""
Acepta cualquier nombre de proyecto sin validación.

El nombre se usa TAL CUAL el usuario lo especifique.
"""
from typing import Dict, Any


class ProjectNameValidator:
    """Acepta cualquier nombre de proyecto tal cual el usuario lo especifique."""
    
    @classmethod
    def validate(cls, project_name: str) -> Dict[str, Any]:
        """
        Acepta el nombre del proyecto tal cual sin validación.
        
        Args:
            project_name: Nombre del proyecto
            
        Returns:
            Dict con:
            - is_valid (bool): Siempre True (solo False si vacío)
            - name (str): Nombre original sin modificar
            - issues (list): Vacío si válido
            
        Examples:
            >>> ProjectNameValidator.validate("my-api")
            {'is_valid': True, 'name': 'my-api', 'issues': []}
            
            >>> ProjectNameValidator.validate("My_Api")
            {'is_valid': True, 'name': 'My_Api', 'issues': []}
        """
        # Solo verificar que no esté vacío
        if not project_name or not project_name.strip():
            return {
                "is_valid": False,
                "name": project_name,
                "issues": ["El nombre del proyecto no puede estar vacío"]
            }
        
        original = project_name.strip()
        
        # Aceptar cualquier nombre sin validación
        return {
            "is_valid": True,
            "name": original,
            "issues": []
        }
    
    @classmethod
    def get_validation_rules(cls) -> str:
        """
        Retorna información sobre el manejo de nombres.
        
        Returns:
            String con la información
        """
        return """
**NOMBRES DE PROYECTOS SATRACK**

El nombre del proyecto se usa TAL CUAL el usuario lo especifique.
No se aplica ninguna validación ni transformación.

**Ejemplos:**
- Si el usuario dice "my-api" → se usa "my-api"
- Si el usuario dice "My_Api" → se usa "My_Api"
- Si el usuario dice "myapi123" → se usa "myapi123"

**La plantilla Satrack convierte el nombre internamente:**
- Si se usa `-n payment-service`, la plantilla genera:
  - `payment.service.sln`
  - `payment.service.Api/`
  - etc.
""".strip()
