"""
Tests para el validador de nombres de proyectos.
"""
import pytest
from mcp_rules_server.name_validator import ProjectNameValidator


class TestProjectNameValidator:
    """Tests para validación de nombres de proyectos."""
    
    def test_valid_names(self):
        """Prueba nombres válidos en formato kebab-case."""
        valid_names = [
            "my-api",
            "payment-service",
            "user-management-api",
            "api-v2",
            "worker-123",
            "a",  # Mínimo válido
            "api",
            "my-first-api",
            "really-long-project-name-with-many-words",
        ]
        
        for name in valid_names:
            result = ProjectNameValidator.validate(name)
            assert result["is_valid"] is True, f"Expected {name} to be valid"
            assert result["name"] == name
            assert len(result["issues"]) == 0
            assert len(result["suggestions"]) == 0
    
    def test_uppercase_letters(self):
        """Prueba rechazo de nombres con mayúsculas."""
        invalid_names = [
            ("MyApi", ["my-api"]),
            ("My-Api", ["my-api"]),
            ("myApi", ["myapi"]),
            ("MY-API", ["my-api"]),
        ]
        
        for name, expected_suggestions in invalid_names:
            result = ProjectNameValidator.validate(name)
            assert result["is_valid"] is False
            assert "mayúsculas" in " ".join(result["issues"]).lower()
            assert result["suggestions"] == expected_suggestions
    
    def test_underscores(self):
        """Prueba rechazo de nombres con guiones bajos."""
        invalid_names = [
            ("my_api", ["my-api"]),
            ("my_first_api", ["my-first-api"]),
            ("user_management_service", ["user-management-service"]),
        ]
        
        for name, expected_suggestions in invalid_names:
            result = ProjectNameValidator.validate(name)
            assert result["is_valid"] is False
            assert "guiones bajos" in " ".join(result["issues"]).lower()
            assert result["suggestions"] == expected_suggestions
    
    def test_spaces(self):
        """Prueba rechazo de nombres con espacios."""
        invalid_names = [
            ("my api", ["my-api"]),
            ("payment service", ["payment-service"]),
        ]
        
        for name, expected_suggestions in invalid_names:
            result = ProjectNameValidator.validate(name)
            assert result["is_valid"] is False
            assert "espacios" in " ".join(result["issues"]).lower()
            assert result["suggestions"] == expected_suggestions
    
    def test_leading_hyphen(self):
        """Prueba rechazo de nombres que comienzan con guión."""
        result = ProjectNameValidator.validate("-my-api")
        assert result["is_valid"] is False
        assert any("comenzar" in issue.lower() for issue in result["issues"])
    
    def test_trailing_hyphen(self):
        """Prueba rechazo de nombres que terminan con guión."""
        result = ProjectNameValidator.validate("my-api-")
        assert result["is_valid"] is False
        assert any("terminar" in issue.lower() for issue in result["issues"])
    
    def test_consecutive_hyphens(self):
        """Prueba rechazo de nombres con guiones consecutivos."""
        result = ProjectNameValidator.validate("my--api")
        assert result["is_valid"] is False
        assert any("consecutivos" in issue.lower() for issue in result["issues"])
    
    def test_invalid_characters(self):
        """Prueba rechazo de nombres con caracteres especiales."""
        invalid_names = [
            "my@api",
            "my.api",
            "my/api",
            "my\\api",
            "my#api",
            "my$api",
            "my%api",
        ]
        
        for name in invalid_names:
            result = ProjectNameValidator.validate(name)
            assert result["is_valid"] is False
            assert any("no permitidos" in issue.lower() for issue in result["issues"])
    
    def test_starts_with_number(self):
        """Prueba rechazo de nombres que comienzan con número."""
        result = ProjectNameValidator.validate("123-api")
        assert result["is_valid"] is False
        assert any("comenzar con una letra" in issue.lower() for issue in result["issues"])
    
    def test_empty_name(self):
        """Prueba rechazo de nombres vacíos."""
        empty_names = ["", "   ", "\t", "\n"]
        
        for name in empty_names:
            result = ProjectNameValidator.validate(name)
            assert result["is_valid"] is False
            assert any("vacío" in issue.lower() for issue in result["issues"])
    
    def test_multiple_issues(self):
        """Prueba detección de múltiples problemas."""
        result = ProjectNameValidator.validate("My_First API")
        assert result["is_valid"] is False
        # Debería detectar: mayúsculas, guiones bajos, espacios
        assert len(result["issues"]) >= 3
        assert result["suggestions"] == ["my-first-api"]
    
    def test_get_validation_rules(self):
        """Prueba obtención de reglas de validación."""
        rules = ProjectNameValidator.get_validation_rules()
        assert isinstance(rules, str)
        assert "kebab-case" in rules.lower()
        assert "✅" in rules
        assert "❌" in rules
        assert "my-api" in rules
    
    def test_name_not_modified(self):
        """Verifica que el nombre original nunca se modifica."""
        invalid_names = [
            "My_API",
            "myApi",
            "my api",
            "-my-api-",
            "my--api",
        ]
        
        for name in invalid_names:
            result = ProjectNameValidator.validate(name)
            assert result["name"] == name, "El nombre original no debe modificarse"
    
    def test_suggestions_are_valid(self):
        """Verifica que las sugerencias siempre sean válidas."""
        invalid_names = [
            "My_API",
            "myApi",
            "My First API",
            "user_management_service",
        ]
        
        for name in invalid_names:
            result = ProjectNameValidator.validate(name)
            if result["suggestions"]:
                for suggestion in result["suggestions"]:
                    # Validar la sugerencia
                    validation = ProjectNameValidator.validate(suggestion)
                    assert validation["is_valid"] is True, \
                        f"Suggestion '{suggestion}' for '{name}' should be valid"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
