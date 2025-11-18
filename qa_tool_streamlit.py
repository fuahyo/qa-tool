import streamlit as st
import pandas as pd
import sqlite3
import json
import re
import os
import importlib.util
import time
import io
from typing import Dict, List, Optional, Union
from revere_cre import RevereCompletenessAnalyzer


##########################
# Helper Functions
##########################
class HeroDataProcessor:
    @staticmethod
    def load_json(file):
        """Load JSON Lines file into a DataFrame"""
        try:
            # Read the file content
            if isinstance(file, io.IOBase):
                content = file.read().decode('utf-8')
            else:
                # If it's a string path or file-like object
                with open(file, 'r', encoding='utf-8') as f:
                    content = f.read()
            
            # Split by newlines and filter out empty lines
            lines = [line.strip() for line in content.split('\n') if line.strip()]
            
            # Parse each line as JSON
            data = [json.loads(line) for line in lines]
            
            return pd.DataFrame(data)
        except Exception as e:
            st.error(f"Error loading JSON Lines file: {e}")
            return None

    @staticmethod
    def combine_hero_data(a1: Optional[pd.DataFrame], a2: Optional[pd.DataFrame]):
    # def combine_hero_data(a1: Optional[pd.DataFrame], a2: Optional[pd.DataFrame], a3: Optional[pd.DataFrame]):
        """Combine Hero project data files into a unified DataFrame based on lead_id"""
        try:
            # List to hold all DataFrames that have lead_id
            dfs = []
            
            # Check each input DataFrame
            for df, name in zip([a1, a2], ['A1', 'A2']):
            # for df, name in zip([a1, a2, a3], ['A1', 'A2', 'A3']):
                if df is not None and 'lead_id' in df.columns:
                    dfs.append(df)
                elif df is not None:
                    st.warning(f"{name} data doesn't contain lead_id column, skipping")
            
            if not dfs:
                st.error("No data with lead_id found to combine")
                return None
            
            # Start with first DataFrame
            combined = dfs[0]
            
            # Merge subsequent DataFrames
            for df in dfs[1:]:
                combined = combined.merge(
                    df,
                    on='lead_id',
                    how='outer',
                    suffixes=('', '_drop')  # Add suffix to identify duplicate columns
                )
                
                # Drop columns that ended with _drop (duplicates from right DF)
                combined = combined[[col for col in combined.columns if not col.endswith('_drop')]]
            
            return combined
        except Exception as e:
            st.error(f"Error combining Hero data: {e}")
            return None
             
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
        # Handle unhashable types (lists, dicts) by converting to strings
        try:
            return series.nunique()
        except TypeError:
            # If series contains unhashable types, convert to strings first
            return series.astype(str).nunique()
    elif op == "Check if All Values Equal":
        # Handle unhashable types (lists, dicts) by converting to strings
        try:
            return series.nunique() == 1
        except TypeError:
            # If series contains unhashable types, convert to strings first
            return series.astype(str).nunique() == 1
    else:
        return f"[Unknown operation: {op}]"
def execute_custom_sql(sql_query, filters, df, menu_df=None, old_df=None):
    conn = sqlite3.connect(':memory:')
    try:
        def regexp(pattern, value):
            if value is None:
                return False
            return re.match(pattern, str(value)) is not None
        conn.create_function("REGEXP", 2, regexp)

        filtered_main_df = apply_filters(df, filters)
        
        if filtered_main_df.empty:
            return "[No data available]"

        # ✅ Convert problematic columns to strings
        for col in filtered_main_df.columns:
            if filtered_main_df[col].apply(lambda x: isinstance(x, dict) or isinstance(x, list)).any():
                filtered_main_df[col] = filtered_main_df[col].apply(lambda x: str(x))

        # ✅ Now safe to insert into SQLite
        filtered_main_df.to_sql('data', conn, index=False, if_exists='replace')

        if menu_df is not None and not menu_df.empty:
            for col in menu_df.columns:
                if menu_df[col].apply(lambda x: isinstance(x, dict) or isinstance(x, list)).any():
                    menu_df[col] = menu_df[col].apply(lambda x: str(x))
            menu_df.to_sql('menu_data', conn, index=False, if_exists='replace')

        if old_df is not None and not old_df.empty:
            for col in old_df.columns:
                if old_df[col].apply(lambda x: isinstance(x, dict) or isinstance(x, list)).any():
                    old_df[col] = old_df[col].apply(lambda x: str(x))
            old_df.to_sql('old_data', conn, index=False, if_exists='replace')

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


