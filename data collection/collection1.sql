/* ============================================================================
   EXTRACTION SCRIPT v3 - MODELING-READY, PSEUDONYMOUS
   Purpose : Feed 3 models - revenue prediction, client segmentation,
             discount recommendation.
   DB      : Oracle
   Safety  : Read-only SELECTs only.

   Names are NOT extracted at all (no RAISON, no GERANT, no lookup table -
   they aren't needed by any of the 3 models). Every table below carries
   CLIENT_ID / CODE as the join key only, plus contact/identity PII
   (ADRESSE, EMAIL, TEL, FAX, MOB, RIB, NIF, NIS, RC, NUMPI, ART) is
   excluded throughout since none of it feeds the models.
   ============================================================================ */

DEFINE START_DATE = '2020-01-01'


/* ============================================================================
   MODELING EXTRACTION (pseudonymous: CLIENT_ID / CODE only, no names)
   ============================================================================ */

-- ----------------------------------------------------------------------------
-- B1. CLIENT (attributes only - segmentation + revenue features)
-- ----------------------------------------------------------------------------
SELECT
    ID              AS CLIENT_ID,
    CODE,
    NATURE,
    SECTEUR_ACTIVITE,
    DATE_CREATION,
    SOLDE_TERME,
    SOLDE_AVANCE,
    BLOCKED,
    EXONHORED
FROM   VENTEPROD.CLIENT
WHERE  DATE_CREATION >= DATE '&START_DATE'
AND    DATE_CREATION <  TRUNC(SYSDATE) + 1;

-- ----------------------------------------------------------------------------
-- B2. PROJET (segmentation + revenue: volumes, targets, activity segment)
-- ----------------------------------------------------------------------------
SELECT
    PROJET_ID,
    CLIENT_ID,
    SEGMENT_ACTIVITE,
    WILAYA,
    DATE_CREATION,
    DATE_DEBUT,
    DATE_FIN,
    DELAIS,
    MONTANT,
    BESOIN_EXPRIME,
    BESOIN_ACCORDE,
    TOT_QT_PROGRAMMEE,
    TOT_QT_LIVREE,
    BESOIN_EXPRIME_CLINKER,
    BESOIN_ACCORDE_CLINKER,
    TOT_QT_PROGRAMMEE_CLINKER,
    TOT_QT_LIVREE_CLINKER,
    RISTOURNE,
    BLOQUED,
    VALIDE
FROM   VENTEPROD.PROJET
WHERE  DATE_CREATION >= DATE '&START_DATE'
AND    DATE_CREATION <  TRUNC(SYSDATE) + 1;

-- ----------------------------------------------------------------------------
-- B3. COMMANDE (revenue: ordered vs delivered quantities over time)
-- ----------------------------------------------------------------------------
SELECT
    COMMANDE_ID,
    PROJET_ID,
    PRODUIT_ID,
    PROGRAMME_ID,
    DATE_COMMANDE,
    MODE_PAIEMENT,
    QT_SAC,
    QT_VRAC,
    QT_SACL,
    QT_VRACL,
    QT_CLINKER,
    QT_CLINKERL
FROM   VENTEPROD.COMMANDE
WHERE  DATE_COMMANDE >= DATE '&START_DATE'
AND    DATE_COMMANDE <  TRUNC(SYSDATE) + 1;

-- ----------------------------------------------------------------------------
-- B4. FACTURE (revenue: the core transactional/billing signal)
-- ----------------------------------------------------------------------------
SELECT
    FACTURE_ID,
    CLIENT_ID,
    COMMANDE_ID,
    DATE_FACTURE,
    TYPE_FACTURE,
    MODE_PAIEMENT,
    NATURE_PAIEMENT,
    ANNULLE,
    QT_SAC,
    QT_VRAC,
    QT_CLINKER,
    MONTANT,
    MONTANT_TVA,
    MONTANT_TTC,
    MONTANT_TIMBRE,
    MONTANT_REMISE,
    PU,
    FACT_RISTOURNE,
    FACT_BONUS
FROM   VENTEPROD.FACTURE
WHERE  DATE_FACTURE >= DATE '&START_DATE'
AND    DATE_FACTURE <  TRUNC(SYSDATE) + 1;

