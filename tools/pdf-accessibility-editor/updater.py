import pikepdf
import pandas as pd

def update_pdf_from_spreadsheet(pdf_path, spreadsheet_path, output_pdf_path):
    """
    Updates a PDF's accessibility data from a spreadsheet.

    Args:
        pdf_path (str): Path to the original PDF.
        spreadsheet_path (str): Path to the Excel file with updated data.
        output_pdf_path (str): Path to save the modified PDF.
    """
    print(f"Loading data from spreadsheet: {spreadsheet_path}")
    try:
        xls = pd.read_excel(spreadsheet_path, sheet_name=None)
        df_meta = xls.get('Metadata', pd.DataFrame())
        df_forms = xls.get('Form Fields', pd.DataFrame())
        df_figures = xls.get('Figures', pd.DataFrame())
    except FileNotFoundError:
        print(f"Error: Spreadsheet not found at {spreadsheet_path}")
        return
    except Exception as e:
        print(f"Error reading spreadsheet: {e}")
        return

    print(f"Opening PDF for update: {pdf_path}")
    pdf = pikepdf.Pdf.open(pdf_path)

    # 1. --- Update Metadata ---
    if not df_meta.empty:
        print("Updating metadata...")
        with pdf.open_metadata() as meta:
            for _, row in df_meta.iterrows():
                key = row['Key']
                value = row['Value']
                # pikepdf uses specific keys like '/Title'
                if not key.startswith('/'):
                    key = '/' + key
                # Update if the key exists in docinfo
                if key in pdf.docinfo:
                    pdf.docinfo[key] = pikepdf.String(str(value))
        print("Metadata update complete.")

    # 2. --- Update Form Fields ---
    if not df_forms.empty:
        print("Updating form fields...")
        # Create a mapping of Field ID to new Tooltip
        form_updates = {row['Field ID']: row['Tooltip'] for _, row in df_forms.iterrows()}

        # AcroForm fields are in a central dictionary
        if '/AcroForm' in pdf.Root and '/Fields' in pdf.Root.AcroForm:
            for field in pdf.Root.AcroForm.Fields:
                field_id = str(field.get('/T', ''))
                if field_id in form_updates:
                    new_tooltip = str(form_updates[field_id])
                    field['/TU'] = pikepdf.String(new_tooltip)
                    print(f"  - Updated tooltip for field ID: {field_id}")
        print("Form field update complete.")

    # 3. --- Update Figure Alt Text ---
    # This is complex as it requires finding the exact structure element.
    # PyMuPDF is better at reading structags, but pikepdf is better at writing.
    # We will iterate through all objects, a bit slow but reliable.
    if not df_figures.empty and '/StructTreeRoot' in pdf.Root:
        print("Updating figure alt text...")
        figure_updates = {row['UniqueID']: row['Alt Text'] for _, row in df_figures.iterrows()}
        
        # We need to find the struct elements to update them.
        # This requires traversing the structure tree recursively.
        def traverse_structure(element):
            if not isinstance(element, pikepdf.Dictionary):
                return

            # If it is a struct element, check if it needs an update
            if element.get('/Type') == '/StructElem':
                # The UniqueID from PyMuPDF's structags can correspond to the ID entry.
                if '/ID' in element and str(element.ID) in figure_updates:
                    struct_id = str(element.ID)
                    new_alt = str(figure_updates[struct_id])
                    element['/Alt'] = pikepdf.String(new_alt)
                    print(f"  - Updated alt text for figure with ID: {struct_id}")
            
            # Recurse through children (K entry)
            if '/K' in element:
                children = element.K
                if isinstance(children, pikepdf.Array):
                    for child in children:
                        traverse_structure(child)
                elif isinstance(children, pikepdf.Dictionary):
                    traverse_structure(children)

        # Start traversal from the top-level kids of the StructTreeRoot
        if '/K' in pdf.Root.StructTreeRoot:
             for elem in pdf.Root.StructTreeRoot.K:
                 traverse_structure(elem)

        print("Figure alt text update complete.")
    
    print(f"Saving updated PDF to: {output_pdf_path}")
    pdf.save(output_pdf_path)
    pdf.close()

