"""
Script simple pour calculer le revenu total par année et le total général
à partir du fichier factures.csv.

Utilise MONTANT_TTC comme montant de revenu.
Les factures annulées (ANNULLE = 1) sont exclues du calcul.
"""

import csv
from collections import defaultdict
from datetime import datetime

# Lecture
with open(r"Data\factures.csv", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f, delimiter=";")

    revenue_par_annee = defaultdict(float)
    total_global = 0.0
    nb_factures = 0
    nb_exclues = 0

    for row in reader:
        # Ignorer les factures annulées
        if row["ANNULLE"].strip() == "1":
            nb_exclues += 1
            continue

        # Extraire l'année depuis DATE_FACTURE ("2016-01-14 00:00:00.000")
        date_str = row["DATE_FACTURE"].strip()
        annee = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S.%f").year

        # Lire le montant TTC (gérer les chaînes vides)
        montant_str = row["MONTANT_TTC"].strip()
        montant = float(montant_str) if montant_str else 0.0

        revenue_par_annee[annee] += montant
        total_global += montant
        nb_factures += 1

# Affichage
print("=" * 50)
print("REVENU TOTAL PAR ANNÉE (MONTANT TTC)")
print("=" * 50)

for annee in sorted(revenue_par_annee):
    print(f"  {annee} : {revenue_par_annee[annee]:>15,.2f} DA")

print("-" * 50)
print(f"  TOTAL GÉNÉRAL : {total_global:>15,.2f} DA")
print("=" * 50)
print(f"\nFactures incluses : {nb_factures}")
print(f"Factures annulées (exclues) : {nb_exclues}")
