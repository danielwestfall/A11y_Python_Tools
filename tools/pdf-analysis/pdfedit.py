import tkinter
import tkinter.filedialog
import customtkinter as ctk
import pikepdf
import fitz  # PyMuPDF
from PIL import Image, ImageDraw
import io
import re
import logging
import os
import copy
import tkinter.messagebox as messagebox
import threading
import queue

# --- UI Theming ---
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

# Logging setup: PDFEDIT_DEBUG can be:
# 0 or unset -> INFO
# 1 -> DEBUG but only log failures and skips (less noisy)
# 2 -> DEBUG and also log successful resolves (very verbose)
PDFEDIT_DEBUG_LEVEL = os.environ.get("PDFEDIT_DEBUG", "0")
LOG_LEVEL = logging.DEBUG if PDFEDIT_DEBUG_LEVEL != "0" else logging.INFO
RESOLVE_LOG_SUCCESS = PDFEDIT_DEBUG_LEVEL == "2"
logging.basicConfig(level=LOG_LEVEL, format="%(asctime)s %(levelname)s:%(name)s: %(message)s")
logger = logging.getLogger("pdfedit")

# --- Core PDF Processing Logic ---

def extract_all_data(pdf_path):
    # UPDATED with robust try/except blocks to handle malformed elements
    pdf = pikepdf.Pdf.open(pdf_path)
    doc = fitz.open(pdf_path)
    elements = []
    page_obj_to_index = {page.obj.objgen: i for i, page in enumerate(pdf.pages)}

    def _resolve(obj):
        """Safely resolve a pikepdf.Object or return the object if already a high-level type.

        pikepdf often returns indirect objects; attempting to treat them as Dictionary/Array
        without resolving raises "Object isn't a dictionary or stream". This helper
        dereferences using the pdf object and returns None for unresolvable types.
        """
        try:
            # pikepdf.Object can be dereferenced via Pdf.get_object
            # If obj has objgen attribute, it's probably an indirect object wrapper
            if hasattr(obj, 'objgen'):
                gen = getattr(obj, 'objgen', None)
                # Skip invalid objgens like (0,0) which are commonly returned as None
                if gen == (0, 0):
                    return None
                # Simple per-run cache so we only resolve/log each objgen once
                if not hasattr(_resolve, '_cache'):
                    _resolve._cache = {}
                cache = _resolve._cache
                if gen in cache:
                    return cache[gen]
                try:
                    resolved = pdf.get_object(gen)
                    cache[gen] = resolved
                    # Only log successful resolves when explicitly requested (level 2)
                    if RESOLVE_LOG_SUCCESS:
                        logger.debug("Resolved obj with objgen %s to %s", gen, type(resolved))
                    return resolved
                except Exception as e:
                    logger.debug("Failed to resolve objgen %s: %s", gen, e)
                    cache[gen] = obj
                    return obj
            return obj
        except Exception as e:
            logger.debug("_resolve encountered unexpected error resolving object: %s", e)
            return None

    metadata = {
        "Title": str(pdf.docinfo.get('/Title', '')),
        "Author": str(pdf.docinfo.get('/Author', '')),
        "Subject": str(pdf.docinfo.get('/Subject', '')),
        "Lang": str(pdf.Root.get('/Lang', ''))
    }

    if "/StructTreeRoot" in pdf.Root:
        struct_root = pdf.Root.StructTreeRoot
        def walk_struct_tree(elem, parent_page_obj=None):
            try:
                # Resolve indirect objects safely
                elem = _resolve(elem)
                # Accept dict-like pikepdf objects (some pikepdf versions return a low-level
                # pikepdf.objects.Object that still exposes get/items), so use duck-typing.
                if not (isinstance(elem, pikepdf.Dictionary) or hasattr(elem, 'get')):
                    logger.debug("Skipping non-dict-like struct element: %s", type(elem))
                    return

                current_page_obj = None
                try:
                    pg = elem.get("/Pg", parent_page_obj)
                    pg = _resolve(pg)
                    if pg and hasattr(pg, 'objgen'):
                        current_page_obj = pg
                except Exception:
                    current_page_obj = parent_page_obj

                page_index = None
                try:
                    if current_page_obj and hasattr(current_page_obj, 'objgen'):
                        page_index = page_obj_to_index.get(current_page_obj.objgen)
                except Exception:
                    page_index = None

                tag = ""
                try:
                    s = elem.get("/S", "")
                    s = _resolve(s) or s
                    tag = str(s).strip('/')
                except Exception:
                    tag = ""

                bbox = None
                try:
                    a = elem.get("/A")
                    a = _resolve(a)
                    if a and hasattr(a, 'BBox'):
                        bbox = list(a.BBox)
                except Exception:
                    pass
                try:
                    k_attr = elem.get("/K")
                    k_attr = _resolve(k_attr)
                    if bbox is None and k_attr and hasattr(k_attr, 'BBox'):
                        bbox = list(k_attr.BBox)
                except Exception:
                    pass

                if tag in ["Figure", "Fig"]:
                    node = {"type": "figure", "tag": tag, "alt": str(elem.get("/Alt", "")), "page": page_index, "bbox": bbox, "objgen": getattr(elem, 'objgen', None)}
                    elements.append(node)
                    logger.debug("Added figure node: %s", node)
                elif "/ActualText" in elem:
                    node = {"type": "actual_text", "tag": tag, "actual_text": str(elem.get("/ActualText", "")), "page": page_index, "bbox": bbox, "objgen": getattr(elem, 'objgen', None)}
                    elements.append(node)
                    logger.debug("Added actual_text node: %s", node)

                # Recurse into kids, resolving arrays and dicts safely
                try:
                    kids = elem.get("/K")
                    kids = _resolve(kids)
                    # If kids is iterable (array-like) iterate; if it's dict-like, walk it.
                    if kids is not None:
                        if hasattr(kids, '__iter__') and not hasattr(kids, 'get'):
                            for k in kids:
                                walk_struct_tree(k, current_page_obj)
                        elif hasattr(kids, 'get'):
                            walk_struct_tree(kids, current_page_obj)
                except Exception:
                    pass
            except Exception as e:
                logger.warning("Skipping a malformed element in the structure tree. Error: %s", e)

        walk_struct_tree(struct_root)

    def process_form_fields(fields_array):
        for field in fields_array:
            try:
                field = _resolve(field)
                if not (isinstance(field, pikepdf.Dictionary) or hasattr(field, 'get')):
                    logger.debug("Skipping non-dict-like form field: %s", type(field))
                    continue

                page_index = None
                try:
                    if "/P" in field:
                        p = _resolve(field.P)
                        if p and hasattr(p, 'objgen'):
                            page_index = page_obj_to_index.get(p.objgen)
                    elif "/Kids" in field and field.Kids:
                        first_kid = _resolve(field.Kids[0])
                        if hasattr(first_kid, 'get') and "/P" in first_kid:
                            pk = _resolve(first_kid.P)
                            if pk and hasattr(pk, 'objgen'):
                                page_index = page_obj_to_index.get(pk.objgen)
                except Exception:
                    page_index = None

                bbox = None
                try:
                    if "/Rect" in field:
                        bbox = [float(c) for c in _resolve(field.Rect) or field.Rect]
                    elif "/Kids" in field and field.Kids:
                        min_x0, min_y0, max_x1, max_y1 = float('inf'), float('inf'), float('-inf'), float('-inf')
                        has_rects = False
                        for kid in field.Kids:
                            kid = _resolve(kid)
                            if not hasattr(kid, 'get'):
                                continue
                            if "/Rect" in kid:
                                try:
                                    has_rects = True; kid_rect = [float(c) for c in _resolve(kid.Rect) or kid.Rect]
                                    min_x0 = min(min_x0, kid_rect[0]); min_y0 = min(min_y0, kid_rect[1])
                                    max_x1 = max(max_x1, kid_rect[2]); max_y1 = max(max_y1, kid_rect[3])
                                except Exception:
                                    continue
                        if has_rects: bbox = [min_x0, min_y0, max_x1, max_y1]
                except Exception:
                    bbox = None

                field_type = "Unknown"
                try:
                    ft = field.get("/FT", "Unknown")
                    ft = _resolve(ft) or ft
                    field_type = str(ft).strip('/')
                except Exception:
                    field_type = "Unknown"

                options, original_options = [], []
                try:
                    if field_type == "Ch" and "/Opt" in field:
                        opt = _resolve(field.Opt) or field.Opt
                        # Opt can be an array of strings or arrays [export, display]
                        opts = []
                        try:
                            # opt may be array-like
                            if hasattr(opt, '__iter__') and not isinstance(opt, (str, bytes)):
                                for o in opt:
                                    o_res = _resolve(o) or o
                                    if hasattr(o_res, '__iter__') and not hasattr(o_res, 'get') and len(o_res) > 1:
                                        opts.append(str(o_res[1]))
                                    else:
                                        opts.append(str(o_res))
                        except Exception:
                            opts = []
                        options = opts
                    elif field_type == "Btn" and "/Kids" in field:
                        for kid in field.Kids:
                            kid_res = _resolve(kid)
                            if not hasattr(kid_res, 'get'):
                                continue
                            try:
                                if hasattr(kid_res, "AP") and kid_res.AP and hasattr(kid_res.AP, "N") and kid_res.AP.N:
                                    for key in kid_res.AP.N:
                                        if str(key) != "/Off":
                                            options.append(str(key).strip('/'))
                            except Exception:
                                continue
                except Exception:
                    options = []

                if field_type == "Btn":
                    original_options = list(options)

                node = {"type": "form", "field_type": field_type, "field_name": str(field.get("/T", "")), "form_label": str(field.get("/TU", "")), "options": options, "original_options": original_options, "bbox": bbox, "page": page_index, "objgen": getattr(field, 'objgen', None)}
                elements.append(node)
                logger.debug("Added form node: %s", {k:v for k,v in node.items() if k!='objgen'})
            except Exception as e:
                logger.warning("Skipping a malformed form field. Error: %s", e)
        
    if "/AcroForm" in pdf.Root and "/Fields" in pdf.Root.AcroForm: process_form_fields(pdf.Root.AcroForm.Fields)
    # Fallback: if no figure nodes found in the structure tree, detect images via PyMuPDF
    try:
        figure_count = sum(1 for e in elements if e.get('type') == 'figure')
        if figure_count == 0:
            detected = 0
            for i, page in enumerate(doc):
                try:
                    imgs = page.get_images(full=True)
                    for img in imgs:
                        xref = img[0]
                        node = {"type": "figure", "tag": "Image", "alt": "", "page": i, "bbox": None, "xref": xref, "objgen": None}
                        elements.append(node); detected += 1
                except Exception:
                    continue
            if detected:
                logger.info("Fallback image detection: added %d figure nodes from page images", detected)
    except Exception as e:
        logger.debug("Error during fallback image detection: %s", e)

    return elements, doc, metadata

