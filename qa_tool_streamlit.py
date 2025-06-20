import streamlit as st
import pandas as pd
import sqlite3
import json
import re
import os
import importlib.util
import time


##########################
# Helper Functions
##########################

def apply_filters(df, filters):
    """Apply a list of filter dictionaries to the DataFrame."""
    filtered = df.copy()
    for f in filters:
        column = f.get("column")
        operator = f.get("operator")
        value = f.get("value")
        if column and operator and value:
            if column not in filtered.columns:
                st.warning(f"Column '{column}' does not exist in the DataFrame. Skipping this filter.")
                continue  # Skip this filter if the column doesn't exist
            try:
                if operator == "=":
                    filtered = filtered[filtered[column] == value]
                elif operator == "!=":
                    filtered = filtered[filtered[column] != value]
                elif operator == "<":
                    filtered = filtered[pd.to_numeric(filtered[column], errors='coerce') < float(value)]
                elif operator == "<=":
                    filtered = filtered[pd.to_numeric(filtered[column], errors='coerce') <= float(value)]
                elif operator == ">":
                    filtered = filtered[pd.to_numeric(filtered[column], errors='coerce') > float(value)]
                elif operator == ">=":
                    filtered = filtered[pd.to_numeric(filtered[column], errors='coerce') >= float(value)]
                elif operator == "contains":
                    filtered = filtered[filtered[column].astype(str).str.contains(value, na=False)]
            except Exception as e:
                st.error(f"Error applying filter on column '{column}': {e}")
    return filtered

def compute_operation(op, col, filters, df):
    filtered = apply_filters(df, filters)
    if filtered.empty:
        return "[No data available]"
    if col not in filtered.columns:
        return f"[Column '{col}' not found]"
    series = filtered[col]
    if op == "Count Total Records":
        return len(series)
    elif op == "Count Unique":
        return series.nunique()
    elif op == "Check if All Values Equal":
        return series.nunique() == 1
    else:
        return f"[Unknown operation: {op}]"

def execute_custom_sql(sql_query, filters, df):
    conn = sqlite3.connect(':memory:')
    try:
        # Allow REGEXP in SQLite queries
        def regexp(pattern, value):
            if value is None:
                return False
            return re.match(pattern, str(value)) is not None
        conn.create_function("REGEXP", 2, regexp)
        
        filtered = apply_filters(df, filters)
        if filtered.empty:
            return "[No data available]"
        filtered.to_sql('data', conn, index=False, if_exists='replace')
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

def run_operations(building_text, df, filters, custom_sql):
    """Find and replace placeholders with computed results."""
    pattern = r'\{([^\{\}]+)\}'
    placeholders = re.findall(pattern, building_text)
    results = {}
    for ph in placeholders:
        match = re.match(r'([^\(]+)\(([^)]*)\)', ph)
        if match:
            op = match.group(1).strip()
            args_str = match.group(2).strip()
            args = []
            params = {}
            if args_str:
                parts = re.findall(r'(?:[^,"]|"(?:\\.|[^"])*")+', args_str)
                for part in parts:
                    if '=' in part:
                        key, value = part.split('=', 1)
                        params[key.strip()] = value.strip().strip('"')
                    else:
                        args.append(part.strip())
            if op == "Custom SQL":
                query_name = params.get("name")
                if not query_name:
                    results[ph] = "[Error: No query name specified]"
                    continue
                sql_query = custom_sql.get(query_name, "")
                if not sql_query:
                    results[ph] = f"[SQL query '{query_name}' not found]"
                    continue
                try:
                    res = execute_custom_sql(sql_query, filters, df)
                    results[ph] = res
                except Exception as e:
                    results[ph] = f"[Error: {e}]"
            if op == "Template":
                results[ph] = {}
                summary_output = ""
                project_name = params.get("name")
                if not project_name:
                    results[ph] = "[Error: No query name specified]"
                    continue
                sql_queries = custom_sql.get(project_name, {})
                if not sql_queries:
                    results[ph] = f"[SQL queries for '{project_name}' not found]"
                else:
                    for query_name, sql_query in sql_queries.items():  # Loop through key-value pairs in queries
                        try:
                            res = execute_custom_sql(sql_query, filters, df)
                            results[ph][query_name] = res
                        except Exception as e:
                            results[ph][query_name] = f"[Error in '{query_name}': {e}]"
                    if isinstance(results[ph], dict):
                        for key, value in results[ph].items():  # Iterate through the key-value pairs
                            summary_output += f"{key}:\n{value}\n\n"  # Append formatted key-value pairs to the summary
                        results[ph] = summary_output
            else:
                if not args:
                    results[ph] = "[Error: No column specified]"
                    continue
                col = args[0]
                try:
                    res = compute_operation(op, col, filters, df)
                    results[ph] = res
                except Exception as e:
                    results[ph] = f"[Error: {e}]"
    summary = building_text
    for ph, res in results.items():
        summary = summary.replace("{" + ph + "}", str(res))
    return summary

