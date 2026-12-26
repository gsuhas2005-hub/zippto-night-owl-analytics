# Zippto Night Owl — public Streamlit dashboard

This is an interactive aggregate-only presentation of the Zippto Night Owl project. No database credentials, raw orders, individual customers, rider IDs or PBIX files are required by the app.

## Local run (Windows)
Copy this Streamlit folder into the existing project root. In the VS Code PowerShell terminal:
```powershell
cd "D:\Zippto Project"
& ".\.venv\Scripts\python.exe" -m pip install -r ".\Streamlit\requirements.txt"
& ".\.venv\Scripts\python.exe" -m streamlit run ".\Streamlit\streamlit_app.py"
```

## Deploy
Stage only the Streamlit folder and commit/push to the existing GitHub repository:
```powershell
git add -- Streamlit/
git diff --cached --name-only
git commit -m "Add aggregate-only Streamlit dashboard"
git push origin main
```
Check the staged paths before committing. Then sign in at https://share.streamlit.io, connect GitHub, and create an app from the existing repository. Select repository `gsuhas2005-hub/zippto-night-owl-analytics`, branch `main`, and main file path `Streamlit/streamlit_app.py`. Deploy and check the final generated URL in a signed-out incognito tab. Set public sharing if needed.

## Data provenance
`aggregates.json` is derived from the project's cleaned CSVs, the rider cost table and cost sheet, the experiment customer-level analysis, weekly experiment results, forecast, and audit exports. It contains grouped metrics, not row-level records. The included optional `build_aggregates.py` regenerates the JSON locally from the original project files; it uses pandas and scipy (already in the root project requirements). It is not run during hosting.

The operating view has city and day/night selectors. Global retention and experiment metrics are explicitly independent of operating filters. Weekly charts exclude the partial week beginning 23 Nov. Fixed cost uses the whole post-launch calendar (57 nights) matching the prior SQL model. Contribution excludes corporate overhead and does not demonstrate company net profit. Experiment lift is frequency lift, not causal proof of profitability.