def save_pdf_to_path(input_path, output_path, elements, metadata):
    pdf = pikepdf.Pdf.open(input_path)
    with pdf.open_metadata(set_pikepdf_as_editor=False) as meta:
        # write Dublin Core and other metadata keys
        if metadata.get('dc:title') or metadata.get('Title'):
            meta['dc:title'] = metadata.get('dc:title') or metadata.get('Title')
        # dc:creator expects a list
        creators = metadata.get('dc:creator') or metadata.get('Creator') or metadata.get('dc:creator')
        if creators:
            if isinstance(creators, (list, tuple)):
                meta['dc:creator'] = list(creators)
            else:
                # accept CSV
                meta['dc:creator'] = [s.strip() for s in str(creators).split(',') if s.strip()]
        if metadata.get('dc:description') or metadata.get('Description'):
            meta['dc:description'] = metadata.get('dc:description') or metadata.get('Description')
        # dc:subject as list
        subjects = metadata.get('dc:subject') or metadata.get('Subject')
        if subjects:
            if isinstance(subjects, (list, tuple)):
                meta['dc:subject'] = list(subjects)
            else:
                meta['dc:subject'] = [s.strip() for s in str(subjects).split(',') if s.strip()]
        # pdf:Keywords as a single string
        if metadata.get('pdf:Keywords'):
            meta['pdf:Keywords'] = str(','.join(metadata.get('pdf:Keywords')) if isinstance(metadata.get('pdf:Keywords'), (list, tuple)) else metadata.get('pdf:Keywords'))
    if metadata.get("Lang"): pdf.Root.Lang = pikepdf.String(metadata["Lang"])
    elif "/Lang" in pdf.Root: del pdf.Root.Lang
    # UA-tagged flag: set /MarkInfo /Marked true to indicate PDF/UA tagging
    try:
        ua_flag = metadata.get('UA-Tagged') or metadata.get('UA') or False
        if ua_flag:
            if '/MarkInfo' not in pdf.Root:
                pdf.Root['/MarkInfo'] = pikepdf.Dictionary()
            pdf.Root.MarkInfo['/Marked'] = pikepdf.Boolean(True)
        else:
            # optionally remove MarkInfo/Marked if present and flag false
            if '/MarkInfo' in pdf.Root and '/Marked' in pdf.Root.MarkInfo:
                try:
                    del pdf.Root.MarkInfo['/Marked']
                except Exception:
                    pass
    except Exception as e:
        logger.debug("Failed to set UA MarkInfo: %s", e)
    for node in elements:
        objgen = node.get("objgen")
        if not objgen: continue
        try:
            pdf_elem = pdf.get_object(objgen)
            if node["type"] == "figure":
                if node.get("alt"): pdf_elem.Alt = pikepdf.String(node["alt"])
                elif "/Alt" in pdf_elem: del pdf_elem.Alt
            elif node["type"] == "actual_text":
                if node.get("actual_text"): pdf_elem.ActualText = pikepdf.String(node["actual_text"])
                elif "/ActualText" in pdf_elem: del pdf_elem.ActualText
            elif node["type"] == "form":
                if node.get("form_label"): pdf_elem.TU = pikepdf.String(node["form_label"])
                elif "/TU" in pdf_elem: del pdf_elem.TU
                if node.get("options") and node.get("field_type") == "Ch":
                    pdf_elem.Opt = pikepdf.Array([pikepdf.String(o) for o in node["options"]])
                elif node.get("field_type") == "Btn" and "/Kids" in pdf_elem:
                    original_options, new_options = node.get("original_options", []), node.get("options", [])
                    if len(original_options) == len(new_options):
                        rename_map = {orig: new for orig, new in zip(original_options, new_options) if orig != new}
                        for kid in pdf_elem.Kids:
                            if isinstance(kid, pikepdf.Dictionary) and hasattr(kid, "AP") and kid.AP and hasattr(kid.AP, "N") and kid.AP.N:
                                for key_name in list(kid.AP.N.keys()):
                                    key_str = str(key_name).strip('/')
                                    if key_str in rename_map:
                                        new_key_str = rename_map[key_str]
                                        value = kid.AP.N[key_name]
                                        del kid.AP.N[key_name]
                                        kid.AP.N[pikepdf.Name(f"/{new_key_str}")] = value
        except (KeyError, pikepdf.PdfError):
            logger.warning("Could not find PDF object to update for element.")
    pdf.save(output_path)