def get_filters_string(filters):
    parts = []
    for f in filters:
        parts.append(f"{f['column']}{f['operator']}'{f['value']}'")
    return " AND ".join(parts)

def get_operations_list():
    ops = basic_operations.copy()
    # Combine global and view custom SQL queries:
    custom_sql = st.session_state.custom_sql_global.copy()
    custom_sql.update(st.session_state.custom_sql_view)
    custom_sql.update({
        f"Template - {key}": value
        for key, value in st.session_state.template_sql_global.items()
    })
    ops.extend(list(custom_sql.keys()))
    return ops

def get_template_operations_list():
    ops = []
    # Combine global and view custom SQL queries:
    template_sql = {}
    template_sql.update(st.session_state.template_sql_global)
    ops.extend(list(template_sql.keys()))
    return ops

def load_template_sql_global(file_path, project_name, session_key, function_name="queries"):
    # Remove all pre-existing custom SQL
    st.session_state[session_key] = {}

    # Load the file as a module
    spec = importlib.util.spec_from_file_location("qa_template", file_path)
    qa_template = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(qa_template)
    
    # Instantiate the QATemplate class
    template = qa_template.QATemplate() 
    # Initialize custom_sql_global if not already set in session_state
    if session_key not in st.session_state:
        st.session_state[session_key] = {}

    st.session_state[session_key][project_name] = {}
    sql_queries = getattr(template, function_name)
    
    # Update the session_state with the queries
    for cs_name, cs_sql in sql_queries.items():
    # for cs_name, cs_sql in template.function_name.items():
        st.session_state[session_key][project_name].update({cs_name: cs_sql})



def auto_load_csv(file_path="data.csv"):  # Default file path
    try:
        return pd.read_csv(file_path)
    except Exception as e:
        st.sidebar.error(f"Error reading CSV: {e}")
        return None

##########################
# Session State Defaults
##########################
if 'file_data' not in st.session_state:
    st.session_state.file_data = None
if 'filtered_data' not in st.session_state:
    st.session_state.filtered_data = None
if 'selected_columns' not in st.session_state:
    st.session_state.selected_columns = []
if 'current_index' not in st.session_state:
    st.session_state.current_index = 0
if 'filters' not in st.session_state:
    st.session_state.filters = []  # list of dicts: {"column": ..., "operator": ..., "value": ...}
if 'building_text' not in st.session_state:
    st.session_state.building_text = ""
if 'summary_output' not in st.session_state:
    st.session_state.summary_output = ""
if 'brand_check' not in st.session_state:
    st.session_state.brand_check = ""
if 'custom_sql_global' not in st.session_state:
    st.session_state.custom_sql_global = {}  # persistent across views
if 'custom_sql_view' not in st.session_state:
    st.session_state.custom_sql_view = {}  # only for current view
if 'template_sql_global' not in st.session_state:
    st.session_state.template_sql_global = {}  # persistent across views
if 'template_sql_brand_check' not in st.session_state:
    st.session_state.template_sql_brand_check = {}  # persistent across views
# if 'selected_project' not in st.session_state:
#     st.session_state.selected_project = None  # persistent across views

