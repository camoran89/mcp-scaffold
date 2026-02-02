"""
Simplified Validation - Creates real projects for key combinations
"""

import os
import subprocess
import json
from datetime import datetime
from pathlib import Path
import shutil

from template_flags import get_template_config, get_available_templates


def create_sample_projects(output_base_dir="projects"):
    """Create sample projects with key flag combinations"""
    
    script_dir = Path(__file__).parent
    output_dir = script_dir / output_base_dir
    
    # Clean and create output directory
    if output_dir.exists():
        print(f"Cleaning existing directory: {output_dir}")
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"\n{'#'*80}")
    print(f"# SATRACK Template - Real Project Creation Test")
    print(f"# Output Directory: {output_dir}")
    print(f"{'#'*80}\n")
    
    # Key combinations to test
    test_cases = {
        "st-api": [
            {
                "name": "API_Default",
                "desc": "Default configuration (all defaults)",
                "params": {}
            },
            {
                "name": "API_Minimal",
                "desc": "Minimal setup (no tests, no demo, no healthcheck)",
                "params": {
                    "tests": False,
                    "demo": False,
                    "healthcheck": False
                }
            },
            {
                "name": "API_Full",
                "desc": "Full features (everything enabled)",
                "params": {
                    "demo": True,
                    "tests": True,
                    "healthcheck": True,
                    "readme": True,
                    "dockerfile": True,
                    "azure-pipelines": True
                }
            },
            {
                "name": "API_NoCICD",
                "desc": "No CI/CD (no docker, no pipelines)",
                "params": {
                    "dockerfile": False,
                    "azure-pipelines": False
                }
            },
        ],
        "st-worker": [
            {
                "name": "Worker_Default",
                "desc": "Default configuration",
                "params": {}
            },
            {
                "name": "Worker_WithKafka",
                "desc": "With Kafka enabled",
                "params": {
                    "enable-kafka": True
                }
            },
            {
                "name": "Worker_Minimal",
                "desc": "Minimal setup",
                "params": {
                    "dockerfile": False,
                    "azure-pipelines": False,
                    "readme": False
                }
            },
            {
                "name": "Worker_Full",
                "desc": "Full features with Kafka and demo",
                "params": {
                    "enable-kafka": True,
                    "demo": True,
                    "readme": True,
                    "dockerfile": True,
                    "azure-pipelines": True
                }
            },
        ]
    }
    
    results = []
    total_tests = sum(len(cases) for cases in test_cases.values())
    test_num = 0
    
    for template_name, cases in test_cases.items():
        config = get_template_config(template_name)
        if not config:
            print(f"❌ Template '{template_name}' not found")
            continue
        
        print(f"\n{'='*80}")
        print(f"Testing: {template_name}")
        print(f"{'='*80}\n")
        
        for case in cases:
            test_num += 1
            project_name = case["name"]
            project_dir = output_dir / template_name / project_name
            project_dir.mkdir(parents=True, exist_ok=True)
            
            print(f"[{test_num}/{total_tests}] Creating: {project_name}")
            print(f"  Description: {case['desc']}")
            
            # Build command
            params = {
                "name": project_name,
                "output": str(project_dir),
                **case["params"]
            }
            
            command = config.build_command(**params)
            print(f"  Command: {command}")
            
            # Execute
            try:
                result = subprocess.run(
                    command,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                
                success = result.returncode == 0
                
                # Verify project was created
                if success:
                    # Check for .sln or .csproj files
                    sln_files = list(project_dir.rglob("*.sln"))
                    csproj_files = list(project_dir.rglob("*.csproj"))
                    
                    if not sln_files and not csproj_files:
                        success = False
                        error_msg = "No .sln or .csproj files found"
                    else:
                        print(f"  ✓ Created: {len(sln_files)} .sln, {len(csproj_files)} .csproj files")
                        
                        # List key files created
                        key_files = []
                        if (project_dir / project_name / "Dockerfile").exists():
                            key_files.append("Dockerfile")
                        if (project_dir / project_name / "README.md").exists():
                            key_files.append("README.md")
                        if list(project_dir.rglob("azure-pipelines*.yml")):
                            key_files.append("Azure Pipelines")
                        if list(project_dir.rglob("*Tests.csproj")):
                            key_files.append("Test Projects")
                        
                        if key_files:
                            print(f"  ✓ Key files: {', '.join(key_files)}")
                        
                        error_msg = ""
                else:
                    error_msg = result.stderr[:200] if result.stderr else "Unknown error"
                    print(f"  ✗ Failed: {error_msg}")
                
                status = "PASS" if success else "FAIL"
                print(f"  Status: {status}")
                
            except subprocess.TimeoutExpired:
                success = False
                error_msg = "Timeout after 60 seconds"
                status = "FAIL"
                print(f"  ✗ {error_msg}")
            except Exception as e:
                success = False
                error_msg = str(e)
                status = "FAIL"
                print(f"  ✗ Exception: {error_msg}")
            
            results.append({
                "template": template_name,
                "test_case": project_name,
                "description": case["desc"],
                "parameters": case["params"],
                "command": command,
                "success": success,
                "error": error_msg if not success else "",
                "project_path": str(project_dir)
            })
            
            print()
    
    # Generate report
    report = {
        "timestamp": datetime.now().isoformat(),
        "total_tests": total_tests,
        "passed": sum(1 for r in results if r["success"]),
        "failed": sum(1 for r in results if not r["success"]),
        "output_directory": str(output_dir),
        "results": results
    }
    
    # Save to report directory
    report_dir = script_dir / "report"
    report_dir.mkdir(exist_ok=True)
    report_file = report_dir / "validation_sample_projects_report.json"
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    
    # Print summary
    print(f"\n{'='*80}")
    print(f"SUMMARY")
    print(f"{'='*80}")
    print(f"Total Tests:    {report['total_tests']}")
    print(f"Passed:         {report['passed']} ✓")
    print(f"Failed:         {report['failed']} ✗")
    print(f"Success Rate:   {report['passed']/report['total_tests']*100:.1f}%")
    print(f"\nProjects created in: {output_dir}")
    print(f"Report saved to: {report_file}")
    print(f"{'='*80}\n")
    
    return report


if __name__ == "__main__":
    create_sample_projects()
