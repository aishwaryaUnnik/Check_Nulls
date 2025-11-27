import pandas as pd
import os

# 🔧 UPDATE THIS PATH
folder_path = r"C:\Users\aishw\OneDrive\Desktop\DataQtyCheck"

CHUNK_SIZE = 100000  # safe & memory efficient


# ==================================================================
# READ CSV IN CHUNKS (safe for large files)
# ==================================================================
def read_csv_chunks(path):
    return pd.read_csv(
        path,
        chunksize=CHUNK_SIZE,
        dtype=str,
        low_memory=False,
        na_values=["", " ", "NULL", "NaN"],
        keep_default_na=True
    )


# ==================================================================
# CHECK PRIMARY KEY CANDIDATES
# ==================================================================
def find_primary_keys(df):
    candidates = []
    for col in df.columns:
        if df[col].isnull().sum() == 0 and df[col].is_unique:
            candidates.append(col)
    return candidates


# ==================================================================
# FORMAT CHECKS
# ==================================================================
def check_format(df):
    issues = []

    for col in df.columns:
        s = df[col].astype(str)

        # Non-ASCII special characters
        if s.str.contains(r"[^\x00-\x7F]", na=False).any():
            issues.append(f"{col}: contains special characters")

        # Mixed numeric + text (format inconsistency)
        numeric_like = s.str.match(r"^\d+(\.\d+)?$", na=False).sum()
        alpha_like = s.str.match(r"[A-Za-z]+", na=False).sum()

        if numeric_like > 0 and alpha_like > 0:
            issues.append(f"{col}: mixed numeric & alphabetic formats")

    return issues


# ==================================================================
# RELATIONSHIP CHECKS (lightweight)
# Find columns ending with 'ID' and see if values appear in other tables
# ==================================================================
def detect_relationships(all_data):
    relationships = []

    for file1, df1 in all_data.items():
        for col1 in df1.columns:

            # Look only for possible foreign key columns
            if not col1.lower().endswith("id"):
                continue

            for file2, df2 in all_data.items():
                if file1 == file2:
                    continue

                for col2 in df2.columns:

                    # Check overlap %
                    overlap = df1[col1].isin(df2[col2]).sum()

                    if overlap >= len(df1) * 0.20 and overlap > 0:  # 20% match
                        relationships.append({
                            "File": file1,
                            "Column": col1,
                            "Refers To File": file2,
                            "Referenced Column": col2,
                            "Overlapping Values": int(overlap)
                        })

    return relationships


# ==================================================================
# MAIN FUNCTION
# ==================================================================
def check_data_quality():
    csv_files = [f for f in os.listdir(folder_path) if f.endswith(".csv")]

    all_data_for_relationships = {}

    print("\n========================")
    print(" DATA QUALITY CHECK STARTED")
    print("========================\n")

    for file in csv_files:
        file_path = os.path.join(folder_path, file)
        print(f"\n📌 FILE: {file}\n-------------------------")

        df_sample = pd.DataFrame()
        null_counts = None
        total_duplicates = 0

        try:
            for chunk in read_csv_chunks(file_path):
                chunk = chunk.applymap(lambda x: x.strip() if isinstance(x, str) else x)

                # Count null values
                chunk_nulls = chunk.isnull().sum()
                null_counts = chunk_nulls if null_counts is None else null_counts + chunk_nulls

                # Count duplicates inside chunk
                total_duplicates += chunk.duplicated().sum()

                # Collect sample for key & relationship checks
                if len(df_sample) < 100000:
                    df_sample = pd.concat([df_sample, chunk], ignore_index=True)

        except Exception as e:
            print(f"❌ Error reading {file}: {e}")
            continue

        # Save sample for relationship detection
        all_data_for_relationships[file] = df_sample

        # Primary Key detection
        primary_keys = find_primary_keys(df_sample)

        # Format Issues
        format_issues = check_format(df_sample)

        # Print results
        print("🔹 Null Values (column-wise):")
        print(null_counts)

        print(f"\n🔹 Duplicate Rows: {total_duplicates}")

        print("\n🔹 Primary Key Candidates:")
        print(primary_keys if primary_keys else "None")

        print("\n🔹 Format Issues:")
        print(format_issues if format_issues else "None")

    # -----------------------------------------------------------
    # RELATIONSHIP ANALYSIS ACROSS TABLES
    # -----------------------------------------------------------
    print("\n========================")
    print(" RELATIONSHIP ANALYSIS")
    print("========================\n")

    relations = detect_relationships(all_data_for_relationships)

    if not relations:
        print("No relationships detected.")
    else:
        for r in relations:
            print(
                f"{r['File']}.{r['Column']}  →  {r['Refers To File']}.{r['Referenced Column']}  "
                f"({r['Overlapping Values']} matching values)"
            )


# ==================================================================
# RUN
# ==================================================================
if __name__ == "__main__":
    check_data_quality()
