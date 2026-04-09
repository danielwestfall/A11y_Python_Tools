# PDF Accessibility & Analysis Toolkit

A comprehensive collection of Python tools for extracting, analyzing, and managing PDF accessibility metadata. Built for multilingual document workflows with support for bilingual (EN/SP) PDF comparison, bulk processing, and machine learning-powered analysis.

## 📦 Tools Overview

### Core Product
- **[pdf-accessibility-editor](tools/pdf-accessibility-editor/)** – Extract and update PDF accessibility data (GUI + CLI)

### Analysis & Inspection
- **[pdf-analysis](tools/pdf-analysis/)** – Inspect PDF structure, accessibility tags, and metadata
- **[image-extraction](tools/image-extraction/)** – Extract images and alt text from PDFs
- **[preview-inspect](tools/preview-inspect/)** – Preview and validate extraction outputs

### Bilingual Workflows
- **[translation-comparison](tools/translation-comparison/)** – Compare EN/SP document pairs, detect duplicates
- **[language-tags](tools/language-tags/)** – Manage PDF language metadata

### Data & File Management
- **[file-management](tools/file-management/)** – Organize, rename, move, and deduplicate files
- **[data-processing](tools/data-processing/)** – Parse and analyze accessibility audit reports
- **[file-download](tools/file-download/)** – Bulk download from URLs and manifests

### Specialized Tools
- **[html-anonymizer](tools/html-anonymizer/)** – Strip and anonymize HTML attributes (Streamlit app)
- **[experimental](tools/experimental/)** – ML-powered embedding analysis for translation quality

## 🚀 Quick Start

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/danielwestfall/A11y_Python_Tools.git
   cd A11y_Python_Tools
   ```

2. **Create a virtual environment** (recommended)
   ```bash
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1  # Windows
   source .venv/bin/activate      # macOS/Linux
   ```

3. **Install all dependencies**
   ```bash
   pip install -r requirements.txt
   ```

### Using Individual Tools

Each tool is in its own directory with its own README and optional `requirements.txt`.

**Example: PDF Accessibility Editor**
```bash
cd tools/pdf-accessibility-editor
python main.py extract my_document.pdf -o ./output
python gui.py
```

**Example: Translation Comparison**
```bash
cd tools/translation-comparison
python compare_translations.py document_en.pdf document_sp.pdf
```

## 📋 Dependency Overview

**Core Dependencies:**
- `pymupdf` – PDF processing and rendering
- `pikepdf` – PDF structure manipulation
- `pandas` – Data handling and analysis
- `openpyxl` – Excel workbook creation
- `Pillow` – Image processing

**GUI & Web:**
- `customtkinter` – Modern desktop GUI
- `streamlit` – Web interface

**Data & Tools:**
- `requests` – HTTP downloads
- `BeautifulSoup` – HTML/XML parsing
- `numpy` – Numerical computation

**ML (Experimental):**
- `transformers` – Hugging Face models

See individual tool READMEs for specific dependencies.

## 🏗️ Project Structure

```
.
├── tools/                           # All tools organized by category
│   ├── pdf-accessibility-editor/    # Main product (CLI + GUI)
│   ├── pdf-analysis/                # PDF inspection & audit tools
│   ├── image-extraction/            # Image extraction utilities
│   ├── translation-comparison/      # EN/SP document analysis
│   ├── language-tags/               # PDF metadata manipulation
│   ├── html-anonymizer/             # Streamlit HTML tool
│   ├── file-management/             # File organization utilities
│   ├── data-processing/             # Report parsing & analysis
│   ├── file-download/               # Bulk download tools
│   ├── preview-inspect/             # Output validation
│   └── experimental/                # ML-based analysis
├── README.md                        # This file
├── requirements.txt                 # All dependencies
├── .gitignore                       # Git ignore rules
└── LICENSE
```

## 🔧 Configuration

### Environment Variables

Some tools support environment variables:
- `PDF_TOOLKIT_OUTPUT_DIR` – Default output directory
- `LOG_LEVEL` – Logging level (DEBUG, INFO, WARNING, ERROR)

### Python Version

Requires **Python 3.8+**

## 📚 Documentation

Each tool directory contains:
- `README.md` – Tool-specific documentation
- `requirements.txt` – Tool-specific dependencies (if unique)

## ✅ Testing

Run tests for individual tools:

```bash
# Test PDF extraction (if pytest configured)
cd tools/pdf-accessibility-editor
python -m pytest tests/
```

## 🐛 Troubleshooting

**Issue: "Module not found" error**
```bash
# Ensure all dependencies are installed
pip install -r requirements.txt

# Or install tool-specific dependencies
cd tools/<tool-name>
pip install -r requirements.txt
```

**Issue: Image extraction not working**
```bash
# Ensure openpyxl is installed (required for image embedding)
pip install openpyxl>=3.0
```

**Issue: GUI window won't open**
```bash
# Windows: Try using pythonw.exe
pythonw tools\pdf-accessibility-editor\gui.py

# macOS: May need tkinter package
brew install python-tk
```

## 📝 Contributing

When adding new tools:

1. Create a new folder in `tools/`
2. Include a `README.md` with usage instructions
3. Add tool-specific `requirements.txt` if needed
4. Update this master README
5. Test all dependencies

## 📄 License

See LICENSE file for details.

---

**Last Updated:** April 2026

For questions, issues, or feature requests, please open an issue in the repository.