basic_operations = ["Count Total Records", "Count Unique", "Check if All Values Equal"]

AUTO_LOAD_ENABLED = False  # Enable to automatically load a csv file in the directory -> For faster debugging
csv_path = "dump/20250317_Naivas_KE_Nairobi_missing.csv" # The default csv path for debugging

##########################
# Set the page configuration
##########################
st.set_page_config(
    page_title="Internal QA Tool (Streamlit Version)",  # Title of the app
    page_icon=":shark:",                                   # Icon to display in the browser tab
    layout="wide"                                         # Use 'wide' layout
)

##########################
# Sidebar: File & Custom SQL Management
##########################

@st.dialog("Confirm required field", width=800)
def vote(df):
    all_columns = [col for col in df.columns if col not in ['Scraped_Content', 'Screenshot_Path', 'Record_ID', 'Validation']]
    selected_cols = st.multiselect("Select columns to include", options=all_columns, default=all_columns)
    randomize = st.checkbox("Randomize records", value=False)
    if randomize:
        df = df.sample(frac=1).reset_index(drop=True)

    # Automate confirmation if AUTO_LOAD_ENABLED is True
    if AUTO_LOAD_ENABLED:
        st.session_state.selected_columns = selected_cols
        st.session_state.file_data = df[selected_cols]
        st.session_state.filtered_data = df[selected_cols]
        st.session_state.selected_cols = True
        st.session_state.dialog_open = False  # Close the dialog
        st.success("Data loaded successfully!")
        st.rerun()  # Refresh to show the updated data
    else:
        # Regular manual confirmation process
        if st.button("Confirm Selection"):
            st.session_state.selected_columns = selected_cols
            st.session_state.file_data = df[selected_cols]
            st.session_state.filtered_data = df[selected_cols]
            st.session_state.selected_cols = True
            st.session_state.dialog_open = False  # Close the dialog
            st.success("Data loaded successfully!")
            st.rerun()  # Refresh to show the updated data

# Sidebar for file upload and other options
st.sidebar.header("File Options")
uploaded_file = st.sidebar.file_uploader("Confirm required field", type="csv")

# ✅ Define this early so it's always available
custom_sql_all = st.session_state.custom_sql_global.copy()
custom_sql_all.update(st.session_state.custom_sql_view)

# Track the dialog state in session state
if 'dialog_open' not in st.session_state:
    st.session_state.dialog_open = True  # Show dialog initially

if 'uploaded_file' not in st.session_state:
    st.session_state.uploaded_file = None 

if AUTO_LOAD_ENABLED:
    # Automatically load CSV from the directory
    csv_path = os.path.join(os.getcwd(), csv_path)  # Adjust path if necessary
    df = auto_load_csv(csv_path)
    if df is not None:
        st.sidebar.success("Data loaded automatically!")
        if st.session_state.dialog_open:
            vote(df)
else:
    # Check if the file is uploaded manually
    if uploaded_file is not None: 
        if uploaded_file != st.session_state.uploaded_file:  # Check if it's a new file
            st.session_state.uploaded_file = uploaded_file  # Update the uploaded file in session state
            st.session_state.dialog_open = True  # Open the dialog again
            st.session_state.file_data = None  # Clear previous file data
            st.session_state.filtered_data = None  # Clear filtered data
            st.session_state.selected_columns = []  # Reset selected columns
            st.session_state.filters = []  # Clear any applied filters
            st.session_state.building_text = ""  # Reset building text
            st.session_state.summary_output = ""  # Reset summary output
            st.session_state.brand_check = ""  # Reset brand check

        if "vote" not in st.session_state:
            try:
                df = pd.read_csv(uploaded_file)
                if st.session_state.dialog_open:
                    vote(df)  # Call the vote function after uploading the file
                else:
                    st.sidebar.success("Data loaded successfully!")
                # pd.set_option('display.max_columns', None)
                # print(df.head())
            except Exception as e:
                st.sidebar.error(f"Error reading CSV: {e}")
        else:
            st.sidebar.success("Data loaded successfully!")