-- ----------------------------------------------------------------------------
-- B5. PRODUIT (reference - price/discount base, no date column, full extract)
-- ----------------------------------------------------------------------------
SELECT
    PRODUIT_ID,
    CODE,
    DESIGNATION,
    PU,
    REMISE
FROM   VENTEPROD.PRODUIT;

-- ----------------------------------------------------------------------------
-- B6. PROGRAMME (revenue: supply/cadence context)
-- ----------------------------------------------------------------------------
SELECT
    PROGRAMME_ID,
    ANNEE,
    MOIS,
    DU,
    AU,
    DEPOT,
    CADENCE_SAC,
    CADENCE_VRAC,
    CADENCE_CLINKER,
    TOT_SAC_PROG,
    TOT_SAC_LIV,
    TOT_VRAC_PROG,
    TOT_VRAC_LIV,
    TOT_CLINKER_PROG,
    TOT_CLINKER_LIV
FROM   VENTEPROD.PROGRAMME
WHERE  DU >= DATE '&START_DATE'
AND    DU <  TRUNC(SYSDATE) + 1;

-- ----------------------------------------------------------------------------
-- B7. REMISES (discount recommendation: standard discount rules)
-- ----------------------------------------------------------------------------
SELECT
    REMISE_ID_PK,
    PRODUIT_FK,
    SECTEUR_ACTIVITE_FK,
    DU,
    AU,
    POURCENT,
    ORDRE,
    VALIDE
FROM   VENTEPROD.REMISES
WHERE  DU >= DATE '&START_DATE'
AND    DU <  TRUNC(SYSDATE) + 1;

-- ----------------------------------------------------------------------------
-- B8. RIST_RISTOURNE (discount recommendation: rebate periods/rules)
-- ----------------------------------------------------------------------------
SELECT
    RIST_PERIODE_PK,
    PRODUIT_FK,
    SECTEUR_ACTIVITE_FK,
    BAREM_FK,
    ANNEE,
    MOIS,
    DATE_CACULE,
    CUMUL_MOIS,
    VALIDE
FROM   VENTEPROD.RIST_RISTOURNE
WHERE  DATE_CACULE >= DATE '&START_DATE'
AND    DATE_CACULE <  TRUNC(SYSDATE) + 1;

-- ----------------------------------------------------------------------------
-- B9. RIST_BAREM (reference - rebate scale definitions, full extract)
-- ----------------------------------------------------------------------------
SELECT
    RIST_BAREM_ID,
    DESIGNATION
FROM   VENTEPROD.RIST_BAREM;

-- ----------------------------------------------------------------------------
-- B10. RIST_LIGNE_BAREM (reference - rebate scale tiers, full extract)
-- ----------------------------------------------------------------------------
SELECT
    RIST_BAREM_PK,
    RIST_BAREM_FK,
    QT_CUMUL,
    TAUX_MOYEN
FROM   VENTEPROD.RIST_LIGNE_BAREM;

-- ----------------------------------------------------------------------------
-- B11. RIST_CLIENT_CALCULE (discount recommendation: per-client rebate calc)
-- ----------------------------------------------------------------------------
SELECT
    rcc.PK_RIST_CALCULE_ID,
    rcc.CLIENT_ID_FK                AS CLIENT_ID,
    rcc.RISTOURNE_FK,
    rcc.PRODUIT_ID_FK,
    rcc.QT_CUMUL_ANTERIEUR,
    rcc.QT_REALISE,
    rcc.QT_SOUMISE_REST,
    rcc.QT_RIST_CUMUL,
    rcc.TAUX_MOY,
    rcc.PU,
    rcc.VAL_HT_CUMULEE
FROM   VENTEPROD.RIST_CLIENT_CALCULE rcc
JOIN   VENTEPROD.RIST_RISTOURNE rr
       ON rr.RIST_PERIODE_PK = rcc.RISTOURNE_FK
WHERE  rr.DATE_CACULE >= DATE '&START_DATE'
AND    rr.DATE_CACULE <  TRUNC(SYSDATE) + 1;

