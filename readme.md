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
-**Code Overview**
    The main Python file for the project is `qa_tool_streamlit.py`. This file serves as a single-page application that handles the entire user interface and all backend logic, utilizing Streamlit for display and Pandas for data manipulation.
-**Usage Instructions**
    To run the application, execute the following command in your terminal:
    ```bash
    streamlit run qa_tool_streamlit.py
    ```


Additional configurations or parameters are not required for basic usage. The application will automatically launch in your default web browser.

--

# Example Usage
Once the application is running:
1. Upload a CSV file for processing.
2. Select columns to include in analysis.
3. Apply filters using the custom form.
4. Insert operations using the operation builder and hit "Run Operations" to see the results.