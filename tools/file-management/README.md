# File Management Tools

Organize, move, copy, rename, and process file collections.

## Tools

### file_mover.py
Move files from a list to a specified subdirectory.
```bash
python file_mover.py <file_list> <destination_dir>
```

### move_conflicts.py
Move conflicting or problematic files to a designated conflict folder.
```bash
python move_conflicts.py [--input <list_file>] [--output <conflict_dir>]
```

### copy_files.py
Copy files from a manifest list to a destination.
```bash
python copy_files.py <file_list> <destination_dir>
```

### find_duplicates.py
Find duplicate files in a directory using MD5 hashing.
```bash
python find_duplicates.py <directory> [--output <report_file>]
```

### rename.py
Rename files sequentially (A1, A2, A3, etc.).
```bash
python rename.py <directory> [--prefix <prefix>]
```

### rename_language_suffixes.py
Rename PDFs by extracting/adding language suffixes (EN, SP, etc.).
```bash
python rename_language_suffixes.py <directory> [--mapping <csv_file>]
```

## Dependencies

- `os`, `shutil` – File operations
- `hashlib` – MD5 hashing
- `re` – Pattern matching

## Input Formats

- File lists (text files with one path per line)
- CSV manifest files
- Directory paths

## Use Cases

- Organize files by language version
- Clean up directory structures
- Batch rename operations
- Identify duplicate content
- Move conflicting files for review
