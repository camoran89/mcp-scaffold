"""
Test script to debug command generation
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.validate_template.template_flags import get_template_config

config = get_template_config('st-api')

# Test 1: Basic command
print("="*80)
print("Test 1: Basic command")
print("="*80)
cmd = config.build_command(name='TestAPI', output='./test')
print(f"Command: {cmd}")
print(f"Length: {len(cmd)}")
print()

# Test 2: With demo=False (should add flag since default is False)
print("="*80)
print("Test 2: With demo=False")
print("="*80)
cmd = config.build_command(name='TestAPI', output='./test', demo=False)
print(f"Command: {cmd}")
parts = cmd.split()
print("Parts:")
for i, p in enumerate(parts):
    print(f"  {i}: [{p}]")
print()

# Test 3: With demo=True (should add flag)
print("="*80)
print("Test 3: With demo=True")
print("="*80)
cmd = config.build_command(name='TestAPI', output='./test', demo=True)
print(f"Command: {cmd}")
parts = cmd.split()
print("Parts:")
for i, p in enumerate(parts):
    print(f"  {i}: [{p}]")
print()

# Test 4: Multiple boolean flags set to False
print("="*80)
print("Test 4: Multiple flags (all False)")
print("="*80)
params = {
    'name': 'TestAPI',
    'output': './test',
    'demo': False,
    'tests': False,
    'readme': False,
    'dockerfile': False,
    'azure-pipelines': False,
    'healthcheck': False
}
cmd = config.build_command(**params)
print(f"Command: {cmd}")
parts = cmd.split()
print("Parts:")
for i, p in enumerate(parts):
    print(f"  {i}: [{p}]")
print()

# Test 5: Check what to_cli_arg returns for False values
print("="*80)
print("Test 5: Check to_cli_arg for each flag")
print("="*80)
for flag_name in ['demo', 'tests', 'readme', 'dockerfile', 'azure-pipelines', 'healthcheck']:
    flag = config.get_flag(flag_name)
    if flag:
        result_false = flag.to_cli_arg(False)
        result_true = flag.to_cli_arg(True)
        result_default = flag.to_cli_arg()
        print(f"{flag_name}:")
        print(f"  default={flag.default_value}")
        print(f"  to_cli_arg(False)=[{result_false}]")
        print(f"  to_cli_arg(True)=[{result_true}]")
        print(f"  to_cli_arg()=[{result_default}]")