-- ----------------------------------------------------------------------------
-- B12. RIST_CLIENT_CALCULE_DETAIL (discount recommendation: rebate tiers hit)
-- ----------------------------------------------------------------------------
SELECT
    rccd.RIST_CLIENT_CALC_DET_ID,
    rccd.RIST_CLIENT_CALC_FK,
    rccd.NUM_ORDRE,
    rccd.QT_PALIER,
    rccd.QT_CUMULE,
    rccd.QT_RIST_PALIER,
    rccd.QT_RIST_CUMULE,
    rccd.TAUX,
    rccd.PU,
    rccd.MONTANT_HT_PALIER,
    rccd.MONTANT_HT_CUMULE,
    rccd.MONTANT_RIST_PALIER,
    rccd.MONTANT_RIST_CUMUL
FROM   VENTEPROD.RIST_CLIENT_CALCULE_DETAIL rccd
JOIN   VENTEPROD.RIST_CLIENT_CALCULE rcc
       ON rcc.PK_RIST_CALCULE_ID = rccd.RIST_CLIENT_CALC_FK
JOIN   VENTEPROD.RIST_RISTOURNE rr
       ON rr.RIST_PERIODE_PK = rcc.RISTOURNE_FK
WHERE  rr.DATE_CACULE >= DATE '&START_DATE'
AND    rr.DATE_CACULE <  TRUNC(SYSDATE) + 1;

-- ----------------------------------------------------------------------------
-- B13. BONUS_REMISE_BONUS (discount recommendation: bonus thresholds/rules)
-- ----------------------------------------------------------------------------
SELECT
    RIST_REMISE_BONUS_PK,
    ANNEE,
    MOIS,
    DATE_CACULE,
    SEUIL,
    TAUX,
    VALIDE
FROM   VENTEPROD.BONUS_REMISE_BONUS
WHERE  DATE_CACULE >= DATE '&START_DATE'
AND    DATE_CACULE <  TRUNC(SYSDATE) + 1;

-- ----------------------------------------------------------------------------
-- B14. BONUS_CLIENT_CALCULE (discount recommendation: per-client bonus calc)
-- ----------------------------------------------------------------------------
SELECT
    bcc.BONUS_CLIENT_CALCULE_PK,
    bcc.CLIENT_ID_FK                AS CLIENT_ID,
    bcc.BONUS_REMISE_BONUS_FK,
    bcc.PU,
    bcc.QT_BONUS_CUMULE,
    bcc.QT_REALISE,
    bcc.QT_SOUMISE_REST,
    bcc.VAL_HT_BONUS_CUMULE,
    bcc.VAL_HT_REALISE,
    bcc.VAL_TTC_REALISE
FROM   VENTEPROD.BONUS_CLIENT_CALCULE bcc
JOIN   VENTEPROD.BONUS_REMISE_BONUS brb
       ON brb.RIST_REMISE_BONUS_PK = bcc.BONUS_REMISE_BONUS_FK
WHERE  brb.DATE_CACULE >= DATE '&START_DATE'
AND    brb.DATE_CACULE <  TRUNC(SYSDATE) + 1;

-- ----------------------------------------------------------------------------
-- B15. NATURE_CLIENT (reference - label lookup, full extract)
-- ----------------------------------------------------------------------------
SELECT
    NATURE_CLIENT_ID,
    CODE,
    DESIGNATION
FROM   VENTEPROD.NATURE_CLIENT;

-- ----------------------------------------------------------------------------
-- B16. SECTEUR_ACTIVITE (reference - label lookup, full extract)
-- ----------------------------------------------------------------------------
SELECT
    SECTEUR_ACTIVITE_ID,
    CODE,
    DESIGNATION,
    DESIGNATIONGICA
FROM   VENTEPROD.SECTEUR_ACTIVITE;

-- ----------------------------------------------------------------------------
-- B17. SEGMENT_ACTIVITE (reference - label lookup, full extract)
-- ----------------------------------------------------------------------------
SELECT
    SEGMENT_ACTIVITE_ID,
    CODE,
    DESIGNATION,
    DESIGNATIONGICA
FROM   VENTEPROD.SEGMENT_ACTIVITE;

/* ============================================================================
   Tables from the original v1 script that are dropped from the modeling
   extraction entirely (not relevant to revenue / segmentation / discount
   models): BANQUE, DEPOT, COMPLEMENT, MV_TERME, MV_AVANCE, BESOIN_PREVISIONNEL,
   ROLE_MODULES. Say the word if you want any of these added back for a
   specific feature idea (e.g. MV_AVANCE/MV_TERME for a payment-behavior
   feature in the discount model).
   ============================================================================ */