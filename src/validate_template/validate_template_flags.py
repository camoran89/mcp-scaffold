"""
Template Flags Validator
Script para validar todas las combinaciones posibles de flags de templates SATRACK
"""

import os
import sys
import subprocess
import json
from datetime import datetime
from pathlib import Path
from itertools import product
from typing import Dict, List, Tuple, Any
import tempfile
import shutil

# Añadir el path del módulo
sys.path.insert(0, str(Path(__file__).parent))

from template_flags import (
    get_template_config, 
    get_available_templates,
    FlagType,
    TemplateFlag
)


class FlagCombinationValidator:
    """Valida combinaciones de flags para templates"""
    
    def __init__(self, template_name: str, output_base_dir: str = None, use_dry_run: bool = False):
        self.template_name = template_name
        self.config = get_template_config(template_name)
        if not self.config:
            raise ValueError(f"Template '{template_name}' not found")
        
        self.output_base_dir = output_base_dir or tempfile.mkdtemp(prefix=f"validate_{template_name}_")
        self.use_dry_run = use_dry_run
        self.results = []
        
        # Crear directorio base si no existe
        os.makedirs(self.output_base_dir, exist_ok=True)
        
    def generate_boolean_combinations(self) -> List[Dict[str, bool]]:
        """Genera todas las combinaciones posibles de flags booleanos"""
        # Excluir flags especiales que no son parte del template
        excluded_flags = {'dry-run', 'force'}
        
        bool_flags = [f for f in self.config.get_all_flags() 
                      if f.flag_type == FlagType.BOOL 
                      and not f.required
                      and f.name not in excluded_flags]
        
        if not bool_flags:
            return [{}]
        
        flag_names = [f.name for f in bool_flags]
        combinations = []
        
        # Generar todas las combinaciones de True/False
        for values in product([True, False], repeat=len(flag_names)):
            combo = dict(zip(flag_names, values))
            # Solo añadir combinaciones que difieren del default para reducir redundancia
            # Si todos los valores son default, incluir solo una vez
            if any(combo.get(f.name) != f.default_value for f in bool_flags):
                combinations.append(combo)
            elif not combinations:  # Añadir la combinación de defaults solo una vez
                combinations.append(combo)
        
        return combinations
    
    def generate_string_test_values(self, flag: TemplateFlag) -> List[str]:
        """Genera valores de prueba para flags de string"""
        test_values = [flag.default_value]  # Siempre probar el default
        
        # Valores específicos según el flag
        if "name" in flag.name.lower():
            test_values.extend([
                "TestProject",
                "My-Test-API",
                "Project_123"
            ])
        elif "image" in flag.name.lower():
            test_values.extend([
                "myapp:latest",
                "registry.io/myapp:v1.0.0"
            ])
        elif "mail" in flag.name.lower() or "email" in flag.name.lower():
            test_values.extend([
                "test@example.com",
                "developer@satrack.com"
            ])
        else:
            test_values.extend([
                "test-value",
                "CustomValue123"
            ])
        
        return list(set(test_values))  # Eliminar duplicados
    
    def execute_template_command(
        self, 
        params: Dict[str, Any],
        test_id: int
    ) -> Tuple[bool, str, str]:
        """
        Ejecuta el comando del template y retorna (success, stdout, stderr)
        """
        # Crear directorio para esta prueba, separado por template
        template_dir = os.path.join(self.output_base_dir, self.template_name)
        test_output_dir = os.path.join(template_dir, f"test_{test_id:04d}")
        os.makedirs(test_output_dir, exist_ok=True)
        
        # Construir parámetros completos
        full_params = {
            "name": f"TestProject{test_id}",
            "output": test_output_dir,
            "force": True,  # Always use force to avoid overwrite prompts
            **params
        }
        
        # Solo añadir dry-run si está habilitado
        if self.use_dry_run:
            full_params["dry-run"] = True
        
        # Construir comando
        command = self.config.build_command(**full_params)
        
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=120  # Aumentar timeout para creación real
            )
            
            # Verificar éxito basado en returncode
            success = result.returncode == 0
            
            # Si fue exitoso y no es dry-run, verificar que se crearon archivos
            if success and not self.use_dry_run:
                # Verificar que el proyecto se creó
                project_path = Path(test_output_dir)
                if not project_path.exists():
                    success = False
                    stderr_msg = f"Project directory not created at {project_path}"
                    return success, result.stdout, stderr_msg
                
                # Verificar que hay archivos .csproj o .sln
                csproj_files = list(project_path.rglob("*.csproj"))
                sln_files = list(project_path.rglob("*.sln"))
                
                if not csproj_files and not sln_files:
                    success = False
                    stderr_msg = f"No .csproj or .sln files found in created project.\nStdout: {result.stdout}\nStderr: {result.stderr}"
                    return success, result.stdout, stderr_msg
            
            # Si el comando falló, capturar el error
            if not success:
                stderr_msg = result.stderr if result.stderr else result.stdout
                return success, result.stdout, stderr_msg
            
            return success, result.stdout, result.stderr
            
        except subprocess.TimeoutExpired:
            return False, "", "Command timeout after 120 seconds"
        except Exception as e:
            return False, "", f"Exception: {str(e)}"
    
    def validate_basic_combinations(self) -> List[Dict]:
        """Valida combinaciones básicas de flags booleanos"""
        print(f"\n{'='*80}")
        print(f"Validating template: {self.template_name}")
        print(f"{'='*80}\n")
        
        bool_combinations = self.generate_boolean_combinations()
        total_tests = len(bool_combinations)
        
        print(f"Testing {total_tests} boolean flag combinations...\n")
        
        results = []
        for idx, combo in enumerate(bool_combinations, 1):
            test_id = idx
            
            # Ejecutar prueba
            success, stdout, stderr = self.execute_template_command(combo, test_id)
            
            result = {
                "test_id": test_id,
                "template": self.template_name,
                "parameters": combo,
                "success": success,
                "stdout": stdout[:500] if stdout else "",  # Limitar output
                "stderr": stderr[:500] if stderr else "",
                "timestamp": datetime.now().isoformat()
            }
            
            results.append(result)
            self.results.append(result)
            
            # Mostrar progreso
            status = "✓ PASS" if success else "✗ FAIL"
            print(f"[{idx}/{total_tests}] {status} - Test {test_id}")
            if not success:
                print(f"    Error: {stderr[:100]}")
        
        return results
    
    def validate_critical_combinations(self) -> List[Dict]:
        """Valida combinaciones críticas específicas"""
        print(f"\n{'='*80}")
        print(f"Validating critical combinations for: {self.template_name}")
        print(f"{'='*80}\n")
        
        critical_tests = []
        
        if self.template_name == "st-api":
            critical_tests = [
                {"demo": True, "tests": True},
                {"demo": False, "tests": False},
                {"dockerfile": True, "azure-pipelines": True},
                {"dockerfile": False, "azure-pipelines": False},
                {"healthcheck": True, "tests": True},
            ]
        elif self.template_name == "st-worker":
            critical_tests = [
                {"enable-kafka": True, "demo": True},
                {"enable-kafka": False, "demo": False},
                {"dockerfile": True, "azure-pipelines": True},
                {"dockerfile": False, "azure-pipelines": False},
            ]
        
        results = []
        total_tests = len(critical_tests)
        
        for idx, combo in enumerate(critical_tests, 1):
            test_id = 10000 + idx  # IDs separados para tests críticos
            
            success, stdout, stderr = self.execute_template_command(combo, test_id)
            
            result = {
                "test_id": test_id,
                "template": self.template_name,
                "parameters": combo,
                "success": success,
                "stdout": stdout[:500] if stdout else "",
                "stderr": stderr[:500] if stderr else "",
                "timestamp": datetime.now().isoformat(),
                "test_type": "critical"
            }
            
            results.append(result)
            self.results.append(result)
            
            status = "✓ PASS" if success else "✗ FAIL"
            print(f"[{idx}/{total_tests}] {status} - Critical Test {test_id}: {combo}")
        
        return results
    
    def generate_report(self, output_file: str = None):
        """Genera reporte de resultados"""
        # Save to report directory
        report_dir = Path(__file__).parent / "report"
        report_dir.mkdir(exist_ok=True)
        
        if not output_file:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = str(report_dir / f"validation_report_{self.template_name}_{timestamp}.json")
        
        total = len(self.results)
        passed = sum(1 for r in self.results if r["success"])
        failed = total - passed
        
        report = {
            "template": self.template_name,
            "timestamp": datetime.now().isoformat(),
            "summary": {
                "total_tests": total,
                "passed": passed,
                "failed": failed,
                "success_rate": f"{(passed/total*100):.2f}%" if total > 0 else "0%"
            },
            "results": self.results,
            "failed_tests": [r for r in self.results if not r["success"]]
        }
        
        # Guardar a archivo
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        print(f"\n{'='*80}")
        print(f"VALIDATION REPORT - {self.template_name}")
        print(f"{'='*80}")
        print(f"Total Tests:   {total}")
        print(f"Passed:        {passed} ✓")
        print(f"Failed:        {failed} ✗")
        print(f"Success Rate:  {report['summary']['success_rate']}")
        print(f"\nReport saved to: {output_file}")
        print(f"{'='*80}\n")
        
        return report
    
    def cleanup(self):
        """Limpia archivos temporales"""
        # Solo limpiar si es un directorio temporal (no el directorio de projects)
        if os.path.exists(self.output_base_dir) and "Temp" in self.output_base_dir:
            try:
                shutil.rmtree(self.output_base_dir)
                print(f"Cleaned up temporary directory: {self.output_base_dir}")
            except Exception as e:
                print(f"Warning: Could not clean up {self.output_base_dir}: {e}")
        elif os.path.exists(self.output_base_dir):
            print(f"Projects kept at: {self.output_base_dir}")


