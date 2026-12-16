# How to calculate revenue: a guide for game sales and catalog questions

This guide explains how revenue is recorded in `CORTEX_SENSE_DEMO.GAME_SALES`, which revenue to use for which question, and how to combine revenue with game attributes from `CORTEX_SENSE_DEMO.GAME_CATALOG` (franchise, developer, publisher, genre, engine, monetization model). It describes methods and rules only. Run the queries to get the figures; never quote figures from memory.

## 1. The three revenue streams

The company earns money in three independent ways. Each has its own transaction table, its own date column and its own amount column.

| Stream | What the business sells | Source table | Amount | Date | Tied to a game? |
|---|---|---|---|---|---|
| Hardware | Consoles, controllers, VR headsets | `HARDWARE_SALES_TRANSACTIONS` (product details in `HARDWARE_PRODUCTS`) | `GROSS_REVENUE` | `SALE_TIMESTAMP` | No |
| Subscriptions | Recurring membership plans | `SUBSCRIPTION_CHARGES` (plan details in `SUBSCRIPTION_PLANS`) | `GROSS_REVENUE` | `CHARGE_TIMESTAMP` | No (`SUBSCRIPTION_PLANS.GAME_ID` is empty) |
| Digital game sales | Games, DLC and in-game purchases | `DIGITAL_PRODUCT_TRANSACTIONS` (product details in `DIGITAL_PRODUCTS`, `REVENUE_TYPES`) | `GROSS_REVENUE`, and `NET_DEVELOPER_REVENUE` | `TRANSACTION_TIMESTAMP` | Yes |

All three are gross figures. Only digital sales also have a net figure: `NET_DEVELOPER_REVENUE` is gross minus the platform commission. The streams start in different years, so all-time totals cover different spans of history for each.

## 2. Total company revenue

Total company revenue (also called total gross revenue or total company gross revenue) is hardware + subscriptions + digital, **each summed on its own table first**, then added together. `SV_GAME_SALES` models it as the metric `TOTAL_GROSS_REVENUE`.

```sql
SELECT 'Hardware' AS stream, SUM(GROSS_REVENUE) AS gross_revenue FROM CORTEX_SENSE_DEMO.GAME_SALES.HARDWARE_SALES_TRANSACTIONS
UNION ALL
SELECT 'Subscriptions', SUM(GROSS_REVENUE) FROM CORTEX_SENSE_DEMO.GAME_SALES.SUBSCRIPTION_CHARGES
UNION ALL
SELECT 'Digital game sales', SUM(GROSS_REVENUE) FROM CORTEX_SENSE_DEMO.GAME_SALES.DIGITAL_PRODUCT_TRANSACTIONS;
```

Rules:

- **It's a company-wide figure only.** Hardware sales and subscription charges can't be attributed to a game, so total company revenue is **never** broken down by title, genre, franchise, developer or publisher. Any per-game breakdown uses digital revenue (section 4) and must say that it excludes hardware and subscriptions.
- **Never join the three transaction tables together** before summing (for example through customers). Joining multiplies rows and inflates the total. Aggregate each stream first, then combine. The same applies to revenue per customer.
- **For a period, filter each stream by its own date column.**
- **A "net" company total doesn't exist.** At most it would be digital net + hardware gross + subscription gross, and it must be labelled that way.

## 3. Pre-built revenue tables: the same digital revenue, not extra revenue

These tables repeat the **digital** stream, pre-aggregated. They're convenient, but they aren't additional revenue. **Never add any of them to the digital transactions, to each other, or to total company revenue**, because that double counts.

| Table | Grain | Use it for |
|---|---|---|
| `GAME_REVENUE` | One row per title | Lifetime revenue per game (`INCOME`, digital gross) |
| `MONTHLY_REVENUE` | Title × month × monetization type | Monthly trends and lifecycle phases (section 7) |
| `QUARTERLY_REVENUE` | Title × year × quarter | Quarterly and year-over-year trends (section 8) |
| `VW_PLATFORM_EXCLUSIVITY` | Title × exclusive platform | Revenue of exclusive titles (section 9) |

`VW_PLATFORM_REVENUE_SUMMARY` is different: it pre-aggregates **all three** streams by month and stream group (`HARDWARE`, `SUBSCRIPTION`, `DIGITAL`). Use it for the monthly revenue mix, and never add it to anything, because it already contains everything.

## 4. Revenue for a game

"Game revenue", "lifetime revenue", "earnings by game" and "income" all mean **lifetime digital gross revenue per title**: `GAME_REVENUE.INCOME`. It excludes hardware and subscriptions.

