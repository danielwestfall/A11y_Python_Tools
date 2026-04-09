import customtkinter as ctk
from tkinter import filedialog, messagebox
import threading
import os
from extractor import extract_pdf_data
from updater import update_pdf_from_spreadsheet

# Set appearance mode
ctk.set_appearance_mode("System")  # Modes: "System" (default), "Dark", "Light"
ctk.set_default_color_theme("blue")  # Themes: "blue" (default), "green", "dark-blue"

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        # --- Configure window ---
        self.title("PDF Accessibility Editor")
        self.geometry("700x500")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # --- State Variables ---
        self.extract_pdf_path = ctk.StringVar()
        self.extract_output_dir = ctk.StringVar()
        self.update_pdf_path = ctk.StringVar()
        self.update_spreadsheet_path = ctk.StringVar()
        self.update_output_path = ctk.StringVar()

        # --- Main Title ---
        self.title_label = ctk.CTkLabel(self, text="PDF Accessibility Editor", font=ctk.CTkFont(size=20, weight="bold"))
        self.title_label.grid(row=0, column=0, padx=20, pady=(20, 10))

        # --- Tab View ---
        self.tab_view = ctk.CTkTabview(self)
        self.tab_view.grid(row=1, column=0, padx=20, pady=10, sticky="nsew")
        self.tab_view.add("Extract")
        self.tab_view.add("Update")

        # --- Configure Grids for Tabs ---
        self.tab_view.tab("Extract").grid_columnconfigure(0, weight=1)
        self.tab_view.tab("Update").grid_columnconfigure(0, weight=1)

        # --- Widgets for Extract Tab ---
        self.create_extract_widgets()

        # --- Widgets for Update Tab ---
        self.create_update_widgets()

    def create_extract_widgets(self):
        extract_tab = self.tab_view.tab("Extract")
        
        # --- PDF File Selection ---
        extract_tab.rowconfigure(0, pad=10)
        ctk.CTkLabel(extract_tab, text="1. Select PDF to Extract From:").grid(row=0, column=0, padx=20, pady=(10, 0), sticky="w")
        
        pdf_frame = ctk.CTkFrame(extract_tab)
        pdf_frame.grid(row=1, column=0, padx=20, sticky="ew")
        pdf_frame.columnconfigure(0, weight=1)
        
        ctk.CTkEntry(pdf_frame, textvariable=self.extract_pdf_path).grid(row=0, column=0, padx=10, pady=10, sticky="ew")
        ctk.CTkButton(pdf_frame, text="Browse...", command=self.select_extract_pdf).grid(row=0, column=1, padx=10, pady=10)

        # --- Output Directory Selection ---
        extract_tab.rowconfigure(2, pad=10)
        ctk.CTkLabel(extract_tab, text="2. Select Output Directory:").grid(row=2, column=0, padx=20, pady=(10, 0), sticky="w")
        
        output_frame = ctk.CTkFrame(extract_tab)
        output_frame.grid(row=3, column=0, padx=20, sticky="ew")
        output_frame.columnconfigure(0, weight=1)
        
        ctk.CTkEntry(output_frame, textvariable=self.extract_output_dir).grid(row=0, column=0, padx=10, pady=10, sticky="ew")
        ctk.CTkButton(output_frame, text="Browse...", command=self.select_output_dir).grid(row=0, column=1, padx=10, pady=10)
        
        # --- Run Button ---
        self.extract_button = ctk.CTkButton(extract_tab, text="Run Extraction", command=self.run_extraction_thread, height=40)
        self.extract_button.grid(row=4, column=0, padx=20, pady=20, sticky="ew")

    def create_update_widgets(self):
        update_tab = self.tab_view.tab("Update")
        
        # --- PDF File Selection ---
        update_tab.rowconfigure(0, pad=10)
        ctk.CTkLabel(update_tab, text="1. Select PDF to Update:").grid(row=0, column=0, padx=20, pady=(10, 0), sticky="w")
        
        pdf_frame = ctk.CTkFrame(update_tab)
        pdf_frame.grid(row=1, column=0, padx=20, sticky="ew")
        pdf_frame.columnconfigure(0, weight=1)
        
        ctk.CTkEntry(pdf_frame, textvariable=self.update_pdf_path).grid(row=0, column=0, padx=10, pady=10, sticky="ew")
        ctk.CTkButton(pdf_frame, text="Browse...", command=self.select_update_pdf).grid(row=0, column=1, padx=10, pady=10)

        # --- Spreadsheet File Selection ---
        update_tab.rowconfigure(2, pad=10)
        ctk.CTkLabel(update_tab, text="2. Select Spreadsheet (.xlsx):").grid(row=2, column=0, padx=20, pady=(10, 0), sticky="w")
        
        sheet_frame = ctk.CTkFrame(update_tab)
        sheet_frame.grid(row=3, column=0, padx=20, sticky="ew")
        sheet_frame.columnconfigure(0, weight=1)
        
        ctk.CTkEntry(sheet_frame, textvariable=self.update_spreadsheet_path).grid(row=0, column=0, padx=10, pady=10, sticky="ew")
        ctk.CTkButton(sheet_frame, text="Browse...", command=self.select_spreadsheet).grid(row=0, column=1, padx=10, pady=10)
        
        # --- Output File Path ---
        update_tab.rowconfigure(4, pad=10)
        ctk.CTkLabel(update_tab, text="3. Select Save Location for Updated PDF:").grid(row=4, column=0, padx=20, pady=(10, 0), sticky="w")
        
        output_frame = ctk.CTkFrame(update_tab)
        output_frame.grid(row=5, column=0, padx=20, sticky="ew")
        output_frame.columnconfigure(0, weight=1)

        ctk.CTkEntry(output_frame, textvariable=self.update_output_path).grid(row=0, column=0, padx=10, pady=10, sticky="ew")
        ctk.CTkButton(output_frame, text="Browse...", command=self.select_update_output).grid(row=0, column=1, padx=10, pady=10)

        # --- Run Button ---
        self.update_button = ctk.CTkButton(update_tab, text="Run Update", command=self.run_update_thread, height=40)
        self.update_button.grid(row=6, column=0, padx=20, pady=20, sticky="ew")

    # --- Callback Functions for Extract ---
    def select_extract_pdf(self):
        path = filedialog.askopenfilename(filetypes=[("PDF Files", "*.pdf")])
        if path:
            self.extract_pdf_path.set(path)
            # Auto-suggest output directory
            pdf_basename = os.path.basename(path)
            pdf_name, _ = os.path.splitext(pdf_basename)
            output_dir = os.path.join(os.path.dirname(path), f"{pdf_name}_extracted")
            self.extract_output_dir.set(output_dir)

    def select_output_dir(self):
        path = filedialog.askdirectory()
        if path:
            self.extract_output_dir.set(path)

    def run_extraction_thread(self):
        pdf_path = self.extract_pdf_path.get()
        output_dir = self.extract_output_dir.get()
        if not pdf_path or not output_dir:
            messagebox.showerror("Error", "Please select a PDF and an output directory.")
            return
        
        self.extract_button.configure(state="disabled", text="Extracting...")
        thread = threading.Thread(target=self.run_extraction, args=(pdf_path, output_dir))
        thread.start()
        
    def run_extraction(self, pdf_path, output_dir):
        try:
            if not os.path.exists(output_dir):
                os.makedirs(output_dir)
            extract_pdf_data(pdf_path, output_dir)
            messagebox.showinfo("Success", f"Extraction complete!\nData saved in: {output_dir}")
        except Exception as e:
            messagebox.showerror("Error", f"An error occurred during extraction:\n{e}")
        finally:
            self.extract_button.configure(state="normal", text="Run Extraction")

    # --- Callback Functions for Update ---
    def select_update_pdf(self):
        path = filedialog.askopenfilename(filetypes=[("PDF Files", "*.pdf")])
        if path:
            self.update_pdf_path.set(path)
            # Auto-suggest output path
            pdf_dir = os.path.dirname(path)
            pdf_basename = os.path.basename(path)
            pdf_name, ext = os.path.splitext(pdf_basename)
            self.update_output_path.set(os.path.join(pdf_dir, f"{pdf_name}_updated{ext}"))
            
    def select_spreadsheet(self):
        path = filedialog.askopenfilename(filetypes=[("Excel Files", "*.xlsx")])
        if path:
            self.update_spreadsheet_path.set(path)
            
    def select_update_output(self):
        path = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF Files", "*.pdf")])
        if path:
            self.update_output_path.set(path)
            
    def run_update_thread(self):
        pdf_path = self.update_pdf_path.get()
        spreadsheet_path = self.update_spreadsheet_path.get()
        output_path = self.update_output_path.get()
        
        if not all([pdf_path, spreadsheet_path, output_path]):
            messagebox.showerror("Error", "Please fill in all three fields.")
            return

        self.update_button.configure(state="disabled", text="Updating...")
        thread = threading.Thread(target=self.run_update, args=(pdf_path, spreadsheet_path, output_path))
        thread.start()

    def run_update(self, pdf_path, spreadsheet_path, output_path):
        try:
            update_pdf_from_spreadsheet(pdf_path, spreadsheet_path, output_path)
            messagebox.showinfo("Success", f"PDF update complete!\nFile saved to: {output_path}")
        except Exception as e:
            messagebox.showerror("Error", f"An error occurred during update:\n{e}")
        finally:
            self.update_button.configure(state="normal", text="Run Update")


if __name__ == "__main__":
    app = App()
    app.mainloop()

