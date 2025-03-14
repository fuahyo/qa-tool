import os
# Force light mode before importing customtkinter
os.environ["NSRequiresAquaSystemAppearance"] = "YES"

import customtkinter as ctk
from tkinter import filedialog, messagebox
import pandas as pd
import re
import sqlite3
import json
import traceback
import logging

# Set customtkinter appearance and theme.
ctk.set_appearance_mode("light")   # Options: "system", "light", "dark"
ctk.set_default_color_theme("blue")

logging.basicConfig(level=logging.DEBUG,
                    format="%(asctime)s [%(levelname)s] %(message)s")

# --- Custom LabelFrame ---
# CustomTkinter does not have a built-in CTkLabelFrame, so we define one.
class CTkLabelFrame(ctk.CTkFrame):
    def __init__(self, master=None, text="", fg_color="white", **kwargs):
        super().__init__(master, fg_color=fg_color, **kwargs)
        self.label = ctk.CTkLabel(self, text=text, anchor="w", font=("Arial", 12, "bold"), text_color="black")
        self.label.pack(side="top", anchor="w", padx=5, pady=5)

# --- Scrollable Frame ---
class ScrollableFrame(ctk.CTkFrame):
    def __init__(self, container, *args, **kwargs):
        logging.debug("Initializing ScrollableFrame")
        super().__init__(container, fg_color="white", **kwargs)
        self.canvas = ctk.CTkCanvas(self, bg="white", highlightthickness=0)
        self.scrollbar = ctk.CTkScrollbar(self, orientation="vertical", command=self.canvas.yview)
        self.scrollable_frame = ctk.CTkFrame(self.canvas, fg_color="white", corner_radius=0, padx=10, pady=10)
        
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        self.bind_events()
        
    def bind_events(self):
        def _on_mousewheel(event):
            self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        self.canvas.bind("<Enter>", lambda e: self.canvas.bind_all("<MouseWheel>", _on_mousewheel))
        self.canvas.bind("<Leave>", lambda e: self.canvas.unbind_all("<MouseWheel>"))

# --- Custom SQL Manager ---
class CustomSQLManager:
    def __init__(self, filename="custom_sql_queries.json"):
        logging.debug("Initializing CustomSQLManager with file: %s", filename)
        self.filename = filename
        self.global_queries = {}
        self.view_queries = {}
        self.load_custom_sql_queries()

    def load_custom_sql_queries(self):
        logging.debug("Loading custom SQL queries from %s", self.filename)
        if os.path.exists(self.filename):
            try:
                with open(self.filename, "r") as f:
                    data = json.load(f)
                    self.global_queries = data.get("global", {})
            except Exception as e:
                print(f"Error loading global custom SQL queries: {e}")
        else:
            self.global_queries = {}

    def save_custom_sql_queries(self):
        try:
            with open(self.filename, "w") as f:
                json.dump({"global": self.global_queries}, f, indent=4)
        except Exception as e:
            print(f"Error saving global custom SQL queries: {e}")

    def add_custom_sql(self, name, sql, scope="global"):
        if scope == "global":
            self.global_queries[name] = sql
            self.save_custom_sql_queries()
        elif scope == "view":
            self.view_queries[name] = sql

    def delete_custom_sql(self, name, scope="global"):
        if scope == "global":
            if name in self.global_queries:
                del self.global_queries[name]
                self.save_custom_sql_queries()
        elif scope == "view":
            if name in self.view_queries:
                del self.view_queries[name]

    def get_custom_sql_queries(self):
        queries = self.global_queries.copy()
        queries.update(self.view_queries)
        return queries

    def clear_view_queries(self):
        self.view_queries = {}

    def set_view_queries(self, queries):
        self.view_queries = queries

