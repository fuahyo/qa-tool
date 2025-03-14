import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import pandas as pd
import os
import re
import sqlite3
import json
import traceback

class ScrollableFrame(ttk.Frame):
    def __init__(self, container, *args, **kwargs):
        super().__init__(container, *args, **kwargs)
        
        self.canvas = tk.Canvas(self, borderwidth=0, background="#f0f0f0")
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = ttk.Frame(self.canvas, padding=(10,10,10,10))

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(
                scrollregion=self.canvas.bbox("all")
            )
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

class CustomSQLManager:
    def __init__(self, filename="custom_sql_queries.json"):
        self.filename = filename
        self.global_queries = {}
        self.view_queries = {}
        self.load_custom_sql_queries()

    def load_custom_sql_queries(self):
        if os.path.exists(self.filename):
            try:
                with open(self.filename, 'r') as f:
                    data = json.load(f)
                    self.global_queries = data.get('global', {})
            except Exception as e:
                print(f"Error loading global custom SQL queries: {e}")
        else:
            self.global_queries = {}

    def save_custom_sql_queries(self):
        try:
            with open(self.filename, 'w') as f:
                json.dump({'global': self.global_queries}, f, indent=4)
        except Exception as e:
            print(f"Error saving global custom SQL queries: {e}")

    def add_custom_sql(self, name, sql, scope='global'):
        if scope == 'global':
            self.global_queries[name] = sql
            self.save_custom_sql_queries()
        elif scope == 'view':
            self.view_queries[name] = sql

    def delete_custom_sql(self, name, scope='global'):
        if scope == 'global':
            if name in self.global_queries:
                del self.global_queries[name]
                self.save_custom_sql_queries()
        elif scope == 'view':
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

class CustomSQLDialog(tk.Toplevel):
    def __init__(self, parent, custom_sql_manager=None, query_name=None, query_text=None, scope='global'):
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
        padding = {'padx': 10, 'pady': 5}

        frame = ttk.Frame(self)
        frame.pack(fill=tk.BOTH, expand=True, **padding)

        name_label = ttk.Label(frame, text="Enter a name for the custom SQL query:")
        name_label.pack(anchor=tk.W, **padding)

        self.name_entry = ttk.Entry(frame, width=50)
        self.name_entry.pack(fill=tk.X, **padding)
        self.name_entry.focus()

        if self.query_name:
            self.name_entry.insert(0, self.query_name)
            self.name_entry.config(state='disabled')

        sql_label = ttk.Label(frame, text="Enter your SQL query below:")
        sql_label.pack(anchor=tk.W, **padding)

        self.sql_text_widget = tk.Text(frame, wrap=tk.WORD, height=15)
        self.sql_text_widget.pack(fill=tk.BOTH, expand=True, **padding)
        if self.query_text:
            self.sql_text_widget.insert(tk.END, self.query_text)
        else:
            self.sql_text_widget.insert(tk.END, "-- Write your SQL query here.\n-- Example:\n-- SELECT COUNT(*) FROM data;")

        scope_label = ttk.Label(frame, text="Select scope for the custom SQL query:")
        scope_label.pack(anchor=tk.W, **padding)

        self.scope_var = tk.StringVar(value='global')
        global_radio = ttk.Radiobutton(frame, text='Global', variable=self.scope_var, value='global')
        global_radio.pack(anchor=tk.W, **padding)
        view_radio = ttk.Radiobutton(frame, text='Current View', variable=self.scope_var, value='view')
        view_radio.pack(anchor=tk.W, **padding)

        if self.scope == 'view':
            self.scope_var.set('view')

        buttons_frame = ttk.Frame(frame)
        buttons_frame.pack(fill=tk.X, **padding)

        self.ok_button = ttk.Button(buttons_frame, text="Save", command=self.on_ok)
        self.ok_button.pack(side=tk.RIGHT, padx=5)

        self.cancel_button = ttk.Button(buttons_frame, text="Cancel", command=self.on_cancel)
        self.cancel_button.pack(side=tk.RIGHT, padx=5)

    def on_ok(self):
        try:
            name = self.name_entry.get().strip()
            sql = self.sql_text_widget.get("1.0", tk.END).strip()
            scope = self.scope_var.get()
            if not name:
                messagebox.showerror("Input Error", "Please enter a name for the custom SQL query.")
                return
            if not sql:
                messagebox.showerror("Input Error", "Please enter your SQL query.")
                return
            self.custom_sql_manager.add_custom_sql(name, sql, scope=scope)
            self.parameters['name'] = name
            self.parameters['sql'] = sql
            self.parameters['scope'] = scope
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", f"An error occurred: {e}")

    def on_cancel(self):
        self.parameters = None
        self.destroy()

