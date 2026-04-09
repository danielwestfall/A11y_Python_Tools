import fitz
import pandas as pd
import os

# Simple script to analyze PDF images and recreate extractor
pdf_path = r'C:\Users\clean\Downloads\assessment1.pdf'
doc = fitz.open(pdf_path)

print("=== PDF IMAGE ANALYSIS ===")
all_images = []
for page_num, page in enumerate(doc):
    images = page.get_images(full=True)
    print(f"Page {page_num+1}: {len(images)} image references")
    for i, img in enumerate(images):
        xref = img[0]
        width = img[1] if len(img) > 1 else 0
        height = img[2] if len(img) > 2 else 0
        try:
            imgdict = doc.extract_image(xref)
            size_bytes = len(imgdict.get('image', b''))
            ext = imgdict.get('ext', 'unknown')
            all_images.append({
                'Page': page_num+1,
                'Index': i,
                'XRef': xref,
                'Width': width,
                'Height': height,
                'Bytes': size_bytes,
                'Extension': ext
            })
            print(f"  Image {i}: xref={xref}, size={width}x{height}, bytes={size_bytes}, ext={ext}")
        except Exception as e:
            print(f"  Image {i}: xref={xref}, ERROR: {e}")

df = pd.DataFrame(all_images)
print(f"\n=== SUMMARY ===")
print(f"Total image references: {len(all_images)}")
print(f"Unique XRefs: {df['XRef'].nunique()}")
print("\nUnique images by XRef:")
unique_imgs = df.drop_duplicates('XRef')
for _, row in unique_imgs.iterrows():
    print(f"  XRef {row['XRef']}: {row['Width']}x{row['Height']}, {row['Bytes']} bytes")

doc.close()