### Build the Executable File for macOS (only)

#### Prerequisites
Make sure you have the following installed on your macOS system:
- **Python**: Version 3.6 or higher.
- **PyInstaller**: If not installed, you can install it using pip:
  ```bash
  pip install pyinstaller
  ```

#### Steps to Build
1. **Navigate to Your Project Directory**: Open a terminal and navigate to the directory where your project files and `qa_tool_win.spec` file are located.
   ```bash
   cd path/to/your/project
   ```
2. **Run PyInstaller**: Execute the following command to build your executable:
   ```bash
   pyinstaller qa_tool_win.spec --clean --onefile
   ```
   - `--clean`: Cleans the PyInstaller cache before building, which can help avoid issues from previous builds.
   - `--onefile`: Compiles the application into a single executable file.
3. **Locate the Executable**: After running the command, PyInstaller will create several directories, including a `dist` folder. Find your executable file named `QA_Tool` (not `QA_Tool.exe`) inside the `dist` folder.
   ```
   Your project folder
   ├── build
   ├── dist
   │   └── QA_Tool
   ├── qa_tool_streamlit.py
   ├── qa_tool_win.spec
   ├── run_qa_tool.py
   └── (other project files)
   ```

### Customizing qa_tool_win.spec
Make sure your `qa_tool_win.spec` file is correctly set up to include any needed resources or modules.  

---

## Running the Executable on macOS

Once you have built the executable file for macOS, you can run it using the following methods:

### Double-Clicking the File
1. Navigate to the `dist` folder within your project directory. You will find the executable named `QA_Tool`.
2. Simply double-click on the `QA_Tool` file to launch the application. 
3. If you encounter a security warning stating that the application is from an unidentified developer, you may need to:
   - Go to **System Preferences** > **Security & Privacy**.
   - Under the **General** tab, find the message about the application being blocked.
   - Click **Open Anyway** to allow your macOS to run the application.

### Running from Terminal
1. Open the Terminal application.
2. Navigate to the `dist` directory where the `QA_Tool` executable is located:
   ```bash
   cd path/to/your/project/dist
   ```
3. Run the application by executing the following command:
   ```bash
   ./QA_Tool
   ```
   Note: You may need to grant execute permissions to the file the first time you run it. You can do this by running:
   ```bash
   chmod +x QA_Tool
   ```

### Important Notes
- Ensure that your macOS version is compatible with the application.
- If you run into any issues when executing the app, check the Terminal for any error messages that might help you troubleshoot.
- For smooth operation, make sure that the necessary libraries and templates used by the application are included correctly in the packaged executable.

---

This section now clearly indicates that the building and running instructions are specifically for macOS and uses appropriate terminology (`QA_Tool` instead of `QA_Tool.exe`). Adjust the paths as necessary depending on your specific directory structure.