**Getting a transaction's title.** Take it from the product: `DIGITAL_PRODUCT_TRANSACTIONS` → `DIGITAL_PRODUCTS` → `TITLES`, using `DIGITAL_PRODUCTS.TITLE_ID`. The transaction's own `TITLE_ID` is empty for part of the revenue. The product's is always filled in and agrees wherever both exist.

**"Top revenue earners"** means a simple ranked list: titles ordered by `INCOME` descending, top 5 unless the user asks for another number. Don't apply a top-quartile or percentile cutoff unless the user asks for one.

**By title vs. by title code.** A title code is a PlayStation Store product listing: one title on one PlayStation platform. Revenue by title code covers only sales that match a PlayStation code, so it leaves out other platforms and titles without codes. Use it for PlayStation platform comparisons (for example, a game's PS4 vs. PS5 versions) or for matching platform payout reports. **Never use it as a game's total revenue.** When joining revenue to title codes, join on both title and platform (`PLATFORMS.PLATFORM_CODE`), never on the title alone.

## 5. Connecting sales to the catalog

Sales and the catalog are separate systems that give the same game different IDs. Sales uses a **title** (`TITLE_ID`); the catalog uses a **game** (`GAME_ID`). Revenue lives in sales, and attributes such as franchise, developer, publisher, genre and engine live in the catalog. So every "revenue by <attribute>" question has to bridge the two.

**The only reliable bridge is the title-code list, `GAME_SALES.TITLE_CODE_XREF`.** Each PlayStation code records its sales title (`TITLE_ID`) and its catalog game (`CATALOG_GAME_ID`).

- **Make it one row per title first.** A game released on several PlayStation platforms has one code per platform, so it appears several times. Joining revenue straight to the list counts that game's revenue once per code. Always reduce it first:

  ```sql
  SELECT DISTINCT TITLE_ID, CATALOG_GAME_ID FROM CORTEX_SENSE_DEMO.GAME_SALES.TITLE_CODE_XREF
  ```

- **Don't use `TITLES.CATALOG_GAME_ID`.** It looks like the link, but it's empty for some titles that do have a catalog game, so their revenue silently disappears.
- **Keep unmapped titles.** A few titles with sales have no catalog game at all. Use a LEFT JOIN and report them as `'Unmapped'`, so the breakdown still adds up to the revenue total.
- **Join by ID, never by name.** The two systems spell names differently. The publisher is `PUBLISHER_LABEL = 'SIE'` in sales and `PUBLISHER_NAME = 'Sony Interactive Entertainment'` in the catalog. Studio names use spaces in `TITLES.STUDIO` and underscores in `GAMES.DEVELOPER_NAME`. Display developer names with `REPLACE(DEVELOPER_NAME, '_', ' ')`.

**Revenue by franchise, publisher, developer, or indie vs. studio:** map titles through the distinct title-code list, join `CATALOG_GAME_ID = GAMES.GAME_ID`, and group by `GAMES.FRANCHISE_NAME`, `PUBLISHER_NAME`, `DEVELOPER_NAME` or `DEVELOPER_IS_INDIE`.

```sql
WITH title_map AS (
  SELECT DISTINCT TITLE_ID, CATALOG_GAME_ID FROM CORTEX_SENSE_DEMO.GAME_SALES.TITLE_CODE_XREF)
SELECT COALESCE(g.FRANCHISE_NAME, 'Unmapped') AS franchise,
       SUM(r.INCOME) AS revenue,
       COUNT(DISTINCT r.TITLE_ID) AS titles
FROM CORTEX_SENSE_DEMO.GAME_SALES.GAME_REVENUE r
LEFT JOIN title_map m ON m.TITLE_ID = r.TITLE_ID
LEFT JOIN CORTEX_SENSE_DEMO.GAME_CATALOG.GAMES g ON g.GAME_ID = m.CATALOG_GAME_ID
GROUP BY 1
ORDER BY revenue DESC;
```

**Revenue by engine:** the same bridge, then `GAME_CATALOG.GAME_ENGINES` → `ENGINES` on `ENGINE_ID`, grouped by `ENGINE_NAME`. Sum revenue to one row per game before joining any table that has several rows per game, so a game's revenue isn't repeated per row.

## 6. Revenue by genre

Genre revenue is lifetime digital revenue (`GAME_REVENUE.INCOME`) grouped by the catalog genres of each game, connected through the distinct title-code list (section 5).

### What makes a game belong to a genre

Each genre is defined by a rule: a short list of conditions about a game's attributes, such as its point of view, mechanics, gameplay, narrative structure, setting or number of players (`GAME_CATALOG.GENRE_RULES`). A classification process checks every game against every genre rule and records the outcome in `GAME_CATALOG.GAME_GENRE_CLASSIFICATION`, with a **match status**:

| Match status | Meaning | Is the game in the genre? |
|---|---|---|
| `FULL` | The game meets every condition of the genre's rule. | **Yes** |
| `PARTIAL` | The game meets some of the conditions but not all. | No |
| `NONE` | The game meets none of the conditions. | No |
| `UNEVALUABLE` | The game's data needed to check the conditions is missing. | No |

**Only FULL matches count as genre membership.** A partial match means the game resembles the genre, not that it belongs to it. Most games partially match many genres, so counting partial matches would put almost every game in almost every genre.

### Detailed genres and top-level genres

Genres form a tree: a single root, then a small set of broad **top-level genres** (such as Action, Adventure, RPG, Horror, Strategic), then more specific genres beneath them, in some branches two levels deep. `GAME_CATALOG.VW_GENRE_HIERARCHY` shows the tree, with each genre's parent, depth and path.

- **Detailed genres** are the specific genres a game fully matches: `GAME_GENRE_CLASSIFICATION` with `MATCH_STATUS = 'FULL'`. **This is the default** for "revenue by genre", "top genres" or "which genres earn the most".
- **Top-level genres** answer broad questions, such as "Action vs. Adventure", or a question that names a broad genre. A game doesn't match a top-level genre directly; it belongs to one through its detailed genres. **Rolling up** means following each fully matched genre up the tree to its parent genres and counting the game in each of them. `GAME_CATALOG.VW_GAME_GENRE_ROLLUP` does this: one row per game and genre it reaches, where `ROLLUP_DEPTH = 1` is the top level. A game counts once per genre, even if several of its detailed genres lead to the same parent.

Use top-level genres only when the question asks for broad or top-level genres; otherwise use detailed genres. The two levels give different rankings.

```sql
WITH title_map AS (
  SELECT DISTINCT TITLE_ID, CATALOG_GAME_ID FROM CORTEX_SENSE_DEMO.GAME_SALES.TITLE_CODE_XREF),
genres AS (   -- detailed genres
  SELECT DISTINCT GAME_ID, GENRE FROM CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_GENRE_CLASSIFICATION
  WHERE MATCH_STATUS = 'FULL')
  -- top-level genres instead:
  -- SELECT DISTINCT GAME_ID, ROLLUP_GENRE AS GENRE FROM CORTEX_SENSE_DEMO.GAME_CATALOG.VW_GAME_GENRE_ROLLUP WHERE ROLLUP_DEPTH = 1
SELECT COALESCE(g.GENRE, IFF(m.CATALOG_GAME_ID IS NULL, 'Unmapped', 'No full genre match')) AS genre,
       SUM(r.INCOME) AS revenue,
       COUNT(DISTINCT m.CATALOG_GAME_ID) AS games
FROM CORTEX_SENSE_DEMO.GAME_SALES.GAME_REVENUE r
LEFT JOIN title_map m ON m.TITLE_ID = r.TITLE_ID
LEFT JOIN genres g ON g.GAME_ID = m.CATALOG_GAME_ID
GROUP BY 1
ORDER BY revenue DESC;
```

### Reporting genre revenue

- **Genre totals overlap.** A game usually fully matches several genres, and its full revenue counts in every one of them. So genre totals add up to more than total revenue. Never sum them, never present them as shares or percentages of total revenue, and **say so whenever genre revenue is shown.**
- **Report the number of games per genre** (`COUNT(DISTINCT GAME_ID)`), so a genre carried by one hit can be told apart from one with broad success.
- **Keep revenue that doesn't fit a genre**, instead of dropping it:
  - `'No full genre match'`: catalog games that fully match no genre.
  - `'Unmapped'`: titles with sales but no catalog game, which therefore have no genre information.
- **A single game's genres** are its fully matched genres only.

## 7. Monthly revenue and lifecycle phases

Use `MONTHLY_REVENUE` (modeled in `SV_GAME_SALES`, metric `TOTAL_MONTHLY_INCOME`). It is the same digital revenue as the transactions, pre-aggregated by month; never add the two together.

- **Sum `MONTHLY_INCOME`** for a period. Never sum `CUMULATIVE_INCOME`, which is a running total per title.
- **`REVENUE_SOURCE` is the monetization type** (base game, DLC, microtransactions, loot boxes, battle pass, virtual currency). It is **not** a lifecycle phase, and there are no "launch" or "tail" values in it.
- **Derive lifecycle phases from months since release.** Count months from the title's release month (`TITLES.RELEASE_DATE` is a `YYYYMMDD` string; `SV_GAME_SALES` exposes it parsed as `RELEASE_DATE_PARSED`) to `REVENUE_MONTH`: month 0 is the launch month, months 1 to 5 are early life, and month 6 onward is the tail.

## 8. Quarterly and year-over-year revenue

Use `QUARTERLY_REVENUE`, a rollup of monthly revenue by `REVENUE_YEAR` and `REVENUE_QUARTER` (1 to 4).

- For quarterly trends, group by `REVENUE_YEAR, REVENUE_QUARTER`.
- **Year over year** compares the **same quarter** across years (for example, Q1 this year vs. Q1 last year), not consecutive quarters.

## 9. Revenue from exclusive titles

Use `VW_PLATFORM_EXCLUSIVITY` filtered to `IS_CURRENTLY_EXCLUSIVE = TRUE`. It already carries each title's lifetime `INCOME`, so no join to `GAME_REVENUE` is needed. A title can have several exclusivity rows (one per exclusive platform), so **count each title's income once**: reduce to one row per `TITLE_ID` before summing. Never use `SUM(DISTINCT INCOME)`, which merges different titles that happen to have equal income.

## 10. Revenue by monetization model

"Monetization model" means the business models **tagged on each title**: premium, DLC, microtransactions, loot boxes, battle pass, subscription. The tags are in `GAME_SALES.GAME_MONETIZATION` (title to model) and `GAME_SALES.MONETIZATION_TYPES` (model names).

- Join `GAME_MONETIZATION` → `MONETIZATION_TYPES` on `MONETIZATION_ID`, then → `GAME_REVENUE` on `TITLE_ID`. Report `SUM(INCOME)` and `COUNT(DISTINCT TITLE_ID)` per `MONETIZATION_NAME`.
- **Don't** answer this from `DIGITAL_PRODUCT_TRANSACTIONS`, `DIGITAL_PRODUCTS` or `REVENUE_TYPES.MONETIZATION_TYPE`. Those classify individual purchases (what was bought), not the title's business models.
- **Totals overlap.** A title can use several models, so its full lifetime income counts under each one. Never sum the models or show them as shares of total revenue, and say that they overlap.

Revenue **by purchase type** (how much came from DLC purchases, loot box purchases, and so on) is a different question. For that, use `DIGITAL_PRODUCT_TRANSACTIONS` → `DIGITAL_PRODUCTS` → `REVENUE_TYPES.MONETIZATION_TYPE`, or `MONTHLY_REVENUE.REVENUE_SOURCE`.

## 11. Which revenue to use

| Question | Use |
|---|---|
| Total company revenue, revenue mix by stream | All three streams, each summed separately (section 2) |
| Revenue of a game, title, franchise, publisher, developer, engine | Digital: `GAME_REVENUE.INCOME`, mapped to the catalog through the distinct title-code list (sections 4 and 5) |
| Revenue by genre | Digital, fully matched detailed genres by default; top-level genres via roll-up only when asked (section 6) |
| Revenue by monetization model | Title tags in `GAME_MONETIZATION` (section 10) |
| Revenue by purchase type (DLC, loot box, ...) | Digital transactions via `REVENUE_TYPES`, or `MONTHLY_REVENUE.REVENUE_SOURCE` |
| Monthly trends, launch vs. tail | `MONTHLY_REVENUE` (section 7) |
| Quarterly trends, year over year | `QUARTERLY_REVENUE` (section 8) |
| Exclusive titles | `VW_PLATFORM_EXCLUSIVITY`, each title counted once (section 9) |
| Console and device sales | Hardware |
| Membership revenue, plan tiers, revenue per subscriber | Subscriptions |
| Revenue per customer | All three streams per customer, each aggregated before joining |
| Net revenue | Digital only |
| PlayStation platform comparison, payout reconciliation | Digital revenue by title code (section 4) |

## 12. Checklist before answering a revenue question

1. Is the question about the company (all streams) or about games (digital only)? If it's about games, say that hardware and subscriptions are excluded.
2. Is a pre-built table being added to transactions or to another pre-built table? Don't.
3. Is the catalog involved? Go through `SELECT DISTINCT TITLE_ID, CATALOG_GAME_ID FROM TITLE_CODE_XREF`, never `TITLES.CATALOG_GAME_ID`, and keep `'Unmapped'`.
4. Does one game appear in several groups (genres, monetization models)? Then the totals overlap: don't sum them, don't show shares, and say so.
5. Is anything dropped silently? Report `'Unmapped'` and `'No full genre match'` rows.
