# Revenue Types and How They're Calculated

All revenue in this project lives in `CORTEX_SENSE_DEMO.GAME_SALES`. There are three independent revenue streams. **Total company revenue is their sum: $230,527,280 gross**, all time, through 2026-10-08.

| Stream | What the business sells | Gross revenue | Share | Data from |
|---|---|---|---|---|
| **Hardware** | Consoles, controllers, VR headsets | $175,660,811 | 76.2% | 2000-03-04 |
| **Subscriptions** | Recurring membership plans | $35,634,617 | 15.5% | 2010-06-29 |
| **Digital game sales** | Games, DLC and in-game purchases | $19,231,852 | 8.3% | 2005-03-22 |
| **Total company revenue** | | **$230,527,280** | 100% | |

Hardware is three-quarters of the business; game sales are under a tenth. Questions about "revenue" need to be clear about which of these they mean.

## 1. Hardware revenue

**Business meaning:** money from selling physical devices to customers.

- **Source:** `HARDWARE_SALES_TRANSACTIONS` (one row per sale), with `HARDWARE_PRODUCTS` for product details.
- **Calculation:** `SUM(GROSS_REVENUE)`. Each row is `QUANTITY × UNIT_PRICE`, the realized price, which can differ from the product's `LIST_PRICE`.
- **Breakdowns:**

  | Product type | Gross revenue |
  |---|---|
  | Console | $160,459,732 |
  | Controller | $12,101,149 |
  | VR headset | $3,099,930 |

  Also by `REGION` (on the sale), `MANUFACTURER` and `PRODUCT_NAME` (on the product), or by buyer via `BUYER_ID` → `CUSTOMER_ACCOUNTS`.
- **Not available:** no net or cost figure, and hardware sales aren't tied to a game title.

## 2. Subscription revenue

**Business meaning:** recurring membership charges for a subscription plan.

- **Source:** `SUBSCRIPTION_CHARGES` (one row per billing charge), with `SUBSCRIPTION_PLANS` for plan details.
- **Calculation:** `SUM(GROSS_REVENUE)`, by `CHARGE_TIMESTAMP` for when the money was charged. `BILLING_PERIOD_START` / `BILLING_PERIOD_END` give the period each charge covers.
- **Breakdowns:**

  | Plan tier | Gross revenue |
  |---|---|
  | Legacy | $15,585,060 |
  | Essential | $9,186,206 |
  | Extra | $6,272,739 |
  | Premium | $4,590,612 |

  Also by `PLAN_NAME` or `BILLING_CYCLE`, or per subscriber via `SUBSCRIBER_ID`. Paying subscribers = `COUNT(DISTINCT SUBSCRIBER_ID)`. Average revenue per subscriber (ARPS) = revenue ÷ paying subscribers.
- **Not available:** subscription revenue can't be tied to a game title (`SUBSCRIPTION_PLANS.GAME_ID` is empty for every plan), and there's no net figure.

## 3. Digital game revenue

**Business meaning:** money from selling games and in-game content: base games, DLC and microtransactions.

- **Source:** `DIGITAL_PRODUCT_TRANSACTIONS` (one row per purchase), with `DIGITAL_PRODUCTS` and `REVENUE_TYPES` for product details.
- **Calculation:**
  - **Gross:** `SUM(GROSS_REVENUE)` = $19,231,852.
  - **Net developer revenue:** `SUM(NET_DEVELOPER_REVENUE)` = $19,119,345. This is gross minus platform commission ($112,507). It's the only stream with a net figure.
- **Breakdowns:**

  | Monetization type (`REVENUE_TYPES.MONETIZATION_TYPE` via the product) | Gross revenue |
  |---|---|
  | Base game, digital | $8,907,143 |
  | Base game, physical | $7,881,148 |
  | DLC | $1,077,516 |
  | Cosmetic microtransaction | $486,671 |
  | Loot box | $402,513 |
  | Consumable microtransaction | $188,130 |
  | Battle pass | $150,389 |
  | Virtual currency | $138,341 |

  Also by platform (`PLATFORM_ID` → `PLATFORMS`), by title, or by title code (PlayStation only).
