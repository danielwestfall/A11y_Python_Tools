# Translation & Bilingual Comparison Tools

Compare and analyze parallel English/Spanish PDF documents.

## Tools

### compare_translations.py
Match EN/SP PDF pairs and compute similarity heuristics (word count, image count, page count).
```bash
python compare_translations.py <en_pdf> <sp_pdf> [--output <output_file>]
```

### clean_en.py
Compare English/Spanish PDF pair structure: text extraction, page counts, and metadata.
```bash
python clean_en.py <en_pdf> <sp_pdf>
```

### compare_images.py
Compare image content between corresponding pages in EN/SP PDFs.
```bash
python compare_images.py <en_pdf> <sp_pdf>
```

### compute_similarities.py
Compute MSE (Mean Squared Error) and similarity metrics between first pages.
```bash
python compute_similarities.py <en_pdf> <sp_pdf> [--output <output_file>]
```

### extract_crosslang_duplicates.py
Filter duplicates report to identify cross-language groups (English + Spanish).
```bash
python extract_crosslang_duplicates.py <report_csv> [--output <output_file>]
```

### compare_spa_en_specials.py
Compare special characters, unicode content between Spanish and English versions.
```bash
python compare_spa_en_specials.py <report_csv>
```

### flag_duplicates_across_langs.py
Flag content duplicates that appear across multiple language versions.
```bash
python flag_duplicates_across_langs.py <report_csv>
```

### merge_embeddings_and_reports.py
Merge ML embedding similarity scores into translation comparison reports.
```bash
python merge_embeddings_and_reports.py <report_csv> <embeddings_csv>
```

## Dependencies

- `pymupdf` (fitz) – PDF text extraction
- `Pillow` – Image comparison
- `numpy` – Numerical computation
- `pandas` – Data organization
- `BeautifulSoup` – HTML/XML parsing

## Use Cases

- Validate translation consistency between language versions
- Identify content duplicates across languages
- Compute visual similarity metrics
- Generate translation quality reports
- Flag formatting discrepancies
