"""Main Streamlit app — navigation and landing page."""

import streamlit as st

st.set_page_config(
    page_title="GICA — Pipeline IA Commerciale",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Navigation
page = st.sidebar.radio(
    "Navigation",
    ["Vue d'ensemble", "Prévision des revenus", "Segments clients", "Recommandations de remises"],
)

st.sidebar.markdown("---")
st.sidebar.markdown("**Données du dernier passage**")
st.sidebar.caption("Vérifiez outputs/ pour l'horodatage du dernier passage")

if page == "Vue d'ensemble":
    st.title("🏭 GICA Ciment — Tableau de bord IA Commerciale")
    st.markdown("""
    ### 📖 Comment utiliser ce site

    Ce tableau de bord est organisé en quatre pages, toutes accessibles depuis la barre latérale :

    1. **📈 Prévision des revenus** — la prévision des revenus sur 3 mois par forme
       de livraison (SAC, VRAC, CLINKER) avec intervalles de confiance autour de la
       prédiction du modèle d'ensemble. Utilisez les onglets pour changer de forme
       de livraison, développez **Voir les données brutes** pour le tableau complet,
       et utilisez **Télécharger le CSV des prévisions** pour exporter les chiffres.

    2. **👥 Segments clients** — comment la base clients est répartie entre
       catégories de valeur (Platinum → Bronze) et clusters comportementaux.
       Filtrez par catégorie ou cluster pour explorer un sous-ensemble, et lisez
       les cartes KPI pour les chiffres clés.

    3. **💰 Recommandations de remises** — le taux de remise suggéré par client
       ainsi que la fourchette autorisée. Filtrez par catégorie de valeur et
       utilisez les graphiques pour voir comment les remises sont réparties sur
       la base clients.

    4. **Vue d'ensemble** — cette page.

    Chaque page de données se termine par un bouton **Télécharger** pour exporter
    le CSV sous-jacent, afin que les chiffres puissent être réutilisés en dehors
    du tableau de bord.

    ---

    ### 🛠 Méthodologie

    Ce tableau de bord est la dernière étape d'un pipeline d'apprentissage
    automatique en six étapes qui transforme les données commerciales brutes en
    trois vues analytiques :

    1. **Collecte des données** — les enregistrements commerciaux (clients,
       commandes, factures, projets) sont extraits de la base de données Oracle de
       GICA selon un calendrier. L'extraction incrémentale ne récupère que les
       nouvelles lignes ; une ré-extraction complète est disponible lors d'un
       premier démarrage.

    2. **Nettoyage** — les valeurs manquantes sont comblées et les valeurs
       aberrantes sont plafonnées, avec un rapport de qualité de données produit à
       chaque exécution.

    3. **Ingénierie des caractéristiques** — les tables nettoyées sont agrégées
       dans un feature store : profils clients, historique des remises et séries
       temporelles mensuelles.

    4. **Prévision des revenus** — un modèle **Prophet** (tendance +
       saisonnalité) est combiné à un régresseur **XGBoost** dans un ensemble
       adaptatif qui prédit trois mois de revenus, par forme de livraison, avec
       intervalles de confiance.

    5. **Segmentation clients** — les clients sont notés avec **RFM** (récence,
       fréquence, valeur monétaire) en catégories de valeur (Platinum → Bronze),
       puis regroupés en clusters comportementaux avec **K-Means**.

    6. **Recommandation de remises** — un modèle en deux étapes (régresseur
       **XGBoost** plus optimisation sous contraintes de bornes) suggère un taux
       de remise par client, limité à des bornes réalistes par catégorie.

    Les résultats de chaque étape sont écrits dans `outputs/` et servis à ce site,
    c'est pourquoi le tableau de bord reflète toujours la dernière exécution du
    pipeline.
    """)
elif page == "Prévision des revenus":
    import dashboard.pages.forecast as forecast_page
    forecast_page.show()
elif page == "Segments clients":
    import dashboard.pages.segments as segments_page
    segments_page.show()
elif page == "Recommandations de remises":
    import dashboard.pages.discounts as discounts_page
    discounts_page.show()
