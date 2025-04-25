# 🧪 QA-Tool

The **QA-Tool** is a powerful web application built using **Streamlit** and **Pandas** to streamline data validation and quality assurance workflows. This tool allows users to perform various operations on data, apply filters, and execute custom SQL queries dynamically. It is designed to enhance the workflow for QA teams by offering a user-friendly interface and data exploration capabilities.

---

## 📦 Project Description

This tool allows QA teams and data analysts to:

- Upload and preview CSV files
- Select columns for analysis
- Apply filters using form-based inputs
- Construct operations dynamically and execute them
- View real-time results instantly

Built with:

- `streamlit==1.44.1`
- `pandas==2.2.3`

---

## ✅ Prerequisites

- Python 3.7 or newer
- Internet access (for package installation)
- Git (if cloning from a repository)

You can either install the project **manually on macOS/Linux**, or use the **automated batch file for Windows/Linux** users.

---

## 💻 Before Installation (Cross-Platform)

### 🔃 Clone or Download the Repository

You can either download the ZIP file from GitHub and extract it, or use Git:

**Using Git (Recommended):**

```bash
git clone https://github.com/DataHenHQ/qa-tool.git
cd qa-tool
```

**Or manually:**

1. Visit [https://github.com/DataHenHQ/qa-tool](https://github.com/DataHenHQ/qa-tool)  
2. Click **Code → Download ZIP**
3. Extract the ZIP file to a location of your choice

---

### 🌐 Install Python (if not already installed)

Download the appropriate Python installer for your operating system from:  
👉 [https://www.python.org/downloads/](https://www.python.org/downloads/)

> ⚠️ **Important for Windows users:**  
During installation, make sure to **check this box**:

```
[✓] Add Python to PATH
```

This ensures Python can be used from the command line.

---

## ⚙️ Setup Instructions (Manual)

1. **Create a virtual environment**:
   ```bash
   python -m venv qa_data_tool_env
   ```

2. **Activate the environment**:
   ```bash
   source qa_data_tool_env/bin/activate
   ```

3. **Install required packages**:
   ```bash
   pip install streamlit==1.44.1
   pip install pandas==2.2.3
   ```

4. **Run the app**:
   ```bash
   streamlit run qa_tool_streamlit.py
   ```

---

## 🪟 Setup Instructions (Automatic for Windows)

### 1️. Install Python

- Download from [python.org](https://www.python.org/downloads/windows/)
- Run the installer  
- ✅ **IMPORTANT**: Check the box:
  ```
  [✓] Add Python to PATH
  ```
- Click **Install Now**

- Verify installation via Command Prompt:
    ```cmd
    python --version
    pip --version
    ```

### 2️. Setup the Project Folder

- Make sure the following files exist in your project folder:
    ```
    your_project/
    ├── qa_tool_streamlit.py
    ├── drb_template.py         # (if applicable)
    ├── requirements.txt        # (optional but recommended)
    ├── run_qa_tool.bat         # Windows launcher
    ├── run_qa_tool.sh          # Linux/Macos launcher
    └── README.md
    ```

### 3️. Run the QA Tool (Windows Only)
-   Double-click `run_qa_tool.bat` to:
    - Create and activate a virtual environment
    - Install required Python packages
    - Launch the Streamlit app

    Alternatively, run it manually:

    ```cmd
    cd path\to\your_project
    run_qa_tool.bat
    ```

    The app will launch in your default browser at:
👉 [http://localhost:8501](http://localhost:8501)


### 4️. After You’re Done

- Stop the app with `Ctrl + C` in the terminal
- ❌ Close the Command Prompt to release the virtual environment

---


## 🐧 Setup Instructions (Automatic for Linux / macOS)

### 1️. Install Python (if not installed)
-   Most Linux/macOS systems come with Python preinstalled. To check:
    ```bash
    python3 --version
    ```

-   If not found, install Python 3.7+ using your package manager:

- On **Debian/Ubuntu**:
  ```bash
  sudo apt update
  sudo apt install python3 python3-venv python3-pip
  ```

- On **macOS** (recommended via Homebrew):
  ```bash
  brew install python
  ```

### 2️. Make the Launcher Executable

- Navigate to your project directory and run:
    ```bash
    chmod +x run_qa_tool.sh
    ```

### 3️. Run the QA Tool
- Run the QA Tool:
    ```bash
    ./run_qa_tool.sh
    ```

- This script will:
    - Create and activate a virtual environment (if not already created)
    - Install dependencies from `requirements.txt` (or install `streamlit` if missing)
    - Launch the Streamlit app in your default browser

---

### 🛑 When You're Done

- Stop the Streamlit server with `Ctrl + C` in your terminal
- The script will automatically deactivate the virtual environment after exit

---

```

```


---

# 🚀 Example Usage of QA Data Tool 



## Step-by-Step Guide

### 1. Launch the Application
- If you haven't started the application yet, run the following command in your terminal:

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


---

---


## 🚀 Example Workflow

1. Launch the tool
2. Upload a `.csv` file
3. Select desired columns
4. Apply any filters
5. Use the operation builder
6. Click “Run Operations” to see processed data

---

## 🧠 Project Structure

- `qa_tool_streamlit.py`: Main app logic and interface
- `drb_template.py`: Template logic (if applicable)
- `requirements.txt`: Dependencies list
- `run_qa_tool.bat`: Easy launcher for Windows
- `run_qa_tool.sh`: Easy launcher for Macos/Linux

---

## 🛠 Troubleshooting

| Issue | Solution |
|-------|----------|
| `python` not recognized | Python not installed or not added to PATH |
| `streamlit` not found | Run `pip install streamlit` |
| Browser doesn’t open | Visit [http://localhost:8501](http://localhost:8501) manually |
| Permission error | Right-click `.bat` and select **"Run as Administrator"** |

---

## 🔁 Repeat Usage

Just re-run:

- On macOS/Linux:  
  ```bash
  source qa_data_tool_env/bin/activate
  streamlit run qa_tool_streamlit.py
  ```

- On Windows:  
  Double-click `run_qa_tool.bat`

---

## 📞 Need Help?

If you face any issues or bugs, feel free to:

- Open an issue on the repository
- Reach out to the project maintainer

---

Happy Quality Analyzing! 🔍