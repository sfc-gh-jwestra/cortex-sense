# Query sample 01: Base path from sales to catalog (revenue by developer type)

**Question pattern:** "How much revenue did indie vs studio developers earn in <year>?"

**Join lessons:**
- GAME_SALES revenue is keyed by TITLE_ID; catalog attributes are keyed by GAME_ID.
Bridge them only through SELECT DISTINCT TITLE_ID, CATALOG_GAME_ID FROM TITLE_CODE_XREF
(one xref row per title and platform, so DISTINCT stops double counting).
- Never use TITLES.CATALOG_GAME_ID (NULL for 13 mapped titles).
- LEFT JOIN and label unmapped titles 'Unmapped' so totals still match GAME_REVENUE.
- Join by ID, never by name: sales STUDIO ('Naughty Dog') and catalog DEVELOPER_NAME
('Naughty_Dog') are spelled differently. Display with REPLACE(DEVELOPER_NAME, '_', ' ').
- Sum MONTHLY_INCOME for a time window, never CUMULATIVE_INCOME.

**Influenced by:** eval T02 gt_sql (franchise revenue via xref); dashboard franchise query
(MONTHLY_REVENUE + LEFT JOIN + 'Unmapped'); revenue_guide.md section 5 (connecting sales
to the catalog); feedback rule Publisher and Studio Names; documentation pattern 1 (base path).

```sql
WITH title_map AS (
  SELECT DISTINCT TITLE_ID, CATALOG_GAME_ID
  FROM CORTEX_SENSE_DEMO.GAME_SALES.TITLE_CODE_XREF
)
SELECT
  COALESCE(IFF(g.DEVELOPER_IS_INDIE, 'Indie', 'Studio'), 'Unmapped') AS developer_type,
  COALESCE(REPLACE(g.DEVELOPER_NAME, '_', ' '), 'Unmapped')          AS developer,
  SUM(m.MONTHLY_INCOME)                                              AS income_2023,
  COUNT(DISTINCT m.TITLE_ID)                                         AS titles
FROM CORTEX_SENSE_DEMO.GAME_SALES.MONTHLY_REVENUE m
LEFT JOIN title_map x ON x.TITLE_ID = m.TITLE_ID
LEFT JOIN CORTEX_SENSE_DEMO.GAME_CATALOG.GAMES g ON g.GAME_ID = x.CATALOG_GAME_ID
WHERE YEAR(m.REVENUE_MONTH) = 2023
GROUP BY 1, 2
ORDER BY income_2023 DESC;
```
