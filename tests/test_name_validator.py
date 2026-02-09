"""
Tests para el validador de nombres de proyectos.

El validador actual acepta cualquier nombre sin validación.
Solo rechaza nombres vacíos.
"""
import pytest
from mcp_rules_server.name_validator import ProjectNameValidator


class TestProjectNameValidator:
    """Tests para validación de nombres de proyectos."""
    
    def test_all_names_accepted(self):
        """Prueba que todos los nombres son aceptados sin validación."""
        test_names = [
            "my-api",
            "payment-service",
            "MyApi",
            "My_API",
            "myApi",
            "MY-API",
            "my_api",
            "my_first_api",
            "my api",
            "payment service",
            "-my-api",
            "my-api-",
            "my--api",
            "my@api",
            "my.api",
            "123-api",
            "a",
            "really-long-project-name-with-many-words",
            "My_First API",
        ]
        
        for name in test_names:
            result = ProjectNameValidator.validate(name)
            assert result["is_valid"] is True, f"Expected '{name}' to be valid"
            assert result["name"] == name, f"Name should not be modified"
            assert len(result["issues"]) == 0, f"Should have no issues"
    
    def test_empty_name_rejected(self):
        """Prueba rechazo de nombres vacíos."""
        empty_names = ["", "   ", "\t", "\n", None]
        
        for name in empty_names:
            result = ProjectNameValidator.validate(name)
            assert result["is_valid"] is False, f"Empty name '{repr(name)}' should be rejected"
            assert any("vacío" in issue.lower() for issue in result["issues"])
    
    def test_name_not_modified(self):
        """Verifica que el nombre original nunca se modifica."""
        test_names = [
            "My_API",
            "myApi",
            "my api",
            "-my-api-",
            "my--api",
            "payment-service",
        ]
        
        for name in test_names:
            result = ProjectNameValidator.validate(name)
            assert result["name"] == name, "El nombre original no debe modificarse"
    
    def test_stripped_whitespace(self):
        """Verifica que se elimina whitespace al inicio/final."""
        result = ProjectNameValidator.validate("  my-api  ")
        assert result["is_valid"] is True
        assert result["name"] == "my-api", "Should strip whitespace"
    
    def test_get_validation_rules(self):
        """Prueba obtención de información sobre nombres."""
        rules = ProjectNameValidator.get_validation_rules()
        assert isinstance(rules, str)
        assert "TAL CUAL" in rules
        assert "no se aplica" in rules.lower() or "sin validación" in rules.lower()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