# ✅ Toggle this to show/hide the Manage Custom SQL UI
SHOW_CUSTOM_SQL_UI = False

if SHOW_CUSTOM_SQL_UI:
    with st.sidebar.expander("Manage Custom SQL", expanded=False):
        st.write("### Add New Custom SQL")
        with st.form("add_custom_sql_form"):
            cs_name = st.text_input("Query Name")
            cs_sql = st.text_area("SQL Query", value="-- Write your SQL query here.")
            cs_scope = st.radio("Scope", options=["global", "view"], index=0)
            submitted_cs = st.form_submit_button("Add Custom SQL")
            if submitted_cs:
                if cs_name and cs_sql:
                    if cs_scope == "global":
                        st.session_state.custom_sql_global[cs_name] = cs_sql
                    else:
                        st.session_state.custom_sql_view[cs_name] = cs_sql
                    st.success("Custom SQL added!")
                    time.sleep(2)
                    st.rerun()
                else:
                    st.error("Please provide both a query name and SQL text.")

        with st.container():
            st.markdown("### Existing Custom SQL Queries")
            if custom_sql_all:
                for key, sql in custom_sql_all.items():
                    st.markdown(f"**{key}**:")
                    st.code(sql, language="sql")
            else:
                st.warning("No custom SQL queries defined.")


# with st.sidebar.expander("View Template SQL", expanded=False):
#     st.markdown("### Existing Templates")
#     project_sql_all = {}
#     project_sql_all.update(st.session_state.template_sql_global)

#     if project_sql_all:
#         for project, sql_kv in project_sql_all.items():
#             st.markdown(f"#### {project}")
#             for key, sql in sql_kv.items():
#                 # Break long SQL statements into multiple lines
#                 st.markdown(f"**{key}**:")
#                 st.code(sql, language="sql")  # Multi-line SQL formatting
#         else:
#             st.warning("No Project Templates query was defined.")
    

##########################
# Main App Layout: Tabs
##########################

