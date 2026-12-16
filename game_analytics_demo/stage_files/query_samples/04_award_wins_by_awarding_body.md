# Query sample 04: Reduce to game grain before joining a many-per-game table (awards)

**Question pattern:** "Which awarding bodies' winners earn the most revenue per game?"

**Join lessons:**
- Build one row per catalog game with its revenue first (DISTINCT xref, then GROUP BY game).
- GAME_AWARDS has many rows per game (several awards and years). Joining it before aggregating
repeats a game's revenue once per award. Reduce awards to DISTINCT (GAME_ID, AWARDING_BODY) first.
- Wins only: WON_OR_NOMINATED = 'won'. Nominations are not wins.
- A game that won at two bodies counts under both bodies; totals overlap across bodies.
- Never SUM(DISTINCT income) to hide duplicates; fix the grain instead.

**Influenced by:** eval S02 gt_sql (winners vs never-won, via DISTINCT winners CTE); feedback rules
Awards and Breakout Hit Prediction; rule_checks _sum_distinct_income.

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
),
winners AS (
  SELECT DISTINCT ga.GAME_ID, a.AWARDING_BODY
  FROM CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_AWARDS ga
  JOIN CORTEX_SENSE_DEMO.GAME_CATALOG.AWARDS a ON a.AWARD_ID = ga.AWARD_ID
  WHERE ga.WON_OR_NOMINATED = 'won'
)
SELECT w.AWARDING_BODY,
       COUNT(*)                AS winning_games,
       SUM(gr.income)          AS total_income,
       AVG(gr.income)          AS avg_income_per_game
FROM winners w
JOIN game_rev gr ON gr.game_id = w.GAME_ID
GROUP BY 1
ORDER BY avg_income_per_game DESC;
```
