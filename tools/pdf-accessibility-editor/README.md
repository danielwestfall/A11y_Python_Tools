# PDF Accessibility Editor

Extract and update accessibility metadata in PDF files with ease.

## Features

- **Extract** accessibility data (metadata, form fields, figure alt text) to an Excel spreadsheet
- **Update** PDFs with accessibility data from the exported spreadsheet
- **GUI** interface for easy management (customtkinter)
- **CLI** for batch processing

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Extract PDF Data
```bash
python main.py extract path\to\file.pdf -o path\to\output_dir
```

### 3. Run the GUI
```bash
python gui.py
```

## Output

The extractor creates:
- `accessibility_data.xlsx` - Structured spreadsheet with all extracted data
- `screenshots/` - First-page screenshots of the PDF

## Modules

- **main.py** – CLI entry point with argparse command structure
- **gui.py** – Lightweight customtkinter interface
- **extractor.py** – Core extraction logic (PyMuPDF, pandas, Pillow)
- **updater.py** – Applies spreadsheet updates back to PDFs (pikepdf)

## Dependencies

- `pymupdf` – PDF processing
- `pandas` – Data handling
- `openpyxl` – Excel workbooks with embedded images
- `Pillow` – Image embedding
- `customtkinter` – Modern GUI widgets
- `pikepdf` – PDF updating

## Notes

- Requires Python 3.8+
- Tested with the specified dependency versions in requirements.txt
- Images require `openpyxl` ≥ 3.0
