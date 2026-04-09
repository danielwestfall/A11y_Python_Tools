import fitz

# Comprehensive analysis of all potential image content
pdf_path = r'C:\Users\clean\Downloads\assessment1.pdf'
doc = fitz.open(pdf_path)

print("=== COMPREHENSIVE PDF IMAGE SEARCH ===")

for page_num, page in enumerate(doc):
    print(f"\nPage {page_num+1}:")
    
    # Method 1: get_images()
    images = page.get_images(full=True)
    print(f"  get_images(): {len(images)} image references")
    
    # Method 2: text blocks with images
    try:
        text_dict = page.get_text("dict")
        image_blocks = [b for b in text_dict.get('blocks', []) if b.get('type') == 1]
        print(f"  image blocks: {len(image_blocks)} blocks")
        for i, block in enumerate(image_blocks):
            bbox = block.get('bbox', [0,0,0,0])
            width = bbox[2] - bbox[0]
            height = bbox[3] - bbox[1]
            print(f"    Block {i}: {width:.1f}x{height:.1f} at {bbox}")
    except Exception as e:
        print(f"  image blocks: ERROR {e}")
    
    # Method 3: drawings/vector content
    try:
        drawings = page.get_drawings()
        print(f"  drawings: {len(drawings)} vector drawings")
    except Exception as e:
        print(f"  drawings: ERROR {e}")

print(f"\nTotal pages: {len(doc)}")
doc.close()