def render_preview(doc, page_num, bbox=None, crop_to_element=True):
    if page_num is None or page_num >= len(doc): return None
    page = doc[page_num]; zoom = 2; mat = fitz.Matrix(zoom, zoom); p_height = page.rect.height
    clip_rect = page.cropbox
    if crop_to_element and bbox:
        bbox = [float(c) for c in bbox]; padding = 25
        r = fitz.Rect(bbox[0], p_height - bbox[3], bbox[2], p_height - bbox[1])
        clip_rect = r + (-padding, -padding, padding, padding)
        clip_rect.intersect(page.cropbox)
    pix = page.get_pixmap(matrix=mat, clip=clip_rect)
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    if bbox:
        draw = ImageDraw.Draw(img)
        bbox = [float(c) for c in bbox]
        draw_x0, draw_y0 = bbox[0] - clip_rect.x0, (p_height - bbox[3]) - clip_rect.y0
        draw_x1, draw_y1 = bbox[2] - clip_rect.x0, (p_height - bbox[1]) - clip_rect.y0
        rect_coords = [draw_x0 * zoom, draw_y0 * zoom, draw_x1 * zoom, draw_y1 * zoom]
        draw.rectangle(rect_coords, outline="red", width=4)
    max_size = (1000, 1000) if not crop_to_element else (300, 300)
    img.thumbnail(max_size, Image.Resampling.LANCZOS)
    return ctk.CTkImage(light_image=img, dark_image=img, size=img.size)

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("PDF Accessibility Editor")
        self.geometry("1200x800")
        self.pdf_path = None
        self.elements = []
        self.doc = None
        self.metadata = {}
        self.widget_map = {}
        self.alt_text_list = []
        # Multi-document support: store documents as dicts {id: {...}}
        self.documents = {}
        self.doc_order = []
        self.active_doc_id = None
        self._next_doc_id = 1
        # Per-widget undo stacks and mapping from widget id -> widget key
        self._widget_undo_stacks = {}
        self._widget_to_key = {}
        self._last_focused_widget_key = None
        
        # --- UI initialization (moved here) ---
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self.control_frame = ctk.CTkFrame(self, height=50)
        self.control_frame.grid(row=0, column=0, padx=10, pady=10, sticky="ew")
        self.open_button = ctk.CTkButton(self.control_frame, text="Open PDF", command=self.open_pdf_file)
        self.open_button.pack(side="left", padx=10)
        # 'Add PDFs' removed for single-document interface
        self.add_button = None
        self.save_button = ctk.CTkButton(self.control_frame, text="Save As...", command=self.save_pdf_file, state="disabled")
        self.save_button.pack(side="left", padx=10)
        # Undo button removed - use Ctrl+Z shortcut instead
        self.export_alt_button = ctk.CTkButton(self.control_frame, text="Export Alt Text...", command=self.export_alt_text, state="disabled")
        self.export_alt_button.pack(side="left", padx=10)

        ctk.CTkLabel(self.control_frame, text="Open Document:").pack(side="left", padx=(20,5))

        self.status_label = ctk.CTkLabel(self.control_frame, text="Please open a tagged PDF file to begin.")
        self.status_label.pack(side="right", padx=10)

        # Global undo keyboard shortcut (Ctrl+Z). Also accept uppercase
        try:
            # Bind a smart Ctrl+Z that prefers per-widget undo, falling back to document-level undo
            self.bind_all('<Control-z>', lambda e: self._on_ctrl_z(e))
            self.bind_all('<Control-Z>', lambda e: self._on_ctrl_z(e))
        except Exception:
            pass

        self.fetch_frame = ctk.CTkFrame(self)
        self.fetch_frame.grid(row=1, column=0, padx=10, pady=0, sticky="ew")
        self.fetch_button = ctk.CTkButton(self.fetch_frame, text="Load Alt Text from File...", command=self.load_alt_text_file)
        self.fetch_button.pack(side="left", padx=10, pady=5)
        self.alt_text_status_label = ctk.CTkLabel(self.fetch_frame, text="No presets loaded.")
        self.alt_text_status_label.pack(side="left", padx=10, pady=5)

        self.tab_view = ctk.CTkTabview(self)
        self.tab_view.grid(row=2, column=0, padx=10, pady=10, sticky="nsew")
        for tab_name in ["Metadata", "Figures", "Forms", "Actual Text"]:
            self.tab_view.add(tab_name)

        self.figure_scroll_frame = ctk.CTkScrollableFrame(self.tab_view.tab("Figures"))
        self.figure_scroll_frame.pack(fill="both", expand=True)
        self.form_scroll_frame = ctk.CTkScrollableFrame(self.tab_view.tab("Forms"))
        self.form_scroll_frame.pack(fill="both", expand=True)
        self.actual_text_scroll_frame = ctk.CTkScrollableFrame(self.tab_view.tab("Actual Text"))
        self.actual_text_scroll_frame.pack(fill="both", expand=True)

    def _register_widget_key(self, widget, key):
        """Register a widget (CTk wrapper) and any underlying tkinter child widgets
        so focus_get() (which sometimes returns the inner tk widget) can be mapped
        back to the logical widget key used by our undo stacks.
        """
        try:
            self._widget_to_key[id(widget)] = key
            # Map common underlying attribute names used by CTk widgets to the same key
            for attr in ('entry', 'textbox', 'text', '_entry', '_text', 'text_widget', 'text_area'):
                sub = getattr(widget, attr, None)
                if isinstance(sub, tkinter.Widget):
                    self._widget_to_key[id(sub)] = key
            # Also map immediate children widgets (best-effort)
            try:
                for child in widget.winfo_children():
                    if isinstance(child, tkinter.Widget):
                        self._widget_to_key[id(child)] = key
            except Exception:
                pass
        except Exception as e:
            logger.debug("_register_widget_key failed for %s: %s", key, e)
        # end _register_widget_key
        except Exception:
            # ignore if unsupported
            pass

    def _on_drop(self, data):
        # Data is platform-dependent; on Windows typically a space-separated list of paths
        try:
            files = self.tk.splitlist(data)
            pdfs = [f for f in files if f.lower().endswith('.pdf')]
            if pdfs:
                # single-document mode: open the first PDF only
                self.open_pdf_path(pdfs[0])
        except Exception as e:
            logger.debug("Drop handling failed: %s", e)
    
    # --- NEW THREADED PDF OPENING LOGIC ---
    def open_pdf_path(self, path):
        # This method now starts the background thread and the UI checker
        self.status_label.configure(text=f"Analyzing {os.path.basename(path)}...")
        self.open_button.configure(state="disabled")
        self.save_button.configure(state="disabled")
        self.export_alt_button.configure(state="disabled")

        self.pdf_queue = queue.Queue()
        # Start the PDF processing in a daemon thread
        thread = threading.Thread(target=self._process_pdf_thread, args=(path,), daemon=True)
        thread.start()

        # Start the periodic check for results from the main thread
        self.after(100, self._check_pdf_queue)

    def _process_pdf_thread(self, path):
        # This runs in the background and won't freeze the UI
        try:
            elements, doc, metadata = extract_all_data(path)
            # Put the successful result into the queue
            self.pdf_queue.put(("success", (path, elements, doc, metadata)))
        except Exception as e:
            logger.error(f"Failed to process PDF in background: {e}")
            # Put the error into the queue
            self.pdf_queue.put(("error", str(e)))

    def _check_pdf_queue(self):
        # This runs on the main thread to safely update the UI
        try:
            # Check if the queue has anything
            message_type, data = self.pdf_queue.get_nowait()

            if message_type == "success":
                path, elements, doc, metadata = data
                # single-document: replace current document state
                self._open_pdf_path = path
                self.elements = elements
                self.doc = doc
                self.metadata = metadata
                # initial history
                self.history = [{"elements": copy.deepcopy(elements), "metadata": copy.deepcopy(metadata)}]
                logger.info("Loaded document %s with %d elements", path, len(elements))
                
                self.populate_all_tabs()
                self.status_label.configure(text=f"Loaded: {os.path.basename(path)}")

                # Re-enable buttons on success
                self.save_button.configure(state="normal")
                self.export_alt_button.configure(state="normal")

            elif message_type == "error":
                error_message = data
                messagebox.showerror("Error", f"Failed to open PDF: {error_message}")
                self.status_label.configure(text="Failed to load PDF.")

            # Always re-enable the open button
            self.open_button.configure(state="normal")

        except queue.Empty:
            # If the queue is empty, it means the thread is still working.
            # Check again in 100ms.
            self.after(100, self._check_pdf_queue)


    def load_alt_text_file(self):
        filepath = tkinter.filedialog.askopenfilename(title="Select an Alt Text file", filetypes=[("Text files", "*.txt")])
        if not filepath: return
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                self.alt_text_list = [line.strip() for line in f if line.strip()]
            # remember the path so it persists until replaced
            self._alt_text_file_path = filepath
            self.alt_text_status_label.configure(text=f"Loaded {len(self.alt_text_list)} presets. (file: {os.path.basename(filepath)})")
            self.populate_all_tabs()
        except Exception as e:
            self.alt_text_status_label.configure(text=f"Error: {e}")

    def add_pdf_files(self):
        # disabled in single-document mode
        return

    def _on_widget_focus_in(self, widget):
        # push a snapshot once when the user starts editing a widget
        try:
            if not hasattr(self, '_last_snapshot_time'):
                self._last_snapshot_time = 0
            import time
            now = time.time()
            # only push if >1s since last snapshot to avoid flooding
            if now - getattr(self, '_last_snapshot_time', 0) > 1:
                self.push_snapshot(); self._last_snapshot_time = now
        except Exception:
            try:
                self.push_snapshot()
            except Exception:
                pass

    def _push_widget_undo(self, key, value):
        """Push a value onto the per-widget undo stack (keeps last 20)."""
        try:
            stack = self._widget_undo_stacks.setdefault(key, [])
            # only push when value differs from last to avoid duplicates
            if not stack or stack[-1] != value:
                stack.append(value)
                if len(stack) > 20: stack.pop(0)
        except Exception as e:
            logger.debug("Failed to push widget undo for %s: %s", key, e)

    def _on_ctrl_z(self, event=None):
        """Smart Ctrl+Z: prefer per-widget undo for focused widget, else fallback to document-level undo."""
        try:
            # Prefer last-focused widget key recorded on FocusIn (more robust than focus_get())
            key = getattr(self, '_last_focused_widget_key', None)
            focused = self.focus_get()
            # If the focused widget requests suppression, do not fall back to document undo
            try:
                if focused and getattr(focused, '_suppress_global_undo', False):
                    logger.debug("Focused widget suppresses global undo; ignoring global fallback")
                    # But still try to perform per-widget undo if possible
            except Exception:
                pass
            # If we don't have a last-focused key, try to derive from the currently focused widget id
            if not key and focused:
                try:
                    # walk up through widget and its masters to find a registered key
                    w = focused
                    derived = None
                    while w:
                        derived = self._widget_to_key.get(id(w))
                        if derived:
                            key = derived; break
                        w = getattr(w, 'master', None)
                    if key:
                        logger.debug("Derived key from focused widget chain: %s", key)
                except Exception:
                    pass
            logger.debug("_on_ctrl_z invoked; focused=%r id=%s last_key=%s", focused, id(focused) if focused else None, key)
            # If focused widget suppresses global undo and we couldn't derive a per-widget key,
            # avoid falling back to document-level undo to prevent repopulation while editing.
            try:
                if focused and getattr(focused, '_suppress_global_undo', False) and not key:
                    logger.debug("Focused widget suppresses global undo but no per-widget key found; ignoring global fallback")
                    return
            except Exception:
                pass
            if key:
                # Ensure current widget content is captured in the stack before deciding
                try:
                    widget_for_key = self.widget_map.get(key)
                    if widget_for_key:
                        try:
                            cur_val = widget_for_key.get('1.0', 'end-1c') if isinstance(widget_for_key, ctk.CTkTextbox) else widget_for_key.get()
                            self._push_widget_undo(key, cur_val)
                        except Exception:
                            pass
                except Exception:
                    pass
                stack = self._widget_undo_stacks.get(key, [])
                logger.debug("Found widget undo stack for key=%s (len=%d)", key, len(stack))
                if len(stack) >= 2:
                    # pop current and restore previous
                    try:
                        stack.pop()
                        prev = stack[-1]
                    except Exception:
                        return
                    widget = self.widget_map.get(key)
                    if widget:
                        # snapshot before changing
                        self.push_snapshot()
                        logger.debug("Performing per-widget undo for key=%s", key)
                        if isinstance(widget, ctk.CTkTextbox):
                            widget.delete('1.0', 'end'); widget.insert('1.0', prev)
                        else:
                            try:
                                widget.delete(0, 'end'); widget.insert(0, prev)
                            except Exception:
                                pass
                        return
            # if no widget-focused undo, fallback to document-level
            self.undo()
        except Exception as e:
            logger.debug("_on_ctrl_z handler failed: %s", e)

    def _on_widget_focused(self, key, widget):
        """Centralize behavior when a widget receives focus: record last-focused key and push snapshot(s)."""
        try:
            self._last_focused_widget_key = key
            # push per-widget initial state and a document snapshot
            try:
                if isinstance(widget, ctk.CTkTextbox):
                    val = widget.get('1.0', 'end-1c')
                else:
                    val = widget.get()
            except Exception:
                val = ''
            self._push_widget_undo(key, val)
            # set suppression flag so the global handler doesn't fall back
            try:
                setattr(widget, '_suppress_global_undo', True)
                widget.bind('<FocusOut>', lambda e, w=widget: setattr(w, '_suppress_global_undo', False))
            except Exception:
                pass
            self._on_widget_focus_in(widget)
        except Exception as e:
            logger.debug("_on_widget_focused failed for %s: %s", key, e)
        else:
            logger.debug("Widget focused: key=%s id=%s", key, id(widget))

    def _bind_widget_change(self, widget, key, is_text=False):
        """Bind key-release to push widget changes into the per-widget undo stack."""
        try:
            if is_text:
                widget.bind('<KeyRelease>', lambda e, w=widget, k=key: self._push_widget_undo(k, w.get('1.0', 'end-1c')))
            else:
                widget.bind('<KeyRelease>', lambda e, w=widget, k=key: self._push_widget_undo(k, w.get()))
        except Exception as e:
            logger.debug("Failed to bind widget change for %s: %s", key, e)

    def _widget_undo_handler(self, key, event=None):
        """Handle Ctrl+Z for a specific widget and stop event propagation when handled."""
        try:
            stack = self._widget_undo_stacks.get(key, [])
            logger.debug("_widget_undo_handler called for key=%s stack_len=%d", key, len(stack))
            if len(stack) >= 2:
                try:
                    stack.pop()
                    prev = stack[-1]
                except Exception:
                    return 'break'
                widget = self.widget_map.get(key)
                if widget:
                    self.push_snapshot()
                    if isinstance(widget, ctk.CTkTextbox):
                        widget.delete('1.0', 'end'); widget.insert('1.0', prev)
                    else:
                        try:
                            widget.delete(0, 'end'); widget.insert(0, prev)
                        except Exception:
                            pass
                return 'break'
        except Exception as e:
            logger.debug("_widget_undo_handler error for %s: %s", key, e)
        return 'break'

    def push_snapshot(self):
        # push current elements/metadata to history for undo
        # keep only last 20 snapshots for the single open document
        if not hasattr(self, 'history'): self.history = []
        self.history.append({"elements": copy.deepcopy(self.elements), "metadata": copy.deepcopy(self.metadata)})
        if len(self.history) > 20: self.history.pop(0)

    def undo(self):
        if not hasattr(self, 'history') or not self.history:
            messagebox.showinfo("Undo", "Nothing to undo")
            return
        if len(self.history) < 2:
            messagebox.showinfo("Undo", "Nothing to undo")
            return
        # pop last and restore previous
        self.history.pop()
        snap = self.history[-1]
        self.elements = copy.deepcopy(snap['elements'])
        self.metadata = copy.deepcopy(snap['metadata'])
        self.populate_all_tabs()

    def switch_active_document(self, doc_id_or_value):
        # No-op in single-document mode
        return

    def refresh_docs_combo(self):
        # No-op in single-document mode
        return

    def export_alt_text(self):
        if not self.elements: return
        # Update document elements from current UI widgets first so recent edits are included
        try:
            for i, node in enumerate(self.elements):
                if node.get('type') == 'figure':
                    widget = self.widget_map.get(f"{i}_alt")
                    if widget:
                        node['alt'] = widget.get("1.0", "end-1c")
        except Exception as e:
            logger.debug("Error syncing UI widgets into document before export: %s", e)

        alts = []
        for el in self.elements:
            if el.get('type') == 'figure':
                alt = el.get('alt')
                # If UI widget exists for this figure, prefer that
                idx = None
                try:
                    # Find index by identity if possible
                    # (we're iterating in order so i is available but keep safe)
                    pass
                except Exception:
                    pass
                if el.get('alt') is None or el.get('alt') == '':
                    # check widget map for updated text
                    i = self.elements.index(el) # <-- FIX: Was 'doc['elements']'
                    widget = self.widget_map.get(f"{i}_alt")
                    if widget:
                        alt = widget.get("1.0", "end-1c")
                if alt:
                    alts.append(alt)
        if not alts:
            messagebox.showinfo("Export Alt Text", "No alt text to export in this document.")
            return

        # Show a confirmation modal with the alt text preview
        preview = ctk.CTkToplevel(self)
        preview.title("Export Alt Text Preview")
        preview.geometry("700x560")
        preview.transient(self)
        ctk.CTkLabel(preview, text=f"{len(alts)} alt text entries found:").pack(anchor="w", padx=10, pady=(10,0))

        # Options frame
        opts_frame = ctk.CTkFrame(preview)
        opts_frame.pack(fill="x", padx=10, pady=(5,0))
        dedupe_var = ctk.BooleanVar(value=False)
        normalize_var = ctk.BooleanVar(value=False)
        lowercase_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(opts_frame, text="Deduplicate entries", variable=dedupe_var).pack(side="left", padx=6)
        ctk.CTkCheckBox(opts_frame, text="Normalize (trim & collapse spaces)", variable=normalize_var).pack(side="left", padx=6)
        ctk.CTkCheckBox(opts_frame, text="Lowercase entries", variable=lowercase_var).pack(side="left", padx=6)

        txt = ctk.CTkTextbox(preview, width=650, height=420)
        txt.pack(fill="both", expand=True, padx=10, pady=10)

        def process_alts(raw_alts, dedupe=False, normalize=False, lowercase=False):
            processed = []
            seen = set()
            for a in raw_alts:
                s = a or ''
                if normalize:
                    # trim and collapse internal whitespace
                    s = ' '.join(s.split())
                if lowercase:
                    s = s.lower()
                if dedupe:
                    if s in seen or s.strip() == '':
                        continue
                    seen.add(s)
                processed.append(s)
            return processed

        def refresh_preview():
            processed = process_alts(alts, dedupe=dedupe_var.get(), normalize=normalize_var.get(), lowercase=lowercase_var.get())
            txt.configure(state="normal"); txt.delete("1.0", "end"); txt.insert("1.0", "\n".join(processed)); txt.configure(state="disabled")

        # attach callbacks to update preview
        for var in (dedupe_var, normalize_var, lowercase_var):
            var.trace_add('write', lambda *args: refresh_preview())

        # initial fill
        refresh_preview()

        def _do_export_and_close():
            processed = process_alts(alts, dedupe=dedupe_var.get(), normalize=normalize_var.get(), lowercase=lowercase_var.get())
            if not processed:
                messagebox.showinfo("Export Alt Text", "No entries to export after processing options.")
                return
            out = tkinter.filedialog.asksaveasfilename(title="Export Alt Text", defaultextension='.txt', filetypes=[('Text files','*.txt')])
            if not out:
                return
            try:
                with open(out, 'w', encoding='utf-8') as f:
                    for a in processed:
                        f.write(a + '\n')
                messagebox.showinfo("Export Alt Text", f"Exported {len(processed)} alt texts to {out}")
                preview.destroy()
            except Exception as e:
                messagebox.showerror("Export Alt Text", f"Failed: {e}")

        btn_frame = ctk.CTkFrame(preview)
        btn_frame.pack(fill="x", padx=10, pady=10)
        ctk.CTkButton(btn_frame, text="Confirm Export", command=_do_export_and_close).pack(side="right", padx=(0,5))
        ctk.CTkButton(btn_frame, text="Cancel", command=preview.destroy).pack(side="right")

    def update_text_from_selection(self, selected_text, textbox_widget):
        if selected_text:
            # snapshot before applying selection so Undo can revert
            self.push_snapshot()
            textbox_widget.delete("1.0", "end"); textbox_widget.insert("1.0", selected_text)

    def _find_previous_widget(self, current_index, key_suffix):
        for i in range(current_index - 1, -1, -1):
            if self.elements[i].get("type") == self.elements[current_index].get("type"):
                prev_widget = self.widget_map.get(f"{i}_{key_suffix}")
                if prev_widget: return prev_widget
        return None
    
    def copy_previous_text(self, current_index, key_suffix):
        # Create a snapshot before mutating widgets
        self.push_snapshot()
        current_widget = self.widget_map.get(f"{current_index}_{key_suffix}")
        prev_widget = self._find_previous_widget(current_index, key_suffix)
        if current_widget and prev_widget:
            text = prev_widget.get("1.0", "end-1c") if isinstance(prev_widget, ctk.CTkTextbox) else prev_widget.get()
            if isinstance(current_widget, ctk.CTkTextbox):
                current_widget.delete("1.0", "end"); current_widget.insert("1.0", text)
            else: current_widget.delete(0, "end"); current_widget.insert(0, text)

    def copy_and_increment_text(self, current_index, key_suffix):
        # Create a snapshot before mutating widgets
        self.push_snapshot()
        current_widget = self.widget_map.get(f"{current_index}_{key_suffix}")
        prev_widget = self._find_previous_widget(current_index, key_suffix)
        if not (current_widget and prev_widget): return
        source_text = prev_widget.get("1.0", "end-1c") if isinstance(prev_widget, ctk.CTkTextbox) else prev_widget.get()
        numbers = re.findall(r'\d+', source_text)
        if numbers:
            last_num_str = numbers[-1]
            incremented_num = int(last_num_str) + 1
            pos = source_text.rfind(last_num_str)
            new_text = f"{source_text[:pos]}{incremented_num}{source_text[pos+len(last_num_str):]}"
        else: new_text = f"{source_text} 2"
        if isinstance(current_widget, ctk.CTkTextbox):
            current_widget.delete("1.0", "end"); current_widget.insert("1.0", new_text)
        else: current_widget.delete(0, "end"); current_widget.insert(0, new_text)

    def open_pdf_file(self):
        path = tkinter.filedialog.askopenfilename(title="Select a PDF file", filetypes=[("PDF files", "*.pdf")])
        if not path: return
        try:
            # The new threaded method will handle the rest
            self.open_pdf_path(path)
        except Exception as e:
            logger.warning("Error opening file %s: %s", path, e)
            messagebox.showerror("Error", f"Could not open file: {e}")

    def populate_all_tabs(self):
        self.widget_map = {}
        logger.info("Populating tabs: total elements=%d", len(self.elements))
        types_count = {}
        for el in self.elements:
            types_count[el.get('type')] = types_count.get(el.get('type'), 0) + 1
        logger.info("Element types: %s", types_count)
        for frame in [self.tab_view.tab("Metadata"), self.figure_scroll_frame, self.form_scroll_frame, self.actual_text_scroll_frame]:
            for widget in frame.winfo_children(): widget.destroy()
        meta_frame = self.tab_view.tab("Metadata")
        # Metadata fields: dc:title, dc:creator (CSV), dc:subject (CSV), dc:description, pdf:Keywords, Lang, UA Tagged
        fields = [
            ("dc:title", "Title"), ("dc:creator", "Creator (CSV)"), ("dc:subject", "Subject (CSV)"),
            ("dc:description", "Description"), ("pdf:Keywords", "PDF Keywords (CSV)"), ("Lang", "Lang"),
        ]
        for i, (meta_key, label) in enumerate(fields):
            ctk.CTkLabel(meta_frame, text=f"{label}:").grid(row=i, column=0, padx=10, pady=6, sticky="w")
            entry = ctk.CTkEntry(meta_frame, width=600); entry.grid(row=i, column=1, padx=10, pady=6, sticky="ew")
            # populate from metadata dict (try both short and prefixed keys)
            val = self.metadata.get(label) or self.metadata.get(meta_key) or self.metadata.get(label.title(), "")
            if isinstance(val, (list, tuple)):
                entry.insert(0, ','.join(val))
            else:
                entry.insert(0, str(val or ""))
            self.widget_map[f"meta_{meta_key}"] = entry
            try:
                self._register_widget_key(entry, f"meta_{meta_key}")
            except Exception:
                pass
        # UA tagged checkbox
        self._ua_tagged_var = ctk.BooleanVar(value=self.metadata.get('UA', False) or self.metadata.get('UA-Tagged', False) or False)
        ctk.CTkCheckBox(meta_frame, text="UA Tagged (MarkInfo) ", variable=self._ua_tagged_var).grid(row=len(fields), column=1, sticky='w', padx=10, pady=6)
        tab_map = {"figure": self.figure_scroll_frame, "form": self.form_scroll_frame, "actual_text": self.actual_text_scroll_frame}
        for i, node in enumerate(self.elements):
            node_type = node.get("type"); parent_frame = tab_map.get(node_type)
            logger.debug("Processing node %d type=%s", i, node_type)
            if not parent_frame: continue
            item_frame = ctk.CTkFrame(parent_frame); item_frame.pack(fill="x", padx=5, pady=5)
            item_frame.grid_columnconfigure(0, weight=2); item_frame.grid_columnconfigure(1, weight=1)
            editor_frame = ctk.CTkFrame(item_frame); editor_frame.grid(row=0, column=0, padx=5, pady=5, sticky="nsew")
            preview_frame = ctk.CTkFrame(item_frame); preview_frame.grid(row=0, column=1, padx=5, pady=5, sticky="nsew")
            widget = None; key_suffix = ""
            page_num_text = f"Page: {node['page'] + 1 if node.get('page') is not None else 'N/A'}"
            if node_type == "figure":
                ctk.CTkLabel(editor_frame, text=f"Figure {i+1}", font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=5)
                ctk.CTkLabel(editor_frame, text=page_num_text).pack(anchor="w", padx=5)
                widget = ctk.CTkTextbox(editor_frame, height=100)
                widget.insert("1.0", node.get("alt", ""))
                self.widget_map[f"{i}_alt"] = widget; key_suffix = "alt"
                # initialize per-widget undo stack and register widget key mapping
                self._widget_undo_stacks[f"{i}_alt"] = [widget.get("1.0", "end-1c")]
                self._register_widget_key(widget, f"{i}_alt")
                self._bind_widget_change(widget, f"{i}_alt", is_text=True)
                # push snapshot when user begins editing this widget (focus-in)
                try:
                    widget.bind('<FocusIn>', lambda e, w=widget, key=f"{i}_alt": self._on_widget_focused(key, w))
                    widget.bind('<Control-z>', lambda e, key=f"{i}_alt": self._widget_undo_handler(key, e))
                    widget.bind('<Control-Z>', lambda e, key=f"{i}_alt": self._widget_undo_handler(key, e))
                except Exception:
                    pass
                if self.alt_text_list:
                    ctk.CTkLabel(editor_frame, text="Select a preset:").pack(anchor="w", padx=5, pady=(5,0))
                    combo = ctk.CTkComboBox(editor_frame, values=[""] + self.alt_text_list, command=lambda choice, w=widget: self.update_text_from_selection(choice, w))
                    combo.pack(fill="x", padx=5, pady=(0,5)); combo.set("")
                ctk.CTkLabel(editor_frame, text="Alt Text:").pack(anchor="w", padx=5, pady=(5,0))
                widget.pack(fill="x", expand=True, padx=5, pady=5)
            elif node_type == "actual_text":
                ctk.CTkLabel(editor_frame, text=f"Tagged Element: <{node.get('tag', 'Unknown')}>", font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=5)
                ctk.CTkLabel(editor_frame, text=page_num_text).pack(anchor="w", padx=5)
                ctk.CTkLabel(editor_frame, text="Actual Text:").pack(anchor="w", padx=5, pady=(5,0))
                widget = ctk.CTkTextbox(editor_frame, height=100)
                widget.insert("1.0", node.get("actual_text", "")); widget.pack(fill="x", expand=True, padx=5, pady=5)
                self.widget_map[f"{i}_actual_text"] = widget; key_suffix = "actual_text"
                self._widget_undo_stacks[f"{i}_actual_text"] = [widget.get("1.0", "end-1c")]
                self._register_widget_key(widget, f"{i}_actual_text")
                self._bind_widget_change(widget, f"{i}_actual_text", is_text=True)
                try:
                    widget.bind('<FocusIn>', lambda e, w=widget, key=f"{i}_actual_text": self._on_widget_focused(key, w))
                    widget.bind('<Control-z>', lambda e, key=f"{i}_actual_text": self._widget_undo_handler(key, e))
                    widget.bind('<Control-Z>', lambda e, key=f"{i}_actual_text": self._widget_undo_handler(key, e))
                except Exception:
                    pass
            elif node_type == "form":
                ctk.CTkLabel(editor_frame, text=f"Form: {node.get('field_name', 'Unnamed')}", font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=5)
                full_caption = f"{page_num_text} | Type: {node.get('field_type')}"
                ctk.CTkLabel(editor_frame, text=full_caption).pack(anchor="w", padx=5)
                ctk.CTkLabel(editor_frame, text="Accessible Label (Tooltip):").pack(anchor="w", padx=5, pady=(5,0))
                widget = ctk.CTkEntry(editor_frame); widget.insert(0, node.get("form_label", "")); widget.pack(fill="x", expand=True, padx=5, pady=5)
                self.widget_map[f"{i}_form_label"] = widget; key_suffix = "form_label"
                self._widget_undo_stacks[f"{i}_form_label"] = [widget.get()]
                self._register_widget_key(widget, f"{i}_form_label")
                self._bind_widget_change(widget, f"{i}_form_label", is_text=False)
                try:
                    widget.bind('<FocusIn>', lambda e, w=widget, key=f"{i}_form_label": self._on_widget_focused(key, w))
                    widget.bind('<Control-z>', lambda e, key=f"{i}_form_label": self._widget_undo_handler(key, e))
                    widget.bind('<Control-Z>', lambda e, key=f"{i}_form_label": self._widget_undo_handler(key, e))
                except Exception:
                    pass
                if node.get("field_type") == "Btn" and node.get("options"):
                    ctk.CTkLabel(editor_frame, text="Radio Button Export Values:").pack(anchor="w", padx=5, pady=(5,0))
                    option_widgets = []
                    for j, option in enumerate(node["options"]):
                        option_entry = ctk.CTkEntry(editor_frame); option_entry.pack(fill="x", expand=True, padx=5, pady=(0,5))
                        option_entry.insert(0, option); option_widgets.append(option_entry)
                        # per-widget undo for option entries
                        self._widget_undo_stacks[f"{i}_options_{j}"] = [option_entry.get()]
                        self._register_widget_key(option_entry, f"{i}_options_{j}")
                        self._bind_widget_change(option_entry, f"{i}_options_{j}", is_text=False)
                        try:
                            option_entry.bind('<FocusIn>', lambda e, w=option_entry, key=f"{i}_options_{j}": self._on_widget_focused(key, w))
                            option_entry.bind('<Control-z>', lambda e, key=f"{i}_options_{j}": self._widget_undo_handler(key, e))
                            option_entry.bind('<Control-Z>', lambda e, key=f"{i}_options_{j}": self._widget_undo_handler(key, e))
                        except Exception:
                            pass
                    self.widget_map[f"{i}_options"] = option_widgets
            if widget:
                copy_frame = ctk.CTkFrame(editor_frame); copy_frame.pack(fill="x", padx=5, pady=(0,5))
                copy_button = ctk.CTkButton(copy_frame, text="Copy Prev", width=120, command=lambda idx=i, ks=key_suffix: self.copy_previous_text(idx, ks))
                copy_button.pack(side="left", padx=(0,5))
                incr_button = ctk.CTkButton(copy_frame, text="Copy & Incr", width=120, command=lambda idx=i, ks=key_suffix: self.copy_and_increment_text(idx, ks))
                incr_button.pack(side="left")
            if node.get("bbox"):
                cropped_img = render_preview(self.doc, node.get("page"), node.get("bbox"), crop_to_element=True)
                if cropped_img: ctk.CTkLabel(preview_frame, image=cropped_img, text="").pack(pady=5)
                ctk.CTkButton(preview_frame, text="View Full Page Context", command=lambda idx=i: self.show_full_page_modal(idx)).pack(pady=10)
            else:
                # If fallback image detection stored an xref, render it
                if node.get('xref') is not None:
                    try:
                        # Extract pixmap from the page's xref
                        page = self.doc[node.get('page')]
                        pix = fitz.Pixmap(self.doc, node.get('xref'))
                        if pix.n - pix.alpha < 4:
                            mode = "RGB"
                        else:
                            mode = "RGBA"
                        img = Image.frombytes(mode, [pix.width, pix.height], pix.samples)
                        img.thumbnail((300, 300), Image.Resampling.LANCZOS)
                        ctki = ctk.CTkImage(light_image=img, dark_image=img, size=img.size)
                        ctk.CTkLabel(preview_frame, image=ctki, text="").pack(pady=5)
                        ctk.CTkButton(preview_frame, text="View Full Page Context", command=lambda idx=i: self.show_full_page_modal(idx)).pack(pady=10)
                    except Exception as e:
                        logger.debug("Failed to render fallback image xref %s: %s", node.get('xref'), e)
                        ctk.CTkLabel(preview_frame, text="No location data for preview.").pack(pady=5)
                else:
                    ctk.CTkLabel(preview_frame, text="No location data for preview.").pack(pady=5)

    def show_full_page_modal(self, item_index):
        node = self.elements[item_index]
        modal = ctk.CTkToplevel(self)
        modal.title(f"Full Page Preview for Item {item_index+1}")
        modal.geometry("800x600"); modal.transient(self)
        img = render_preview(self.doc, node.get("page"), node.get("bbox"), crop_to_element=False)
        if img: ctk.CTkLabel(modal, image=img, text="").pack(fill="both", expand=True, padx=10, pady=10)

    def save_pdf_file(self):
        # operate on the single open document
        if not hasattr(self, '_open_pdf_path') or not self._open_pdf_path:
            messagebox.showinfo("Save", "No open document to save")
            return
        # Save metadata fields back into self.metadata
        for meta_key in list(self.widget_map.keys()):
            if meta_key.startswith('meta_'):
                key = meta_key[len('meta_'):]
                widget = self.widget_map.get(meta_key)
                if not widget: continue
                value = widget.get()
                # split CSV-ish fields into lists for certain keys
                if key in ('dc:creator', 'dc:subject', 'pdf:Keywords'):
                    self.metadata[key] = [s.strip() for s in value.split(',') if s.strip()]
                else:
                    self.metadata[key] = value
        # UA tag
        self.metadata['UA-Tagged'] = bool(self._ua_tagged_var.get())
        for i, node in enumerate(self.elements):
            if node["type"] == "figure":
                widget = self.widget_map.get(f"{i}_alt")
                if widget: node["alt"] = widget.get("1.0", "end-1c")
            elif node["type"] == "actual_text":
                widget = self.widget_map.get(f"{i}_actual_text")
                if widget: node["actual_text"] = widget.get("1.0", "end-1c")
            elif node["type"] == "form":
                label_widget = self.widget_map.get(f"{i}_form_label")
                if label_widget: node["form_label"] = label_widget.get()
                if node.get("field_type") == "Btn":
                    option_widgets = self.widget_map.get(f"{i}_options")
                    if option_widgets: node["options"] = [w.get() for w in option_widgets]
        output_path = tkinter.filedialog.asksaveasfilename(title="Save Edited PDF As...", defaultextension=".pdf", filetypes=[("PDF files", "*.pdf")])
        if not output_path: return
        try:
            self.status_label.configure(text="Saving PDF..."); self.update_idletasks()
            save_pdf_to_path(self._open_pdf_path, output_path, self.elements, self.metadata)
            self.status_label.configure(text=f"Successfully saved to {output_path}")
        except Exception as e:
            self.status_label.configure(text=f"Error saving file: {e}")

if __name__ == "__main__":
    app = App()
    app.mainloop()