if st.session_state.selected_columns: 
    st.subheader("Operation Builder") 

    # Get a string representation of current filters
    filters_str = get_filters_string(st.session_state.filters) 


    load_template_sql_global("drb_template.py", "DRB", "template_sql_global", "mainDrbQueries")
    load_template_sql_global("drb_template.py", "DRB", "template_sql_brand_check", "drbBrandQueries") 
    # load_template_sql_global("drb_template.py", "DRB", "template_sql_global", "queries")
    # load_template_sql_global("drb_template.py", "DRB", "template_sql_brand_check", "brandQueries")

    # print(st.session_state.template_sql_global)
    # print(st.session_state.template_sql_brand_check)
    # st.sidebar.success("DRB template loaded successfully!")

    # # Define the dropdown
    # selected_option = st.selectbox(
    #     "Select the Project Template: (Optional)",
    #     options=["None", "DRB", "DHero"]
    # )
    # # Execute load_template_sql_global based on the selected option
    # if selected_option == "DRB":
    #     st.session_state.selected_project = "DRB"
    #     load_template_sql_global("drb_template.py", "DRB", "template_sql_global")
    #     st.sidebar.success("DRB template loaded successfully!")
    # elif selected_option == "DHero":
    #     st.session_state.selected_project = "DHero"
    #     load_template_sql_global("dhero_template.py", "DHero", "template_sql_global")
    #     st.sidebar.success("DHero template loaded successfully!")
    # elif selected_option == "None":
    #     st.session_state.template_sql_global = {}
    #     st.sidebar.info("No template selected.")

    # template_ops_list = get_template_operations_list()
    # selected_template_ops = st.selectbox(
    #     "Select the Template Operations: (Optional)",
    #     options=template_ops_list
    # )

    # if st.button("Insert Template Operation"):
    #     if not selected_template_ops:
    #         st.error("Please select an operation.")
    #     else:
    #         if filters_str:
    #             placeholder = f"{{Template (name={selected_template_ops}, filters=\"{filters_str}\")}}"
    #         else:
    #             placeholder = f"{{Custom SQL(name={selected_template_ops})}}"
    #         st.session_state.building_text += placeholder + "\n" 
    #         st.sidebar.success("Template Operation inserted into Building Box.")
    #         st.rerun()

    col1, col2 = st.columns(2)
    
    with col1:
        ops_list = get_operations_list()
        selected_op = st.selectbox("Select Operation", options=ops_list).replace("Template - ", "")

    with col2:
        selected_col = st.selectbox("Select Column", options=st.session_state.selected_columns)

    if st.button("Insert Operation"):
        st.session_state.building_text = st.session_state.building_box_area
        if not selected_op:
            st.error("Please select an operation.")
        else:
            if selected_op in custom_sql_all:
                # For custom SQL, the placeholder uses the query name
                if filters_str:
                    placeholder = f"{{Custom SQL(name={selected_op}, filters=\"{filters_str}\")}}"
                else:
                    placeholder = f"{{Custom SQL(name={selected_op})}}"
            elif selected_op in st.session_state.template_sql_global.keys():
                # For custom SQL, the placeholder uses the query name
                if filters_str:
                    placeholder = f"{{Template(name={selected_op}, filters=\"{filters_str}\")}}"
                else:
                    placeholder = f"{{Template(name={selected_op})}}"
            else:
                if not selected_col:
                    st.error("Please select a column for the operation.")
                else:
                    if filters_str:
                        placeholder = f"{{{selected_op}({selected_col}, filters=\"{filters_str}\")}}"
                    else:
                        placeholder = f"{{{selected_op}({selected_col})}}"
            # Append the placeholder to the building text
            st.session_state.building_text += placeholder + "\n" 
            st.rerun()
            st.sidebar.success("Operation inserted into Building Box.")

    # Create two columns for displaying the building text and current state
    # col3, col4 = st.columns((3, 2))
    # with col3:
    #     st.text_area("Building Box", value=st.session_state.building_text, height=150, key="building_box_area")
    # with col4:
    #     # Show the current state of building_text
    #     st.write("Current State of Building Text:")
    #     st.code(st.session_state.building_text)

    st.text_area("Building Box", value=st.session_state.building_text, height=150, key="building_box_area")

    col5, col6 = st.columns((1, 2))

    # with col6:
    #     if st.button("Submit Building Box (after manual change)"):
    #         st.session_state.building_text = st.session_state.building_box_area
    #         # st.sidebar.success("Building Box submitted.")
    #         st.rerun() 
    # with col6:
    #     if st.button("Submit Building Box (after manual change)"):
    #         st.session_state.building_text = st.session_state.building_box_area
    #         # st.sidebar.success("Building Box submitted.")
    #         st.rerun() 
            
    with col5:       
        # if st.button("🆑 Clear Building Box"): 
        #     st.session_state.building_text = ""
        #     st.sidebar.success("Building Box cleared.")
        #     st.rerun()
                   
        if st.button("▶️ Run Operations"):
            st.session_state.building_text = st.session_state.building_box_area
            # st.rerun() 
            st.session_state.building_text = st.session_state.building_box_area
            # st.rerun() 
            with col6: 
                if st.session_state.file_data is None:
                    st.error("No CSV data available.")
                elif st.session_state.building_text.strip() == "":
                    st.error("Building Box is empty.")
                else:
                    try:
                        sql_brand_check = st.session_state.template_sql_brand_check.copy()
                        sql_all = st.session_state.custom_sql_global.copy()
                        sql_all.update(st.session_state.template_sql_global)
                        sql_all.update(st.session_state.custom_sql_view)
                        # print(sql_all)
                        # print(sql_brand_check)
                        placeholder = st.empty()
                        placeholder.info("Executing operation...")
                        summary = run_operations(st.session_state.building_text, st.session_state.file_data, st.session_state.filters, sql_all)
                        brandCheck = run_operations(st.session_state.building_text, st.session_state.file_data, st.session_state.filters, sql_brand_check)
                        placeholder.empty()
                        st.success("Done!")
                        st.session_state.summary_output = summary
                        st.session_state.brand_check = brandCheck
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error running operations: {e}")


    st.text_area("Summary Output", value=st.session_state.summary_output, height=400)   
    st.text_area("Brand Check", value=st.session_state.brand_check, height=200)   

    
    # if st.button("Copy Summary Output"):   
    #     summary_output = st.session_state.get("summary_output", "No summary available.")

    #     # Add a button with JavaScript to copy the summary output to the clipboard
    #     copy_button = f"""
    #         <button onclick="copyToClipboard()">Copy Summary Output</button>
    #         <script>
    #         function copyToClipboard() {{
    #             navigator.clipboard.writeText(`{summary_output}`);
    #             alert('Summary Output copied to clipboard!');
    #         }}
    #         </script>
    #     """
    #     print(summary_output)
    #     st.markdown(copy_button, unsafe_allow_html=True)




