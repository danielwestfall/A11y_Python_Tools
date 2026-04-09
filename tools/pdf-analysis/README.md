# PDF Analysis & Inspection Tools

Analyze PDF structure, accessibility metadata, form fields, and content.

## Tools

### analyze_pdf_images.py
Basic analysis of image references and image-related accessibility data in PDFs.
```bash
python analyze_pdf_images.py <pdf_path>
```

### comprehensive_analysis.py
Comprehensive search for all image content types (XObject, SMask, embedded files).
```bash
python comprehensive_analysis.py <pdf_path>
```

### inspect_pdf_structure.py
Inspect PDF structure tree tags, resources, and hierarchical organization using pikepdf.
```bash
python inspect_pdf_structure.py <pdf_path>
```

### dump_pdf_accessibility.py
Extract and dump all accessibility data (form fields, tooltips, alt text) to CSV.
```bash
python dump_pdf_accessibility.py <pdf_path> [--output <output_file>]
```

### pdfa11ycheck.py
Comprehensive PDF accessibility audit: scans for tags, form fields, metadata, and missing alt text.
```bash
python pdfa11ycheck.py <pdf_path> [--output <output_file>]
```

### extract_accessibility_attributes.py
Extract structured accessibility attributes from PDF form fields and alt text.
```bash
python extract_accessibility_attributes.py <pdf_path> [--output <output_file>]
```

### extract_headings_from_html.py
Extract heading structure and hierarchy from PDF/HTML content.
```bash
python extract_headings_from_html.py <pdf_path>
```

### pdfedit.py
Generic PDF editing utilities module (used by other tools).

## Dependencies

- `pymupdf` (fitz) – PDF parsing and reading
- `pikepdf` – PDF structure manipulation
- `pandas` – Data organization
- `BeautifulSoup` – HTML/XML parsing

## Use Cases

- Audit PDF accessibility compliance
- Extract form field metadata
- Analyze image resources and alt text
- Inspect PDF structure tags
- Generate accessibility reports
