# Image Extraction Tools

Extract and process images from PDF documents.

## Tools

### image_extractor.py
Extract all images from a PDF and embed them in an Excel workbook.
```bash
python image_extractor.py <pdf_path> [--output <output_file>]
```

### logo_extractor.py
Extract the top-left corner (logo) from the first page of each PDF.
```bash
python logo_extractor.py <pdf_path> [--output <output_file>]
```

### logo_image_extractor.py
Alternative logo extraction tool with different extraction parameters.
```bash
python logo_image_extractor.py <pdf_path>
```

### extract_pdf_alt_text.py
Extract form fields, figure alt text, and image descriptions from PDFs to CSV.
```bash
python extract_pdf_alt_text.py <pdf_path> [--output <output_file>]
```

### pdf_firstpage_screenshots.py
Generate and export first-page screenshots from PDF files.
```bash
python pdf_firstpage_screenshots.py <pdf_path> [--output <output_dir>]
```

## Dependencies

- `pymupdf` (fitz) – PDF rendering
- `Pillow` – Image processing
- `openpyxl` – Excel workbook creation
- `pikepdf` – PDF structure extraction

## Output Formats

- **Excel files** (.xlsx) – Images embedded in workbooks with openpyxl
- **PNG/JPEG** – Individual image files
- **CSV** – Alt text and metadata

## Notes

- Works with multi-page PDFs
- Handles various image formats
- Preserves image quality based on zoom level
