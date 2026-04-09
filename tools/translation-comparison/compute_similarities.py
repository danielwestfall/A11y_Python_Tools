import os
import csv
import fitz  # PyMuPDF
from PIL import Image
import numpy as np
import io

en_dir = r"C:\Users\DanielW1814\Desktop\READY SPA11Y\To Send\EN"
sp_dir = r"C:\Users\DanielW1814\Desktop\READY SPA11Y\To Send\SP"

def get_image(filepath):
    try:
        doc = fitz.open(filepath)
        page = doc.load_page(0)
        pix = page.get_pixmap(matrix=fitz.Matrix(0.5, 0.5))
        img = Image.open(io.BytesIO(pix.tobytes()))
        return np.array(img)
    except Exception as e:
        return None

def compute_mse(img1, img2):
    if img1 is None or img2 is None:
        return None
    img1_pil = Image.fromarray(img1)
    img2_pil = Image.fromarray(img2)
    img2_pil = img2_pil.resize(img1_pil.size)
    img1_arr = np.array(img1_pil)
    img2_arr = np.array(img2_pil)
    mse = np.mean((img1_arr - img2_arr) ** 2)
    return mse

# Read CSV and update similarities
rows = []
with open('pair_check_updated.csv', 'r', encoding='utf-8') as csvfile:
    reader = csv.DictReader(csvfile)
    for row in reader:
        status = row['Status']
        if status == 'Matched':
            en_file = row['EN_Files'].split('; ')[0]
            sp_file = row['SP_Files'].split('; ')[0]
            en_path = os.path.join(en_dir, en_file)
            sp_path = os.path.join(sp_dir, sp_file)
            en_img = get_image(en_path)
            sp_img = get_image(sp_path)
            mse = compute_mse(en_img, sp_img)
            row['Similarity'] = mse if mse is not None else 'Error'
        else:
            row['Similarity'] = 'N/A'
        rows.append(row)

# Write updated CSV
with open('pair_check_with_similarity.csv', 'w', newline='', encoding='utf-8') as csvfile:
    if rows:
        writer = csv.DictWriter(csvfile, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

print("CSV updated with all similarities.")