# Ensure the state is synchronized, you might want to use st.experimental_rerun() if needed to refresh after submission

##########################
# Sidebar: Data & Filters
##########################
with st.sidebar.expander("Manage Filters", expanded=False):
    if st.session_state.selected_columns: 
        st.subheader("Filters")

        # Display existing filters with remove buttons
        if st.session_state.filters:
            st.write("### Current Filters:")
            for i, f in enumerate(st.session_state.filters):
                col1, col2 = st.columns([0.1, 0.9])  # Small space for button, large for filter
                with col1:
                    if st.button("✖", key=f"remove_{i}", help="Remove this filter"):
                        del st.session_state.filters[i]
                        st.rerun()  # Refresh the page to reflect changes
                with col2:
                    st.write(f"{f['column']} {f['operator']} '{f['value']}'")
        else:
            st.write("No filters applied.")

        # Filter form
        with st.form("filter_form"):             
            if st.session_state.selected_columns:
                col = st.selectbox("Column", options=st.session_state.selected_columns, key="filter_col")
            else:
                col = "" 
            operator = st.selectbox("Operator", options=["=", "!=", "<", "<=", ">", ">=", "contains"], key="filter_op") 
            value = st.text_input("Value", key="filter_val")  
            add_filter = st.form_submit_button("Add Filter")
            if add_filter:
                if col and operator and value:
                    st.session_state.filters.append({"column": col, "operator": operator, "value": value})
                    st.success("Filter added.")
                    st.rerun()  # Refresh after adding a filter
                else:
                    st.error("Please complete all filter fields.")
                    
        # Clear All Filters button
        if st.button("Clear All Filters"):
            st.session_state.filters = []
            st.success("Filters cleared.")
            st.rerun()  # Refresh after clearing filters

    # Apply filters to the DataFrame and show filtered records in the sidebar

with st.sidebar:
    if st.session_state.file_data is not None:
        filtered_df = apply_filters(st.session_state.file_data, st.session_state.filters)
        st.session_state.filtered_data = filtered_df.reset_index(drop=True)

        # Check if filtered data is empty
        if filtered_df.empty:
            st.info("No records available after applying filters.")
        else:
            # Display current record details in the sidebar
            idx = st.session_state.current_index
            if idx < 0 or idx >= len(filtered_df):
                idx = 0
                st.session_state.current_index = 0
            record = filtered_df.iloc[idx]
            
            st.write("### Record Details")
            col1, col2, col3 = st.columns(3)
            
            if col1.button("Previous"):
                if st.session_state.current_index > 0:
                    st.session_state.current_index -= 1
            if col2.button("Next"):
                if st.session_state.current_index < len(filtered_df) - 1:
                    st.session_state.current_index += 1
            
            col3.write(f"Record {st.session_state.current_index + 1} of {len(filtered_df)}")
            
            # Convert the record to a vertical table format, ensuring all values are strings
            record_df = pd.DataFrame(record.astype(str)).reset_index()
            record_df.columns = ["Field", "Value"]  # Rename columns for clarity

            # Display as a scrollable dataframe with fixed-width
            row_height = 35
            num_rows = len(record_df)
            table_height = min(600, row_height * num_rows + 35)  # max height cap for usability

            st.dataframe(record_df, height=table_height, use_container_width=True)
            # st.dataframe(record_df, height=2000, use_container_width=True)

