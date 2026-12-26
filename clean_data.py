"""Clean the customer-support CSAT export.

Reads Customer_support_data.csv, standardizes names and timestamps, drops only
rows with an invalid response duration or an out-of-range CSAT score, and
writes cleaned_csat.csv. Sparse fields (city, product, price, handling time)
are kept so the ~80% of tickets that never recorded them are not discarded.
"""

from pathlib import Path
import re

import pandas as pd

# Paths are relative to the working directory (the project root).
RAW_PATH = Path("Customer_support_data.csv")
OUT_PATH = Path("cleaned_csat.csv")

# Valid survey answers on this 1–5 scale. Anything else is dropped.
CSAT_MIN = 1
CSAT_MAX = 5
# A score of 4 or 5 counts as satisfied.
SATISFIED_MIN = 4

# Low-cardinality attributes. A missing value is a real category ("not
# captured"), so we label it instead of dropping the ticket.
CATEGORICAL_COLUMNS = [
    "channel_name",
    "category",
    "sub_category",
    "customer_city",
    "product_category",
    "agent_name",
    "supervisor",
    "manager",
    "tenure_bucket",
    "agent_shift",
]

# Numeric measures that are blank on most rows. Leave NaN in place and add a
# flag so models can tell "missing" apart from a real zero.
SPARSE_NUMERIC_COLUMNS = ["item_price", "connected_handling_time"]

# Free text and identifiers. Filling these with "Unknown" would invent a
# shared remark or a fake order key, so nulls stay null.
LEAVE_NULL_COLUMNS = ["customer_remarks", "order_id", "order_date_time"]


def to_snake_case(name: str) -> str:
    """Turn a header into lowercase snake_case.

    "Issue_reported at" -> "issue_reported_at"
    "Sub-category"      -> "sub_category"
    "CSAT Score"        -> "csat_score"
    """
    text = str(name).strip()
    # Spaces and hyphens are word breaks in this file.
    text = re.sub(r"[\s\-]+", "_", text)
    # Split CamelCase leftovers such as "responseDate" if they appear.
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", text)
    text = re.sub(r"[^0-9a-zA-Z_]", "", text)
    text = re.sub(r"_+", "_", text)
    return text.lower().strip("_")


def satisfaction_rate(csat: pd.Series) -> float:
    """Share of scores that meet the satisfied threshold, ignoring nulls."""
    valid = csat.dropna()
    if valid.empty:
        return float("nan")
    return float((valid >= SATISFIED_MIN).mean())


def print_missing(missing: pd.Series) -> None:
    """Print a null-count table. Columns with zero nulls are included."""
    for column, count in missing.items():
        print(f"  {column}: {int(count):,}")


def main() -> None:
    if not RAW_PATH.exists():
        raise FileNotFoundError(f"Could not find {RAW_PATH.resolve()}")

    raw = pd.read_csv(RAW_PATH)
    rows_before = len(raw)

    # Satisfaction on the raw file, before any rows are removed.
    raw_csat = pd.to_numeric(raw["CSAT Score"], errors="coerce")
    rate_before = satisfaction_rate(raw_csat)
    missing_before = raw.isna().sum()

    # 1. Standardize every column name before the rest of the pipeline.
    cleaned = raw.copy()
    cleaned.columns = [to_snake_case(column) for column in cleaned.columns]
    duplicates = cleaned.columns[cleaned.columns.duplicated()].unique()
    if len(duplicates):
        raise ValueError(f"Snake_case rename collided on: {list(duplicates)}")

    # 2. Parse the two issue timestamps. The file uses day/month/year
    # ("01/08/2023 11:13"), so dayfirst=True is required. Unparseable
    # values become NaT and fail the duration check below.
    cleaned["issue_reported_at"] = pd.to_datetime(
        cleaned["issue_reported_at"], dayfirst=True, errors="coerce"
    )
    cleaned["issue_responded"] = pd.to_datetime(
        cleaned["issue_responded"], dayfirst=True, errors="coerce"
    )
    duration = cleaned["issue_responded"] - cleaned["issue_reported_at"]
    cleaned["response_time_mins"] = duration.dt.total_seconds() / 60.0

    cleaned["csat_score"] = pd.to_numeric(cleaned["csat_score"], errors="coerce")

    # Keep zero-minute responses (same clock minute). Drop negatives, which
    # mean the response stamp is earlier than the report stamp, and drop
    # durations we could not compute. Also drop CSAT outside 1–5.
    duration_ok = cleaned["response_time_mins"].ge(0)
    csat_ok = cleaned["csat_score"].between(CSAT_MIN, CSAT_MAX, inclusive="both")
    n_negative = int((~duration_ok).sum())
    n_bad_csat = int((~csat_ok).sum())
    n_either = int((~(duration_ok & csat_ok)).sum())

    cleaned = cleaned.loc[duration_ok & csat_ok].copy()

    # 3. Missing values.
    # Categorical attributes: one explicit label so group-bys stay complete.
    for column in CATEGORICAL_COLUMNS:
        if column not in cleaned.columns:
            continue
        cleaned[column] = cleaned[column].fillna("Unknown").astype("string")
        # Blank strings are the same problem as nulls in this export.
        cleaned.loc[cleaned[column].str.strip().eq(""), column] = "Unknown"

    # Sparse numerics stay float with NaN. Flags record that the value was
    # never captured, without throwing away the ticket.
    for column in SPARSE_NUMERIC_COLUMNS:
        cleaned[column] = pd.to_numeric(cleaned[column], errors="coerce")
        cleaned[f"{column}_missing"] = cleaned[column].isna().astype("int8")

    # 4. Binary satisfaction label used by later models and the summary.
    cleaned["is_satisfied"] = (
        cleaned["csat_score"].ge(SATISFIED_MIN).astype("int8")
    )

    rows_after = len(cleaned)
    rate_after = float(cleaned["is_satisfied"].mean()) if rows_after else float("nan")
    missing_after = cleaned.isna().sum()

    # 5. Before / after summary, then export.
    print("=== BEFORE ===")
    print(f"Rows: {rows_before:,}")
    print(f"Satisfaction rate (CSAT >= {SATISFIED_MIN}): {rate_before:.2%}")
    print("Missing values:")
    print_missing(missing_before)

    print()
    print("=== FILTER ===")
    print(f"Negative or unparseable response time: {n_negative:,}")
    print(f"CSAT outside {CSAT_MIN}–{CSAT_MAX}: {n_bad_csat:,}")
    print(f"Rows removed (either reason): {n_either:,}")
    print(
        "Rows kept despite null item_price / connected_handling_time / city: "
        f"{rows_after:,}"
    )

    print()
    print("=== AFTER ===")
    print(f"Rows: {rows_after:,}")
    print(f"Satisfaction rate (is_satisfied == 1): {rate_after:.2%}")
    print("Missing values:")
    print_missing(missing_after)
    print()
    print(
        "Left as null on purpose: "
        + ", ".join(column for column in LEAVE_NULL_COLUMNS if column in cleaned.columns)
    )

    cleaned.to_csv(OUT_PATH, index=False)
    print(f"Wrote {OUT_PATH.resolve()} ({rows_after:,} rows, {cleaned.shape[1]} columns)")


if __name__ == "__main__":
    main()
