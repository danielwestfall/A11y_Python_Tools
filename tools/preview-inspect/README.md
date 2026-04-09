# Preview & Inspect Utilities

Inspect and preview data in Excel spreadsheets and test output files.

## Tools

### preview_sheets.py
Preview Excel workbook structure, sheet names, and first rows.
```bash
python preview_sheets.py <output_dir> [--sheet <sheet_name>] [--rows <n>]
```

### preview_test_output.py
Preview results from GUI or CLI test extraction (GUI format).
```bash
python preview_test_output.py <output_dir>
```

### preview_test_output_cli.py
Preview results from CLI test extraction (CLI format).
```bash
python preview_test_output_cli.py <output_dir>
```

### preview_figures_sheet.py
Preview extracted figures data and metadata from Excel.
```bash
python preview_figures_sheet.py <excel_file> [--show-images]
```

### inspect_xlsx.py
Comprehensive inspection of XLSX file contents: sheets, tables, images, formulas.
```bash
python inspect_xlsx.py <excel_file> [--verbose]
```

## Dependencies

- `openpyxl` – Excel inspection
- `pandas` – Data preview
- `PIL` – Image display (optional)

## Features

- List all sheets in workbook
- Display cell contents
- Show embedded images
- Report metadata
- Validate data structure

## Use Cases

- Debug extraction output
- Verify data quality
- Preview large datasets
- Inspect embedded images
- Validate Excel structure

## Tips

- Use `--verbose` for detailed inspection
- `--rows` parameter limits preview size for large files
- Useful for validating extraction tool outputs
