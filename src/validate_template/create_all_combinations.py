"""
Create ALL possible flag combinations for SATRACK templates
This creates real projects for every valid combination
"""

import os
import subprocess
import json
from datetime import datetime
from pathlib import Path
from itertools import product
import shutil

from template_flags import get_template_config, FlagType


def generate_all_combinations(template_name: str) -> list:
    """Generate all boolean flag combinations for a template"""
    config = get_template_config(template_name)
    if not config:
        return []
    
    bool_flags = [f for f in config.get_all_flags() 
                  if f.flag_type == FlagType.BOOL and not f.required]
    
    if not bool_flags:
        return [{}]
    
    flag_names = [f.name for f in bool_flags]
    combinations = []
    
    # Generate all combinations
    for values in product([True, False], repeat=len(flag_names)):
        combinations.append(dict(zip(flag_names, values)))
    
    return combinations


def create_all_projects(template_name: str, output_dir: Path, max_projects: int = None):
    """Create projects for all flag combinations"""
    
    config = get_template_config(template_name)
    if not config:
        print(f"❌ Template '{template_name}' not found")
        return []
    
    combinations = generate_all_combinations(template_name)
    
    if max_projects:
        combinations = combinations[:max_projects]
    
    print(f"\n{'='*80}")
    print(f"Creating projects for: {template_name}")
    print(f"Total combinations: {len(combinations)}")
    print(f"Output directory: {output_dir}")
    print(f"{'='*80}\n")
    
    template_dir = output_dir / template_name
    template_dir.mkdir(parents=True, exist_ok=True)
    
    results = []
    
    for idx, combo in enumerate(combinations, 1):
        project_name = f"{template_name.replace('st-', '').upper()}_Combo_{idx:03d}"
        project_path = template_dir / project_name
        project_path.mkdir(parents=True, exist_ok=True)
        
        print(f"[{idx}/{len(combinations)}] Creating: {project_name}")
        print(f"  Flags: {combo}")
        
        # Build command
        params = {
            "name": project_name,
            "output": str(project_path),
            **combo
        }
        
        command = config.build_command(**params)
        
        # Execute
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=90
            )
            
            success = result.returncode == 0
            
            # Verify files created
            if success:
                sln_files = list(project_path.rglob("*.sln"))
                csproj_files = list(project_path.rglob("*.csproj"))
                
                if sln_files or csproj_files:
                    print(f"  ✓ SUCCESS: {len(sln_files)} .sln, {len(csproj_files)} .csproj")
                    error_msg = ""
                else:
                    success = False
                    error_msg = "No project files created"
                    print(f"  ✗ FAIL: {error_msg}")
            else:
                error_msg = result.stderr[:150] if result.stderr else "Unknown error"
                print(f"  ✗ FAIL: {error_msg}")
        
        except subprocess.TimeoutExpired:
            success = False
            error_msg = "Timeout"
            print(f"  ✗ TIMEOUT")
        except Exception as e:
            success = False
            error_msg = str(e)
            print(f"  ✗ ERROR: {error_msg}")
        
        results.append({
            "combination_id": idx,
            "project_name": project_name,
            "flags": combo,
            "command": command,
            "success": success,
            "error": error_msg if not success else "",
            "path": str(project_path)
        })
    
    return results


def main():
    """Main execution"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Create all template flag combinations")
    parser.add_argument("--template", choices=["st-api", "st-worker", "all"], default="all")
    parser.add_argument("--max", type=int, help="Maximum projects per template (for testing)")
    parser.add_argument("--output", default="projects", help="Output directory name")
    
    args = parser.parse_args()
    
    script_dir = Path(__file__).parent
    output_dir = script_dir / args.output
    
    # Clean output directory
    if output_dir.exists():
        print(f"Cleaning: {output_dir}")
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True)
    
    print(f"\n{'#'*80}")
    print(f"# SATRACK Templates - ALL Combinations Validation")
    print(f"# Mode: Real Project Creation")
    print(f"{'#'*80}\n")
    
    all_results = {}
    templates = ["st-api", "st-worker"] if args.template == "all" else [args.template]
    
    for template in templates:
        results = create_all_projects(template, output_dir, args.max)
        all_results[template] = results
    
    # Generate report
    total_tests = sum(len(results) for results in all_results.values())
    total_passed = sum(sum(1 for r in results if r["success"]) for results in all_results.values())
    total_failed = total_tests - total_passed
    
    report = {
        "timestamp": datetime.now().isoformat(),
        "mode": "real_project_creation",
        "total_combinations": total_tests,
        "passed": total_passed,
        "failed": total_failed,
        "success_rate": f"{total_passed/total_tests*100:.1f}%" if total_tests > 0 else "0%",
        "results_by_template": all_results
    }
    
    report_file = script_dir / "validation_all_combinations_report.json"
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    
    # Summary
    print(f"\n{'#'*80}")
    print(f"# FINAL SUMMARY")
    print(f"{'#'*80}")
    print(f"Total Projects Created: {total_tests}")
    print(f"Successful:             {total_passed} ✓")
    print(f"Failed:                 {total_failed} ✗")
    print(f"Success Rate:           {report['success_rate']}")
    print(f"\nProjects location: {output_dir}")
    print(f"Report saved: {report_file}")
    print(f"{'#'*80}\n")
    
    # Per-template summary
    for template, results in all_results.items():
        passed = sum(1 for r in results if r["success"])
        failed = len(results) - passed
        print(f"\n{template}:")
        print(f"  Total: {len(results)}")
        print(f"  Passed: {passed}")
        print(f"  Failed: {failed}")
        if failed > 0:
            print(f"  Failed combinations:")
            for r in results:
                if not r["success"]:
                    print(f"    - {r['combination_id']}: {r['error'][:50]}")


if __name__ == "__main__":
    main()
