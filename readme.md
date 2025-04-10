# QA Data Tool

## Project Description
The QA Data Tool is a powerful web application built using Streamlit and Pandas to facilitate data validation and quality assurance processes. This tool allows users to perform various operations on data, apply filters, and execute custom SQL queries dynamically. It is designed to streamline the workflow for QA teams by providing a user-friendly interface and real-time data manipulation capabilities.



## Prerequisites
Before getting started, ensure you have the following:
- **Clone the repositor**:
   ```bash
   git clone https://github.com/DataHenHQ/qa-tool.git
   cd qa-tool
   ```
- **Python version**: 3.7 or later 
- **Necessary packages**:
  - Streamlit version `1.44.1`
  - Pandas version `2.2.3`



## Environment Setup
To set up your environment for the QA Data Tool, follow these steps:
1. **Create a virtual environment**:
   ```bash
   python -m venv qa_data_tool_env
   ```
2. **Activate the virtual environment**:
   - On Windows:
     ```bash
     qa_data_tool_env\Scripts\activate
     ```
   - On macOS and Linux:
     ```bash
     source qa_data_tool_env/bin/activate
     ```
3. **Install the required packages**:
   ```bash
   pip install streamlit==1.44.1
   pip install pandas==2.2.3
   ```



## Installation Instructions
To install the necessary dependencies, run the following commands in your terminal: 
**Code Overview**
    The main Python file for the project is `qa_tool_streamlit.py`. This file serves as a single-page application that handles the entire user interface and all backend logic, utilizing Streamlit for display and Pandas for data manipulation.
**Usage Instructions**
    -To run the application, execute the following command in your terminal:
```bash
streamlit run qa_tool_streamlit.py
```


Additional configurations or parameters are not required for basic usage. The application will automatically launch in your default web browser.


--
-------------------------------------------------------------
-------------------------------------------------------------
-------------------------------------------------------------



# Example Usage of QA Data Tool

## Step-by-Step Guide

### 1. Launch the Application
If you haven't started the application yet, run the following command in your terminal:

```bash
streamlit run qa_tool_streamlit.py
```

This command will start the Streamlit server and open the application in your default web browser.

### 2. Upload a CSV File
- Navigate to the sidebar of the application.
- Use the **"File Options"** section to upload a CSV file by clicking on the file uploader.
- Ensure the CSV file contains the necessary data that you want to analyze.

### 3. Select Columns
- After uploading the file, you will be prompted to select which columns you would like to include in your analysis.
- Select the columns of interest from the list provided, then confirm your selection. The data will be loaded for processing.

### 4. Apply Filters (Optional)
- In the **Manage Filters** section on the sidebar, you can define filters to narrow down your dataset. 
- Each filter requires specifying a column, an operator (e.g., `=`, `!=`, `<`, etc.), and a value. 
- Click "Add Filter" to include it in your analysis.

**Example Filter:**
- **Column**: price
- **Operator**: `>`
- **Value**: `50`

### 5. Use the Operation Builder
- In the main section, locate the **Operation Builder**.
- Select an operation you want to perform from the dropdown menu.
  
**Available Operations:**
- Count Total Records
- Count Unique
- Check if All Values Equal
- (Custom SQL queries defined in the sidebar)

- Select a column from the dropdown for the chosen operation and click **"Insert Operation"**.
  
### 6. Build Your Query
- You will see your selected operation appear in the **Building Box**. You can add multiple operations.
- Make any necessary adjustments directly in the **Building Box**, as needed.

### 7. Execute Operations
- Once you're satisfied with the entries in the Building Box, click the **"Run Operations"** button.
- The application will process your request and display results in the **Summary Output** area. 

### 8. Review Results
- Check the **Summary Output** to see the results of your operations.
- If applicable, review the **Brand Check** section for any specific brand-related queries you executed.

### 9. Navigate Records (If Filters Are Applied)
- If you have applied filters, you can navigate through the resulting records by using the **Previous** and **Next** buttons.
- The currently viewed record will be displayed, allowing you to analyze individual records conveniently.

### 10. Clear Operations (If Needed)
- If you need to start over, you can click on the **"Clear Building Box"** button to reset the Building Box area.

## Conclusion
The QA Data Tool provides a flexible and powerful way to handle data analysis with custom SQL capabilities. Use this guide to help you navigate the tool effectively. Experiment with different filters and operations to see how they affect your dataset, and enjoy streamlined data validation and quality assurance processes!

 