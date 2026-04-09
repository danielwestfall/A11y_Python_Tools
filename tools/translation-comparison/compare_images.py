import os
import csv
import fitz  # PyMuPDF
from PIL import Image
import numpy as np
import io

en_dir = r"C:\Users\DanielW1814\Desktop\READY SPA11Y\To Send\EN"
sp_dir = r"C:\Users\DanielW1814\Desktop\READY SPA11Y\To Send\SP"
screenshot_dir = r"C:\Users\DanielW1814\Desktop\READY SPA11Y\To Send\Screenshots"

def get_image(filepath):
    try:
        doc = fitz.open(filepath)
        page = doc.load_page(0)
        pix = page.get_pixmap(matrix=fitz.Matrix(0.5, 0.5))  # Lower resolution for speed
        img = Image.open(io.BytesIO(pix.tobytes()))
        return np.array(img)
    except Exception as e:
        print(f"Error converting {filepath}: {e}")
        return None

def compute_mse(img1, img2):
    if img1 is None or img2 is None:
        return None
    # Resize to same size
    img1_pil = Image.fromarray(img1)
    img2_pil = Image.fromarray(img2)
    img2_pil = img2_pil.resize(img1_pil.size)
    img1_arr = np.array(img1_pil)
    img2_arr = np.array(img2_pil)
    mse = np.mean((img1_arr - img2_arr) ** 2)
    return mse

# Generate images for all
all_images = {}

# EN files
for file in os.listdir(en_dir):
    if file.endswith('.pdf'):
        filepath = os.path.join(en_dir, file)
        img = get_image(filepath)
        if img is not None:
            pil_img = Image.fromarray(img)
            pil_img.save(os.path.join(screenshot_dir, file.replace('.pdf', '_EN.png')))
            all_images[file] = img

# SP files
for file in os.listdir(sp_dir):
    if file.endswith('.pdf'):
        filepath = os.path.join(sp_dir, file)
        img = get_image(filepath)
        if img is not None:
            pil_img = Image.fromarray(img)
            pil_img.save(os.path.join(screenshot_dir, file.replace('.pdf', '_SP.png')))
            all_images[file] = img

print("All screenshots generated.")

# Now, read CSV and add similarity
rows = []
with open('pair_check_updated.csv', 'r', encoding='utf-8') as csvfile:
    reader = csv.DictReader(csvfile)
    for row in reader:
        base = row['Base']
        status = row['Status']
        en_files = row['EN_Files'].split('; ') if row['EN_Files'] else []
        sp_files = row['SP_Files'].split('; ') if row['SP_Files'] else []
        similarity = 'N/A'
        if status == 'Matched' and en_files and sp_files:
            en_file = en_files[0]
            sp_file = sp_files[0]
            if en_file in all_images and sp_file in all_images:
                mse = compute_mse(all_images[en_file], all_images[sp_file])
                similarity = mse if mse is not None else 'Error'
        row['Similarity'] = similarity
        rows.append(row)

# Write updated CSV
with open('pair_check_with_similarity.csv', 'w', newline='', encoding='utf-8') as csvfile:
    if rows:
        writer = csv.DictWriter(csvfile, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

print("Updated CSV with similarities: pair_check_with_similarity.csv")