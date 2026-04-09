# File Download Tools

Download files from URLs and manage bulk download operations.

## Tools

### download_script.py
Download files from URLs in a spreadsheet; track download status and errors.
```bash
python download_script.py <spreadsheet> [--output <download_dir>]
```

### extract_pdfs.py
Extract PDF URLs and filenames from Asana export CSV files.
```bash
python extract_pdfs.py <asana_csv> [--output <urls_list>]
```

### create_download_list.py
Create a download manifest from Asana workflow CSV exports.
```bash
python create_download_list.py <asana_csv> [--output <manifest_csv>]
```

## Dependencies

- `requests` – HTTP downloads
- `pandas` – Data parsing
- `pathlib`, `os` – File operations

## Input Formats

- Asana export CSV files
- Excel spreadsheets (.xlsx, .csv)
- URL lists (plain text)

## Output Formats

- Downloaded files in specified directory
- Status reports (CSV)
- Download manifests

## Use Cases

- Bulk download from Asana projects
- Track download progress
- Handle errors and retries
- Organize downloaded PDFs by project
- Generate download manifests for verification
