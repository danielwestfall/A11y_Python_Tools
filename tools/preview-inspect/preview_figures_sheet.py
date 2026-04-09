import pandas as pd
import os

# File path to the Excel file
file_path = r'test_output_pike/accessibility_data.xlsx'

if not os.path.exists(file_path):
    print(f"File not found: {file_path}")
    exit(1)

# Load the Excel file
xls = pd.ExcelFile(file_path)
print("Sheets:", xls.sheet_names)

# Check if 'Figures' sheet exists
if 'Figures' in xls.sheet_names:
    df = pd.read_excel(xls, sheet_name='Figures')
    print("\nFigures sheet contents (first 20 rows):\n")
    print(df.head(20).to_string(index=False))
else:
    print("'Figures' sheet not found in the Excel file.")