def run_operations(building_text, df, filters, custom_sql, menu_df=None, old_df=None, deakin_file_type=None):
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
                    if query_name == "item_coverage_check" and st.session_state.selected_project == "Hero" and st.session_state.hero_menu_data is not None:
                        res = execute_custom_sql(sql_query, filters, df, menu_df=st.session_state.hero_menu_data)
                    elif query_name == "lead_id_continuity_check" and st.session_state.selected_project == "Hero" and st.session_state.hero_old_restaurant_data is not None:
                        res = execute_custom_sql(sql_query, filters, df, old_df=st.session_state.hero_old_restaurant_data)
                    elif query_name == "lead_id_continuity_check" and st.session_state.selected_project == "Wolt" and st.session_state.uploaded_WOLT_old_file_df is not None:
                        res = execute_custom_sql(sql_query, filters, df, old_df=st.session_state.uploaded_WOLT_old_file_df)
                    else:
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
                # Check template_sql_global first, then custom_sql
                sql_queries = st.session_state.template_sql_global.get(project_name, {})
                if not sql_queries:
                    sql_queries = custom_sql.get(project_name, {})
                if not sql_queries:
                    results[ph] = f"[SQL queries for '{project_name}' not found]"
                else:
                    for query_name, sql_query in sql_queries.items():  # Loop through key-value pairs in queries
                        try:
                            # For 'Template' operations, if a specific query inside needs menu_df, handle it here too.
                            # For item_coverage_check inside a template, it will be handled by the main 'Custom SQL' block above
                            # if the placeholder refers to it directly. If it's part of a template loop, it needs to be careful.
                            # Assuming item_coverage_check will be called as a direct 'Custom SQL' for simplicity for now.
                            # If it needs to be inside a template loop and use menu_df, more complex logic is needed.
                            # For now, let's keep it simple: only direct Custom SQL call handles menu_df.
                            res = execute_custom_sql(sql_query, filters, df, menu_df=menu_df, old_df=old_df)
                            results[ph][query_name] = res
                        except Exception as e:
                            results[ph][query_name] = f"[Error in '{query_name}': {e}]"
                    if isinstance(results[ph], dict):
                        for key, value in results[ph].items():  # Iterate through the key-value pairs
                            summary_output += f"{key}:\n{value}\n\n"  # Append formatted key-value pairs to the summary
                        results[ph] = summary_output
            elif op == "Completeness Analysis":
                try:
                    # Apply filters first
                    filtered_df = apply_filters(df, filters)
                    if filtered_df.empty:
                        results[ph] = "[No data available after applying filters]"
                    else:
                        output_parts = []
                        
                        # 1. Run Completeness Analysis
                        analyzer = RevereCompletenessAnalyzer()
                        completeness_df = analyzer.analyze_completeness(filtered_df)
                        output_parts.append(analyzer.format_results(completeness_df))
                        
                        # 2. Automatically run template queries if project is Revere
                        if st.session_state.selected_project == "Revere":
                            template_queries = st.session_state.template_sql_global.get("REVERE", {})
                            if template_queries:
                                output_parts.append("\n" + "=" * 80)
                                output_parts.append("REVERE TEMPLATE QUERIES")
                                output_parts.append("=" * 80 + "\n")
                                
                                for query_name, sql_query in template_queries.items():
                                    try:
                                        res = execute_custom_sql(sql_query, filters, df, menu_df=menu_df, old_df=old_df)
                                        output_parts.append(f"{query_name}:")
                                        output_parts.append(f"{res}\n")
                                    except Exception as e:
                                        output_parts.append(f"{query_name}:")
                                        output_parts.append(f"[Error: {e}]\n")
                        
                        # Combine all outputs
                        results[ph] = "\n".join(output_parts)
                except Exception as e:
                    results[ph] = f"[Error in Completeness Analysis: {e}]"
            else:
                # For other operations, column is required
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