def validate_all_templates(output_dir: str = None, use_dry_run: bool = False):
    """Valida todos los templates disponibles"""
    templates = get_available_templates()
    
    print(f"\n{'#'*80}")
    print(f"# SATRACK TEMPLATE FLAGS VALIDATION")
    print(f"# Total templates to validate: {len(templates)}")
    print(f"# Mode: {'DRY-RUN (simulation only)' if use_dry_run else 'REAL PROJECT CREATION'}")
    print(f"{'#'*80}\n")
    
    all_reports = {}
    
    for template in templates:
        validator = FlagCombinationValidator(template, output_dir, use_dry_run)
        
        try:
            # Validar combinaciones básicas
            validator.validate_basic_combinations()
            
            # Validar combinaciones críticas
            validator.validate_critical_combinations()
            
            # Generar reporte
            report = validator.generate_report()
            all_reports[template] = report
            
        finally:
            # Limpiar
            validator.cleanup()
    
    # Reporte consolidado
    report_dir = Path(__file__).parent / "report"
    report_dir.mkdir(exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    consolidated_file = str(report_dir / f"validation_report_all_templates_{timestamp}.json")
    
    consolidated = {
        "timestamp": datetime.now().isoformat(),
        "templates_validated": len(templates),
        "reports": all_reports
    }
    
    with open(consolidated_file, 'w', encoding='utf-8') as f:
        json.dump(consolidated, f, indent=2, ensure_ascii=False)
    
    print(f"\n{'#'*80}")
    print(f"# CONSOLIDATED REPORT")
    print(f"{'#'*80}")
    print(f"Consolidated report saved to: {consolidated_file}")
    print(f"{'#'*80}\n")
    
    return consolidated


def main():
    """Función principal"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Validate SATRACK template flags combinations"
    )
    parser.add_argument(
        "--template",
        choices=get_available_templates() + ["all"],
        default="all",
        help="Template to validate (default: all)"
    )
    parser.add_argument(
        "--output-dir",
        help="Output directory for test files (default: src/validate_template/projects)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Use dry-run mode (simulation only, don't create real projects)"
    )
    parser.add_argument(
        "--no-cleanup",
        action="store_true",
        help="Keep test projects after validation (don't cleanup)"
    )
    
    args = parser.parse_args()
    
    # Default output directory
    if not args.output_dir:
        script_dir = Path(__file__).parent
        args.output_dir = str(script_dir / "projects")
    
    if args.template == "all":
        validate_all_templates(args.output_dir, args.dry_run)
    else:
        validator = FlagCombinationValidator(args.template, args.output_dir, args.dry_run)
        try:
            validator.validate_basic_combinations()
            validator.validate_critical_combinations()
            validator.generate_report()
        finally:
            if not args.no_cleanup:
                validator.cleanup()
            else:
                print(f"\nProjects kept at: {validator.output_base_dir}")


if __name__ == "__main__":
    main()
