# A11y Python Tools - Getting Started

Welcome to the A11y (Accessibility) Python Tools repository! This guide will help you get up and running quickly.

## 📥 Installation

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)
- Virtual environment (recommended)

### Quick Setup (5 minutes)

```bash
# 1. Clone the repository
git clone https://github.com/danielwestfall/A11y_Python_Tools.git
cd A11y_Python_Tools

# 2. Create virtual environment (recommended)
python -m venv .venv
.\.venv\Scripts\Activate.ps1  # Windows
source .venv/bin/activate      # macOS/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. You're ready to go!
```

## 🎯 Choosing Your Tool

All tools are organized in the `tools/` directory by category. Here's how to find what you need:

### Core Product - Extract PDF Accessibility Data
```bash
cd tools/pdf-accessibility-editor

# GUI interface
python gui.py

# Command-line interface
python main.py extract my_document.pdf -o ./output
```

### PDF Analysis - Inspect Document Structure
```bash
cd tools/pdf-analysis

# Inspect PDF structure tags
python inspect_pdf_structure.py my_document.pdf

# Audit for accessibility issues
python pdfa11ycheck.py my_document.pdf
```

### Image Extraction - Extract Images & Alt Text
```bash
cd tools/image-extraction

# Extract all images to Excel
python image_extractor.py my_document.pdf

# Extract just logos
python logo_extractor.py my_document.pdf
```

### Translation Comparison - Compare EN/SP Documents
```bash
cd tools/translation-comparison

# Compare English and Spanish PDFs
python compare_translations.py document_en.pdf document_es.pdf

# Compute similarity metrics
python compute_similarities.py document_en.pdf document_es.pdf
```

### File Management - Organize Your PDFs
```bash
cd tools/file-management

# Find duplicate files
python find_duplicates.py /path/to/documents

# Rename PDFs by language
python rename_language_suffixes.py /path/to/documents
```

**See [tool-specific READMEs](tools/) for more examples.**

## 📚 Documentation

- **[README.md](README.md)** – Project overview and tool index
- **[CONTRIBUTING.md](CONTRIBUTING.md)** – How to contribute
- **[tools/*/README.md](tools/)** – Documentation for each tool
- **[REORGANIZATION_SUMMARY.md](REORGANIZATION_SUMMARY.md)** – Project structure details

## 🐛 Troubleshooting

### "Module not found" Error
```bash
# Ensure dependencies are installed
pip install -r requirements.txt

# Verify installation
python -c "import fitz; print('PyMuPDF OK')"
python -c "import pandas; print('Pandas OK')"
```

### Image Extraction Not Working
```bash
# openpyxl is required for embedding images
pip install openpyxl>=3.10.0
```

### GUI Won't Launch (Windows)
```bash
# Try with pythonw.exe instead
pythonw tools\pdf-accessibility-editor\gui.py
```

### GUI Won't Launch (macOS)
```bash
# May need tkinter
brew install python-tk@3.10  # or your Python version
```

### PDF Processing Errors
```bash
# Verify PDF file integrity
python tools/pdf-analysis/inspect_pdf_structure.py your_file.pdf

# Try updating PyMuPDF
pip install --upgrade pymupdf
```

## 💡 Common Use Cases

### Extract accessibility metadata from a PDF
```bash
cd tools/pdf-accessibility-editor
python main.py extract document.pdf -o ./results
# Output: results/accessibility_data.xlsx + screenshots/
```

### Check if a PDF has accessibility tags
```bash
cd tools/pdf-analysis
python pdfa11ycheck.py document.pdf
```

### Extract all images and their alt text
```bash
cd tools/image-extraction
python extract_pdf_alt_text.py document.pdf
```

### Compare English and Spanish versions
```bash
cd tools/translation-comparison
python compare_translations.py en_version.pdf es_version.pdf
```

### Find and organize duplicate files
```bash
cd tools/file-management
python find_duplicates.py /path/to/directory
```

## 🚀 Next Steps

1. **Pick a tool** – Browse tools by category at [tools/README](tools/)
2. **Read the guide** – Each tool has a detailed README
3. **Try an example** – Most tools have usage examples
4. **Report issues** – Found a bug? Open an issue on GitHub
5. **Contribute** – Have improvements? See [CONTRIBUTING.md](CONTRIBUTING.md)

## 📞 Getting Help

- 💬 **Questions?** Open a GitHub Discussion
- 🐛 **Found a bug?** Open a GitHub Issue with details
- 📖 **Need docs?** Check the tool-specific READMEs
- 🤝 **Want to contribute?** See [CONTRIBUTING.md](CONTRIBUTING.md)

## 📋 Python Version & Dependencies

- **Python:** 3.8 - 3.11 (3.12+ should work)
- **Core Dependencies:**
  - `pymupdf` – PDF reading
  - `pikepdf` – PDF manipulation
  - `pandas` – Data handling
  - `openpyxl` – Excel files
  - `Pillow` – Image processing

See `requirements.txt` for full list with versions.

## 💻 System Requirements

| Aspect | Requirement |
|--------|-------------|
| **OS** | Windows, macOS, Linux |
| **Python** | 3.8+ |
| **RAM** | 2GB minimum (4GB recommended) |
| **Disk** | ~500MB (+ model downloads for ML tools) |

## ✅ Verification

After installation, verify everything works:

```bash
# Test PDF processing
python -c "import fitz; print(f'PyMuPDF {fitz.version}')"

# Test data handling
python -c "import pandas; print(f'Pandas {pandas.__version__}')"

# Test image processing
python -c "from PIL import Image; print('Pillow OK')"

# Test PDF structure tools
python -c "import pikepdf; print('pikepdf OK')"
```

All outputs should show versions without errors.

---

**Ready to go!** Start with a tool that matches your needs. Happy PDF accessibility work! 🎉
