# PDF Language Tag Tools

Manipulate language metadata in PDF structure trees for accessibility compliance.

## Tools

### copyright_eng.py
Set English language tags on all elements in the PDF structure tree.
```bash
python copyright_eng.py <pdf_path> [--output <output_pdf>]
```

### strip_all_lang.py
Remove all language declarations from the PDF structure tree.
```bash
python strip_all_lang.py <pdf_path> [--output <output_pdf>]
```

## Dependencies

- `pikepdf` – PDF structure manipulation
- `pypdf` – PDF processing

## Use Cases

- Set correct language metadata for accessibility
- Prepare PDFs for translation
- Ensure proper screen reader behavior
- Compliance with PDF/UA accessibility standards

## Notes

- Modifies the document structure tree (/StructTreeRoot)
- Creates backup of original PDF
- Language tags affect how assistive technologies process the content
