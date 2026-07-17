/* ============================================================================
   EXTRACTION SCRIPT - VENTEPROD SCHEMA
   Purpose : Read-only extraction of data from 2020-01-01 until today
   DB      : Oracle
   Safety  : Every statement is a plain SELECT (no DML/DDL, no locks taken,
             no writes). Safe to run against a production database at any
             time. For very large tables (FACTURE, COMMANDE, MV_TERME,
             MV_AVANCE) consider running during low-traffic hours simply to
             reduce load on the server, not because the query itself is risky.

   How to use
   ----------
   - In SQLcl / SQL Developer: run the whole script, or run one block at a
     time and use "Export" on each result grid (CSV/XLSX/etc - "format of
     your choosing").
   - In SQLcl you can also auto-export every query to CSV by uncommenting
     the SET SQLFORMAT / SPOOL lines provided at the bottom of each block.
   - In SQL*Plus, prefix the script with:
         SET PAGESIZE 50000
         SET LINESIZE 32767
         SET TRIMSPOOL ON

   Date logic
   ----------
   Two bind-style substitution variables control the window; change these
   two lines only if you ever need a different range:
   ============================================================================ */

DEFINE START_DATE = '2020-01-01'
-- End bound is "today" computed dynamically (TRUNC(SYSDATE)+1, i.e. < tomorrow
-- 00:00) so the whole current day is included regardless of the time you run it.

/* ----------------------------------------------------------------------------
   Column-mapping notes (why each WHERE clause looks the way it does)
   ----------------------------------------------------------------------------
   Tables with a direct, meaningful date column -> filtered on that column:
     CLIENT (DATE_CREATION), PROJET (DATE_CREATION), COMMANDE (DATE_COMMANDE),
     FACTURE (DATE_FACTURE), COMPLEMENT (DATE_C), MV_TERME (DATEMVTERM),
     MV_AVANCE (DATEAV), BONUS_REMISE_BONUS (DATE_CACULE),
     RIST_RISTOURNE (DATE_CACULE), PROGRAMME (DU), REMISES (DU)

   Tables with year/month only (no DATE column) -> filtered on ANNEE:
     BESOIN_PREVISIONNEL

   Tables with NO date column at all, and no date on a direct parent either
   -> these are small reference/config tables, so they are extracted in full:
     BANQUE, DEPOT, NATURE_CLIENT, PRODUIT, RIST_BAREM, RIST_LIGNE_BAREM,
     ROLE_MODULES, SECTEUR_ACTIVITE, SEGMENT_ACTIVITE

   Tables with NO date column of their own, but linked to a parent that has
   one -> filtered via a join to that parent:
     RIST_CLIENT_CALCULE          -> joins RIST_RISTOURNE.DATE_CACULE
     RIST_CLIENT_CALCULE_DETAIL   -> joins RIST_CLIENT_CALCULE -> RIST_RISTOURNE
     BONUS_CLIENT_CALCULE         -> joins BONUS_REMISE_BONUS.DATE_CACULE
---------------------------------------------------------------------------- */


-- ============================================================================
-- 1. CLIENT
-- ============================================================================
SELECT *
FROM   VENTEPROD.CLIENT
WHERE  DATE_CREATION >= DATE '&START_DATE'
AND    DATE_CREATION <  TRUNC(SYSDATE) + 1;

-- ============================================================================
-- 2. PROJET
-- ============================================================================
SELECT *
FROM   VENTEPROD.PROJET
WHERE  DATE_CREATION >= DATE '&START_DATE'
AND    DATE_CREATION <  TRUNC(SYSDATE) + 1;

-- ============================================================================
-- 3. MV_TERME
-- ============================================================================
SELECT *
FROM   VENTEPROD.MV_TERME
WHERE  DATEMVTERM >= DATE '&START_DATE'
AND    DATEMVTERM <  TRUNC(SYSDATE) + 1;

-- ============================================================================
-- 4. MV_AVANCE
-- ============================================================================
SELECT *
FROM   VENTEPROD.MV_AVANCE
WHERE  DATEAV >= DATE '&START_DATE'
AND    DATEAV <  TRUNC(SYSDATE) + 1;

-- ============================================================================
-- 5. RIST_CLIENT_CALCULE  (no own date -> filtered via parent RIST_RISTOURNE)
-- ============================================================================
SELECT rcc.*
FROM   VENTEPROD.RIST_CLIENT_CALCULE rcc
JOIN   VENTEPROD.RIST_RISTOURNE rr
       ON rr.RIST_PERIODE_PK = rcc.RISTOURNE_FK
WHERE  rr.DATE_CACULE >= DATE '&START_DATE'
AND    rr.DATE_CACULE <  TRUNC(SYSDATE) + 1;

-- ============================================================================
-- 6. FACTURE
-- ============================================================================
SELECT *
FROM   VENTEPROD.FACTURE
WHERE  DATE_FACTURE >= DATE '&START_DATE'
AND    DATE_FACTURE <  TRUNC(SYSDATE) + 1;

-- ============================================================================
-- 7. BONUS_CLIENT_CALCULE  (no own date -> filtered via parent BONUS_REMISE_BONUS)
-- ============================================================================
SELECT bcc.*
FROM   VENTEPROD.BONUS_CLIENT_CALCULE bcc
JOIN   VENTEPROD.BONUS_REMISE_BONUS brb
       ON brb.RIST_REMISE_BONUS_PK = bcc.BONUS_REMISE_BONUS_FK
