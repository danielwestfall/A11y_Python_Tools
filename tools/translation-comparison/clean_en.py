import os
import csv
from PyPDF2 import PdfReader

en_dir = r"C:\Users\DanielW1814\Desktop\READY SPA11Y\To Send\EN"
sp_dir = r"C:\Users\DanielW1814\Desktop\READY SPA11Y\To Send\SP"

def get_base(filename):
    if filename.endswith('_ENa11y.pdf'):
        return filename[:-11]  # remove _ENa11y.pdf
    elif filename.endswith('_EN.pdf'):
        return filename[:-7]   # remove _EN.pdf
    else:
        return None  # not a matching file

def get_sp_base(filename):
    if filename.endswith('_SPa11y.pdf'):
        return filename[:-11]
    elif filename.endswith('_SP.pdf'):
        return filename[:-7]
    else:
        return None

def get_pdf_info(filepath):
    try:
        with open(filepath, 'rb') as f:
            reader = PdfReader(f)
            pages = len(reader.pages)
            size = os.path.getsize(filepath)
            return pages, size
    except Exception as e:
        return None, None

# Collect EN files
en_files = {}
for file in os.listdir(en_dir):
    base = get_base(file)
    if base:
        filepath = os.path.join(en_dir, file)
        pages, size = get_pdf_info(filepath)
        info = {'file': file, 'pages': pages, 'size': size}
        if base not in en_files:
            en_files[base] = []
        en_files[base].append(info)

# Collect SP files
sp_files = {}
for file in os.listdir(sp_dir):
    base = get_sp_base(file)
    if base:
        filepath = os.path.join(sp_dir, file)
        pages, size = get_pdf_info(filepath)
        info = {'file': file, 'pages': pages, 'size': size}
        if base not in sp_files:
            sp_files[base] = []
        sp_files[base].append(info)

# All unique bases
all_bases = set(en_files.keys()) | set(sp_files.keys())

# Output to CSV
with open('pair_check_updated.csv', 'w', newline='', encoding='utf-8') as csvfile:
    writer = csv.writer(csvfile)
    writer.writerow(['Base', 'EN_Files', 'EN_Pages', 'EN_Size', 'SP_Files', 'SP_Pages', 'SP_Size', 'Status'])
    for base in sorted(all_bases):
        en_list = en_files.get(base, [])
        sp_list = sp_files.get(base, [])
        
        en_files_str = '; '.join([info['file'] for info in en_list])
        en_pages_str = '; '.join([str(info['pages']) if info['pages'] is not None else 'N/A' for info in en_list])
        en_size_str = '; '.join([str(info['size']) if info['size'] is not None else 'N/A' for info in en_list])
        
        sp_files_str = '; '.join([info['file'] for info in sp_list])
        sp_pages_str = '; '.join([str(info['pages']) if info['pages'] is not None else 'N/A' for info in sp_list])
        sp_size_str = '; '.join([str(info['size']) if info['size'] is not None else 'N/A' for info in sp_list])
        
        if en_list and sp_list:
            status = 'Matched'
        elif en_list:
            status = 'EN Only'
        elif sp_list:
            status = 'SP Only'
        else:
            status = 'Error'
        writer.writerow([base, en_files_str, en_pages_str, en_size_str, sp_files_str, sp_pages_str, sp_size_str, status])

print("CSV updated: pair_check_updated.csv")