# Query sample 05: Pair table joined twice (cross-franchise overlap ranked by combined revenue)

**Question pattern:** "Which highly overlapping game pairs from different franchises earn the most together?"

**Join lessons:**
- GAME_SIMILARITY_SCORES has two game keys (GAME_A_ID, GAME_B_ID); each pair is stored in one
direction only, so do not look for the reverse row.
- Sum revenue per catalog game FIRST (DISTINCT xref, GROUP BY game), then join that CTE twice,
once per side of the pair, with two aliases. This avoids double counting.
- Use the stored OVERLAP_TIER (HIGH >= 0.6, MEDIUM 0.3 to under 0.6, LOW < 0.3); never re-derive it.
- GAMES is joined twice as well, to compare each side's FRANCHISE_NAME by ID.

**Influenced by:** documentation pattern 3 (pair table); eval S07 gt_sql (GAMES joined on both sides,
HIGH tier); feedback rules Audience Comparison and Franchise Cannibalization.

```sql
WITH title_map AS (
  SELECT DISTINCT TITLE_ID, CATALOG_GAME_ID
  FROM CORTEX_SENSE_DEMO.GAME_SALES.TITLE_CODE_XREF
),
game_rev AS (
  SELECT x.CATALOG_GAME_ID AS game_id, SUM(r.INCOME) AS revenue
  FROM CORTEX_SENSE_DEMO.GAME_SALES.GAME_REVENUE r
  JOIN title_map x ON x.TITLE_ID = r.TITLE_ID
  GROUP BY 1
)
SELECT s.GAME_A_NAME, ga.FRANCHISE_NAME AS franchise_a,
       s.GAME_B_NAME, gb.FRANCHISE_NAME AS franchise_b,
       s.WEIGHTED_OVERLAP, s.OVERLAP_TIER,
       a.revenue AS game_a_revenue,
       b.revenue AS game_b_revenue,
       a.revenue + b.revenue AS combined_revenue
FROM CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_SIMILARITY_SCORES s
JOIN CORTEX_SENSE_DEMO.GAME_CATALOG.GAMES ga ON ga.GAME_ID = s.GAME_A_ID
JOIN CORTEX_SENSE_DEMO.GAME_CATALOG.GAMES gb ON gb.GAME_ID = s.GAME_B_ID
JOIN game_rev a ON a.game_id = s.GAME_A_ID
JOIN game_rev b ON b.game_id = s.GAME_B_ID
WHERE s.OVERLAP_TIER = 'HIGH'
  AND ga.FRANCHISE_NAME <> gb.FRANCHISE_NAME
ORDER BY combined_revenue DESC
LIMIT 15;
```
