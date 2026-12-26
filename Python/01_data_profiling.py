from pathlib import Path
import pandas as pd
import json
# Project directories
ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "raw"
REPORT_DIR = ROOT / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)
print("=" * 65)
print("ZIPPT0 NIGHT OWL - DATASET PROFILING")
print("=" * 65)
if not DATA_DIR.exists():
    raise FileNotFoundError(f"Dataset folder not found: {DATA_DIR}")
files = sorted(p for p in DATA_DIR.rglob("*") if p.is_file())
print(f"\nTotal files discovered: {len(files)}")
report = []
for file in files:
    print("\n" + "=" * 65)
    print("FILE:", file.relative_to(DATA_DIR))
    print("SIZE:", file.stat().st_size, "bytes")
    report.append(f"\nFILE: {file.relative_to(DATA_DIR)}")
    try:
        if file.suffix.lower() == ".csv":
            df = pd.read_csv(file, low_memory=False)
            print("\nROWS:", len(df))
            print("COLUMNS:", len(df.columns))
            print("\nCOLUMN NAMES:")
            print(df.columns.tolist())
            print("\nDATA TYPES:")
            print(df.dtypes.to_string())
            print("\nMISSING VALUES:")
            print(df.isna().sum().to_string())
            print("\nDUPLICATE FULL ROWS:")
            print(df.duplicated().sum())
            print("\nSAMPLE RECORDS:")
            print(df.head(3).to_string(index=False))
            report.append(f"ROWS: {len(df)}")
            report.append(f"COLUMNS: {len(df.columns)}")
            report.append(f"FIELDS: {df.columns.tolist()}")
            report.append(f"DUPLICATE ROWS: {df.duplicated().sum()}")
        elif file.suffix.lower() == ".json":
            with open(file, "r", encoding="utf-8") as f:
                data = json.load(f)
            print("\nJSON ROOT TYPE:", type(data).__name__)
            if isinstance(data, dict):
                print("TOP LEVEL KEYS:", list(data.keys()))
            elif isinstance(data, list):
                print("NUMBER OF ITEMS:", len(data))
                if data:
                    print("FIRST ITEM:", data[0])
            report.append("JSON STRUCTURE:")
            report.append(json.dumps(data, indent=2, default=str))
        elif file.suffix.lower() in [".md", ".txt"]:
            content = file.read_text(
                encoding="utf-8",
                errors="replace"
            )
            print("\nTEXT CONTENT:")
            print(content[:12000])
            report.append(content[:12000])
        elif file.suffix.lower() in [".xlsx", ".xls"]:
            excel = pd.ExcelFile(file)
            print("\nEXCEL SHEETS:", excel.sheet_names)
            for sheet in excel.sheet_names:
                df = pd.read_excel(file, sheet_name=sheet)
                print(f"\nSHEET: {sheet}")
                print("ROWS:", len(df))
                print("COLUMNS:", df.columns.tolist())
                report.append(
                    f"SHEET {sheet}: {len(df)} rows; "
                    f"columns={df.columns.tolist()}"
                )
        else:
            print("\nFormat not yet profiled:", file.suffix)
    except Exception as e:
        print("\nERROR:", str(e))
        report.append("ERROR: " + str(e))
# Save report
report_path = REPORT_DIR / "initial_data_profile.txt"
report_path.write_text(
    "\n".join(report),
    encoding="utf-8"
)
print("\n" + "=" * 65)
print("PROFILING FINISHED")
print("REPORT:", report_path)
print("=" * 65)
