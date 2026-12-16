# Query sample 02: One-to-many genre join (top-level genre revenue per year)

**Question pattern:** "Which broad genres earned the most revenue each year?"

**Join lessons:**
- Map sales to catalog with the DISTINCT xref, then join CATALOG_GAME_ID straight to the genre table.
- A game has many genre rows. Use fully matched genres only: MATCH_STATUS = 'FULL'
(GAME_GENRE_CLASSIFICATION), or the pre-filtered VW_GAME_GENRE_ROLLUP for broad genres
(ROLLUP_DEPTH = 1 is top level).
- Each game's full revenue counts once in EVERY genre it belongs to, so genre totals add up
to more than total revenue. Compare genres with each other; never show them as shares
of the total, and always report COUNT(DISTINCT GAME_ID).
- LEFT JOIN the xref, then report revenue that never reaches a genre as its own rows ('Unmapped' for titles with no
  catalog game, 'No full genre match' for games with no fully matched genre) so nothing is dropped silently.

**Influenced by:** eval S01 gt_sql (detailed genres, lifetime); dashboard GENRE_LEVELS and the
top-5-genres-by-year query; revenue_guide.md section 6 (revenue by genre); rule_checks _genre_full_match;
documentation pattern 2.

```sql
WITH title_map AS (
  SELECT DISTINCT TITLE_ID, CATALOG_GAME_ID
  FROM CORTEX_SENSE_DEMO.GAME_SALES.TITLE_CODE_XREF
),
rev AS (
  SELECT YEAR(m.REVENUE_MONTH) AS revenue_year, m.TITLE_ID, x.CATALOG_GAME_ID,
         SUM(m.MONTHLY_INCOME) AS income
  FROM CORTEX_SENSE_DEMO.GAME_SALES.MONTHLY_REVENUE m
  LEFT JOIN title_map x ON x.TITLE_ID = m.TITLE_ID
  GROUP BY 1, 2, 3
),
genre_rev AS (
  SELECT r.revenue_year, gg.ROLLUP_GENRE AS genre,
         SUM(r.income) AS income, COUNT(DISTINCT gg.GAME_ID) AS games
  FROM rev r
  JOIN CORTEX_SENSE_DEMO.GAME_CATALOG.VW_GAME_GENRE_ROLLUP gg
    ON gg.GAME_ID = r.CATALOG_GAME_ID AND gg.ROLLUP_DEPTH = 1
  GROUP BY 1, 2
),
ranked AS (
  SELECT revenue_year, genre, income, games,
         RANK() OVER (PARTITION BY revenue_year ORDER BY income DESC) AS genre_rank
  FROM genre_rev
),
not_in_a_genre AS (  -- revenue the genre ranking cannot show; report it, never drop it
  SELECT r.revenue_year,
         IFF(r.CATALOG_GAME_ID IS NULL, 'Unmapped', 'No full genre match') AS genre,
         SUM(r.income) AS income, COUNT(DISTINCT r.TITLE_ID) AS games, NULL AS genre_rank
  FROM rev r
  WHERE r.CATALOG_GAME_ID IS NULL
     OR NOT EXISTS (SELECT 1 FROM CORTEX_SENSE_DEMO.GAME_CATALOG.VW_GAME_GENRE_ROLLUP g
                    WHERE g.GAME_ID = r.CATALOG_GAME_ID AND g.ROLLUP_DEPTH = 1)
  GROUP BY 1, 2
)
SELECT revenue_year, genre, income, games, genre_rank FROM ranked WHERE genre_rank <= 3
UNION ALL
SELECT revenue_year, genre, income, games, genre_rank FROM not_in_a_genre
ORDER BY revenue_year, genre_rank NULLS LAST;
-- Genre totals overlap: a game in several genres contributes its full revenue to each one.
```