class InternalQATool:
    def __init__(self, root):
        self.root = root
        self.root.title("Internal QA Tool")
        self.root.geometry("1600x900")
        self.root.resizable(True, True)

        self.script_dir = os.path.dirname(os.path.abspath(__file__))

        self.file_data = None
        self.filtered_data = None
        self.file_path = None
        self.selected_columns = []
        self.display_columns = []
        self.current_index = 0

        self.filters = []

        self.basic_operations = [
            'Count Total Records',
            'Count Unique',
            'Check if All Values Equal',
        ]

        self.custom_sql_manager = CustomSQLManager()

        self.operations_list = self.basic_operations + list(self.custom_sql_manager.get_custom_sql_queries().keys())

        self.setup_gui()

        self.root.protocol("WM_DELETE_WINDOW", self.on_exit)

    def setup_gui(self):
        self.menu_bar = tk.Menu(self.root)
        self.root.config(menu=self.menu_bar)

        self.file_menu = tk.Menu(self.menu_bar, tearoff=0)
        self.menu_bar.add_cascade(label="File", menu=self.file_menu)
        self.file_menu.add_command(label="New View", command=self.new_view)
        self.file_menu.add_command(label="Open View", command=self.open_view)
        self.file_menu.add_command(label="Save View", command=self.save_view)
        self.file_menu.add_separator()
        self.file_menu.add_command(label="Exit", command=self.on_exit)

        self.template_menu = tk.Menu(self.menu_bar, tearoff=0)
        self.menu_bar.add_cascade(label="Templates", menu=self.template_menu)
        self.template_menu.add_command(label="Save Template", command=self.save_template)
        self.template_menu.add_command(label="Load Template", command=self.load_template)

        self.button_frame = ttk.Frame(self.root)
        self.button_frame.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)

        self.open_csv_button = ttk.Button(self.button_frame, text="Open CSV", command=self.open_csv)
        self.open_csv_button.pack(side=tk.LEFT, padx=2)

        self.manage_custom_sql_button = ttk.Button(self.button_frame, text="Manage Custom SQL", command=self.manage_custom_sql)
        self.manage_custom_sql_button.pack(side=tk.LEFT, padx=2)

        self.paned_window = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        self.paned_window.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.left_pane = ttk.Frame(self.paned_window)
        self.paned_window.add(self.left_pane, weight=1)

        self.row_data_label_frame = ttk.LabelFrame(self.left_pane, text="Row Data")
        self.row_data_label_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.file_label_frame = ttk.LabelFrame(self.row_data_label_frame, text="File Selection")
        self.file_label_frame.pack(fill=tk.X, padx=5, pady=5)

        self.file_label = ttk.Label(self.file_label_frame, text="No CSV file selected.")
        self.file_label.pack(side=tk.TOP, anchor=tk.W, padx=5)

        self.filters_label_frame = ttk.LabelFrame(self.row_data_label_frame, text="Filters")
        self.filters_label_frame.pack(fill=tk.X, padx=5, pady=5)

        self.filters_frame = ttk.Frame(self.filters_label_frame)
        self.filters_frame.pack(fill=tk.X, padx=5, pady=5)

        self.add_filter_button = ttk.Button(self.filters_frame, text="Add Filter", command=self.add_filter_row)
        self.add_filter_button.pack(side=tk.LEFT, padx=2)

        self.clear_filters_button = ttk.Button(self.filters_frame, text="Clear Filters", command=self.clear_filters)
        self.clear_filters_button.pack(side=tk.LEFT, padx=2)

        self.filters_container = ttk.Frame(self.filters_label_frame)
        self.filters_container.pack(fill=tk.X, padx=5, pady=5)

        self.filter_rows = []

        self.form_label_frame = ttk.LabelFrame(self.row_data_label_frame, text="Data Form")
        self.form_label_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.form_scrollable = ScrollableFrame(self.form_label_frame)
        self.form_scrollable.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.form_frame = self.form_scrollable.scrollable_frame
        self.form_widgets = {}

        self.create_form_headers()

        self.nav_frame = ttk.Frame(self.row_data_label_frame)
        self.nav_frame.pack(fill=tk.X, padx=5, pady=5)

        self.left_nav = ttk.Frame(self.nav_frame)
        self.left_nav.pack(side=tk.LEFT)

        self.prev_button = ttk.Button(self.left_nav, text="Previous", command=self.prev_record, state=tk.DISABLED)
        self.prev_button.pack(side=tk.LEFT, padx=2)

        self.next_button = ttk.Button(self.left_nav, text="Next", command=self.next_record, state=tk.DISABLED)
        self.next_button.pack(side=tk.LEFT, padx=2)

        self.pagination_label = ttk.Label(self.nav_frame, text="0/0")
        self.pagination_label.pack(side=tk.RIGHT, padx=5)

        self.right_pane = ttk.Frame(self.paned_window)
        self.paned_window.add(self.right_pane, weight=1)

        self.right_paned_window = ttk.PanedWindow(self.right_pane, orient=tk.VERTICAL)
        self.right_paned_window.pack(fill=tk.BOTH, expand=True)

        self.building_box_frame = ttk.LabelFrame(self.right_paned_window, text="Building Box")
        self.right_paned_window.add(self.building_box_frame, weight=1)

        self.building_text = tk.Text(self.building_box_frame, wrap=tk.WORD, height=10)
        self.building_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.building_text.tag_configure("operation", foreground="blue", font=("Arial", 10, "bold"))

        self.toolbox_frame = ttk.Frame(self.building_box_frame)
        self.toolbox_frame.pack(fill=tk.X, padx=5, pady=5)

        self.operation_column_label = ttk.Label(self.toolbox_frame, text="Select Column:")
        self.operation_column_label.pack(side=tk.LEFT, padx=2)

        self.operation_column_var = tk.StringVar()
        self.operation_column_menu = ttk.OptionMenu(self.toolbox_frame, self.operation_column_var, '')
        self.operation_column_menu.pack(side=tk.LEFT, padx=2)

        self.operation_label = ttk.Label(self.toolbox_frame, text="Select Operation:")
        self.operation_label.pack(side=tk.LEFT, padx=2)

        self.operation_var = tk.StringVar()
        self.operation_menu = ttk.OptionMenu(self.toolbox_frame, self.operation_var, '')
        self.operation_menu.pack(side=tk.LEFT, padx=2)

        self.update_operation_menu()

        self.insert_operation_button = ttk.Button(self.toolbox_frame, text="Insert Operation", command=self.insert_operation)
        self.insert_operation_button.pack(side=tk.LEFT, padx=2)

        self.summary_frame = ttk.LabelFrame(self.right_paned_window, text="Summary")
        self.right_paned_window.add(self.summary_frame, weight=1)

        self.summary_text = tk.Text(self.summary_frame, wrap=tk.WORD)
        self.summary_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.run_operations_button = ttk.Button(self.summary_frame, text="Run Operations", command=self.run_operations)
        self.run_operations_button.pack(pady=5)

    def create_form_headers(self):
        header_font = ("Arial", 10, "bold")
        column_header = ttk.Label(self.form_frame, text="Column", font=header_font)
        column_header.grid(row=0, column=0, sticky=tk.W, padx=5, pady=2)
        value_header = ttk.Label(self.form_frame, text="Value", font=header_font)
        value_header.grid(row=0, column=1, sticky=tk.W, padx=5, pady=2)

    def update_operation_menu(self):
        self.operations_list = self.basic_operations + list(self.custom_sql_manager.get_custom_sql_queries().keys())
        menu = self.operation_menu['menu']
        menu.delete(0, 'end')
        for op in self.operations_list:
            menu.add_command(label=op, command=lambda value=op: self.operation_var.set(value))
        if self.operations_list:
            self.operation_var.set(self.operations_list[0])
        else:
            self.operation_var.set('')

    def update_operation_column_menu(self):
        menu = self.operation_column_menu['menu']
        menu.delete(0, 'end')
        if self.selected_columns:
            for col in self.selected_columns:
                menu.add_command(label=col, command=lambda value=col: self.operation_column_var.set(value))
            self.operation_column_var.set(self.selected_columns[0])
        else:
            self.operation_column_var.set('')

    def get_current_filters_string(self):
        filters = []
        for _, (column_var, operator_var, value_var) in self.filter_rows:
            column = column_var.get()
            operator = operator_var.get()
            value = value_var.get()
            if column and operator and value:
                filters.append(f"{column}{operator}'{value}'")
        filters_str = " AND ".join(filters)
        return filters_str

    def insert_operation(self):
        op = self.operation_var.get()
        if not op:
            messagebox.showwarning("Selection Error", "Please select an operation.")
            return

        if op in self.custom_sql_manager.get_custom_sql_queries():
            filters_str = self.get_current_filters_string()
            if filters_str:
                placeholder = f"{{Custom SQL(name={op}, filters=\"{filters_str}\")}}"
            else:
                placeholder = f"{{Custom SQL(name={op})}}"
        else:
            col = self.operation_column_var.get()
            if not col:
                messagebox.showwarning("Selection Error", "Please select a column for the operation.")
                return
            filters_str = self.get_current_filters_string()
            if filters_str:
                placeholder = f"{{{op}({col}, filters=\"{filters_str}\")}}"
            else:
                placeholder = f"{{{op}({col})}}"

        current_index = self.building_text.index(tk.INSERT)
        self.building_text.insert(tk.INSERT, placeholder)
        start = f"{current_index}"
        end = f"{start} + {len(placeholder)}c"
        self.building_text.tag_add("operation", start, end)

    def run_operations(self):
        text = self.building_text.get("1.0", tk.END)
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
                    filters_str = params.get('filters', '')
                if op == 'Custom SQL':
                    query_name = params.get('name')
                    if not query_name:
                        messagebox.showerror("Parsing Error", f"No query name specified in placeholder: {placeholder}")
                        continue
                    sql = self.custom_sql_manager.get_custom_sql_queries().get(query_name, '')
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
            if key[0] == 'Custom SQL':
                op, query_name, filters_str = key
                if filters_str:
                    placeholder = f"{{Custom SQL(name={query_name}, filters=\"{filters_str}\")}}"
                else:
                    placeholder = f"{{Custom SQL(name={query_name})}}"
            else:
                op, col, filters_str = key
                if filters_str:
                    placeholder = f"{{{op}({col}, filters=\"{filters_str}\")}}"
                else:
                    placeholder = f"{{{op}({col})}}"
            text = text.replace(placeholder, str(result))

        self.summary_text.delete("1.0", tk.END)
        self.summary_text.insert(tk.END, text)

    def compute_operation(self, op, col, filters_str):
        df = self.apply_filters_to_data(filters_str)
        if df is None or df.empty:
            return "[No data available]"
        if col not in df.columns:
            return f"[Column '{col}' not found]"
        series = df[col]
        if op == 'Count Total Records':
            return len(series)
        elif op == 'Count Unique':
            return series.nunique()
        elif op == 'Check if All Values Equal':
            return series.nunique() == 1
        else:
            return f"[Unknown operation: {op}]"

    def execute_custom_sql(self, sql_query, filters_str):
        conn = sqlite3.connect(':memory:')
        try:
            def regexp(pattern, value):
                if value is None:
                    return False
                return re.match(pattern, str(value)) is not None

            conn.create_function("REGEXP", 2, regexp)

            df = self.apply_filters_to_data(filters_str)
            if df is None or df.empty:
                return "[No data available]"
            df.to_sql('data', conn, index=False, if_exists='replace')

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
                query_str = filters_str.replace('=', '==').replace('<==', '<=').replace('>==', '>=')
                df = df.query(query_str)
            except Exception as e:
                messagebox.showerror("Filter Error", f"Error applying filters '{filters_str}': {e}")
                return None
        return df

    def manage_custom_sql(self):
        manager = CustomSQLManagerDialog(self.root, self.custom_sql_manager, self.update_operation_menu)
        self.root.wait_window(manager)

    def open_csv(self):
        downloads_dir = os.path.join(os.path.expanduser("~"), "Downloads")
        file_path = filedialog.askopenfilename(
            initialdir=downloads_dir,
            filetypes=[("CSV Files", "*.csv")],
            title="Select CSV File"
        )
        if file_path:
            try:
                df = pd.read_csv(file_path, low_memory=False)
                file_import_dialog = FileImportDialog(self.root, file_path, df)
                self.root.wait_window(file_import_dialog)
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
                self.file_label.config(text=f"Loaded File: {os.path.basename(file_path)}")
                self.update_operation_column_menu()
                self.update_form_view()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to read CSV file {file_path}.\n{str(e)}")

    def save_template(self):
        template_text = self.building_text.get("1.0", tk.END).strip()
        if not template_text:
            messagebox.showwarning("Empty Template", "Building Box is empty. Cannot save an empty template.")
            return
        templates_dir = os.path.join(self.script_dir, "Building Box Templates")
        os.makedirs(templates_dir, exist_ok=True)
        template_path = filedialog.asksaveasfilename(
            initialdir=templates_dir,
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")],
            title="Save Template"
        )
        if not template_path:
            return
        try:
            with open(template_path, 'w') as f:
                f.write(template_text)
            messagebox.showinfo("Template Saved", f"Template saved at {template_path}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save template.\n{str(e)}")

    def load_template(self):
        templates_dir = os.path.join(self.script_dir, "Building Box Templates")
        os.makedirs(templates_dir, exist_ok=True)
        template_path = filedialog.askopenfilename(
            initialdir=templates_dir,
            title="Select Template File",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")]
        )
        if not template_path:
            return
        try:
            with open(template_path, 'r') as f:
                template_text = f.read()
            self.building_text.delete("1.0", tk.END)
            self.building_text.insert(tk.END, template_text)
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
        display_cols = self.display_columns
        for key in display_cols:
            value = record[key]
            label = ttk.Label(self.form_frame, text=f"{key}:")
            label.grid(row=row, column=0, sticky=tk.W, padx=5, pady=2)
            entry = ttk.Entry(self.form_frame, width=80)
            entry.insert(0, str(value))
            entry.config(state='readonly')
            entry.grid(row=row, column=1, sticky=tk.W, padx=5, pady=2)
            self.form_widgets[key] = entry
            row += 1
        self.update_navigation_buttons()

    def update_navigation_buttons(self):
        df = self.filtered_data
        if df is None or df.empty:
            self.prev_button.config(state=tk.DISABLED)
            self.next_button.config(state=tk.DISABLED)
            self.pagination_label.config(text="0/0")
            return
        index = self.current_index
        total = len(df)
        if index > 0:
            self.prev_button.config(state=tk.NORMAL)
        else:
            self.prev_button.config(state=tk.DISABLED)

        if index < total - 1:
            self.next_button.config(state=tk.NORMAL)
        else:
            self.next_button.config(state=tk.DISABLED)

        self.pagination_label.config(text=f"{index + 1}/{total}")

    def prev_record(self):
        df = self.filtered_data
        if df is None:
            return
        index = self.current_index
        if index > 0:
            index -= 1
            self.current_index = index
            self.display_record(index)

    def next_record(self):
        df = self.filtered_data
        if df is None:
            return
        index = self.current_index
        if index < len(df) - 1:
            index += 1
            self.current_index = index
            self.display_record(index)

    def clear_form(self):
        for widget in self.form_frame.winfo_children():
            widget.destroy()

    def on_exit(self):
        self.root.destroy()

    def new_view(self):
        confirm = messagebox.askyesno("Confirm New View", "Any unsaved changes will be lost. Do you want to proceed?")
        if confirm:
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
        self.building_text.delete("1.0", tk.END)
        self.summary_text.delete("1.0", tk.END)
        self.file_label.config(text="No CSV file selected.")
        self.update_operation_column_menu()
        self.clear_form()
        self.clear_filters()

    def save_view(self):
        views_dir = os.path.join(self.script_dir, "Views")
        os.makedirs(views_dir, exist_ok=True)
        view_data = {
            'file': {
                'selected_columns': self.selected_columns,
                'file_path': self.file_path,
                'data': self.file_data.to_dict(orient='list') if self.file_data is not None else None
            },
            'building_text': self.building_text.get("1.0", tk.END),
            'custom_sql': self.custom_sql_manager.view_queries
        }

        file_path = filedialog.asksaveasfilename(
            initialdir=views_dir,
            defaultextension=".json",
            filetypes=[("JSON Files", "*.json")],
            title="Save View"
        )
        if file_path:
            try:
                with open(file_path, 'w') as f:
                    json.dump(view_data, f, indent=4)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save view.\n{str(e)}")

    def open_view(self):
        views_dir = os.path.join(self.script_dir, "Views")
        os.makedirs(views_dir, exist_ok=True)
        file_path = filedialog.askopenfilename(
            initialdir=views_dir,
            filetypes=[("JSON Files", "*.json")],
            title="Open View"
        )
        if file_path:
            self.clear_view()
            try:
                with open(file_path, 'r') as f:
                    view_data = json.load(f)
                self.building_text.insert(tk.END, view_data.get('building_text', ''))
                self.custom_sql_manager.set_view_queries(view_data.get('custom_sql', {}))
                file_info = view_data.get('file', {})
                if file_info and file_info.get('data'):
                    selected_columns = file_info['selected_columns']
                    data = pd.DataFrame(file_info['data'])
                    self.file_data = data
                    self.filtered_data = data.copy()
                    self.selected_columns = selected_columns
                    self.display_columns = self.selected_columns.copy()
                    self.current_index = 0
                    self.filters = []
                    self.file_path = file_info.get('file_path', '')
                    self.file_label.config(text=f"Loaded File: {os.path.basename(self.file_path)}")
                    self.update_operation_column_menu()
                    self.update_form_view()
                else:
                    print("No file data found in the view.")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load view.\n{str(e)}")

    def add_filter_row(self):
        if self.file_data is None:
            messagebox.showwarning("No File Loaded", "Please load a file to add filters.")
            return
        if not self.selected_columns:
            messagebox.showwarning("No Columns Available", "No columns available for filtering.")
            return

        row_frame = ttk.Frame(self.filters_container)
        row_frame.pack(fill=tk.X, padx=5, pady=2)

        column_var = tk.StringVar()
        column_menu = ttk.Combobox(row_frame, textvariable=column_var, values=self.selected_columns, state='readonly', width=20)
        column_menu.pack(side=tk.LEFT, padx=2)
        column_menu.current(0)

        operator_var = tk.StringVar(value='=')
        operator_menu = ttk.Combobox(row_frame, textvariable=operator_var, values=['=', '!=', '<', '<=', '>', '>=', 'contains'], state='readonly', width=10)
        operator_menu.pack(side=tk.LEFT, padx=2)

        value_var = tk.StringVar()
        value_entry = ttk.Entry(row_frame, textvariable=value_var, width=20)
        value_entry.pack(side=tk.LEFT, padx=2)

        remove_button = ttk.Button(row_frame, text="Remove", command=lambda: self.remove_filter_row(row_frame))
        remove_button.pack(side=tk.LEFT, padx=2)

        filter_components = (column_var, operator_var, value_var)
        self.filter_rows.append((row_frame, filter_components))

        column_var.trace_add('write', lambda *args: self.apply_filters())
        operator_var.trace_add('write', lambda *args: self.apply_filters())
        value_var.trace_add('write', lambda *args: self.apply_filters())

        self.apply_filters()

    def remove_filter_row(self, row_frame):
        for i, (frame, _) in enumerate(self.filter_rows):
            if frame == row_frame:
                self.filter_rows.pop(i)
                break
        row_frame.destroy()
        self.filters_container.update_idletasks()
        self.filters_label_frame.update_idletasks()
        self.row_data_label_frame.update_idletasks()
        self.root.update_idletasks()
        self.apply_filters()

    def clear_filters(self):
        for frame, _ in self.filter_rows:
            frame.destroy()
        self.filter_rows.clear()
        self.filters_container.update_idletasks()
        self.filters_label_frame.update_idletasks()
        self.row_data_label_frame.update_idletasks()
        self.root.update_idletasks()
        self.apply_filters()

    def apply_filters(self):
        df = self.file_data
        if df is None:
            return

        filtered_df = df.copy()

        for _, (column_var, operator_var, value_var) in self.filter_rows:
            column = column_var.get()
            operator = operator_var.get()
            value = value_var.get()

            if column and operator and value:
                try:
                    if operator == '=':
                        filtered_df = filtered_df[filtered_df[column] == value]
                    elif operator == '!=':
                        filtered_df = filtered_df[filtered_df[column] != value]
                    elif operator == '<':
                        filtered_df = filtered_df[pd.to_numeric(filtered_df[column], errors='coerce') < float(value)]
                    elif operator == '<=':
                        filtered_df = filtered_df[pd.to_numeric(filtered_df[column], errors='coerce') <= float(value)]
                    elif operator == '>':
                        filtered_df = filtered_df[pd.to_numeric(filtered_df[column], errors='coerce') > float(value)]
                    elif operator == '>=':
                        filtered_df = filtered_df[pd.to_numeric(filtered_df[column], errors='coerce') >= float(value)]
                    elif operator == 'contains':
                        filtered_df = filtered_df[filtered_df[column].astype(str).str.contains(value, na=False)]
                except Exception as e:
                    messagebox.showerror("Filter Error", f"Error applying filter on column '{column}': {e}")
                    return

        self.filtered_data = filtered_df.reset_index(drop=True)
        self.current_index = 0
        self.update_form_view()

