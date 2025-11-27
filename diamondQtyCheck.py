import pandas as pd
import os

# 🔧 UPDATE THIS PATH
folder_path = r"C:\Users\aishw\OneDrive\Desktop\DataQtyCheck"


# ==================================================================
# SAFE CSV READER — HANDLES BROKEN SAP EXPORTS
# ==================================================================
def read_csv_safe(path):
    try:
        return pd.read_csv(
            path,
            sep=';',                 # SAP ECC / S4HANA export default
            engine='python',         # allows on_bad_lines
            dtype=str,               # force all columns as text
            na_values=["", " ", "NULL", "NaN"],
            keep_default_na=True,
            on_bad_lines='skip',     # ⛔ skip corrupted lines
            quoting=3                # csv.QUOTE_NONE — treat quotes as text
        )
    except Exception as e:
        print(f"❌ Error reading file: {e}")
        return None


# ==================================================================
# PRIMARY KEY DETECTION
# (columns with no nulls AND unique values)
# ==================================================================
def find_primary_keys(df):
    candidates = []
    for col in df.columns:
        if df[col].isnull().sum() == 0 and df[col].nunique() == len(df):
            candidates.append(col)
    return candidates


# ==================================================================
# CHECK MIXED DATA TYPES (str + numeric mixtures)
# ==================================================================
def check_mixed_types(df):
    mixed = []
    for col in df.columns:

        numeric_like = df[col].str.match(r"^\d+(\.\d+)?$", na=False).sum()
        alpha_like = df[col].str.contains(r"[A-Za-z]", na=False).sum()

        if numeric_like > 0 and alpha_like > 0:
            mixed.append(col)

    return mixed


# ==================================================================
# RELATIONSHIP DETECTION BETWEEN TABLES
# (checks if ID columns match across files)
# ==================================================================
def detect_relationships(all_samples):
    relations = []

    filenames = list(all_samples.keys())

    for i in range(len(filenames)):
        file1 = filenames[i]
        df1 = all_samples[file1]

        for col1 in df1.columns:

            # Look only for typical ID columns
            if not col1.lower().endswith(("id", "nr", "no", "key")):
                continue

            for j in range(len(filenames)):
                if i == j:
                    continue

                file2 = filenames[j]
                df2 = all_samples[file2]

                for col2 in df2.columns:

                    overlap = df1[col1].isin(df2[col2]).sum()

                    # if more than 20% values match → potential foreign key
                    if overlap > 0 and overlap >= len(df1) * 0.20:
                        relations.append({
                            "From File": file1,
                            "Column": col1,
                            "To File": file2,
                            "Referenced Column": col2,
                            "Matches": int(overlap)
                        })

    return relations


# ==================================================================
# MAIN FUNCTION
# ==================================================================
def check_data_quality():
    csv_files = [f for f in os.listdir(folder_path) if f.endswith(".csv")]

    all_samples = {}

    print("\n================================")
    print(" DATA QUALITY CHECK STARTED")
    print("================================\n")

    for file in csv_files:
        print(f"\n--- Checking file: {file} ---\n")

        file_path = os.path.join(folder_path, file)

        df = read_csv_safe(file_path)
        if df is None:
            continue

        # Store first 100k rows for relationship checks
        all_samples[file] = df.head(100000)

        # ------------------------------------------
        # NULL VALUES
        # ------------------------------------------
        try:
            nulls = df.isnull().sum()
            print("Null Values (Column-wise):")
            print(nulls)
        except Exception as e:
            print(f"Error checking null values: {e}")

        print("\n")

        # ------------------------------------------
        # DUPLICATES
        # ------------------------------------------
        try:
            dup_count = df.duplicated().sum()
            print(f"Duplicate Row Count: {dup_count}")
        except Exception as e:
            print(f"Error checking duplicates: {e}")

        print("\n")

        # ------------------------------------------
        # MIXED DATATYPES
        # ------------------------------------------
        try:
            mixed_cols = check_mixed_types(df)
            print("Columns with Mixed Datatypes:")
            print(mixed_cols if mixed_cols else "None")
        except Exception as e:
            print(f"Error checking mixed types: {e}")

        print("\n")

        # ------------------------------------------
        # PRIMARY KEY DETECTION
        # ------------------------------------------
        try:
            pk = find_primary_keys(df)
            print("Primary Key Candidates:")
            print(pk if pk else "None")
        except Exception as e:
            print(f"Error detecting primary keys: {e}")

        print("\n-----------------------------\n")

    # ==================================================================
    # RELATIONSHIP ANALYSIS ACROSS ALL FILES
    # ==================================================================
    print("\n================================")
    print(" RELATIONSHIP ANALYSIS")
    print("================================\n")

    relations = detect_relationships(all_samples)

    if not relations:
        print("No relationships detected.")
    else:
        for r in relations:
            print(
                f"{r['From File']}.{r['Column']}  →  "
                f"{r['To File']}.{r['Referenced Column']}  "
                f"(Matches: {r['Matches']})"
            )


# ==================================================================
# RUN SCRIPT
# ==================================================================
if __name__ == "__main__":
    check_data_quality()
