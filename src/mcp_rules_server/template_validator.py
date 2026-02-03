"""
Validador de plantillas Satrack instaladas y actualizadas.

Verifica que las plantillas st-api y st-worker estén instaladas
y proporciona comandos para instalarlas/actualizarlas desde el
Knowledge Center de Satrack.

Knowledge Center: https://knowledgecentersatrack.z20.web.core.windows.net/kcs-satrack-templates/
"""
import subprocess
import re
from typing import Dict, Any, List, Optional
from pathlib import Path


class TemplateValidator:
    """Valida y gestiona plantillas Satrack (st-api, st-worker)."""
    
    # URLs del Knowledge Center
    KNOWLEDGE_CENTER_URL = "https://knowledgecentersatrack.z20.web.core.windows.net/kcs-satrack-templates/"
    TEMPLATE_PACKAGE = "Satrack.Templates"
    
    # Versión recomendada (actualizar según releases)
    RECOMMENDED_VERSION = "0.4.2"
    
    # Plantillas esperadas
    REQUIRED_TEMPLATES = ["st-api", "st-worker"]
    
    @classmethod
    def check_dotnet_installed(cls) -> Dict[str, Any]:
        """
        Verifica si .NET SDK está instalado.
        
        Returns:
            Dict con:
            - installed (bool): True si .NET está instalado
            - version (str): Versión de .NET si está instalado
            - error (str): Mensaje de error si no está instalado
        """
        try:
            result = subprocess.run(
                ["dotnet", "--version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode == 0:
                version = result.stdout.strip()
                return {
                    "installed": True,
                    "version": version,
                    "error": None
                }
            else:
                return {
                    "installed": False,
                    "version": None,
                    "error": "dotnet comando no disponible"
                }
        except FileNotFoundError:
            return {
                "installed": False,
                "version": None,
                "error": ".NET SDK no está instalado. Descárgalo desde: https://dotnet.microsoft.com/download"
            }
        except Exception as e:
            return {
                "installed": False,
                "version": None,
                "error": f"Error verificando .NET: {str(e)}"
            }
    
    @classmethod
    def list_installed_templates(cls) -> Dict[str, Any]:
        """
        Lista las plantillas .NET instaladas y busca las plantillas Satrack.
        
        Returns:
            Dict con:
            - all_templates (list): Lista de todas las plantillas instaladas
            - satrack_templates (dict): Plantillas Satrack encontradas con versión
            - missing_templates (list): Plantillas Satrack faltantes
        """
        try:
            result = subprocess.run(
                ["dotnet", "new", "list"],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode != 0:
                return {
                    "all_templates": [],
                    "satrack_templates": {},
                    "missing_templates": cls.REQUIRED_TEMPLATES,
                    "error": f"Error ejecutando dotnet new list: {result.stderr}"
                }
            
            output = result.stdout
            satrack_templates = {}
            
            # Buscar plantillas Satrack en la salida
            for template_name in cls.REQUIRED_TEMPLATES:
                # Buscar patrón: st-api o st-worker en la columna de Short Name
                pattern = rf'{template_name}\s+'
                if re.search(pattern, output, re.IGNORECASE):
                    # Intentar extraer versión (aparece en Package column)
                    version_match = re.search(
                        rf'{template_name}.*?Satrack\.Templates::(\d+\.\d+\.\d+)',
                        output,
                        re.IGNORECASE
                    )
                    version = version_match.group(1) if version_match else "unknown"
                    satrack_templates[template_name] = version
            
            missing = [t for t in cls.REQUIRED_TEMPLATES if t not in satrack_templates]
            
            return {
                "all_templates": output.split('\n')[:10],  # Primeras 10 líneas para contexto
                "satrack_templates": satrack_templates,
                "missing_templates": missing,
                "error": None
            }
            
        except Exception as e:
            return {
                "all_templates": [],
                "satrack_templates": {},
                "missing_templates": cls.REQUIRED_TEMPLATES,
                "error": f"Error listando plantillas: {str(e)}"
            }
    
    @classmethod
    def validate_templates(cls) -> Dict[str, Any]:
        """
        Valida que las plantillas Satrack estén instaladas y actualizadas.
        
        Returns:
            Dict con:
            - dotnet_installed (bool): Si .NET está disponible
            - templates_installed (bool): Si todas las plantillas requeridas están instaladas
            - templates_status (dict): Estado de cada plantilla
            - needs_installation (list): Plantillas que necesitan instalación
            - needs_update (list): Plantillas que necesitan actualización
            - install_commands (list): Comandos para instalar/actualizar
            - message (str): Mensaje resumido para el usuario
        """
        # 1. Verificar .NET
        dotnet_check = cls.check_dotnet_installed()
        if not dotnet_check["installed"]:
            return {
                "dotnet_installed": False,
                "templates_installed": False,
                "templates_status": {},
                "needs_installation": cls.REQUIRED_TEMPLATES,
                "needs_update": [],
                "install_commands": [],
                "message": f"❌ {dotnet_check['error']}",
                "knowledge_center_url": cls.KNOWLEDGE_CENTER_URL
            }
        
        # 2. Listar plantillas instaladas
        templates_check = cls.list_installed_templates()
        
        if templates_check.get("error"):
            return {
                "dotnet_installed": True,
                "dotnet_version": dotnet_check["version"],
                "templates_installed": False,
                "templates_status": {},
                "needs_installation": cls.REQUIRED_TEMPLATES,
                "needs_update": [],
                "install_commands": cls._get_install_commands(cls.REQUIRED_TEMPLATES),
                "message": f"❌ Error verificando plantillas: {templates_check['error']}",
                "knowledge_center_url": cls.KNOWLEDGE_CENTER_URL
            }
        
        satrack_templates = templates_check["satrack_templates"]
        missing = templates_check["missing_templates"]
        
        # 3. Verificar versiones
        needs_update = []
        templates_status = {}
        
        for template_name in cls.REQUIRED_TEMPLATES:
            if template_name in satrack_templates:
                installed_version = satrack_templates[template_name]
                templates_status[template_name] = {
                    "installed": True,
                    "version": installed_version,
                    "recommended_version": cls.RECOMMENDED_VERSION,
                    "needs_update": installed_version != cls.RECOMMENDED_VERSION and installed_version != "unknown"
                }
                
                if installed_version != cls.RECOMMENDED_VERSION and installed_version != "unknown":
                    needs_update.append(template_name)
            else:
                templates_status[template_name] = {
                    "installed": False,
                    "version": None,
                    "recommended_version": cls.RECOMMENDED_VERSION,
                    "needs_update": False
                }
        
        # 4. Generar comandos
        install_commands = []
        
        if missing:
            install_commands.extend(cls._get_install_commands(missing))
        
        if needs_update:
            install_commands.extend(cls._get_update_commands(needs_update))
        
        # 5. Generar mensaje
        all_installed = len(missing) == 0
        all_updated = len(needs_update) == 0
        
        if all_installed and all_updated:
            message = f"✅ Todas las plantillas Satrack están instaladas y actualizadas (v{cls.RECOMMENDED_VERSION})"
        elif all_installed and not all_updated:
            message = f"⚠️ Plantillas instaladas pero desactualizadas. Actualiza a v{cls.RECOMMENDED_VERSION}"
        else:
            message = f"❌ Faltan plantillas: {', '.join(missing)}"
        
        return {
            "dotnet_installed": True,
            "dotnet_version": dotnet_check["version"],
            "templates_installed": all_installed,
            "all_updated": all_updated,
            "templates_status": templates_status,
            "needs_installation": missing,
            "needs_update": needs_update,
            "install_commands": install_commands,
            "message": message,
            "knowledge_center_url": cls.KNOWLEDGE_CENTER_URL
        }
    
    @classmethod
    def _get_install_commands(cls, templates: List[str]) -> List[str]:
        """
        Genera comandos para instalar plantillas.
        
        Args:
            templates: Lista de plantillas a instalar (aunque se instalan todas juntas)
            
        Returns:
            Lista de comandos a ejecutar
        """
        return [
            f"# Instalar plantillas Satrack v{cls.RECOMMENDED_VERSION}",
            f"dotnet new install {cls.TEMPLATE_PACKAGE}::{cls.RECOMMENDED_VERSION}",
            "",
            "# Verificar instalación",
            "dotnet new list | findstr Satrack"
        ]
    
    @classmethod
    def _get_update_commands(cls, templates: List[str]) -> List[str]:
        """
        Genera comandos para actualizar plantillas.
        
        Args:
            templates: Lista de plantillas a actualizar
            
        Returns:
            Lista de comandos a ejecutar
        """
        return [
            f"# Actualizar plantillas Satrack a v{cls.RECOMMENDED_VERSION}",
            "dotnet new update",
            "",
            "# O reinstalar con versión específica",
            f"dotnet new install {cls.TEMPLATE_PACKAGE}::{cls.RECOMMENDED_VERSION}",
            "",
            "# Verificar actualización",
            "dotnet new list | findstr Satrack"
        ]
    
    @classmethod
    def install_templates(cls, dry_run: bool = False) -> Dict[str, Any]:
        """
        Instala las plantillas Satrack automáticamente.
        
        Args:
            dry_run: Si es True, solo muestra los comandos sin ejecutarlos
            
        Returns:
            Dict con resultado de la instalación
        """
        # Validar primero
        validation = cls.validate_templates()
        
        if not validation["dotnet_installed"]:
            return {
                "success": False,
                "message": "No se puede instalar. .NET SDK no está disponible.",
                "commands_executed": [],
                "error": validation["message"]
            }
        
        # Si ya están instaladas y actualizadas, no hacer nada
        if validation["templates_installed"] and validation["all_updated"]:
            return {
                "success": True,
                "message": "Plantillas ya instaladas y actualizadas",
                "commands_executed": [],
                "skipped": True
            }
        
        # Determinar qué hacer
        if validation["needs_installation"]:
            command = f"dotnet new install {cls.TEMPLATE_PACKAGE}::{cls.RECOMMENDED_VERSION}"
            action = "Instalando"
        elif validation["needs_update"]:
            command = f"dotnet new install {cls.TEMPLATE_PACKAGE}::{cls.RECOMMENDED_VERSION}"
            action = "Actualizando"
        else:
            return {
                "success": True,
                "message": "No se requiere acción",
                "commands_executed": [],
                "skipped": True
            }
        
        if dry_run:
            return {
                "success": True,
                "message": f"Modo dry-run: {action} plantillas",
                "commands_to_execute": [command],
                "dry_run": True
            }
        
        # Ejecutar comando
        try:
            result = subprocess.run(
                command.split(),
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode == 0:
                return {
                    "success": True,
                    "message": f"✅ Plantillas {action.lower()} correctamente",
                    "commands_executed": [command],
                    "output": result.stdout,
                    "dry_run": False
                }
            else:
                return {
                    "success": False,
                    "message": f"❌ Error {action.lower()} plantillas",
                    "commands_executed": [command],
                    "error": result.stderr,
                    "dry_run": False
                }
        except Exception as e:
            return {
                "success": False,
                "message": f"❌ Excepción {action.lower()} plantillas",
                "commands_executed": [command],
                "error": str(e),
                "dry_run": False
            }
