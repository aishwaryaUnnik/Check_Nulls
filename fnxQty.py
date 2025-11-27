import polars as pl
import os
import re

# ---------------------------------------------
# CONFIG
# ---------------------------------------------
folder_path = r"C:\Users\aishw\OneDrive\Desktop\DataQtyCheck"

# ---------------------------------------------
# SAFE CSV READER (handles broken SAP CSVs)
# ---------------------------------------------
def read_csv_safely(path):
    try:
        return pl.read_csv(
            path,
            ignore_errors=True,
            infer_schema_length=5000,
            try_parse_dates=True,
            null_values=["", "NULL", "null", "NaN"],
            truncate_ragged_lines=True,
            quote_char='"'
        )
    except Exception as e:
        print(f"Error reading {path}: {e}")
        return None


# ---------------------------------------------
# MIXED DATATYPE DETECTION
# ---------------------------------------------
def detect_mixed_types(df):
    mixed = []
    for col in df.columns:
        if df[col].dtype == pl.String:
            contains_digits = df[col].str.contains(r"\d").any()
            contains_alpha = df[col].str.contains(r"[A-Za-z]").any()
            if contains_digits and contains_alpha:
                mixed.append(col)
    return mixed


# ---------------------------------------------
# PRIMARY KEY DETECTION
# ---------------------------------------------
def detect_primary_keys(df):
    pks = []
    for col in df.columns:
        try:
            if df[col].null_count() == 0 and df[col].is_unique().all():
                pks.append(col)
        except:
            pass
    return pks


# ---------------------------------------------
# MAIN FUNCTION (NO RELATIONSHIP ANALYSIS)
# ---------------------------------------------
def run_data_quality():
    print("\n==============================")
    print(" DATA QUALITY CHECK STARTED")
    print("==============================")

    csv_files = [f for f in os.listdir(folder_path) if f.endswith(".csv")]
    if not csv_files:
        print("No CSV files found.")
        return

    # --------------------------
    # PROCESS EACH FILE
    # --------------------------
    for file in csv_files:
        path = os.path.join(folder_path, file)
        print(f"\n\n--- Checking file: {file} ---")

        df = read_csv_safely(path)
        if df is None:
            continue

        # Null Count
        print("\nNull Value Summary:")
        print(df.null_count())

        # Duplicate Rows
        dup_count = df.is_duplicated().sum()
        print(f"\nDuplicate Rows: {dup_count}")

        # Mixed Types
        mixed = detect_mixed_types(df)
        print("\nMixed Type Columns:")
        print(mixed if mixed else "None")

        # Primary Keys
        pk_cols = detect_primary_keys(df)
        print("\nPrimary Key Candidates:")
        print(pk_cols if pk_cols else "None")

    print("\n==============================")
    print(" DATA QUALITY CHECK COMPLETE")
    print("==============================\n")


# Run script
if __name__ == "__main__":
    run_data_quality()
