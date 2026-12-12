# Campus Placement Analytics
Streamlit dashboard for campus placement data. The Home view lets you upload a CSV/Excel dataset, choose a built-in dataset, or upload a text-based placement report PDF. PDF analysis requires confirmation and displays recognized placement figures and extracted text. Scanned/image-only PDFs are not supported. Explore placement trends, edit student records, add a student to the current or a History dataset, check data quality, and download a formal placement summary PDF.

## Run (Windows PowerShell)
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```
Upload a file from Home, or choose the synthetic sample instead of the provided placement dataset. The default dataset is local and does not require internet access. Edits and History are kept for the current Streamlit session; the previous dataset is added to History when you load a different one. You can also save a snapshot manually from Edit and download. Download edited CSV files to keep work beyond the current session. Python 3.12 is required by these setup commands.

## Limitations
Column detection uses predefined aliases; unfamiliar names and labels are skipped. Salary units are not inferred. Excel reads the first sheet. Duplicate rows are removed when a dataset is loaded; review whether duplicates represent distinct students. Sample data is synthetic. Do not upload confidential student data to public deployments or commit it to GitHub.