class FileImportDialog(tk.Toplevel):
    def __init__(self, parent, file_path, df):
        super().__init__(parent)
        self.title("File Import")
        self.file_path = file_path
        self.df = df
        self.selected_columns = []
        self.randomize_records = False
        self.create_widgets()
        self.grab_set()
        self.resizable(True, True)
        self.transient(parent)
        self.protocol("WM_DELETE_WINDOW", self.on_cancel)

    def create_widgets(self):
        padding = {'padx': 10, 'pady': 5}

        frame = ttk.Frame(self)
        frame.pack(fill=tk.BOTH, expand=True, **padding)

        columns_label = ttk.Label(frame, text="Select columns to include:")
        columns_label.pack(anchor=tk.W, pady=(10,5))

        search_frame = ttk.Frame(frame)
        search_frame.pack(fill=tk.X, padx=10, pady=5)

        search_label = ttk.Label(search_frame, text="Search:")
        search_label.pack(side=tk.LEFT, padx=2)

        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var)
        search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)

        search_entry.bind("<KeyRelease>", self.update_column_list)

        buttons_frame = ttk.Frame(frame)
        buttons_frame.pack(fill=tk.X, padx=10, pady=5)

        select_all_button = ttk.Button(buttons_frame, text="Select All", command=self.select_all_columns)
        select_all_button.pack(side=tk.LEFT, padx=2)

        deselect_all_button = ttk.Button(buttons_frame, text="Deselect All", command=self.deselect_all_columns)
        deselect_all_button.pack(side=tk.LEFT, padx=2)

        checkbox_frame = ttk.Frame(frame)
        checkbox_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        canvas = tk.Canvas(checkbox_frame)
        scrollbar = ttk.Scrollbar(checkbox_frame, orient="vertical", command=canvas.yview)
        self.checkbox_inner_frame = ttk.Frame(canvas)

        self.checkbox_inner_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(
                scrollregion=canvas.bbox("all")
            )
        )

        canvas.create_window((0, 0), window=self.checkbox_inner_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.column_vars = {}
        self.all_columns = [col for col in self.df.columns if col not in ['Scraped_Content', 'Screenshot_Path', 'Record_ID', 'Validation']]
        self.update_column_list()

        self.randomize_var = tk.BooleanVar(value=False)
        randomize_check = ttk.Checkbutton(frame, text="Randomize records", variable=self.randomize_var)
        randomize_check.pack(anchor=tk.W, padx=10, pady=5)

        action_buttons_frame = ttk.Frame(frame)
        action_buttons_frame.pack(fill=tk.X, **padding)

        self.ok_button = ttk.Button(action_buttons_frame, text="OK", command=self.on_ok)
        self.ok_button.pack(side=tk.RIGHT, padx=5)

        self.cancel_button = ttk.Button(action_buttons_frame, text="Cancel", command=self.on_cancel)
        self.cancel_button.pack(side=tk.RIGHT, padx=5)

    def update_column_list(self, event=None):
        search_text = self.search_var.get().lower()
        for widget in self.checkbox_inner_frame.winfo_children():
            widget.destroy()
        self.column_vars.clear()
        for col in self.all_columns:
            if search_text in col.lower():
                var = tk.BooleanVar(value=True)
                chk = ttk.Checkbutton(self.checkbox_inner_frame, text=col, variable=var)
                chk.pack(anchor=tk.W, pady=2)
                self.column_vars[col] = var

    def select_all_columns(self):
        for var in self.column_vars.values():
            var.set(True)

    def deselect_all_columns(self):
        for var in self.column_vars.values():
            var.set(False)

    def on_ok(self):
        selected_cols = [col for col, var in self.column_vars.items() if var.get()]
        if not selected_cols:
            messagebox.showwarning("No Columns Selected", "Please select at least one column.")
            return
        self.selected_columns = selected_cols
        self.randomize_records = self.randomize_var.get()
        self.destroy()

    def on_cancel(self):
        self.selected_columns = []
        self.randomize_records = False
        self.destroy()

class CustomSQLManagerDialog(tk.Toplevel):
    def __init__(self, parent, custom_sql_manager, update_operations_callback):
        super().__init__(parent)
        self.title("Manage Custom SQL Queries")
        self.custom_sql_manager = custom_sql_manager
        self.update_operations_callback = update_operations_callback
        self.create_widgets()
        self.grab_set()
        self.resizable(True, True)
        self.transient(parent)

    def create_widgets(self):
        padding = {'padx': 10, 'pady': 5}

        frame = ttk.Frame(self)
        frame.pack(fill=tk.BOTH, expand=True, **padding)

        self.sql_listbox = tk.Listbox(frame)
        self.sql_listbox.pack(fill=tk.BOTH, expand=True, **padding)
        self.refresh_sql_list()

        buttons_frame = ttk.Frame(frame)
        buttons_frame.pack(fill=tk.X, **padding)

        self.add_button = ttk.Button(buttons_frame, text="Add", command=self.add_custom_sql)
        self.add_button.pack(side=tk.LEFT, padx=5)

        self.edit_button = ttk.Button(buttons_frame, text="Edit", command=self.edit_custom_sql)
        self.edit_button.pack(side=tk.LEFT, padx=5)

        self.delete_button = ttk.Button(buttons_frame, text="Delete", command=self.delete_custom_sql)
        self.delete_button.pack(side=tk.LEFT, padx=5)

        self.close_button = ttk.Button(buttons_frame, text="Close", command=self.destroy)
        self.close_button.pack(side=tk.RIGHT, padx=5)

    def refresh_sql_list(self):
        self.sql_listbox.delete(0, tk.END)
        queries = self.custom_sql_manager.get_custom_sql_queries()
        for query_name in queries:
            scope = 'Global' if query_name in self.custom_sql_manager.global_queries else 'View'
            self.sql_listbox.insert(tk.END, f"{query_name} ({scope})")

    def add_custom_sql(self):
        dialog = CustomSQLDialog(self, self.custom_sql_manager)
        self.wait_window(dialog)
        self.refresh_sql_list()
        self.update_operations_callback()

    def edit_custom_sql(self):
        selected = self.sql_listbox.curselection()
        if not selected:
            messagebox.showwarning("Selection Error", "Please select a custom SQL query to edit.")
            return
        item_text = self.sql_listbox.get(selected[0])
        query_name, scope_info = item_text.rsplit(' ', 1)
        scope = 'global' if 'Global' in scope_info else 'view'
        query_text = self.custom_sql_manager.get_custom_sql_queries().get(query_name, '')
        dialog = CustomSQLDialog(self, self.custom_sql_manager, query_name=query_name, query_text=query_text, scope=scope)
        self.wait_window(dialog)
        self.refresh_sql_list()
        self.update_operations_callback()

    def delete_custom_sql(self):
        selected = self.sql_listbox.curselection()
        if not selected:
            messagebox.showwarning("Selection Error", "Please select a custom SQL query to delete.")
            return
        item_text = self.sql_listbox.get(selected[0])
        query_name, scope_info = item_text.rsplit(' ', 1)
        scope = 'global' if 'Global' in scope_info else 'view'
        confirm = messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete the custom SQL query '{query_name}'?")
        if confirm:
            self.custom_sql_manager.delete_custom_sql(query_name, scope=scope)
            self.refresh_sql_list()
            self.update_operations_callback()

def main():
    root = tk.Tk()
    app = InternalQATool(root)
    root.mainloop()

if __name__ == "__main__":
    main()
