from openpyxl import load_workbook
wb = load_workbook('accessibility_data.xlsx', read_only=True)
for sheet in ['Form Fields','Figures']:
    print('\nSheet:', sheet)
    if sheet not in wb.sheetnames:
        print('  Not found')
        continue
    ws = wb[sheet]
    for i, row in enumerate(ws.iter_rows(values_only=True)):
        print(' ', row)
        if i >= 5:
            break
