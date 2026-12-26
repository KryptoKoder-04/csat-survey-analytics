import sqlite3
import pandas as pd

conn = sqlite3.connect("csat.db")
df = pd.read_csv("cleaned_csat.csv")
df.to_sql("csat_tickets", conn, if_exists="replace", index=False)

with open("queries.sql", "r", encoding="utf-8") as f:
    queries = [q.strip() for q in f.read().split(";") if q.strip()]

for i, query in enumerate(queries, 1):
    print(f"\n=== QUERY {i} ===")
    print(pd.read_sql_query(query, conn).to_string(index=False))

conn.close()
