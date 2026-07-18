"""Check: are null-nature clients blocked?"""
from pathlib import Path
import sys
sys.path.insert(0, "ml_pipeline")
from ml_pipeline.preprocessing.loader import load_all_csvs
from ml_pipeline.config import DATA_DIR

tables = load_all_csvs(DATA_DIR)
clients = tables["clients"]

null_nature = clients[clients["nature"].isna()]
has_nature = clients[clients["nature"].notna()]

print("=== Null nature clients ===")
total = len(null_nature)
blocked = null_nature["blocked"].sum()
not_blocked = total - blocked
print(f"Total: {total}")
print(f"Blocked: {blocked} ({100*blocked/total:.1f}%)")
print(f"Not blocked: {not_blocked} ({100*not_blocked/total:.1f}%)")

print()
print("=== Clients WITH nature (for comparison) ===")
total2 = len(has_nature)
blocked2 = has_nature["blocked"].sum()
not_blocked2 = total2 - blocked2
print(f"Total: {total2}")
print(f"Blocked: {blocked2} ({100*blocked2/total2:.1f}%)")
print(f"Not blocked: {not_blocked2} ({100*not_blocked2/total2:.1f}%)")

# Also check unique nature values
print()
print("=== Unique 'nature' values in clients table ===")
print(clients["nature"].value_counts(dropna=False).to_string())

# Check other status columns on null-nature clients
print()
print("=== Other status flags on null-nature clients ===")
if "exonhored" in clients.columns:
    exo = null_nature["exonhored"].sum()
    print(f"  exonhored: {exo} ({100*exo/total:.1f}%)")
if "annulle" in clients.columns:
    ann = null_nature["annulle"].sum()
    print(f"  annulle: {ann} ({100*ann/total:.1f}%)")
if "VALIDE" in clients.columns:
    val = null_nature["VALIDE"].sum()
    print(f"  VALIDE: {val} ({100*val/total:.1f}%)")
