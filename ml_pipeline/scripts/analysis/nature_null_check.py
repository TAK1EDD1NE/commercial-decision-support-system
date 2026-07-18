"""Quick check: do null-nature clients appear anywhere?"""
from pathlib import Path
import sys
sys.path.insert(0, "ml_pipeline")
from ml_pipeline.preprocessing.loader import load_all_csvs
from ml_pipeline.config import DATA_DIR

tables = load_all_csvs(DATA_DIR)
clients = tables["clients"]

null_nature = clients[clients["nature"].isna()]
print(f"Clients with null nature: {len(null_nature)} out of {len(clients)}")

# Tables that likely have a client_id or CLIENT_ID column
tables_to_check = [
    ("factures",    "client_id"),
    ("commandes",   None),   # no direct client_id, check via projet_id -> projets
    ("projets",     "CLIENT_ID"),
    ("remises",     None),
    ("ristournes",  None),
]

# Check tables with direct client_id columns
print()
print("Appearance in other tables:")
for tname, cid_col in tables_to_check:
    df = tables.get(tname)
    if df is None or df.empty:
        print(f"  {tname}: table not found")
        continue

    if cid_col is None:
        print(f"  {tname}: no client_id column (skipped)")
        continue

    if cid_col not in df.columns:
        print(f"  {tname}: column '{cid_col}' not found")
        continue

    match = null_nature[null_nature["client_id"].isin(df[cid_col])]
    print(f"  {tname}.{cid_col}: {len(match)} clients with null nature appear")

# Also check commandes via projet_id -> projets -> CLIENT_ID
commandes = tables.get("commandes")
projets = tables.get("projets")
if commandes is not None and projets is not None and "projet_id" in commandes.columns and "CLIENT_ID" in projets.columns:
    cmd_client_ids = commandes.merge(projets[["PROJET_ID", "CLIENT_ID"]],
                                     left_on="projet_id", right_on="PROJET_ID",
                                     how="left")["CLIENT_ID"].dropna().unique()
    cmd_client_ids = set(int(x) for x in cmd_client_ids)
    match = null_nature[null_nature["client_id"].isin(cmd_client_ids)]
    print(f"  commandes (via projet->client): {len(match)} clients with null nature appear")

# Show activity of non-null nature clients for comparison
has_nature = clients[clients["nature"].notna()]
factures = tables["factures"]
projets = tables["projets"]

nat_with_projets = has_nature[has_nature["client_id"].isin(projets["CLIENT_ID"])]
nat_with_factures = has_nature[has_nature["client_id"].isin(factures["client_id"])]
nat_with_both = nat_with_projets[nat_with_projets["client_id"].isin(factures["client_id"])]
nat_neither = has_nature[
    ~has_nature["client_id"].isin(projets["CLIENT_ID"]) &
    ~has_nature["client_id"].isin(factures["client_id"])
]

print()
print("Comparison: clients WITH a valid nature:")
print(f"  With projects: {len(nat_with_projets)} / {len(has_nature)}")
print(f"  With invoices: {len(nat_with_factures)} / {len(has_nature)}")
print(f"  With both:     {len(nat_with_both)} / {len(has_nature)}")
print(f"  With neither:  {len(nat_neither)} / {len(has_nature)}")