def load_template_sql_global(file_path, project_name, session_key, function_name="mainDrbQueries", **kwargs):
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
    
    if callable(sql_queries):
        queries_to_update = sql_queries(**kwargs)
    else:
        queries_to_update = sql_queries
    
    # Update the session_state with the queries
    for cs_name, cs_sql in queries_to_update.items():
    # for cs_name, cs_sql in template.function_name.items():
        st.session_state[session_key][project_name].update({cs_name: cs_sql})

def auto_load_csv(file_path="data.csv"):  # Default file path
    try:
        return pd.read_csv(file_path)
    except Exception as e:
        st.sidebar.error(f"Error reading CSV: {e}")
        return None

def apply_filters_to_dict(data: dict, filters: List[dict]) -> dict:
    """Apply filters to dictionary data"""
    filtered = {}
    for key, value in data.items():
        if isinstance(value, list):
            # Filter list items
            filtered_list = []
            for item in value:
                include = True
                for f in filters:
                    col = f.get("column")
                    operator = f.get("operator")
                    filter_value = f.get("value")
                    
                    if col in item:
                        item_value = str(item[col])
                        if operator == "=" and item_value != str(filter_value):
                            include = False
                            break
                        elif operator == "!=" and item_value == str(filter_value):
                            include = False
                            break
                        elif operator == "contains" and str(filter_value) not in item_value:
                            include = False
                            break
                        # Add other operators as needed
                
                if include:
                    filtered_list.append(item)
            
            if filtered_list:
                filtered[key] = filtered_list
        else:
            # For non-list values, just copy them
            filtered[key] = value
    
    return filtered

def dict_to_dataframe(data: dict) -> pd.DataFrame:
    """Convert dictionary data to DataFrame if possible"""
    if isinstance(data, dict):
        # Try to find the most table-like data
        if 'products' in data and isinstance(data['products'], list):
            return pd.DataFrame(data['products'])
        elif 'restaurant_details' in data and isinstance(data['restaurant_details'], list):
            return pd.DataFrame(data['restaurant_details'])
        elif len(data) > 0 and isinstance(next(iter(data.values())), list):
            return pd.DataFrame(next(iter(data.values())))
    
    return pd.DataFrame()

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
if 'additional_summary_output' not in st.session_state:
    st.session_state.additional_summary_output = ""
if 'custom_sql_global' not in st.session_state:
    st.session_state.custom_sql_global = {}  # persistent across views
if 'custom_sql_view' not in st.session_state:
    st.session_state.custom_sql_view = {}  # only for current view
if 'template_sql_global' not in st.session_state:
    st.session_state.template_sql_global = {}  # persistent across views
if 'template_sql_additional' not in st.session_state:
    st.session_state.template_sql_additional = {}  # persistent across views
if 'selected_project' not in st.session_state:
    st.session_state.selected_project = None
if 'hero_role' not in st.session_state:
    st.session_state.hero_role = None
if 'vendor_id' not in st.session_state:
    st.session_state.vendor_id = None
if 'dialog_open' not in st.session_state:
    st.session_state.dialog_open = True  # Show dialog initially
if 'uploaded_DRB_file' not in st.session_state:
    st.session_state.uploaded_DRB_file = None  