WHERE  brb.DATE_CACULE >= DATE '&START_DATE'
AND    brb.DATE_CACULE <  TRUNC(SYSDATE) + 1;

-- ============================================================================
-- 8. BESOIN_PREVISIONNEL  (only ANNEE/MOIS available, no DATE column)
-- ============================================================================
SELECT *
FROM   VENTEPROD.BESOIN_PREVISIONNEL
WHERE  ANNEE >= 2020;

-- ============================================================================
-- 9. COMPLEMENT
-- ============================================================================
SELECT *
FROM   VENTEPROD.COMPLEMENT
WHERE  DATE_C >= DATE '&START_DATE'
AND    DATE_C <  TRUNC(SYSDATE) + 1;

-- ============================================================================
-- 10. BANQUE  (pure reference table, no date column -> full extract)
-- ============================================================================
SELECT *
FROM   VENTEPROD.BANQUE;

-- ============================================================================
-- 11. BONUS_REMISE_BONUS
-- ============================================================================
SELECT *
FROM   VENTEPROD.BONUS_REMISE_BONUS
WHERE  DATE_CACULE >= DATE '&START_DATE'
AND    DATE_CACULE <  TRUNC(SYSDATE) + 1;

-- ============================================================================
-- 12. COMMANDE
-- ============================================================================
SELECT *
FROM   VENTEPROD.COMMANDE
WHERE  DATE_COMMANDE >= DATE '&START_DATE'
AND    DATE_COMMANDE <  TRUNC(SYSDATE) + 1;

-- ============================================================================
-- 13. DEPOT  (pure reference table, no date column -> full extract)
-- ============================================================================
SELECT *
FROM   VENTEPROD.DEPOT;

-- ============================================================================
-- 14. NATURE_CLIENT  (pure reference table, no date column -> full extract)
-- ============================================================================
SELECT *
FROM   VENTEPROD.NATURE_CLIENT;

-- ============================================================================
-- 15. PRODUIT  (pure reference table, no date column -> full extract)
-- ============================================================================
SELECT *
FROM   VENTEPROD.PRODUIT;

-- ============================================================================
-- 16. PROGRAMME  (filtered on period start date DU)
-- ============================================================================
SELECT *
FROM   VENTEPROD.PROGRAMME
WHERE  DU >= DATE '&START_DATE'
AND    DU <  TRUNC(SYSDATE) + 1;

-- ============================================================================
-- 17. REMISES  (filtered on period start date DU)
-- ============================================================================
SELECT *
FROM   VENTEPROD.REMISES
WHERE  DU >= DATE '&START_DATE'
AND    DU <  TRUNC(SYSDATE) + 1;

-- ============================================================================
-- 18. RIST_BAREM  (pure reference table, no date column -> full extract)
-- ============================================================================
SELECT *
FROM   VENTEPROD.RIST_BAREM;

-- ============================================================================
-- 19. RIST_CLIENT_CALCULE_DETAIL
--     (no own date -> filtered via RIST_CLIENT_CALCULE -> RIST_RISTOURNE)
-- ============================================================================
SELECT rccd.*
FROM   VENTEPROD.RIST_CLIENT_CALCULE_DETAIL rccd
JOIN   VENTEPROD.RIST_CLIENT_CALCULE rcc
       ON rcc.PK_RIST_CALCULE_ID = rccd.RIST_CLIENT_CALC_FK
JOIN   VENTEPROD.RIST_RISTOURNE rr
       ON rr.RIST_PERIODE_PK = rcc.RISTOURNE_FK
WHERE  rr.DATE_CACULE >= DATE '&START_DATE'
AND    rr.DATE_CACULE <  TRUNC(SYSDATE) + 1;

-- ============================================================================
-- 20. RIST_LIGNE_BAREM  (pure reference table, no date column -> full extract)
-- ============================================================================
SELECT *
FROM   VENTEPROD.RIST_LIGNE_BAREM;

-- ============================================================================
-- 21. RIST_RISTOURNE
-- ============================================================================
SELECT *
FROM   VENTEPROD.RIST_RISTOURNE
WHERE  DATE_CACULE >= DATE '&START_DATE'
AND    DATE_CACULE <  TRUNC(SYSDATE) + 1;

-- ============================================================================
-- 22. ROLE_MODULES  (pure reference/config table, no date column -> full extract)
-- ============================================================================
SELECT *
FROM   VENTEPROD.ROLE_MODULES;

-- ============================================================================
-- 23. SECTEUR_ACTIVITE  (pure reference table, no date column -> full extract)
-- ============================================================================
SELECT *
FROM   VENTEPROD.SECTEUR_ACTIVITE;

-- ============================================================================
-- 24. SEGMENT_ACTIVITE  (pure reference table, no date column -> full extract)
-- ============================================================================
SELECT *
FROM   VENTEPROD.SEGMENT_ACTIVITE;

/* ============================================================================
   OPTIONAL: automatic CSV export per table via SQLcl
   Duplicate this pattern around any of the SELECTs above if you want each
   result set written straight to its own CSV file instead of viewing it
   in the console/grid:

     SET SQLFORMAT csv
     SPOOL client_2020_today.csv
     SELECT * FROM VENTEPROD.CLIENT WHERE DATE_CREATION >= DATE '2020-01-01' ...;
     SPOOL OFF
   ============================================================================ */