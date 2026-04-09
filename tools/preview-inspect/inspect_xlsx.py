import os
from openpyxl import load_workbook

# Search for xlsx files in workspace
root = r"C:\Users\clean\Desktop\Gemini"
files = [os.path.join(root, f) for f in os.listdir(root) if f.lower().endswith('.xlsx')]
if not files:
    print('No .xlsx files found in workspace root; looking in subfolders...')
    for dirpath, dirnames, filenames in os.walk(root):
        for f in filenames:
            if f.lower().endswith('.xlsx'):
                files.append(os.path.join(dirpath, f))

print('Found xlsx files:')
for f in files:
    print(' -', f)
    try:
        wb = load_workbook(f, read_only=True)
        print('   Sheets:', wb.sheetnames)
        # Print first 3 rows of first sheet as preview
        ws = wb[wb.sheetnames[0]]
        rows = []
        for i, row in enumerate(ws.iter_rows(values_only=True)):
            rows.append(row)
            if i >= 2:
                break
        print('   Preview rows:')
        for r in rows:
            print('    ', r)
    except Exception as e:
        print('   Could not read workbook:', e)
