# HTML Anonymizer

A Streamlit web application for stripping and anonymizing HTML attributes for accessibility compliance.

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the App
```bash
streamlit run streamlit_anonymizer.py
```

The app will open at `http://localhost:8501`

## Features

- Upload HTML files or paste HTML directly
- Strip specific accessibility attributes
- Anonymize element attributes
- Generate anonymized output
- Export cleaned HTML

## Dependencies

- `streamlit` – Web interface
- `BeautifulSoup` – HTML parsing

## Use Cases

- Remove sensitive attributes from HTML
- Prepare code examples for documentation
- Anonymize personally identifiable information
- A11y compliance cleanup
