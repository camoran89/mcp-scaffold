"""
Template Flags Validation Module
Sistema de validación de flags para templates SATRACK
"""

from .template_flags import (
    get_template_config,
    get_available_templates,
    TemplateConfig,
    TemplateFlag,
    FlagType,
    TEMPLATES
)

__all__ = [
    'get_template_config',
    'get_available_templates',
    'TemplateConfig',
    'TemplateFlag',
    'FlagType',
    'TEMPLATES'
]
