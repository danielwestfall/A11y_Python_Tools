from openpyxl import load_workbook
wb = load_workbook('test_output/accessibility_data.xlsx', read_only=True)
print('Sheets:', wb.sheetnames)
ws = wb['Figures']
for i, row in enumerate(ws.iter_rows(values_only=True)):
    print(i, row)
    if i >= 20:
        break
