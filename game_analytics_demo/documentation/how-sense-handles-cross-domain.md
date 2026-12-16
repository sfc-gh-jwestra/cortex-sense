
# How Cortex Sense Handles Cross-Domain Questions

## Cross-domain in this demo is Cortex Sense only

Many questions in this demo need both domains: revenue lives in `GAME_SALES` (keyed by `TITLE_ID`), while genre, franchise, developer, awards and similarity live in `GAME_CATALOG` (keyed by `GAME_ID`). Joining them correctly takes knowledge that neither schema carries on its own.

The demo deliberately gives that knowledge to one place only, Cortex Sense:

- **No semantic view spans both domains.** `SV_GAME_SALES` is the only semantic view, and it models `GAME_SALES` alone. It has no relationship to `GAME_CATALOG`, so Cortex Analyst can't answer a catalog-level revenue question through it.
- **No governed ontology connects them.** The demo builds no Business Ontology or other shared model that maps sales titles to catalog games. The only concepts that link the two domains are the ones Cortex Sense builds inside its own context from the sources below.
- **Cortex Sense supplies the cross-domain knowledge.** The context `GAME_ANALYTICS_CTX` gets the joins and business rules from two kinds of source: knowledge-base documents on the `KNOWLEDGE_BASE` stage, which the build turns into concepts, and feedback records (procedural, retrieval-steer and annotation types). For governed business meaning such as formal definitions and entity relationships, the `context-builder` skill uses a Business Ontology instead. Only `GAME_AGENT_SENSE` uses the context.

That is the comparison the demo is built to show. The finance agent stops at the semantic view. The analyst agent can see and query both schemas, but has to guess the joins and falls into the traps. The Sense agent answers cross-domain questions correctly because Cortex Sense, and nothing else, teaches it how.

The rest of this page covers how Cortex Sense learns these joins and the patterns it learns.

## How Cortex Sense learns these joins

Three sources in the context teach the patterns below.