# --- Custom SQL Dialog ---
class CustomSQLDialog(ctk.CTkToplevel):
    def __init__(self, parent, custom_sql_manager=None, query_name=None, query_text=None, scope="global"):
        super().__init__(parent)
        self.title("Custom SQL Query")
        self.custom_sql_manager = custom_sql_manager
        self.parameters = {}
        self.query_name = query_name
        self.query_text = query_text
        self.scope = scope
        self.create_widgets()
        self.grab_set()
        self.resizable(True, True)
        self.transient(parent)
        self.protocol("WM_DELETE_WINDOW", self.on_cancel)

    def create_widgets(self):
        padding = {"padx": 10, "pady": 5}
        frame = ctk.CTkFrame(self, fg_color="white")
        frame.pack(fill="both", expand=True, **padding)

        ctk.CTkLabel(frame, text="Enter a name for the custom SQL query:", text_color="black").pack(anchor="w", **padding)
        self.name_entry = ctk.CTkEntry(frame, width=400)
        self.name_entry.pack(fill="x", **padding)
        self.name_entry.focus()
        if self.query_name:
            self.name_entry.insert(0, self.query_name)
            self.name_entry.configure(state="disabled")

        ctk.CTkLabel(frame, text="Enter your SQL query below:", text_color="black").pack(anchor="w", **padding)
        self.sql_text_widget = ctk.CTkTextbox(frame, width=400, height=200)
        self.sql_text_widget.pack(fill="both", expand=True, **padding)
        if self.query_text:
            self.sql_text_widget.insert("0.0", self.query_text)
        else:
            self.sql_text_widget.insert("0.0", "-- Write your SQL query here.\n-- Example:\n-- SELECT COUNT(*) FROM data;")

        ctk.CTkLabel(frame, text="Select scope for the custom SQL query:", text_color="black").pack(anchor="w", **padding)
        self.scope_var = ctk.StringVar(value="global")
        ctk.CTkRadioButton(frame, text="Global", variable=self.scope_var, value="global").pack(anchor="w", **padding)
        ctk.CTkRadioButton(frame, text="Current View", variable=self.scope_var, value="view").pack(anchor="w", **padding)

        buttons_frame = ctk.CTkFrame(frame, fg_color="white")
        buttons_frame.pack(fill="x", **padding)
        self.ok_button = ctk.CTkButton(buttons_frame, text="Save", command=self.on_ok)
        self.ok_button.pack(side="right", padx=5)
        self.cancel_button = ctk.CTkButton(buttons_frame, text="Cancel", command=self.on_cancel)
        self.cancel_button.pack(side="right", padx=5)

    def on_ok(self):
        try:
            name = self.name_entry.get().strip()
            sql = self.sql_text_widget.get("0.0", "end").strip()
            scope = self.scope_var.get()
            if not name:
                messagebox.showerror("Input Error", "Please enter a name for the custom SQL query.")
                return
            if not sql:
                messagebox.showerror("Input Error", "Please enter your SQL query.")
                return
            self.custom_sql_manager.add_custom_sql(name, sql, scope=scope)
            self.parameters["name"] = name
            self.parameters["sql"] = sql
            self.parameters["scope"] = scope
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", f"An error occurred: {e}")

    def on_cancel(self):
        self.parameters = None
        self.destroy()