- **Getting the title:** take it from `DIGITAL_PRODUCTS.TITLE_ID`, not `DIGITAL_PRODUCT_TRANSACTIONS.TITLE_ID`, which is empty for 10% of revenue ($1.92M). See [Digital revenue by title vs. by title code](#digital-revenue-by-title-vs-by-title-code).

### Pre-built digital revenue tables

These are all the **same digital revenue**, pre-aggregated. They're convenient for title-level and trend questions, but they are not separate revenue.

`MONTHLY_REVENUE` is modeled in `SV_GAME_SALES` (metric `TOTAL_MONTHLY_INCOME`, with `REVENUE_SOURCE` described as the monetization type), along with `TITLES.RELEASE_DATE_PARSED` for date math. The verified query **"What is digital revenue in the launch month, early life and tail?"** shows the lifecycle split: launch month $6,209,694, early life (months 1-5) $6,927,415, tail (month 6+) $6,094,744.

| Table | Grain | Use for |
|---|---|---|
| `MONTHLY_REVENUE` | Title × month × revenue source | Monthly trends; `REVENUE_SOURCE` holds the monetization type (same values and totals as above), not a lifecycle phase. Sum `MONTHLY_INCOME`, never `CUMULATIVE_INCOME`. For launch or tail phases, use months since `TITLES.RELEASE_DATE` (a `YYYYMMDD` string; month 0 = launch). |
| `QUARTERLY_REVENUE` | Title × year × quarter | Quarterly and year-over-year trends |
| `GAME_REVENUE` | Title | Lifetime game revenue (`INCOME`); equals digital gross for every title |
| `VW_PLATFORM_EXCLUSIVITY` | Title × exclusive platform | Revenue of exclusive titles (count each title once) |

`VW_PLATFORM_REVENUE_SUMMARY` is different: it pre-aggregates **all three streams**, one row per month and `CATEGORY_GROUP` (`HARDWARE`, `SUBSCRIPTION`, `DIGITAL`). Its `GROSS_REVENUE` sums to the full **$230,527,279** company total (hardware $175,660,811, subscriptions $35,634,617, digital $19,231,852). Its `PLATFORM_REVENUE` is the platform's share: for `DIGITAL` it is the platform commission ($112,507), for `HARDWARE` and `SUBSCRIPTION` it equals gross. Use it for monthly revenue mix; never add it to any stream or to the transaction tables, which it already contains.

## Calculating total company revenue

Sum **each stream separately**, then add the three totals:

```sql
SELECT 'Hardware' AS stream, SUM(gross_revenue) AS gross_revenue
FROM CORTEX_SENSE_DEMO.GAME_SALES.HARDWARE_SALES_TRANSACTIONS
UNION ALL
SELECT 'Subscriptions', SUM(gross_revenue)
FROM CORTEX_SENSE_DEMO.GAME_SALES.SUBSCRIPTION_CHARGES
UNION ALL
SELECT 'Digital game sales', SUM(gross_revenue)
FROM CORTEX_SENSE_DEMO.GAME_SALES.DIGITAL_PRODUCT_TRANSACTIONS;
```

`SV_GAME_SALES` has this as the metric **`TOTAL_GROSS_REVENUE`** (a view-level metric that adds `HARDWARE_GROSS_REVENUE`, `SUBSCRIPTION_GROSS_REVENUE` and `DIGITAL_GROSS_REVENUE`, each aggregated on its own table) and as the verified query **"What is total company revenue by revenue stream?"**, which also returns each stream's share. The verified query **"What is total spend per customer across digital, hardware and subscriptions?"** gives the same $230.53M total, split by customer instead.

### Rules for getting it right

- **Never add the pre-built tables to the total.** `MONTHLY_REVENUE`, `QUARTERLY_REVENUE`, `GAME_REVENUE` and `VW_PLATFORM_EXCLUSIVITY` repeat the digital stream; adding any of them double-counts $19.2M. `VW_PLATFORM_REVENUE_SUMMARY` already contains all three streams, so adding it doubles the whole total.
- **Never join the three transaction tables together** before summing. Joining them (for example through customers) multiplies rows and inflates the total; aggregate each first.
- **Total company revenue is gross.** Only digital has a net figure. A "net" total could only be digital net + hardware gross + subscription gross, and must be labelled that way.
- **Use each stream's own date** for a period: `SALE_TIMESTAMP` (hardware), `CHARGE_TIMESTAMP` (subscriptions), `TRANSACTION_TIMESTAMP` (digital). For example, 2025 revenue was hardware $10,411,935, subscriptions $4,961,465 and digital $956,229, a total of $16,329,629.
- **Streams start in different years** (hardware 2000, digital 2005, subscriptions 2010), so all-time totals cover different spans of history per stream.

## Which revenue to use

| Question | Use |
|---|---|
| Total company revenue / revenue mix | All three streams, summed separately |
| Game, title, franchise or publisher revenue | Digital (`GAME_REVENUE` or digital transactions), mapped to the catalog via `TITLE_CODE_XREF` |
| Revenue by genre | Digital (`GAME_REVENUE`), mapped to catalog genres; see [Genre revenue](#genre-revenue) |
| Revenue by monetization model (DLC, loot boxes, ...) | Digital, via `DIGITAL_PRODUCTS` → `REVENUE_TYPES` |
| Console / device sales | Hardware |
| Membership revenue, ARPS, plan tiers | Subscriptions |
| Revenue per customer | All three streams per customer, summed separately |
| Net revenue | Digital only |

## Digital revenue by title vs. by title code

`semantic_views/SV_GAME_SALES.yaml` has two verified queries that look similar but answer different business questions:

1. **"What is digital revenue by title?"** (onboarding question): how much each game earned.
2. **"What is digital revenue by title code?"**: how much each PlayStation product listing earned.

On amounts, the title query returns all **$19.23M** of digital revenue. The title-code query returns **$18.63M (96.9%)**.

### How a sale gets its title

Both queries take a transaction's title from its **product**: `DIGITAL_TRANSACTIONS → DIGITAL_PRODUCTS → TITLES`.

`DIGITAL_PRODUCT_TRANSACTIONS.TITLE_ID` is NULL on 53,444 transactions ($1.92M, 10% of revenue), but `DIGITAL_PRODUCTS.TITLE_ID` is always populated, and the two agree on every transaction where both exist. Joining on the transaction's own `TITLE_ID` would leave that $1.92M without a title, so the semantic view has no direct transaction-to-title relationship, and its custom instructions tell Cortex Analyst to use the product path.

### Business standpoint

| | **By title** | **By title code** |
|---|---|---|
| Question it answers | How much did each game earn? | How much did each PlayStation product listing earn? |
| Unit | One row per game (87 titles) | One row per code, i.e. per title on one platform (e.g. `CUSA87843` = PS4) |
| Typical users | Executives, portfolio and franchise reviews, budgeting | Platform partnerships, storefront operations, reconciling against platform payout reports, PS4 vs PS5 performance |
| Includes | Every digital sale | Only sales on a platform where the title has a code |

### Amount returned

| Revenue | Amount | % | By title | By title code |
|---|---|---|---|---|
| Sales that match a title code | $18,628,366 | 96.9% | ✓ | ✓ |
| Title has codes, but not for this platform (Switch, PC, Xbox) | $373,687 | 1.9% | ✓ | — |
| Title has no codes at all | $229,800 | 1.2% | ✓ | — |
| **Total** | **$19,231,852** | | **$19.23M** | **$18.63M** |

The difference is **$603K (3.1%)**. `TITLE_CODE_XREF` only holds PlayStation codes (PS2 to PS5), so Switch, PC and Xbox sales can never match one, and two titles have no codes at all.

### Example: MLB The Show 21

| Platform | Code | Gross revenue |
|---|---|---|
| PlayStation 4 | `CUSA87843` | $85,315 |
| PlayStation 5 | `PPSA97236` | $45,519 |
| Xbox Series X\|S | none | $12,602 |
| Xbox One | none | $6,565 |

- **By title:** one row for MLB The Show 21, at **$150,001**.
- **By title code:** two rows, $85,315 (PS4) and $45,519 (PS5), for **$130,834**. The $19,167 of Xbox revenue doesn't appear, because those sales have no code.

### What this means for users

- **Totals:** never use the title-code query to answer "what did we earn". It leaves out non-PlayStation sales.
- **Platform comparisons:** it is the right query for "how did the PS5 version compare to the PS4 version", and for matching revenue to a PlayStation product code.
- **Non-PlayStation revenue:** the title-code query will never show it. For a full platform split including Xbox, PC and Switch, use digital revenue by title and platform (`DIGITAL_TRANSACTIONS` joined to `SALES_PLATFORMS`, title via `DIGITAL_PRODUCTS`), with no xref involved.

## Genre revenue

**Business meaning:** how much the games in each genre have earned. Genres live in the catalog (`CORTEX_SENSE_DEMO.GAME_CATALOG`) and revenue lives in sales (`CORTEX_SENSE_DEMO.GAME_SALES`), so answering it means connecting the two systems. The method below comes from the "genre revenue" and "total gross revenue" feedback rules in [`scripts/record_feedback.py`](../scripts/record_feedback.py).

### Which revenue counts

Only revenue from selling games and in-game content counts, which is the lifetime digital revenue each title earned (`GAME_REVENUE.INCOME`). Console sales and subscription fees aren't recorded against any particular game, so there is no way to say which genre they belong to. That's why genre revenue is always digital only (about $19.23M in total), and why total company revenue ($230.5M) is never broken down by genre.

### Connecting a sale to a catalog game

The sales system and the catalog give the same game different IDs: a **title** (`TITLE_ID`) in sales, and a **game** (`GAME_ID`) in the catalog. The bridge between them is `TITLE_CODE_XREF`, the list of PlayStation Store product codes. Each code records which sales title it belongs to and which catalog game that is.

A game sold on both PS4 and PS5 has two codes, and so two rows in the list. Joining revenue to the list directly would count that game's revenue twice, once per code. So first reduce the list to one row per title (`SELECT DISTINCT TITLE_ID, CATALOG_GAME_ID`), then join.

`TITLES` also has a `CATALOG_GAME_ID` column, but it's empty for 13 titles that do have a catalog game, so their revenue would silently drop out. Always go through the product-code list instead.

### What makes a game belong to a genre

Each genre is defined by a rule: a short list of conditions about a game's attributes, such as its point of view, mechanics, gameplay, narrative structure, setting or number of players. The rules are in `GENRE_RULES`. For example, `Gore` requires three conditions, one of which is a grotesque setting such as a zombie or monster invasion.

A classification procedure checks every game against every genre rule and records the outcome in `GAME_GENRE_CLASSIFICATION`, with one of these **match statuses**:

| Match status | Meaning | Counts as being in the genre? |
|---|---|---|
| **FULL** | The game meets every condition of the genre's rule. | Yes |
| **PARTIAL** | The game meets some of the conditions but not all. | No |
| **NONE** | The game meets none of the conditions. | No |
| **UNEVALUABLE** | The game's data is missing for the conditions, so it couldn't be checked (one case in the data). | No |

Take God of War (2018). It is a FULL match for `ActionRPG`, `DynamicAdventure` and `FantasyExploration`. It is only a PARTIAL match for `Gore`: it meets 2 of the 3 conditions but lacks the grotesque setting. And it is PARTIAL for `Metroidvania`: it meets 3 of 4, but its camera isn't isometric. A partial match means "resembles the genre", not "is in the genre", so only FULL matches count. Most games are partial matches for many genres (1,150 partial matches across 90 games), so counting them would assign almost every game to almost every genre.

80 of the 90 catalog games have at least one FULL match, and a game averages about three. Ten games with revenue have no FULL match for any genre.

### Detailed genres and top-level genres

Genres form a four-level tree, from the single root `Genre` down to the most specific genres:

| Level | Genres | Examples |
|---|---|---|
| 1, top level | 9 | Action, Adventure, Horror, RPG, Strategic, Simulator, MultiplayerAvailable, LiveService, Other |
| 2 | 27 | ActionRPG, DynamicAdventure, Shooter, Gore, Explorative, Survival |
| 3 | 9 | TPS, FPS, Soulslike, FantasyExploration, BattleRoyale |

For example, the path to `FantasyExploration` is Genre › Adventure › Explorative › FantasyExploration.

- **Detailed genres** are the specific genres a game fully matches, at level 2 or 3: `GAME_GENRE_CLASSIFICATION` with `MATCH_STATUS = 'FULL'`. This is the default for "revenue by genre".
- **Top-level genres** answer broad questions ("Action vs. Adventure"). A game doesn't match a top-level genre directly; it belongs to one through its detailed genres. **Rolling up** means following each fully matched genre up the tree to its parents and counting the game in each of them. God of War (2018) rolls up to Action (through ActionRPG and DynamicAdventure) and to Adventure (through FantasyExploration, via Explorative). `VW_GAME_GENRE_ROLLUP` does this. It lists every game with every genre it reaches, and `ROLLUP_DEPTH` is the level, so `ROLLUP_DEPTH = 1` keeps just the top-level genres. A game counts once per genre even if several of its detailed genres lead there: God of War is in Action once, not twice.

### What to report

- **Revenue and number of games per genre.** Show how many distinct games each genre's revenue comes from (`COUNT(DISTINCT GAME_ID)`), so a genre carried by one hit can be told apart from a genre with broad success.
- **Revenue that doesn't fit a genre.** Keep it visible instead of dropping it, so the figures still reconcile to digital revenue:
  - **No full genre match:** games in the catalog that fully match no genre (10 games, about $2.8M).
  - **Unmapped:** titles that have sales but no catalog game at all (2 titles, about $230K), so they have no genre information.
- **The genres of a single game:** list only the genres it fully matches. For God of War (2018) that's ActionRPG, DynamicAdventure and FantasyExploration, not Gore or Metroidvania.

```sql
WITH title_map AS (
  SELECT DISTINCT TITLE_ID, CATALOG_GAME_ID FROM CORTEX_SENSE_DEMO.GAME_SALES.TITLE_CODE_XREF),
genres AS (
  SELECT DISTINCT GAME_ID, GENRE FROM CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_GENRE_CLASSIFICATION
  WHERE MATCH_STATUS = 'FULL')
SELECT COALESCE(g.GENRE, IFF(m.CATALOG_GAME_ID IS NULL, 'Unmapped', 'No full genre match')) AS genre,
       SUM(r.INCOME) AS revenue,
       COUNT(DISTINCT m.CATALOG_GAME_ID) AS games
FROM CORTEX_SENSE_DEMO.GAME_SALES.GAME_REVENUE r
LEFT JOIN title_map m ON m.TITLE_ID = r.TITLE_ID
LEFT JOIN genres g ON g.GAME_ID = m.CATALOG_GAME_ID
GROUP BY 1
ORDER BY revenue DESC;
```

For top-level genres, replace the `genres` CTE with `SELECT DISTINCT GAME_ID, ROLLUP_GENRE AS GENRE FROM CORTEX_SENSE_DEMO.GAME_CATALOG.VW_GAME_GENRE_ROLLUP WHERE ROLLUP_DEPTH = 1`.

### Genre totals overlap

A game belongs to several genres, about 3.2 fully matched genres on average. Its full revenue counts in every genre it belongs to. So genre totals overlap: never sum them, and never present them as shares of total revenue. Say so whenever genre revenue is shown.

| Detailed genre (`MATCH_STATUS = 'FULL'`) | Revenue | Games |
|---|---|---|
| ActionRPG | $13,238,693 | 42 |
| DynamicAdventure | $12,432,453 | 33 |
| Shooter | $6,404,260 | 27 |
| TPS | $6,201,260 | 18 |
| Gore | $6,080,640 | 11 |
| No full genre match | $2,812,500 | 10 |
| Unmapped | $229,800 | 2 titles |

The detailed genres together add up to $61.8M, 3.2 times the $19.23M of digital revenue, which is why they must not be summed.

### Detailed vs. top-level genres

The two levels give different answers to "which genres earn the most":

| Top-level genre (`ROLLUP_DEPTH = 1`) | Revenue | Games |
|---|---|---|
| Action | $14,412,692 | 64 |
| Horror | $6,080,640 | 11 |
| MultiplayerAvailable | $3,938,360 | 30 |
| Adventure | $3,662,374 | 11 |
| Strategic | $2,008,400 | 18 |

Use detailed genres unless the question asks for broad or top-level genres. The demo question "What are the top 5 genres by lifetime revenue?" expects the detailed list (ActionRPG to Gore). An answer that uses the top-level list instead (Action, Horror, ...) is scored as wrong.

## Source

Figures are from `CORTEX_SENSE_DEMO.GAME_SALES`, queried on 2026-10-22. The title vs. title-code figures are gross revenue from `DIGITAL_PRODUCT_TRANSACTIONS`, with titles taken from `DIGITAL_PRODUCTS` and reconciled against `TITLE_CODE_XREF`, `PLATFORMS` and `TITLES` on 2026-10-28. Genre revenue figures are from `GAME_REVENUE`, `TITLE_CODE_XREF`, `GAME_GENRE_CLASSIFICATION` and `VW_GAME_GENRE_ROLLUP`, queried on 2026-12-15.