| Source | What it teaches | When it takes effect |
|---|---|---|
| **Revenue guide** ([`stage_files/revenue_guide.md`](../stage_files/revenue_guide.md)) | How to compute and report revenue, including every cross-domain revenue question. Map titles only through `SELECT DISTINCT TITLE_ID, CATALOG_GAME_ID FROM TITLE_CODE_XREF`, never `TITLES.CATALOG_GAME_ID`. Use a `LEFT JOIN` and report `'Unmapped'`. Count genres only on `MATCH_STATUS = 'FULL'`, default to detailed genres, and state that genre totals overlap. | After a context rebuild. The build turns the guide into concepts such as **Genre Revenue**, with their rules and SQL; see [how-sense-uses-knowledge-base.md](how-sense-uses-knowledge-base.md). |
| **Query samples** ([`stage_files/query_samples/`](../stage_files/query_samples/)) | Worked example queries for each join shape (see [Query samples](#query-samples) below). | After a context rebuild. They become concepts too, such as **Annual Genre Revenue**. |
| **Feedback rules** (`RECORDS` in `scripts/record_feedback.py`, recorded by `install/08-record-feedback.sql`) | The cross-domain rules that aren't revenue calculations: join by ID, never by name (publisher and studio spellings differ); engine data exists and how to reach it; audience comparison and franchise cannibalization through `GAME_SIMILARITY_SCORES`; and the proxies (proven capability, breakout hit, release calendar, accessibility investment) that combine revenue with catalog attributes. | As soon as they're recorded. |

The revenue rules used to be feedback rules too. They were moved into the revenue guide because they were calculation methods rather than corrections, and the Inbox review kept holding them as duplicates of each other (see [how-to-think-about-feedbackrules.md](how-to-think-about-feedbackrules.md#rules-removed-revenue-moved-to-a-knowledge-base-document)).

The deterministic checks in `scripts/rule_checks.py` then confirm that the agents' SQL follows these rules, whichever source taught them.

## The patterns

The examples cover the questions the xref opens up (see [Joining across domains](how-database-is-designed.md#joining-across-domains)). Each one adds a join lesson the others don't.

| # | Example question | Join lesson |
|---|---|---|
| 1 | Revenue by publisher / developer / franchise | Base path: revenue → xref (made distinct) → `GAMES` |
| 2 | Revenue by genre / mechanic / mode | One-to-many genre table and its double-counting risk |
| 3 | Revenue of similar / cannibalizing games | Pair table that needs the xref joined twice |

A fourth question, which platforms a game shipped on, reads the xref alone with no revenue join, so it teaches no join path. Its lesson ("don't split revenue by `PLATFORM_CODE`") is a warning rather than a join.

The queries below use inner joins to keep them short. The revenue guide goes further: it uses a `LEFT JOIN` and reports titles with no catalog mapping as `'Unmapped'` (and genre gaps as `'No full genre match'`), so totals still match `GAME_REVENUE`.

## 1. Base path: "What is total revenue by franchise?"

Lessons:
- Go through `TITLE_CODE_XREF`, not `TITLES.CATALOG_GAME_ID` (NULL for 13 mapped titles).
- Make the xref distinct on `(TITLE_ID, CATALOG_GAME_ID)` so games on two platforms aren't counted twice.

```sql
with map as (select distinct title_id, catalog_game_id from CORTEX_SENSE_DEMO.GAME_SALES.TITLE_CODE_XREF)
select g.franchise_name, sum(r.income) as total_revenue
from CORTEX_SENSE_DEMO.GAME_SALES.GAME_REVENUE r
join map m on m.title_id = r.title_id
join CORTEX_SENSE_DEMO.GAME_CATALOG.GAMES g on g.game_id = m.catalog_game_id
group by 1 order by 2 desc;
```

## 2. One-to-many genre: "What is revenue by genre?"

Doesn't repeat the `GAMES` hop: joins `CATALOG_GAME_ID` straight to the genre table, so the query shows only the new part.

Lessons:
- **Filter to `MATCH_STATUS = 'FULL'`.** Without it there are about 38 genre rows per game, mostly `NONE` / `PARTIAL`. Even with it, a game averages 3.2 genres.
- **Each game's revenue counts once in every genre it belongs to.** Genre totals deliberately add up to more than total revenue.
- **Report what never reaches a genre.** LEFT JOIN the map, then add an `Unmapped` row (titles with no catalog game, about $230K) and a `No full genre match` row (mapped games with no fully matched genre, about $2.8M), so that revenue is shown rather than silently dropped.

```sql
with map as (select distinct title_id, catalog_game_id from CORTEX_SENSE_DEMO.GAME_SALES.TITLE_CODE_XREF),
rev as (
  select r.title_id, m.catalog_game_id, r.income
  from CORTEX_SENSE_DEMO.GAME_SALES.GAME_REVENUE r
  left join map m on m.title_id = r.title_id)
select gc.genre, sum(rev.income) as genre_revenue, count(distinct gc.game_id) as games
from rev
join CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_GENRE_CLASSIFICATION gc
  on gc.game_id = rev.catalog_game_id and gc.match_status = 'FULL'
group by 1
union all
select iff(rev.catalog_game_id is null, 'Unmapped', 'No full genre match'), sum(rev.income), count(distinct rev.title_id)
from rev
where rev.catalog_game_id is null
   or not exists (select 1 from CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_GENRE_CLASSIFICATION g
                  where g.game_id = rev.catalog_game_id and g.match_status = 'FULL')
group by 1
order by 2 desc;
-- A game in several genres contributes its full revenue to each; genre totals exceed overall revenue.
-- The last two rows count titles, not games.
```

Mechanics and modes use the same one-to-many shape.

## 3. Pair table: "Which highly similar game pairs earn the most combined revenue?"

Lessons:
- `GAME_SIMILARITY_SCORES` has two game keys, `GAME_A_ID` and `GAME_B_ID`.
- Sum revenue per game first, then map it onto each side of the pair with two aliases. This avoids double counting.
- Use `WEIGHTED_OVERLAP` or `OVERLAP_TIER` to keep only strongly similar pairs.

```sql
with map as (select distinct title_id, catalog_game_id from CORTEX_SENSE_DEMO.GAME_SALES.TITLE_CODE_XREF),
game_rev as (
  select m.catalog_game_id as game_id, sum(r.income) as revenue
  from CORTEX_SENSE_DEMO.GAME_SALES.GAME_REVENUE r join map m on m.title_id = r.title_id
  group by 1)
select s.game_a_name, s.game_b_name, s.weighted_overlap,
       a.revenue as game_a_revenue, b.revenue as game_b_revenue,
       a.revenue + b.revenue as combined_revenue
from CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_SIMILARITY_SCORES s
join game_rev a on a.game_id = s.game_a_id
join game_rev b on b.game_id = s.game_b_id
where s.weighted_overlap >= 0.6
order by combined_revenue desc limit 20;
```

The `0.6` cutoff is a placeholder; `OVERLAP_TIER` may be the better filter. The franchise cannibalization feedback rule uses `WEIGHTED_OVERLAP >= 0.3` for same-publisher franchises.

All three queries were compiled against `CORTEX_SENSE_DEMO` but not executed.

## Query samples

Alongside the revenue guide and the feedback rules, Sense learns the joins from five worked example queries in [`stage_files/query_samples/`](../stage_files/query_samples/). They're indexed by their own rule in the `stage_files` source of `context/scope.yaml`; a second rule in the same source indexes the top-level documents (the revenue guide, the FY2027 strategy memo and the EU loot box brief). The samples are variants of the ground-truth SQL (different measure, grouping or filter), not copies, and each file lists what influenced it.

| File | Join lesson |
|---|---|
| `01_revenue_by_developer_base_path.md` | Base path through the distinct xref; `'Unmapped'`; join by ID, not name |
| `02_revenue_by_toplevel_genre_one_to_many.md` | Genre fan-out; overlapping totals |
| `03_engine_revenue_multi_hop.md` | Chained catalog hops after the xref |
| `04_award_wins_by_awarding_body.md` | Reduce to game grain before a many-per-game table |
| `05_similar_pairs_combined_revenue.md` | Pair table joined twice |
