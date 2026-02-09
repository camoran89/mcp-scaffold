"""
Template Flags Configuration
Definición de todos los flags disponibles para los templates de SATRACK
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from enum import Enum


class FlagType(Enum):
    """Tipos de flags soportados"""
    BOOL = "bool"
    STRING = "string"
    

@dataclass
class TemplateFlag:
    """Representa un flag de template"""
    name: str
    short_name: Optional[str]
    description: str
    flag_type: FlagType
    default_value: Any
    required: bool = False
    
    def to_cli_arg(self, value: Any = None) -> str:
        """Convierte el flag a argumento CLI"""
        if value is None:
            value = self.default_value
            
        if self.flag_type == FlagType.BOOL:
            # Para boolean, si es el valor por defecto no hace falta incluirlo
            if value == self.default_value:
                return ""
            return f"--{self.name} {str(value).lower()}"
        else:
            # Para string, solo incluir si no es el default
            if value == self.default_value:
                return ""
            return f"--{self.name} \"{value}\""


# Flags comunes a todos los templates
COMMON_DOTNET_FLAGS = [
    TemplateFlag(
        name="name",
        short_name="n",
        description="The name for the output being created",
        flag_type=FlagType.STRING,
        default_value="",
        required=True
    ),
    TemplateFlag(
        name="output",
        short_name="o",
        description="Location to place the generated output",
        flag_type=FlagType.STRING,
        default_value=".",
        required=True
    ),
    TemplateFlag(
        name="dry-run",
        short_name=None,
        description="Displays a summary without creating files",
        flag_type=FlagType.BOOL,
        default_value=False
    ),
    TemplateFlag(
        name="force",
        short_name=None,
        description="Forces content to be generated even if it would change existing files",
        flag_type=FlagType.BOOL,
        default_value=False
    ),
]


# Flags específicos para st-api
ST_API_FLAGS = [
    TemplateFlag(
        name="readme",
        short_name="r",
        description="Add a README.md markdown file describing the project",
        flag_type=FlagType.BOOL,
        default_value=True
    ),
    TemplateFlag(
        name="dockerfile",
        short_name="p:d",
        description="Adds an optimised Dockerfile",
        flag_type=FlagType.BOOL,
        default_value=True
    ),
    TemplateFlag(
        name="azure-pipelines",
        short_name="ap",
        description="Adds an Azure Pipelines YAML",
        flag_type=FlagType.BOOL,
        default_value=True
    ),
    TemplateFlag(
        name="healthcheck",
        short_name="hck",
        description="Enables the use of healthchecks",
        flag_type=FlagType.BOOL,
        default_value=True
    ),
    TemplateFlag(
        name="tests",
        short_name="t",
        description="Adds an architecture and unit test projects",
        flag_type=FlagType.BOOL,
        default_value=True
    ),
    TemplateFlag(
        name="demo",
        short_name=None,
        description="Adds a set files of sample at different points of API",
        flag_type=FlagType.BOOL,
        default_value=False
    ),
    TemplateFlag(
        name="image-name",
        short_name="imgn",
        description="The image name to use in pipeline",
        flag_type=FlagType.STRING,
        default_value="image-name"
    ),
    TemplateFlag(
        name="contact-name",
        short_name="cn",
        description="The contact name to show into swagger ui",
        flag_type=FlagType.STRING,
        default_value="Pepito Pérez"
    ),
    TemplateFlag(
        name="contact-mail",
        short_name="cm",
        description="The email contact details to show into swagger ui",
        flag_type=FlagType.STRING,
        default_value="user@satrack.com"
    ),
    TemplateFlag(
        name="master-aks",
        short_name="maks",
        description="The MasterAks name to use in pipeline template",
        flag_type=FlagType.STRING,
        default_value="master-aks"
    ),
]


# Flags específicos para st-worker
ST_WORKER_FLAGS = [
    TemplateFlag(
        name="readme",
        short_name="r",
        description="Add a README.md markdown file describing the project",
        flag_type=FlagType.BOOL,
        default_value=True
    ),
    TemplateFlag(
        name="dockerfile",
        short_name="p:d",
        description="Adds an optimised Dockerfile",
        flag_type=FlagType.BOOL,
        default_value=True
    ),
    TemplateFlag(
        name="azure-pipelines",
        short_name="ap",
        description="Adds an Azure Pipelines YAML",
        flag_type=FlagType.BOOL,
        default_value=True
    ),
    TemplateFlag(
        name="enable-kafka",
        short_name="ekafka",
        description="Adds configuration to enable application to use kafka",
        flag_type=FlagType.BOOL,
        default_value=False
    ),
    TemplateFlag(
        name="demo",
        short_name=None,
        description="Adds a set files of sample at different points of WorkerService",
        flag_type=FlagType.BOOL,
        default_value=False
    ),
    TemplateFlag(
        name="image-name",
        short_name="imgn",
        description="The image name to use in pipeline",
        flag_type=FlagType.STRING,
        default_value="image-name"
    ),
]


class TemplateConfig:
    """Configuración completa de un template"""
    
    def __init__(self, template_name: str, flags: List[TemplateFlag]):
        self.template_name = template_name
        self.flags = {flag.name: flag for flag in flags}
        
    def get_flag(self, name: str) -> Optional[TemplateFlag]:
        """Obtiene un flag por nombre"""
        return self.flags.get(name)
    
    def get_all_flags(self) -> List[TemplateFlag]:
        """Obtiene todos los flags"""
        return list(self.flags.values())
    
    def build_command(self, **kwargs) -> str:
        """Construye el comando CLI con los valores proporcionados"""
        cmd_parts = [f"dotnet new {self.template_name}"]
        
        # Añadir flags requeridos primero
        for flag in self.flags.values():
            if flag.required and flag.name in kwargs:
                value = kwargs[flag.name]
                if flag.short_name:
                    cmd_parts.append(f"-{flag.short_name} \"{value}\"")
                else:
                    cmd_parts.append(f"--{flag.name} \"{value}\"")
        
        # Añadir flags opcionales solo si difieren del default
        for flag in self.flags.values():
            if not flag.required and flag.name in kwargs:
                arg = flag.to_cli_arg(kwargs[flag.name])
                if arg:  # Solo añadir si no está vacío
                    cmd_parts.append(arg)
        
        # Filtrar strings vacíos y unir
        cmd_parts = [part for part in cmd_parts if part.strip()]
        return " ".join(cmd_parts)
    
    def validate_values(self, **kwargs) -> tuple[bool, List[str]]:
        """Valida que los valores proporcionados sean correctos"""
        errors = []
        
        # Verificar flags requeridos
        for flag in self.flags.values():
            if flag.required and flag.name not in kwargs:
                errors.append(f"Required flag '{flag.name}' is missing")
        
        # Verificar tipos
        for name, value in kwargs.items():
            flag = self.flags.get(name)
            if not flag:
                errors.append(f"Unknown flag '{name}'")
                continue
                
            if flag.flag_type == FlagType.BOOL:
                if not isinstance(value, bool):
                    errors.append(f"Flag '{name}' expects boolean, got {type(value).__name__}")
            elif flag.flag_type == FlagType.STRING:
                if not isinstance(value, str):
                    errors.append(f"Flag '{name}' expects string, got {type(value).__name__}")
        
        return len(errors) == 0, errors


# Configuraciones de templates disponibles
TEMPLATES = {
    "st-api": TemplateConfig("st-api", COMMON_DOTNET_FLAGS + ST_API_FLAGS),
    "st-worker": TemplateConfig("st-worker", COMMON_DOTNET_FLAGS + ST_WORKER_FLAGS),
}


def get_template_config(template_name: str) -> Optional[TemplateConfig]:
    """Obtiene la configuración de un template"""
    return TEMPLATES.get(template_name)


def get_available_templates() -> List[str]:
    """Retorna lista de templates disponibles"""
    return list(TEMPLATES.keys())
