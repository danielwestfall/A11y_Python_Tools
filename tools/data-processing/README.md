# Data Processing Tools

Parse, analyze, and validate CSV reports and accessibility audit data.

## Tools

### parse_reports.py
Parse HTML accessibility audit reports into structured CSV data.
```bash
python parse_reports.py <report_html> [--output <output_csv>]
```

### analyze_counts.py
Analyze and summarize page/file counts from CSV reports and spreadsheets.
```bash
python analyze_counts.py <report_csv>
```

### check_mismatches.py
Check for page count mismatches between English/Spanish PDF pairs.
```bash
python check_mismatches.py <report_csv> [--output <mismatch_report>]
```

### find_non_matching.py
Find files not matching expected naming patterns or conventions.
```bash
python find_non_matching.py <report_csv> [--pattern <regex>]
```

### list_conflicts.py
Extract and list all conflicting files from an accessibility report.
```bash
python list_conflicts.py <report_csv> [--output <conflicts_list>]
```

### duplicates_map_from_report.py
Parse duplicates report and create a mapping file for batch processing.
```bash
python duplicates_map_from_report.py <report_csv> [--output <mapping_csv>]
```

## Dependencies

- `pandas` – Data manipulation
- `csv` – CSV parsing
- `BeautifulSoup` – HTML parsing
- `os`, `pathlib` – File operations

## Input Formats

- CSV reports
- HTML audit reports
- Text manifests

## Output Formats

- CSV data files
- Mapping files
- Analysis reports

## Use Cases

- Extract data from accessibility audits
- Validate translation pairs
- Identify data quality issues
- Generate analytics
- Flag problematic files
