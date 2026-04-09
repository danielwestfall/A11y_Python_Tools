import pikepdf

pdf_path = r'C:\Users\clean\Downloads\assessment1.pdf'

try:
    pdf = pikepdf.Pdf.open(pdf_path)
    for pnum, page in enumerate(pdf.pages):
        try:
            resources = page.obj.get('/Resources')
            if not resources:
                print(f"Page {pnum+1}: No /Resources found.")
                continue

            xobjects = resources.get('/XObject')
            if not xobjects:
                print(f"Page {pnum+1}: No /XObject found in /Resources.")
                continue

            print(f"Page {pnum+1}: Found /XObject with {len(xobjects)} entries.")
        except Exception as e:
            print(f"Page {pnum+1}: Error accessing /Resources or /XObject: {e}")
except Exception as e:
    print(f"Failed to open PDF: {e}")