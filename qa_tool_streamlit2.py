import streamlit as st
import pandas as pd
import sqlite3
import json
import re
import os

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
    ops.extend(list(custom_sql.keys()))
    return ops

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
if 'custom_sql_global' not in st.session_state:
    st.session_state.custom_sql_global = {}  # persistent across views
if 'custom_sql_view' not in st.session_state:
    st.session_state.custom_sql_view = {}  # only for current view

basic_operations = ["Count Total Records", "Count Unique", "Check if All Values Equal"]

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

@st.dialog("Confirm required field", width=400) 
def vote(df):
    all_columns = [col for col in df.columns if col not in ['Scraped_Content', 'Screenshot_Path', 'Record_ID', 'Validation']]   
    selected_cols = st.multiselect("Select columns to include", options=all_columns, default=all_columns)
    if st.button("Confirm Selection"): 
        st.session_state.selected_columns = selected_cols 
        st.session_state.file_data = df[selected_cols]
        st.session_state.filtered_data = df[selected_cols]
        st.session_state.selected_cols = True
        st.session_state.dialog_open = False   
        st.rerun()   
        st.success("Data loaded successfully!") 
        
st.sidebar.header("File Options")
uploaded_file = st.sidebar.file_uploader("Confirm required field", type="csv")

# Track the dialog state in session state
if 'dialog_open' not in st.session_state:
    st.session_state.dialog_open = True  
    
if uploaded_file is not None:
    if "vote" not in st.session_state:
        try:
            df = pd.read_csv(uploaded_file) 
            randomize = st.sidebar.checkbox("Randomize records", value=False)
            if randomize:
                df = df.sample(frac=1).reset_index(drop=True)  
            if st.session_state.dialog_open:
                vote(df)   
            else:
                st.sidebar.success("Data loaded successfully!")  
                df = st.session_state.filtered_data
                if df is None or df.empty:
                    st.sidebar.info("No data available. Please upload a CSV file and/or adjust filters.")
                else:
                    idx = st.session_state.current_index
                    if idx < 0 or idx >= len(df):
                        idx = 0
                        st.session_state.current_index = 0
                    record = df.iloc[idx]
                    st.sidebar.write("### Record Details")
                    
                    col1, col2 = st.sidebar.columns(2)
                    if col1.button("Previous"):
                        if st.session_state.current_index > 0:
                            st.session_state.current_index -= 1
                    if col2.button("Next"):
                        if st.session_state.current_index < len(df) - 1:
                            st.session_state.current_index += 1
                    st.sidebar.write(record.to_dict())
                    st.sidebar.write(f"Record {st.session_state.current_index + 1} of {len(df)}")
                
        except Exception as e:
            st.sidebar.error(f"Error reading CSV: {e}") 
    else:       
        st.sidebar.success("Data loaded successfully!") 



 
with st.sidebar.expander("Manage Custom SQL", expanded=False):
    st.write("### Existing Custom SQL Queries")
    custom_sql_all = st.session_state.custom_sql_global.copy()
    custom_sql_all.update(st.session_state.custom_sql_view)
    if custom_sql_all:
        for key, sql in custom_sql_all.items():
            st.write(f"**{key}**: `{sql}`")
    else:
        st.write("No custom SQL queries defined.")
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
            else:
                st.error("Please provide both a query name and SQL text.")

##########################
# Main App Layout: Tabs
##########################

tabs = st.tabs(["Operation Builder",  "Data & Filters"])

##########################
# Tab 2: Data & Filters
##########################
with tabs[1]:
    st.subheader("Filters")
    # Display existing filters (if any)
    if st.session_state.filters:
        st.write("Current Filters:")
        for i, f in enumerate(st.session_state.filters):
            st.write(f"{i+1}. {f['column']} {f['operator']} '{f['value']}'")
    else:
        st.write("No filters applied.")
        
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
            else:
                st.error("Please complete all filter fields.")
                
    if st.button("Clear All Filters"):
        st.session_state.filters = []
        st.success("Filters cleared.")
        
    # Show filtered DataFrame (optional preview)
    if st.session_state.file_data is not None:
        filtered_df = apply_filters(st.session_state.file_data, st.session_state.filters)
        st.session_state.filtered_data = filtered_df.reset_index(drop=True)
        st.write("### Filtered Data Preview")
        st.dataframe(st.session_state.filtered_data)

##########################
# Tab 1: Operation Builder
##########################
with tabs[0]:
    st.subheader("Operation Builder")
    
    # Create two columns for side-by-side layout
    col1, col2 = st.columns(2)
    
    with col1:
        ops_list = get_operations_list()
        selected_op = st.selectbox("Select Operation", options=ops_list)
    
    with col2:
        # If the selected operation is not a custom SQL query, choose a column.
        custom_sql_all = st.session_state.custom_sql_global.copy()
        custom_sql_all.update(st.session_state.custom_sql_view)
        selected_col = st.selectbox("Select Column", options=st.session_state.selected_columns)
        # if selected_op not in custom_sql_all and st.session_state.selected_columns:
        #     selected_col = st.selectbox("Select Column", options=st.session_state.selected_columns)
        # else:
        #     selected_col = ""
    
    # Get a string representation of current filters
    
    filters_str = get_filters_string(st.session_state.filters) 
    if st.button("Insert Operation"):
        if not selected_op:
            st.error("Please select an operation.")
        else:
            if selected_op in custom_sql_all:
                # For custom SQL, the placeholder uses the query name
                if filters_str:
                    placeholder = f"{{Custom SQL(name={selected_op}, filters=\"{filters_str}\")}}"
                else:
                    placeholder = f"{{Custom SQL(name={selected_op})}}"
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
            st.success("Operation inserted into Building Box.")  
    st.text_area("Building Box", value=st.session_state.building_text, height=150,key="building_box_area")


    if st.button("Clear Building Box"): 
        col1, col2 = st.columns(2)
        with col1:
            st.session_state.building_text = ""
        with col2:
            st.success("Building Box cleared.") 
            
    st.text_area("Summary Output", value=st.session_state.summary_output, height=200)   
    if st.button("Run Operations"):
        if st.session_state.file_data is None:
            st.error("No CSV data available.")
        elif st.session_state.building_text.strip() == "":
            st.error("Building Box is empty.")
        else:
            try:
                # Use the combined custom SQL queries for lookup
                custom_sql_all = st.session_state.custom_sql_global.copy()
                custom_sql_all.update(st.session_state.custom_sql_view)
                summary = run_operations(st.session_state.building_text, st.session_state.file_data, st.session_state.filters, custom_sql_all)
                st.session_state.summary_output = summary
            except Exception as e:
                st.error(f"Error running operations: {e}")   
    
    
##########################
# Tab 4: Summary
########################## 