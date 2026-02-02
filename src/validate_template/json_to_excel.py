"""
Convert JSON validation reports to Excel format
"""

import json
import sys
from pathlib import Path
from datetime import datetime
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows


def load_json_report(json_file: str) -> dict:
    """Load JSON validation report"""
    with open(json_file, 'r', encoding='utf-8') as f:
        return json.load(f)


def create_summary_sheet(wb: Workbook, data: dict):
    """Create summary sheet with overall statistics"""
    ws = wb.active
    ws.title = "Summary"
    
    # Headers
    ws['A1'] = "SATRACK Template Validation Report"
    ws['A1'].font = Font(size=16, bold=True)
    ws.merge_cells('A1:E1')
    
    ws['A3'] = "Report Date:"
    ws['B3'] = data.get('timestamp', '')
    
    ws['A4'] = "Templates Validated:"
    ws['B4'] = data.get('templates_validated', 0)
    
    # Template summary table
    row = 6
    ws[f'A{row}'] = "Template"
    ws[f'B{row}'] = "Total Tests"
    ws[f'C{row}'] = "Passed"
    ws[f'D{row}'] = "Failed"
    ws[f'E{row}'] = "Success Rate"
    
    # Style headers
    for col in ['A', 'B', 'C', 'D', 'E']:
        cell = ws[f'{col}{row}']
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        cell.alignment = Alignment(horizontal="center")
    
    row += 1
    
    # Add data for each template
    for template_name, report in data.get('reports', {}).items():
        summary = report.get('summary', {})
        ws[f'A{row}'] = template_name
        ws[f'B{row}'] = summary.get('total_tests', 0)
        ws[f'C{row}'] = summary.get('passed', 0)
        ws[f'D{row}'] = summary.get('failed', 0)
        ws[f'E{row}'] = summary.get('success_rate', '0%')
        
        # Color code success rate
        success_rate = summary.get('passed', 0) / max(summary.get('total_tests', 1), 1) * 100
        if success_rate == 100:
            ws[f'E{row}'].fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
        elif success_rate >= 90:
            ws[f'E{row}'].fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
        else:
            ws[f'E{row}'].fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
        
        row += 1
    
    # Adjust column widths
    ws.column_dimensions['A'].width = 20
    ws.column_dimensions['B'].width = 15
    ws.column_dimensions['C'].width = 12
    ws.column_dimensions['D'].width = 12
    ws.column_dimensions['E'].width = 15


def create_template_detail_sheet(wb: Workbook, template_name: str, report: dict):
    """Create detailed sheet for a specific template"""
    ws = wb.create_sheet(title=f"{template_name}")
    
    # Headers
    ws['A1'] = f"{template_name} - Detailed Results"
    ws['A1'].font = Font(size=14, bold=True)
    ws.merge_cells('A1:H1')
    
    summary = report.get('summary', {})
    ws['A3'] = f"Total Tests: {summary.get('total_tests', 0)}"
    ws['C3'] = f"Passed: {summary.get('passed', 0)}"
    ws['E3'] = f"Failed: {summary.get('failed', 0)}"
    ws['G3'] = f"Success Rate: {summary.get('success_rate', '0%')}"
    
    # Test results table
    row = 5
    headers = ['Test ID', 'Status', 'Test Type', 'Parameters', 'Error Message', 'Timestamp']
    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=row, column=col_idx, value=header)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        cell.alignment = Alignment(horizontal="center")
    
    row += 1
    
    # Add test results
    results = report.get('results', [])
    for result in results:
        test_id = result.get('test_id', '')
        success = result.get('success', False)
        test_type = result.get('test_type', 'basic')
        params = str(result.get('parameters', {}))
        error_msg = result.get('stderr', '')[:100] if not success else ''
        timestamp = result.get('timestamp', '')
        
        ws.cell(row=row, column=1, value=test_id)
        
        # Status cell with color
        status_cell = ws.cell(row=row, column=2, value="PASS" if success else "FAIL")
        if success:
            status_cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
            status_cell.font = Font(color="006100", bold=True)
        else:
            status_cell.fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
            status_cell.font = Font(color="9C0006", bold=True)
        
        ws.cell(row=row, column=3, value=test_type)
        ws.cell(row=row, column=4, value=params)
        ws.cell(row=row, column=5, value=error_msg)
        ws.cell(row=row, column=6, value=timestamp)
        
        row += 1
    
    # Adjust column widths
    ws.column_dimensions['A'].width = 12
    ws.column_dimensions['B'].width = 10
    ws.column_dimensions['C'].width = 12
    ws.column_dimensions['D'].width = 40
    ws.column_dimensions['E'].width = 50
    ws.column_dimensions['F'].width = 25