if 'uploaded_HERO_file' not in st.session_state:
    st.session_state.uploaded_HERO_file = None  
if 'uploaded_DEAKIN_file' not in st.session_state:
    st.session_state.uploaded_DEAKIN_file = None  
if 'deakin_file_type' not in st.session_state:
    st.session_state.deakin_file_type = "Without Rank"
if 'hero_menu_data' not in st.session_state:
    st.session_state.hero_menu_data = None
if 'hero_old_restaurant_data' not in st.session_state:
    st.session_state.hero_old_restaurant_data = None
if 'uploaded_WOLT_file' not in st.session_state:
    st.session_state.uploaded_WOLT_file = None
if 'uploaded_WOLT_old_file' not in st.session_state: # Add this line
    st.session_state.uploaded_WOLT_old_file = None # Add this line
if 'uploaded_REVERE_file' not in st.session_state:
    st.session_state.uploaded_REVERE_file = None

basic_operations = ["Count Total Records", "Count Unique", "Check if All Values Equal", "Completeness Analysis"]

AUTO_LOAD_ENABLED = False   
##########################
# Set the page configuration
##########################
st.set_page_config(
    page_title="Internal QA Tool (Streamlit Version)",  # Title of the app
    page_icon=":clipboard:",                                   # Icon to display in the browser tab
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
st.sidebar.header("Project & File Options") 
projects = ["DRB", "Hero", "Deakin", "Other", "Wolt", "Revere"]

# Initialize session state for selected and previous project
if 'selected_project' not in st.session_state or st.session_state.selected_project not in projects:
    st.session_state.selected_project = projects[0]  # default to "DRB"

if 'previous_project' not in st.session_state:
    st.session_state.previous_project = st.session_state.selected_project

# Show the selectbox
selected = st.sidebar.selectbox(
    "Select Project",
    options=projects,
    index=projects.index(st.session_state.selected_project)
)

# Handle project change
if selected != st.session_state.previous_project:
    # Reset DRB state if leaving DRB
    if st.session_state.previous_project == "DRB":
        st.session_state.uploaded_DRB_file = None
        st.session_state.file_data = None
        st.session_state.filtered_data = None
        st.session_state.selected_columns = []
        st.session_state.filters = []
        st.session_state.building_text = ""
        st.session_state.summary_output = ""
        st.session_state.additional_summary_output = ""
        st.session_state.dialog_open = True

    # Reset Hero state if leaving Hero
    if st.session_state.previous_project == "Hero":
        st.session_state.hero_data = {}
        st.session_state.uploaded_HERO_file = None
        st.session_state.file_data = None
        st.session_state.filtered_data = None
        st.session_state.selected_columns = []
        st.session_state.filters = []
        st.session_state.building_text = ""
        st.session_state.summary_output = ""
        st.session_state.additional_summary_output = ""
        st.session_state.hero_upload_expanded = True
        st.session_state.dialog_open = True
        st.session_state.hero_menu_data = None

    # Reset Deakin state if leaving Deakin
    if st.session_state.previous_project == "Deakin":
        st.session_state.uploaded_DEAKIN_file = None
        st.session_state.file_data = None
        st.session_state.filtered_data = None
        st.session_state.selected_columns = []
        st.session_state.filters = []
        st.session_state.building_text = ""
        st.session_state.summary_output = ""
        st.session_state.additional_summary_output = ""
        st.session_state.deakin_upload_expanded = True
        st.session_state.dialog_open = True
        st.session_state.deakin_file_type = "Without Rank"

    # Reset Wolt state if leaving Wolt
    if st.session_state.previous_project == "Wolt":
        st.session_state.uploaded_WOLT_file = None
        st.session_state.uploaded_WOLT_old_file = None
        st.session_state.file_data = None
        st.session_state.filtered_data = None
        st.session_state.selected_columns = []
        st.session_state.filters = []
        st.session_state.building_text = ""
        st.session_state.summary_output = ""
        st.session_state.additional_summary_output = ""
        st.session_state.dialog_open = True

    # Reset Revere state if leaving Revere
    if st.session_state.previous_project == "Revere":
        st.session_state.uploaded_REVERE_file = None
        st.session_state.file_data = None
        st.session_state.filtered_data = None
        st.session_state.selected_columns = []
        st.session_state.filters = []
        st.session_state.building_text = ""
        st.session_state.summary_output = ""
        st.session_state.additional_summary_output = ""
        st.session_state.dialog_open = True

    # Update previous project
    st.session_state.previous_project = selected

# Set current selected project
st.session_state.selected_project = selected


custom_sql_all = st.session_state.custom_sql_global.copy()
custom_sql_all.update(st.session_state.custom_sql_view)

if st.session_state.selected_project == "DRB": 
    # ✅ Define this early so it's always available
    uploaded_file = st.sidebar.file_uploader("Upload CSV File", type="csv")
    # Track the dialog state in session state
    
        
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
            if uploaded_file != st.session_state.uploaded_DRB_file:  # Check if it's a new file
                st.session_state.uploaded_DRB_file = uploaded_file  # Update the uploaded file in session state
                st.session_state.dialog_open = True  # Open the dialog again
                st.session_state.file_data = None  # Clear previous file data
                st.session_state.filtered_data = None  # Clear filtered data
                st.session_state.selected_columns = []  # Reset selected columns
                st.session_state.filters = []  # Clear any applied filters
                st.session_state.building_text = ""  # Reset building text
                st.session_state.summary_output = ""  # Reset summary output
                st.session_state.additional_summary_output = ""  # Reset brand check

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
    
    
elif st.session_state.selected_project == "Hero":   

    if 'hero_data' not in st.session_state:
        st.session_state.hero_data = {}
    if 'hero_upload_expanded' not in st.session_state:
        st.session_state.hero_upload_expanded = True  # default expanded

    with st.sidebar.expander("### Upload Hero Project Files", expanded=st.session_state.hero_upload_expanded):
        st.write("### ")

        # File A1 (Restaurant Data 1)
        a1_file = st.file_uploader("Upload A1 File (Restaurant Data 1)", type="json", key="a1_uploader")
        if a1_file is not None:
            st.session_state.hero_data['a1'] = HeroDataProcessor.load_json(a1_file)

        # File A2 (Restaurant data 2)
        a2_file = st.file_uploader("Upload A2 File (Restaurant data 2)", type="json", key="a2_uploader")
        if a2_file is not None:
            st.session_state.hero_data['a2'] = HeroDataProcessor.load_json(a2_file)

        # File A3 (Menu Data)
        a3_file = st.file_uploader("Upload A3 File (Menu Data)", type="json", key="a3_uploader")
        if a3_file is not None:
            st.session_state.hero_menu_data = HeroDataProcessor.load_json(a3_file)

        # File Old Restaurant Data (A1/A2 File)
        old_restaurant_file = st.file_uploader("Upload Old Restaurant Data (A1/A2 File)", type="json", key="old_restaurant_uploader")
        if old_restaurant_file is not None:
            st.session_state.hero_old_restaurant_data = HeroDataProcessor.load_json(old_restaurant_file)

        # Combine button - only active when A1 and A2 are uploaded
        can_combine = 'a1' in st.session_state.hero_data and 'a2' in st.session_state.hero_data

        if st.button("Combine Hero Data by lead_id", disabled=not can_combine):
            combined = HeroDataProcessor.combine_hero_data(
                st.session_state.hero_data.get('a1'),
                st.session_state.hero_data.get('a2'),
                # st.session_state.hero_data.get('a3')
            )
            if combined is not None:
                st.session_state.uploaded_HERO_file = combined
                st.session_state.dialog_open = True
                st.session_state.hero_upload_expanded = False

                # Shuffle combined data to match DRB behavior
                df = combined.sample(frac=1).reset_index(drop=True)

                if AUTO_LOAD_ENABLED:
                    st.session_state.selected_columns = df.columns.tolist()
                    st.session_state.file_data = df
                    st.session_state.filtered_data = df
                    st.session_state.selected_cols = True
                    st.session_state.dialog_open = False
                    st.success("Hero data combined and loaded automatically!")
                    st.rerun()
                else:
                    # Show the vote dialog
                    if st.session_state.dialog_open:
                        vote(df)
                    else:
                        st.success(f"Combined {len(df)} records by lead_id")
elif st.session_state.selected_project == "Deakin":
    # Add a dropdown for 'with rank' or 'without rank'
    st.session_state.deakin_file_type = st.sidebar.selectbox(
        "Select Deakin File Type",
        options=["Without Rank", "With Rank", "WW"], # Options for the dropdown
        index=["Without Rank", "With Rank", "WW"].index(st.session_state.deakin_file_type) # Set default
    )
    # ✅ Define this early so it's always available
    uploaded_file = st.sidebar.file_uploader("Upload CSV File", type="csv")
    # Track the dialog state in session state
    
        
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
            if uploaded_file != st.session_state.uploaded_DEAKIN_file:  # Check if it's a new file
                st.session_state.uploaded_DEAKIN_file = uploaded_file  # Update the uploaded file in session state
                st.session_state.dialog_open = True  # Open the dialog again
                st.session_state.file_data = None  # Clear previous file data
                st.session_state.filtered_data = None  # Clear filtered data
                st.session_state.selected_columns = []  # Reset selected columns
                st.session_state.filters = []  # Clear any applied filters
                st.session_state.building_text = ""  # Reset building text
                st.session_state.summary_output = ""  # Reset summary output
                st.session_state.additional_summary_output = "" # Reset additional summary output

            if st.session_state.dialog_open:
                try:
                    df = pd.read_csv(uploaded_file)
                    vote(df)  # Call the vote function after uploading the file
                except Exception as e:
                    st.sidebar.error(f"Error reading CSV: {e}")
            else:
                st.sidebar.success("Data loaded successfully!")
elif st.session_state.selected_project == "Other":
    uploaded_file = st.sidebar.file_uploader("Upload CSV File", type="csv")
    if uploaded_file is not None:
        df = pd.read_csv(uploaded_file)
        st.session_state.file_data = df
        st.session_state.filtered_data = df
        st.sidebar.success("Data loaded successfully!")
elif st.session_state.selected_project == "Wolt":
    uploaded_file = st.sidebar.file_uploader("Upload CSV File", type="csv")
    uploaded_old_file = st.sidebar.file_uploader("Upload Old CSV File for Continuity Check", type="csv", key="wolt_old_file_uploader")

    # Update session state with uploaded file objects
    if uploaded_file is not None:
        st.session_state.uploaded_WOLT_file = uploaded_file
    if uploaded_old_file is not None:
        st.session_state.uploaded_WOLT_old_file = uploaded_old_file

    # Check if both files are uploaded to enable the proceed button
    can_proceed = st.session_state.uploaded_WOLT_file is not None and st.session_state.uploaded_WOLT_old_file is not None

    if st.sidebar.button("Proceed with Wolt Data", disabled=not can_proceed):
        if st.session_state.uploaded_WOLT_file is not None and st.session_state.uploaded_WOLT_old_file is not None:
            try:
                df = pd.read_csv(st.session_state.uploaded_WOLT_file)
                st.session_state.uploaded_WOLT_old_file_df = pd.read_csv(st.session_state.uploaded_WOLT_old_file)
                st.session_state.dialog_open = True # Ensure dialog opens after processing
                vote(df)
            except Exception as e:
                st.sidebar.error(f"Error reading CSV: {e}")
        else:
            st.sidebar.warning("Please upload both new and old Wolt CSV files.")
    
    # Display success message only if data is loaded and dialog is closed
    if st.session_state.file_data is not None and st.session_state.uploaded_WOLT_old_file_df is not None and not st.session_state.dialog_open:
        st.sidebar.success("Wolt data loaded successfully!")

elif st.session_state.selected_project == "Revere":
    # ✅ Define this early so it's always available
    uploaded_file = st.sidebar.file_uploader("Upload JSON Lines File", type="json")
    # Track the dialog state in session state
    
    if AUTO_LOAD_ENABLED:
        # Automatically load JSON from the directory
        json_path = os.path.join(os.getcwd(), "revere_2.json")  # Adjust path if necessary
        if os.path.exists(json_path):
            df = HeroDataProcessor.load_json(json_path)
            if df is not None:
                st.sidebar.success("Data loaded automatically!")
                if st.session_state.dialog_open:
                    vote(df)
    else:
        # Check if the file is uploaded manually
        if uploaded_file is not None: 
            if uploaded_file != st.session_state.uploaded_REVERE_file:  # Check if it's a new file
                st.session_state.uploaded_REVERE_file = uploaded_file  # Update the uploaded file in session state
                st.session_state.dialog_open = True  # Open the dialog again
                st.session_state.file_data = None  # Clear previous file data
                st.session_state.filtered_data = None  # Clear filtered data
                st.session_state.selected_columns = []  # Reset selected columns
                st.session_state.filters = []  # Clear any applied filters
                st.session_state.building_text = ""  # Reset building text
                st.session_state.summary_output = ""  # Reset summary output
                st.session_state.additional_summary_output = ""  # Reset additional summary output

            if st.session_state.dialog_open:
                try:
                    df = HeroDataProcessor.load_json(uploaded_file)
                    if df is not None:
                        vote(df)  # Call the vote function after uploading the file
                    else:
                        st.sidebar.error("Failed to load JSON Lines file")
                except Exception as e:
                    st.sidebar.error(f"Error reading JSON Lines file: {e}")
            else:
                st.sidebar.success("Data loaded successfully!")


if st.session_state.selected_columns: 
    st.subheader("Operation Builder") 

    # Get a string representation of current filters
    filters_str = get_filters_string(st.session_state.filters)  
    if st.session_state.selected_project == "DRB":
        load_template_sql_global("drb_template.py", "DRB", "template_sql_global", "mainDrbQueries")
        load_template_sql_global("drb_template.py", "DRB", "template_sql_additional", "drbBrandQueries") 
    elif st.session_state.selected_project == "Hero":
        load_template_sql_global("hero_template.py", "HERO", "template_sql_global", "mainHeroQueries")
        load_template_sql_global("hero_template.py", "HERO", "template_sql_additional", "restaurantMenuQueries") 
    elif st.session_state.selected_project == "Deakin":
        load_template_sql_global("deakin_template.py", "DEAKIN", "template_sql_global", "mainDeakinQueries", deakin_file_type=st.session_state.deakin_file_type)
        load_template_sql_global("deakin_template.py", "DEAKIN", "template_sql_additional", "deakinRankQueries") 
    elif st.session_state.selected_project == "Wolt":
        load_template_sql_global("wolt_template.py", "WOLT", "template_sql_global", "mainWoltQueries")
        load_template_sql_global("wolt_template.py", "WOLT", "template_sql_additional", "woltAdditionalQueries")
    elif st.session_state.selected_project == "Revere":
        load_template_sql_global("revere_template.py", "REVERE", "template_sql_global", "mainRevereQueries")
    else:
        sql_query = {}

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
            elif selected_op == "Completeness Analysis":
                # Completeness Analysis doesn't require a column - it analyzes all fields
                if filters_str:
                    placeholder = f"{{Completeness Analysis(filters=\"{filters_str}\")}}"
                else:
                    placeholder = f"{{Completeness Analysis()}}"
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

    st.text_area("Building Box", value=st.session_state.building_text, height=150, key="building_box_area")

    col5, col6 = st.columns((1, 2)) 
            
    with col5:      
        if st.button("▶️ Run Operations"):
            st.session_state.building_text = st.session_state.building_box_area
            # st.rerun() 
            st.session_state.building_text = st.session_state.building_box_area
            # st.rerun() 
            with col6: 
                if st.session_state.file_data is None:
                    st.error("No data available.")
                elif st.session_state.building_text.strip() == "":
                    st.error("Building Box is empty.")
                else:
                    try:
                        sql_additional_check = st.session_state.template_sql_additional.copy()
                        sql_all = st.session_state.custom_sql_global.copy()
                        sql_all.update(st.session_state.template_sql_global)
                        sql_all.update(st.session_state.custom_sql_view) 
                        placeholder = st.empty()
                        placeholder.info("Executing operation...")
                        if st.session_state.selected_project == "Wolt" and st.session_state.uploaded_WOLT_old_file_df is not None:
                            summary = run_operations(st.session_state.building_text, st.session_state.file_data, st.session_state.filters, sql_all, old_df=st.session_state.uploaded_WOLT_old_file_df)
                        elif st.session_state.selected_project == "Hero":
                            hero_kwargs = {}
                            if st.session_state.hero_menu_data is not None:
                                hero_kwargs["menu_df"] = st.session_state.hero_menu_data
                            if st.session_state.hero_old_restaurant_data is not None:
                                hero_kwargs["old_df"] = st.session_state.hero_old_restaurant_data
                            summary = run_operations(st.session_state.building_text, st.session_state.file_data, st.session_state.filters, sql_all, **hero_kwargs)
                        elif st.session_state.selected_project == "Deakin":
                            summary = run_operations(st.session_state.building_text, st.session_state.file_data, st.session_state.filters, sql_all, deakin_file_type=st.session_state.deakin_file_type)
                        else:
                            summary = run_operations(st.session_state.building_text, st.session_state.file_data, st.session_state.filters, sql_all)

                        # For additional summary check, handle menu_df/old_df as well
                        if st.session_state.selected_project == "Hero":
                            hero_additional_kwargs = {}
                            if st.session_state.hero_menu_data is not None:
                                hero_additional_kwargs["menu_df"] = st.session_state.hero_menu_data
                            if st.session_state.hero_old_restaurant_data is not None:
                                hero_additional_kwargs["old_df"] = st.session_state.hero_old_restaurant_data
                            additionalSummaryCheck = run_operations(st.session_state.building_text, st.session_state.hero_menu_data, st.session_state.filters, sql_additional_check, **hero_additional_kwargs)
                        elif st.session_state.selected_project == "Wolt" and st.session_state.uploaded_WOLT_old_file_df is not None: # Check if old_df is needed for Wolt
                            additionalSummaryCheck = run_operations(st.session_state.building_text, st.session_state.file_data, st.session_state.filters, sql_additional_check, old_df=st.session_state.uploaded_WOLT_old_file_df)
                        elif st.session_state.selected_project == "Deakin":
                            additionalSummaryCheck = run_operations(st.session_state.building_text, st.session_state.file_data, st.session_state.filters, sql_additional_check, deakin_file_type=st.session_state.deakin_file_type)
                        else:
                            additionalSummaryCheck = run_operations(st.session_state.building_text, st.session_state.file_data, st.session_state.filters, sql_additional_check)
                        
                        placeholder.empty()
                        st.success("Done!")
                        st.session_state.summary_output = summary
                        st.session_state.additional_summary_output = additionalSummaryCheck
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error running operations: {e}")
 
    st.text_area("Summary Output", value=st.session_state.summary_output, height=400)   
    st.text_area("Additional Summary Output", value=st.session_state.additional_summary_output, height=400)    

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