# --- Main Application ---
class InternalQATool(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Internal QA Tool")
        self.geometry("1600x900")
        self.configure(bg="white")

        self.script_dir = os.path.dirname(os.path.abspath(__file__))
        self.file_data = None
        self.filtered_data = None
        self.file_path = None
        self.selected_columns = []
        self.display_columns = []
        self.current_index = 0
        self.filters = []
        self.basic_operations = [
            "Count Total Records",
            "Count Unique",
            "Check if All Values Equal",
        ]
        self.custom_sql_manager = CustomSQLManager()
        self.operations_list = self.basic_operations + list(self.custom_sql_manager.get_custom_sql_queries().keys())

        self.setup_gui()

    def setup_gui(self):
        # Toolbar
        self.button_frame = ctk.CTkFrame(self, fg_color="white")
        self.button_frame.pack(side="top", fill="x", padx=5, pady=5)
        self.open_csv_button = ctk.CTkButton(self.button_frame, text="Open CSV", command=self.open_csv)
        self.open_csv_button.pack(side="left", padx=2)
        self.manage_custom_sql_button = ctk.CTkButton(self.button_frame, text="Manage Custom SQL", command=self.manage_custom_sql)
        self.manage_custom_sql_button.pack(side="left", padx=2)

        # Main container
        self.main_frame = ctk.CTkFrame(self, fg_color="white")
        self.main_frame.pack(fill="both", expand=True, padx=5, pady=5)

        # Left pane: Data and Filters
        self.left_pane = ctk.CTkFrame(self.main_frame, fg_color="white")
        self.left_pane.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        self.row_data_label_frame = CTkLabelFrame(self.left_pane, text="Row Data", fg_color="white")
        self.row_data_label_frame.pack(fill="both", expand=True, padx=5, pady=5)
        self.file_label_frame = CTkLabelFrame(self.row_data_label_frame, text="File Selection", fg_color="white")
        self.file_label_frame.pack(fill="x", padx=5, pady=5)
        self.file_label = ctk.CTkLabel(self.file_label_frame, text="No CSV file selected.", text_color="black")
        self.file_label.pack(anchor="w", padx=5)
        self.filters_label_frame = CTkLabelFrame(self.row_data_label_frame, text="Filters", fg_color="white")
        self.filters_label_frame.pack(fill="x", padx=5, pady=5)
        self.filters_frame = ctk.CTkFrame(self.filters_label_frame, fg_color="white")
        self.filters_frame.pack(fill="x", padx=5, pady=5)
        self.add_filter_button = ctk.CTkButton(self.filters_frame, text="Add Filter", command=self.add_filter_row)
        self.add_filter_button.pack(side="left", padx=2)
        self.clear_filters_button = ctk.CTkButton(self.filters_frame, text="Clear Filters", command=self.clear_filters)
        self.clear_filters_button.pack(side="left", padx=2)
        self.filters_container = ctk.CTkFrame(self.filters_label_frame, fg_color="white")
        self.filters_container.pack(fill="x", padx=5, pady=5)
        self.filter_rows = []

        self.form_label_frame = CTkLabelFrame(self.row_data_label_frame, text="Data Form", fg_color="white")
        self.form_label_frame.pack(fill="both", expand=True, padx=5, pady=5)
        self.form_scrollable = ScrollableFrame(self.form_label_frame)
        self.form_scrollable.pack(fill="both", expand=True, padx=5, pady=5)
        self.form_frame = self.form_scrollable.scrollable_frame
        self.form_widgets = {}
        self.create_form_headers()

        self.nav_frame = ctk.CTkFrame(self.row_data_label_frame, fg_color="white")
        self.nav_frame.pack(fill="x", padx=5, pady=5)
        self.left_nav = ctk.CTkFrame(self.nav_frame, fg_color="white")
        self.left_nav.pack(side="left")
        self.prev_button = ctk.CTkButton(self.left_nav, text="Previous", command=self.prev_record, state="disabled")
        self.prev_button.pack(side="left", padx=2)
        self.next_button = ctk.CTkButton(self.left_nav, text="Next", command=self.next_record, state="disabled")
        self.next_button.pack(side="left", padx=2)
        self.pagination_label = ctk.CTkLabel(self.nav_frame, text="0/0", text_color="black")
        self.pagination_label.pack(side="right", padx=5)

        # Right pane: Building Box and Summary
        self.right_pane = ctk.CTkFrame(self.main_frame, fg_color="white")
        self.right_pane.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        self.building_box_frame = CTkLabelFrame(self.right_pane, text="Building Box", fg_color="white")
        self.building_box_frame.pack(fill="both", expand=True, padx=5, pady=5)
        self.building_text = ctk.CTkTextbox(self.building_box_frame, width=600, height=200)
        self.building_text.pack(fill="both", expand=True, padx=5, pady=5)
        self.building_text.tag_configure("operation", foreground="blue", font=("Arial", 10, "bold"))

        self.toolbox_frame = ctk.CTkFrame(self.building_box_frame, fg_color="white")
        self.toolbox_frame.pack(fill="x", padx=5, pady=5)
        self.operation_column_label = ctk.CTkLabel(self.toolbox_frame, text="Select Column:", text_color="black")
        self.operation_column_label.pack(side="left", padx=2)
        self.operation_column_var = ctk.StringVar()
        self.operation_column_menu = ctk.CTkOptionMenu(self.toolbox_frame, variable=self.operation_column_var, values=[])
        self.operation_column_menu.pack(side="left", padx=2)
        self.operation_label = ctk.CTkLabel(self.toolbox_frame, text="Select Operation:", text_color="black")
        self.operation_label.pack(side="left", padx=2)
        self.operation_var = ctk.StringVar()
        self.operation_menu = ctk.CTkOptionMenu(self.toolbox_frame, variable=self.operation_var, values=[])
        self.operation_menu.pack(side="left", padx=2)
        self.update_operation_menu()
        self.insert_operation_button = ctk.CTkButton(self.toolbox_frame, text="Insert Operation", command=self.insert_operation)
        self.insert_operation_button.pack(side="left", padx=2)

        self.summary_frame = CTkLabelFrame(self.right_pane, text="Summary", fg_color="white")
        self.summary_frame.pack(fill="both", expand=True, padx=5, pady=5)
        self.summary_text = ctk.CTkTextbox(self.summary_frame, width=600, height=150)
        self.summary_text.pack(fill="both", expand=True, padx=5, pady=5)

    def create_form_headers(self):
        header_font = ("Arial", 10, "bold")
        column_header = ctk.CTkLabel(self.form_frame, text="Column", font=header_font)
        column_header.grid(row=0, column=0, sticky="w", padx=5, pady=2)
        value_header = ctk.CTkLabel(self.form_frame, text="Value", font=header_font)
        value_header.grid(row=0, column=1, sticky="w", padx=5, pady=2)

    def update_operation_menu(self):
        self.operations_list = self.basic_operations + list(self.custom_sql_manager.get_custom_sql_queries().keys())
        self.operation_menu.configure(values=self.operations_list)
        if self.operations_list:
            self.operation_var.set(self.operations_list[0])
        else:
            self.operation_var.set("")

    def update_operation_column_menu(self):
        if self.selected_columns:
            self.operation_column_menu.configure(values=self.selected_columns)
            self.operation_column_var.set(self.selected_columns[0])
        else:
            self.operation_column_var.set("")

    def get_current_filters_string(self):
        filters = []
        for _, (column_var, operator_var, value_var) in self.filter_rows:
            column = column_var.get()
            operator = operator_var.get()
            value = value_var.get()
            if column and operator and value:
                filters.append(f"{column}{operator}'{value}'")
        return " AND ".join(filters)

    def insert_operation(self):
        op = self.operation_var.get()
        if not op:
            messagebox.showwarning("Selection Error", "Please select an operation.")
            return

        if op in self.custom_sql_manager.get_custom_sql_queries():
            filters_str = self.get_current_filters_string()
            placeholder = f"{{Custom SQL(name={op}, filters=\"{filters_str}\")}}" if filters_str else f"{{Custom SQL(name={op})}}"
        else:
            col = self.operation_column_var.get()
            if not col:
                messagebox.showwarning("Selection Error", "Please select a column for the operation.")
                return
            filters_str = self.get_current_filters_string()
            placeholder = f"{{{op}({col}, filters=\"{filters_str}\")}}" if filters_str else f"{{{op}({col})}}"

        current_index = self.building_text.index("insert")
        self.building_text.insert("insert", placeholder)
        self.building_text.tag_add("operation", current_index, f"{current_index}+{len(placeholder)}c")

    def run_operations(self):
        text = self.building_text.get("0.0", "end")
        pattern = r'\{([^\{\}]+)\}'
        placeholders = re.findall(pattern, text)
        results = {}
        for placeholder in placeholders:
            match = re.match(r'([^\(]+)\(([^)]*)\)', placeholder)
            if match:
                op = match.group(1).strip()
                args_str = match.group(2).strip()
                args = []
                filters_str = ""
                if args_str:
                    args_list = re.findall(r'(?:[^,"]|"(?:\\.|[^"])*")+', args_str)
                    params = {}
                    for arg in args_list:
                        if '=' in arg:
                            key, value = arg.split('=', 1)
                            params[key.strip()] = value.strip().strip('"')
                        else:
                            args.append(arg.strip())
                    filters_str = params.get("filters", "")
                if op == "Custom SQL":
                    query_name = params.get("name")
                    if not query_name:
                        messagebox.showerror("Parsing Error", f"No query name specified in placeholder: {placeholder}")
                        continue
                    sql = self.custom_sql_manager.get_custom_sql_queries().get(query_name, "")
                    if not sql:
                        messagebox.showerror("SQL Error", f"SQL query '{query_name}' not found.")
                        continue
                    key = (op, query_name, filters_str)
                    if key not in results:
                        try:
                            result = self.execute_custom_sql(sql, filters_str)
                            results[key] = result
                        except Exception as e:
                            traceback.print_exc()
                            results[key] = f"[Error: {e}]"
                else:
                    if not args:
                        messagebox.showerror("Parsing Error", f"No column specified in placeholder: {placeholder}")
                        continue
                    col = args[0]
                    key = (op, col, filters_str)
                    if key not in results:
                        try:
                            result = self.compute_operation(op, col, filters_str)
                            results[key] = result
                        except Exception as e:
                            traceback.print_exc()
                            results[key] = f"[Error: {e}]"
            else:
                continue
        for key, result in results.items():
            if key[0] == "Custom SQL":
                op, query_name, filters_str = key
                placeholder = f"{{Custom SQL(name={query_name}, filters=\"{filters_str}\")}}" if filters_str else f"{{Custom SQL(name={query_name})}}"
            else:
                op, col, filters_str = key
                placeholder = f"{{{op}({col}, filters=\"{filters_str}\")}}" if filters_str else f"{{{op}({col})}}"
            text = text.replace(placeholder, str(result))
        self.summary_text.delete("0.0", "end")
        self.summary_text.insert("0.0", text)

    def compute_operation(self, op, col, filters_str):
        df = self.apply_filters_to_data(filters_str)
        if df is None or df.empty:
            return "[No data available]"
        if col not in df.columns:
            return f"[Column '{col}' not found]"
        series = df[col]
        if op == "Count Total Records":
            return len(series)
        elif op == "Count Unique":
            return series.nunique()
        elif op == "Check if All Values Equal":
            return series.nunique() == 1
        else:
            return f"[Unknown operation: {op}]"

    def execute_custom_sql(self, sql_query, filters_str):
        conn = sqlite3.connect(":memory:")
        try:
            def regexp(pattern, value):
                if value is None:
                    return False
                return re.match(pattern, str(value)) is not None
            conn.create_function("REGEXP", 2, regexp)
            df = self.apply_filters_to_data(filters_str)
            if df is None or df.empty:
                return "[No data available]"
            df.to_sql("data", conn, index=False, if_exists="replace")
            cursor = conn.cursor()
            cursor.execute(sql_query)
            result = cursor.fetchall()
            if len(result) == 1 and len(result[0]) == 1:
                return result[0][0]
            else:
                return str(result)
        except Exception as e:
            return f"[Error executing custom SQL query: {e}]"
        finally:
            conn.close()

    def apply_filters_to_data(self, filters_str):
        df = self.file_data.copy()
        if filters_str:
            try:
                query_str = filters_str.replace("=", "==").replace("<==", "<=").replace(">==", ">=")
                df = df.query(query_str)
            except Exception as e:
                messagebox.showerror("Filter Error", f"Error applying filters '{filters_str}': {e}")
                return None
        return df

    def manage_custom_sql(self):
        manager = CustomSQLManagerDialog(self, self.custom_sql_manager, self.update_operation_menu)
        self.wait_window(manager)

    def open_csv(self):
        downloads_dir = os.path.join(os.path.expanduser("~"), "Downloads")
        file_path = filedialog.askopenfilename(initialdir=downloads_dir,
                                               filetypes=[("CSV Files", "*.csv")],
                                               title="Select CSV File")
        if file_path:
            try:
                df = pd.read_csv(file_path, low_memory=False)
                file_import_dialog = FileImportDialog(self, file_path, df)
                self.wait_window(file_import_dialog)
                selected_columns = file_import_dialog.selected_columns
                if not selected_columns:
                    return
                df = df[selected_columns]
                if file_import_dialog.randomize_records:
                    df = df.sample(frac=1).reset_index(drop=True)
                self.file_data = df
                self.filtered_data = self.file_data.copy()
                self.selected_columns = selected_columns
                self.display_columns = self.selected_columns.copy()
                self.current_index = 0
                self.filters = []
                self.file_path = file_path
                self.file_label.configure(text=f"Loaded File: {os.path.basename(file_path)}")
                self.update_operation_column_menu()
                self.update_form_view()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to read CSV file {file_path}.\n{str(e)}")

    def save_template(self):
        template_text = self.building_text.get("0.0", "end").strip()
        if not template_text:
            messagebox.showwarning("Empty Template", "Building Box is empty. Cannot save an empty template.")
            return
        templates_dir = os.path.join(self.script_dir, "Building Box Templates")
        os.makedirs(templates_dir, exist_ok=True)
        template_path = filedialog.asksaveasfilename(initialdir=templates_dir,
                                                     defaultextension=".txt",
                                                     filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")],
                                                     title="Save Template")
        if not template_path:
            return
        try:
            with open(template_path, "w") as f:
                f.write(template_text)
            messagebox.showinfo("Template Saved", f"Template saved at {template_path}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save template.\n{str(e)}")

    def load_template(self):
        templates_dir = os.path.join(self.script_dir, "Building Box Templates")
        os.makedirs(templates_dir, exist_ok=True)
        template_path = filedialog.askopenfilename(initialdir=templates_dir,
                                                   title="Select Template File",
                                                   filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")])
        if not template_path:
            return
        try:
            with open(template_path, "r") as f:
                template_text = f.read()
            self.building_text.delete("0.0", "end")
            self.building_text.insert("0.0", template_text)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load template.\n{str(e)}")

    def update_form_view(self):
        df = self.filtered_data
        if df is None or df.empty:
            self.clear_form()
            messagebox.showinfo("No Data", "No data available after applying filters.")
            return
        index = self.current_index
        if index >= len(df):
            index = 0
            self.current_index = index
        self.display_record(index)

    def display_record(self, index):
        df = self.filtered_data
        if df is None:
            return
        if index < 0 or index >= len(df):
            return
        record = df.iloc[index]
        self.clear_form()
        self.create_form_headers()
        row = 1
        for key in self.display_columns:
            value = record[key]
            label = ctk.CTkLabel(self.form_frame, text=f"{key}:", text_color="black")
            label.grid(row=row, column=0, sticky="w", padx=5, pady=2)
            entry = ctk.CTkEntry(self.form_frame, width=400)
            entry.insert(0, str(value))
            entry.configure(state="readonly")
            entry.grid(row=row, column=1, sticky="w", padx=5, pady=2)
            row += 1
        self.update_navigation_buttons()

    def update_navigation_buttons(self):
        df = self.filtered_data
        if df is None or df.empty:
            self.prev_button.configure(state="disabled")
            self.next_button.configure(state="disabled")
            self.pagination_label.configure(text="0/0")
            return
        index = self.current_index
        total = len(df)
        self.prev_button.configure(state="normal" if index > 0 else "disabled")
        self.next_button.configure(state="normal" if index < total - 1 else "disabled")
        self.pagination_label.configure(text=f"{index + 1}/{total}")

    def prev_record(self):
        if self.current_index > 0:
            self.current_index -= 1
            self.display_record(self.current_index)

    def next_record(self):
        if self.current_index < len(self.filtered_data) - 1:
            self.current_index += 1
            self.display_record(self.current_index)

    def clear_form(self):
        for widget in self.form_frame.winfo_children():
            widget.destroy()

    def new_view(self):
        if messagebox.askyesno("Confirm New View", "Any unsaved changes will be lost. Do you want to proceed?"):
            self.clear_view()

    def clear_view(self):
        self.file_data = None
        self.filtered_data = None
        self.file_path = None
        self.selected_columns = []
        self.display_columns = []
        self.current_index = 0
        self.filters = []
        self.custom_sql_manager.clear_view_queries()
        self.building_text.delete("0.0", "end")
        self.summary_text.delete("0.0", "end")
        self.file_label.configure(text="No CSV file selected.")
        self.update_operation_column_menu()
        self.clear_form()
        self.clear_filters()

    def update_operation_column_menu(self):
        if self.selected_columns:
            self.operation_column_menu.configure(values=self.selected_columns)
            self.operation_column_var = self.selected_columns[0]
        else:
            self.operation_column_var = ""

    def save_view(self):
        views_dir = os.path.join(self.script_dir, "Views")
        os.makedirs(views_dir, exist_ok=True)
        view_data = {
            "file": {
                "selected_columns": self.selected_columns,
                "file_path": self.file_path,
                "data": self.file_data.to_dict(orient="list") if self.file_data is not None else None,
            },
            "building_text": self.building_text.get("0.0", "end"),
            "custom_sql": self.custom_sql_manager.view_queries,
        }
        file_path = filedialog.asksaveasfilename(initialdir=views_dir,
                                                   defaultextension=".json",
                                                   filetypes=[("JSON Files", "*.json")],
                                                   title="Save View")
        if file_path:
            try:
                with open(file_path, "w") as f:
                    json.dump(view_data, f, indent=4)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save view.\n{str(e)}")

    def open_view(self):
        views_dir = os.path.join(self.script_dir, "Views")
        os.makedirs(views_dir, exist_ok=True)
        file_path = filedialog.askopenfilename(initialdir=views_dir,
                                               filetypes=[("JSON Files", "*.json")],
                                               title="Open View")
        if file_path:
            self.clear_view()
            try:
                with open(file_path, "r") as f:
                    view_data = json.load(f)
                self.building_text.insert("0.0", view_data.get("building_text", ""))
                self.custom_sql_manager.set_view_queries(view_data.get("custom_sql", {}))
                file_info = view_data.get("file", {})
                if file_info and file_info.get("data"):
                    selected_columns = file_info["selected_columns"]
                    data = pd.DataFrame(file_info["data"])
                    self.file_data = data
                    self.filtered_data = data.copy()
                    self.selected_columns = selected_columns
                    self.display_columns = self.selected_columns.copy()
                    self.current_index = 0
                    self.filters = []
                    self.file_path = file_info.get("file_path", "")
                    self.file_label.configure(text=f"Loaded File: {os.path.basename(self.file_path)}")
                    self.update_operation_column_menu()
                    self.update_form_view()
                else:
                    print("No file data found in the view.")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load view.\n{str(e)}")

if __name__ == "__main__":
    app = InternalQATool()
    app.mainloop()