def create_failed_tests_sheet(wb: Workbook, data: dict):
    """Create sheet with only failed tests across all templates"""
    ws = wb.create_sheet(title="Failed Tests")
    
    ws['A1'] = "Failed Tests - All Templates"
    ws['A1'].font = Font(size=14, bold=True, color="9C0006")
    ws.merge_cells('A1:F1')
    
    row = 3
    headers = ['Template', 'Test ID', 'Parameters', 'Error Message', 'StdOut', 'Timestamp']
    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=row, column=col_idx, value=header)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="C00000", end_color="C00000", fill_type="solid")
        cell.alignment = Alignment(horizontal="center")
    
    row += 1
    
    has_failures = False
    for template_name, report in data.get('reports', {}).items():
        failed_tests = report.get('failed_tests', [])
        for test in failed_tests:
            has_failures = True
            ws.cell(row=row, column=1, value=template_name)
            ws.cell(row=row, column=2, value=test.get('test_id', ''))
            ws.cell(row=row, column=3, value=str(test.get('parameters', {})))
            ws.cell(row=row, column=4, value=test.get('stderr', '')[:200])
            ws.cell(row=row, column=5, value=test.get('stdout', '')[:200])
            ws.cell(row=row, column=6, value=test.get('timestamp', ''))
            row += 1
    
    if not has_failures:
        ws['A4'] = "✓ No failed tests! All validations passed successfully."
        ws['A4'].font = Font(size=12, color="006100", bold=True)
        ws['A4'].fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
    
    # Adjust column widths
    ws.column_dimensions['A'].width = 15
    ws.column_dimensions['B'].width = 12
    ws.column_dimensions['C'].width = 40
    ws.column_dimensions['D'].width = 50
    ws.column_dimensions['E'].width = 50
    ws.column_dimensions['F'].width = 25


def convert_json_to_excel(json_file: str, output_file: str = None):
    """Main function to convert JSON validation report to Excel"""
    print(f"Loading JSON report: {json_file}")
    data = load_json_report(json_file)
    
    if not output_file:
        json_path = Path(json_file)
        output_file = json_path.parent / f"{json_path.stem}.xlsx"
    
    print(f"Creating Excel workbook: {output_file}")
    wb = Workbook()
    
    # Create summary sheet
    print("  - Creating summary sheet...")
    create_summary_sheet(wb, data)
    
    # Create detail sheets for each template
    for template_name, report in data.get('reports', {}).items():
        print(f"  - Creating detail sheet for {template_name}...")
        create_template_detail_sheet(wb, template_name, report)
    
    # Create failed tests sheet
    print("  - Creating failed tests sheet...")
    create_failed_tests_sheet(wb, data)
    
    # Save workbook
    wb.save(output_file)
    print(f"\n✓ Excel report saved to: {output_file}")
    
    return output_file


def main():
    """Main entry point"""
    if len(sys.argv) < 2:
        print("Usage: python json_to_excel.py <json_report_file> [output_excel_file]")
        print("\nSearching for latest validation report...")
        
        # Find the most recent consolidated report
        json_files = list(Path('.').glob('validation_report_all_templates_*.json'))
        if not json_files:
            print("ERROR: No validation reports found in current directory")
            sys.exit(1)
        
        # Sort by modification time, get most recent
        json_file = max(json_files, key=lambda p: p.stat().st_mtime)
        print(f"Found: {json_file}")
    else:
        json_file = sys.argv[1]
    
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    try:
        result = convert_json_to_excel(str(json_file), output_file)
        print(f"\n{'='*80}")
        print("Conversion completed successfully!")
        print(f"{'='*80}")
        return result
    except Exception as e:
        print(f"\nERROR: Failed to convert report: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
