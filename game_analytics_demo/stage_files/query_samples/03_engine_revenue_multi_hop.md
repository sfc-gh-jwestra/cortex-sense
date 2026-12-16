# Query sample 03: Multi-hop catalog join (average revenue per game by engine)

**Question pattern:** "Do games on custom engine forks earn more per game than standard builds?"

**Join lessons:**
- After the DISTINCT xref, chain catalog tables on GAME_ID: GAME_ENGINES -> ENGINES (ENGINE_ID).
- Engine data exists (GAME_ENGINES, ENGINES); never say it is unavailable.
- Sum revenue to game grain first, so a game's income is not repeated if it has several engine rows.
- Average per game = SUM(income) / COUNT(DISTINCT game), computed after the one-row-per-game step.

**Influenced by:** eval S04 gt_sql (top 5 engines by lifetime revenue); feedback rule Engine Revenue.

```sql
WITH title_map AS (
  SELECT DISTINCT TITLE_ID, CATALOG_GAME_ID
  FROM CORTEX_SENSE_DEMO.GAME_SALES.TITLE_CODE_XREF
),
game_rev AS (
  SELECT x.CATALOG_GAME_ID AS game_id, SUM(r.INCOME) AS income
  FROM CORTEX_SENSE_DEMO.GAME_SALES.GAME_REVENUE r
  JOIN title_map x ON x.TITLE_ID = r.TITLE_ID
  GROUP BY 1
)
SELECT e.ENGINE_NAME,
       ge.CUSTOM_FORK,
       COUNT(DISTINCT gr.game_id)                      AS games,
       SUM(gr.income)                                  AS total_income,
       SUM(gr.income) / COUNT(DISTINCT gr.game_id)     AS avg_income_per_game
FROM game_rev gr
JOIN CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_ENGINES ge ON ge.GAME_ID = gr.game_id
JOIN CORTEX_SENSE_DEMO.GAME_CATALOG.ENGINES e ON e.ENGINE_ID = ge.ENGINE_ID
GROUP BY 1, 2
ORDER BY avg_income_per_game DESC;
```
