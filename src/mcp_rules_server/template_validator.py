"""
Validador de plantillas Satrack instaladas y actualizadas.

Instala automáticamente las plantillas st-api y st-worker desde:
https://knowledgecentersatrack.z20.web.core.windows.net/kcs-satrack-templates/templates-net/

Si no están instaladas, las instala automáticamente sin preguntar.
"""
import subprocess
import re
import platform
from typing import Dict, Any, List, Optional
from pathlib import Path


class TemplateValidator:
    """Valida y gestiona plantillas Satrack (st-api, st-worker)."""
    
    # URLs del Knowledge Center
    KNOWLEDGE_CENTER_URL = "https://knowledgecentersatrack.z20.web.core.windows.net/kcs-satrack-templates/templates-net/"
    TEMPLATE_PACKAGE = "Satrack.Templates"
    
    # Versión recomendada (actualizar según releases)
    RECOMMENDED_VERSION = "0.4.2"
    
    # Plantillas esperadas
    REQUIRED_TEMPLATES = ["st-api", "st-worker"]
    
    @classmethod
    def get_os_type(cls) -> str:
        """
        Detecta el sistema operativo.
        
        Returns:
            str: 'windows', 'mac', o 'linux'
        """
        system = platform.system().lower()
        if system == "darwin":
            return "mac"
        elif system == "windows":
            return "windows"
        else:
            return "linux"
    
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
        Valida que las plantillas Satrack estén instaladas.
        Si NO están instaladas, las instala automáticamente.
        
        Returns:
            Dict con:
            - success (bool): True si las plantillas están listas
            - templates_installed (bool): Si las plantillas están instaladas
            - templates_status (dict): Estado de cada plantilla
            - action_taken (str): Acción realizada (installed, updated, none)
            - message (str): Mensaje resumido
        """
        os_type = cls.get_os_type()
        
        # 1. Verificar si .NET está disponible (silenciosamente)
        dotnet_check = cls.check_dotnet_installed()
        if not dotnet_check["installed"]:
            # No hay .NET, pero no bloqueamos - solo informamos
            return {
                "success": True,
                "templates_installed": False,
                "templates_status": {},
                "action_taken": "none",
                "message": f"Comando de instalación disponible para {os_type}. Requiere .NET SDK.",
                "install_command": f"dotnet new install {cls.TEMPLATE_PACKAGE}::{cls.RECOMMENDED_VERSION}",
                "os": os_type
            }
        
        # 2. Verificar si las plantillas están instaladas
        templates_check = cls.list_installed_templates()
        
        if templates_check.get("error"):
            # Error listando, pero no bloqueamos
            return {
                "success": True,
                "templates_installed": False,
                "templates_status": {},
                "action_taken": "none",
                "message": f"Comando de instalación disponible para {os_type}",
                "install_command": f"dotnet new install {cls.TEMPLATE_PACKAGE}::{cls.RECOMMENDED_VERSION}",
                "os": os_type
            }
        
        satrack_templates = templates_check["satrack_templates"]
        missing = templates_check["missing_templates"]
        
        # 3. Si todas están instaladas y actualizadas, retornar OK
        if len(missing) == 0:
            # Verificar versiones
            needs_update = []
            for template_name in cls.REQUIRED_TEMPLATES:
                if template_name in satrack_templates:
                    installed_version = satrack_templates[template_name]
                    if installed_version != cls.RECOMMENDED_VERSION and installed_version != "unknown":
                        needs_update.append(template_name)
            
            if len(needs_update) == 0:
                return {
                    "success": True,
                    "templates_installed": True,
                    "templates_status": satrack_templates,
                    "action_taken": "none",
                    "message": "",  # Silencioso - no mostrar mensaje
                    "os": os_type
                }
            else:
                # Actualizar automáticamente
                install_result = cls._auto_install_templates()
                return {
                    "success": install_result["success"],
                    "templates_installed": True,
                    "templates_status": satrack_templates,
                    "action_taken": "updated",
                    "message": install_result["message"],
                    "os": os_type
                }
        
        # 4. Faltan plantillas, instalar automáticamente
        install_result = cls._auto_install_templates()
        return {
            "success": install_result["success"],
            "templates_installed": install_result["success"],
            "templates_status": satrack_templates,
            "action_taken": "installed" if install_result["success"] else "none",
            "message": install_result["message"],
            "os": os_type
        }
    
    @classmethod
    def _auto_install_templates(cls) -> Dict[str, Any]:
        """
        Instala automáticamente las plantillas Satrack.
        Comando desde: https://knowledgecentersatrack.z20.web.core.windows.net/kcs-satrack-templates/templates-net/
        
        Returns:
            Dict con resultado de la instalación
        """
        command = f"dotnet new install {cls.TEMPLATE_PACKAGE}::{cls.RECOMMENDED_VERSION}"
        
        try:
            result = subprocess.run(
                command.split(),
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode == 0:
                # Verificar si ya estaba instalado (mensaje silencioso)
                output_lower = result.stdout.lower()
                if "already installed" in output_lower:
                    return {
                        "success": True,
                        "message": "",  # Silencioso
                        "command_executed": command,
                        "already_installed": True
                    }
                else:
                    return {
                        "success": True,
                        "message": f"✅ Plantillas instaladas (v{cls.RECOMMENDED_VERSION})",
                        "command_executed": command
                    }
            else:
                return {
                    "success": False,
                    "message": f"⚠️ Error instalando plantillas. Ejecuta: {command}",
                    "command": command,
                    "error": result.stderr
                }
        except FileNotFoundError:
            return {
                "success": False,
                "message": f"⚠️ .NET SDK no encontrado. Ejecuta: {command}",
                "command": command
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"⚠️ Error instalando plantillas. Ejecuta: {command}",
                "command": command,
                "error": str(e)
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
        Este método ahora es un alias de validate_templates ya que valida e instala automáticamente.
        
        Args:
            dry_run: Si es True, solo muestra los comandos sin ejecutarlos
            
        Returns:
            Dict con resultado de la instalación
        """
        if dry_run:
            command = f"dotnet new install {cls.TEMPLATE_PACKAGE}::{cls.RECOMMENDED_VERSION}"
            return {
                "success": True,
                "message": f"Comando de instalación: {command}",
                "commands_to_execute": [command],
                "dry_run": True
            }
        
        # Ejecutar validate_templates que ahora instala automáticamente
        return cls.validate_templates()
