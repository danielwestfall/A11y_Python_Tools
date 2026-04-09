# Contributing to A11y Python Tools

Thank you for your interest in contributing! This project welcomes contributions, bug reports, and feature suggestions.

## Getting Started

### 1. Fork the Repository
```bash
# Fork on GitHub, then clone YOUR fork
git clone https://github.com/YOUR-USERNAME/A11y_Python_Tools.git
cd A11y_Python_Tools
```

### 2. Create a Feature Branch
```bash
# Create a new branch for your work
git checkout -b feature/your-feature-name
# or for bug fixes:
git checkout -b bugfix/issue-description
```

### 3. Set Up Development Environment
```bash
# Create virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1  # Windows
source .venv/bin/activate      # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Optional: Install dev tools
pip install pytest black flake8
```

## Making Changes

### Code Style
- Follow PEP 8 conventions
- Use meaningful variable and function names
- Add docstrings to functions and classes
- Keep functions focused on single responsibilities

### Testing
```bash
# Run tests (if available)
python -m pytest tests/

# Format code with black
black .

# Check with flake8
flake8 .
```

## Adding a New Tool

1. **Create a new subdirectory** under `tools/`
   ```bash
   mkdir tools/my-new-tool
   ```

2. **Add essential files:**
   - `README.md` – Usage instructions, examples, dependencies
   - `*.py` – Your tool scripts
   - `requirements.txt` – Tool-specific dependencies (if unique)

3. **Update master README.md** with your tool in the appropriate category

4. **Example tool structure:**
   ```
   tools/my-new-tool/
   ├── README.md
   ├── main_script.py
   ├── helper.py
   └── requirements.txt (optional)
   ```

## Submitting Changes

### 1. Commit Your Work
```bash
git add .
git commit -m "feat: add new PDF analysis tool"
# or
git commit -m "fix: resolve image extraction bug"
```

**Commit Message Format:**
- `feat:` – New feature
- `fix:` – Bug fix
- `docs:` – Documentation changes
- `refactor:` – Code restructuring
- `test:` – Test additions/updates

### 2. Push to Your Fork
```bash
git push origin feature/your-feature-name
```

### 3. Create a Pull Request
- Go to the original repository on GitHub
- Click "New Pull Request"
- Select your branch and provide a clear description
- Link any related issues

## Pull Request Guidelines

**Good PR titles:**
- ✅ `Add PDF language detection tool`
- ✅ `Fix: resolve image extraction crash on corrupted PDFs`
- ❌ `updates` or `various fixes`

**PR Description should include:**
1. **What** – Brief description of changes
2. **Why** – Motivation or problem solved
3. **Testing** – How to verify the changes
4. **Related Issues** – Link any GitHub issues (e.g., `Fixes #42`)

## Bug Reports

When reporting bugs, include:
- Python version (`python --version`)
- Operating system
- Step-by-step reproduction
- Expected vs. actual behavior
- Relevant error messages or traceback

**Example:**
```
## Bug: PDF extraction crashes on scanned documents

**Environment:**
- Python 3.10
- Windows 11
- pymupdf 1.23.0

**Steps to reproduce:**
1. Run: `python tools/pdf-analysis/analyze_pdf_images.py scanned_doc.pdf`
2. Result: System crash after 5 seconds

**Expected:** Graceful handling or message
**Actual:** Unhandled exception
```

## Feature Requests

For feature requests, provide:
- Clear description of desired functionality
- Use case or benefit
- Suggested implementation approach (if you have one)

## Questions or Discussions

- Open a GitHub Discussion for general questions
- Check existing Issues to avoid duplicates
- Search closed Issues for similar topics

## Code Review Process

- All pull requests will be reviewed
- Constructive feedback will be provided
- Contributors are expected to be respectful and professional
- Multiple reviews may be needed for complex changes

## License

By contributing, you agree that your contributions will be licensed under the same license as this project (see LICENSE file).

---

**Thank you for making PDF accessibility tools better!** 🙏
