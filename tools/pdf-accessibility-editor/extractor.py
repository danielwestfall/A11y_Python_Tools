import fitz
import pandas as pd
import os
import re
from PIL import Image as PIL_Image, ImageDraw

def safe_filename(text):
    """Sanitizes a string to be a valid filename."""
    text = re.sub(r'[\\/*?:"<>|]', "", str(text))
    return text[:100]

def get_page_structure_tags(page):
    """Gets structure tags from a single page, handling different PyMuPDF versions."""
    if hasattr(page, 'get_struct_tags'):
        return page.get_struct_tags()
    if hasattr(page, 'get_structure_tags'):
        return page.get_structure_tags()
    return []

def capture_element_screenshot(page, rect, output_path, draw_box=False):
    """Captures a screenshot of a given element, optionally zooming out and drawing a red box."""
    if not rect or rect.is_empty:
        return None
    try:
        base_margin = 50
        adaptive_margin = int(max(rect.width, rect.height) * 2.0)
        margin = max(base_margin, adaptive_margin)
        zoom_rect = rect + (-margin, -margin, margin, margin)
        zoom_rect.normalize()
        zoom_rect &= page.rect
        if zoom_rect.is_empty:
            zoom_rect = rect
        dpi = 150
        pix = page.get_pixmap(clip=zoom_rect, dpi=dpi)
        img = PIL_Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        if draw_box:
            draw = ImageDraw.Draw(img)
            scale = pix.width / zoom_rect.width if zoom_rect.width else 1.0
            box_in_pix = (
                (rect.x0 - zoom_rect.x0) * scale,
                (rect.y0 - zoom_rect.y0) * scale,
                (rect.x1 - zoom_rect.x0) * scale,
                (rect.y1 - zoom_rect.y0) * scale,
            )
            draw.rectangle(list(box_in_pix), outline="red", width=3)
        img.save(output_path)
        return output_path
    except Exception as e:
        print(f"Warning: Failed to capture screenshot for rect {rect}. Error: {e}")
        return None

def extract_pdf_data(pdf_path, output_dir, figure_backend='pymupdf'):
    """Extracts accessibility data from a PDF and saves it to a spreadsheet with accompanying screenshots."""
    print(f"Opening PDF: {pdf_path}")
    doc = fitz.open(pdf_path)
    
    figures_dir = os.path.join(output_dir, 'figures')
    forms_dir = os.path.join(output_dir, 'form_fields')
    os.makedirs(figures_dir, exist_ok=True)
    os.makedirs(forms_dir, exist_ok=True)

    # Metadata
    metadata = doc.metadata
    meta_data = {'Key': list(metadata.keys()), 'Value': list(metadata.values())}
    df_meta = pd.DataFrame(meta_data)

    # Form fields - DO NOT MODIFY (works perfectly)
    form_fields_data = []
    for page in doc:
        for field in page.widgets():
            field_id = field.field_name or f"unnamed_{page.number+1}_{int(field.rect.x0)}_{int(field.rect.y0)}"
            screenshot_filename = f"field_{safe_filename(field_id)}.png"
            screenshot_path = os.path.join(forms_dir, screenshot_filename)
            created_path = capture_element_screenshot(page, field.rect, screenshot_path, draw_box=True)
            form_fields_data.append({
                'Page': page.number + 1,
                'Field ID': field_id,
                'Tooltip': field.field_label,
                'Options': str(field.field_flags) if field.field_flags is not None else '',
                'Screenshot Path': os.path.relpath(created_path, output_dir) if created_path else ''
            })
    df_forms = pd.DataFrame(form_fields_data)

    # Figures - ONLY TAGGED FIGURES (NO IMAGE EXTRACTION)
    figures_data = []
    
    print("Searching for tagged figures...")
    for page in doc:
        page_tags = get_page_structure_tags(page)
        print(f"Page {page.number + 1}: Found {len(page_tags)} structure tags")
        for tag in page_tags:
            if tag:
                tag_type = tag.get('type', '')
                print(f"  Tag type: {tag_type}")
                if tag_type.upper() == 'FIGURE':
                    struct_id = tag.get('id')
                    if struct_id is None:
                        print(f"    FIGURE tag found but no ID")
                        continue
                    alt_text = tag.get('alt', '')
                    rect = page.get_tag_bbox(struct_id) if hasattr(page, 'get_tag_bbox') else None
                    if rect:
                        screenshot_filename = f"figure_tagged_{safe_filename(str(struct_id))}.png"
                        screenshot_path = os.path.join(figures_dir, screenshot_filename)
                        created_path = capture_element_screenshot(page, rect, screenshot_path, draw_box=False)
                    figures_data.append({
                        'Page': page.number + 1,
                        'UniqueID': struct_id,
                        'Alt Text': alt_text,
                        'Screenshot Path': os.path.relpath(created_path, output_dir) if created_path else ''
                    })
                    print(f"Captured tagged figure: {struct_id} on page {page.number + 1}")

    df_figures = pd.DataFrame(figures_data)
    if not df_figures.empty:
        df_figures = df_figures.sort_values(by=['Page', 'UniqueID']).reset_index(drop=True)
    print(f"{len(df_figures)} tagged figures found and captured.")

    # Save to Excel
    spreadsheet_path = os.path.join(output_dir, 'accessibility_data.xlsx')
    print(f"Saving data to spreadsheet: {spreadsheet_path}")
    with pd.ExcelWriter(spreadsheet_path, engine='openpyxl') as writer:
        df_meta.to_excel(writer, sheet_name='Metadata', index=False)
        df_forms.to_excel(writer, sheet_name='Form Fields', index=False)
        df_figures.to_excel(writer, sheet_name='Figures', index=False)

        # Embed images for form fields (RESTORED WORKING CODE)
        if from_openpyxl_image:
            ws_forms = writer.sheets['Form Fields']
            ws_forms.column_dimensions['F'].width = 30
            for index, row in df_forms.iterrows():
                if pd.notna(row['Screenshot Path']) and row['Screenshot Path']:
                    img_path = os.path.join(output_dir, row['Screenshot Path'])
                    if os.path.exists(img_path):
                        try:
                            img = from_openpyxl_image(img_path)
                            if img:
                                img.width, img.height = 200, 150
                                ws_forms.row_dimensions[index + 2].height = 115
                                ws_forms.add_image(img, f'F{index + 2}')
                        except Exception as e:
                            print(f"Could not embed form image {img_path}. Error: {e}")

            # Embed images for figures too
            ws_figures = writer.sheets['Figures']
            ws_figures.column_dimensions['E'].width = 30
            for index, row in df_figures.iterrows():
                if pd.notna(row['Screenshot Path']) and row['Screenshot Path']:
                    img_path = os.path.join(output_dir, row['Screenshot Path'])
                    if os.path.exists(img_path):
                        try:
                            img = from_openpyxl_image(img_path)
                            if img:
                                img.width, img.height = 200, 150
                                ws_figures.row_dimensions[index + 2].height = 115
                                ws_figures.add_image(img, f'E{index + 2}')
                        except Exception as e:
                            print(f"Could not embed figure image {img_path}. Error: {e}")

    doc.close()
    print('Extraction process finished.')

# Helper to import openpyxl image class safely
try:
    from openpyxl.drawing.image import Image as from_openpyxl_image
except ImportError:
    from_openpyxl_image = None