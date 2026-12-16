# Why each feedback rule has its type

The 17 rules in `scripts/record_feedback.py` (`RECORDS`) are recorded in `CORTEX_SENSE_DEMO.CONTEXTS.GAME_ANALYTICS_CTX` as feedback records. Cortex Sense accepts only three types: annotation, procedural, retrieval_steer. Business definitions, synonyms and formulas belong in a Business Ontology, not in feedback. Calculation methods that span many questions, such as how to compute revenue, work better as a knowledge-base document (see [Rules removed](#rules-removed-revenue-moved-to-a-knowledge-base-document)).

| Type | What it does for the agent |
|---|---|
| `annotation` | States a fact about the data: what a column holds, how two spellings relate, how rows of a table line up. No action is prescribed. |
| `retrieval_steer` | Points the agent at the right object or join path ("use this table or view, reach it this way"). |
| `procedural` | Tells the agent how to answer: ordered steps, thresholds, and what it must report or disclaim. |

Each rule below lists its type, why that type fits, and, where this review found one, a weakness or a better home. The deciding criteria are summarized at the bottom.

## Summary table

| # | Rule | Type | One-line reason |
|---|---|---|---|
| 1 | Fiscal Year | annotation | Maps fiscal terms to dates; a definition of terms, not a method |
| 2 | Release Date | annotation | Fact about a column's data type |
| 3 | Publisher and Studio Names | annotation | Fact about differing spellings; join by ID |
| 4 | Content Rating Risk | procedural | Criteria to test and a report-which-met requirement |
| 5 | EU Regulatory Risk | procedural | Ordered tiers, mandatory disclosures |
| 6 | Rating Equivalence | annotation | How rows of one table line up (borderline) |
| 7 | Awards | retrieval_steer | Names tables and the filter |
| 8 | Accessibility | retrieval_steer | Names the view and its flag |
| 9 | Franchise Cannibalization | procedural | Threshold test, then ordered recommendations |
| 10 | Live-Service Games | procedural | A multi-part test (borderline: it is a definition) |
| 11 | Proven Capability | procedural | State the data gap, then a labelled proxy |
| 12 | Emerging Genre | procedural | State the data gap, then a labelled proxy |
| 13 | Breakout Hit Prediction | procedural | Disclaimer, definition, formula method |
| 14 | Release Calendar Optimization | procedural | Disclaimer, conflict test, ranking |
| 15 | Accessibility Investment Priority | procedural | Scoring method with mandatory caveats |
| 16 | Audience Comparison | procedural | "Check this first, then that" ordering |
| 17 | Engine Revenue | retrieval_steer | Corrects "unavailable"; names the join path |

## Rule by rule

### 1. Fiscal Year (annotation)
"Fiscal year equals calendar year; this/next/last fiscal year = `YEAR(CURRENT_DATE())` ±1." It prescribes no steps and attaches no reporting duty, so it is a statement about what a term means in dates. It has no `entity_keys` because it applies across both schemas. A governed definition in a Business Ontology would suit it better than feedback.

### 2. Release Date (annotation)
`GAMES.RELEASE_DATE` is already a `DATE`; use it without `TRY_TO_DATE()`. This is a pure fact about a column, and it carries an `entity_keys` link to `GAMES`. The sales-side `TITLES.RELEASE_DATE` is a different thing (a `YYYYMMDD` string); the semantic view exposes `RELEASE_DATE_PARSED` for that.

### 3. Publisher and Studio Names (annotation)
Sales says `SIE` and "Naughty Dog"; the catalog says "Sony Interactive Entertainment" and `Naughty_Dog`. The rule states that they are the same entities and that joins must go by ID through the distinct xref, never by name. The core is a fact about the data. The join instruction follows from the fact. The revenue guide repeats this for revenue joins, which is harmless: the two agree.

### 4. Content Rating Risk (procedural)
A game is a risk if it meets any of three criteria: a mature rating (`MIN_AGE >= 16`), violence signals from genre or theme plus gameplay, or romance signals. The agent must report which criteria each game meets and must not infer sexual content from ratings alone. The test is composite, with required output.

### 5. EU Regulatory Risk (procedural)
Retrieve the EU brief; find live-service games first; apply HIGH, then ELEVATED, then WATCH in order; name the trigger and the regulation; say plainly when nothing is HIGH; report required mitigations; add the "not legal advice" note. A strict sequence with mandatory disclosures.

### 6. Rating Equivalence (annotation)
Self-join `AGE_RATINGS` on `MIN_AGE` ranges to find equivalent ratings across ESRB, PEGI and CERO. It describes how rows of one table relate and prescribes no ordered method, so it is an annotation. It sits close to a retrieval_steer, since it also says how to reach the answer, so this is a borderline call.

### 7. Awards (retrieval_steer)
Join `GAME_AWARDS` to `AWARDS`; filter `WON_OR_NOMINATED = 'won'` for wins; group by `AWARDING_BODY`. Names the tables and the filter. Note that `AWARD_NAME` lives in `AWARDS`, not `GAME_AWARDS`.

### 8. Accessibility (retrieval_steer)
Use `VW_ACCESSIBILITY_GAPS`, a full game-by-feature matrix, where `IS_SUPPORTED = FALSE` means the game lacks the feature. It points at the view and explains its flag.

### 9. Franchise Cannibalization (procedural)
Same-publisher franchises with `WEIGHTED_OVERLAP >= 0.3` are candidates; recommend CONSOLIDATE, SUNSET or REPOSITION under stated conditions, otherwise flag for strategic review. A threshold test followed by an ordered decision list, with `VW_CANNIBALIZATION_CANDIDATES` as the pre-filtered source.

### 10. Live-Service Games (procedural)
Live-service means `ONLINE_REQUIRED = TRUE` and recurring monetization (battle pass, microtransactions, subscription, loot boxes). It is typed `procedural` because it is a multi-part test across two tables, but it is really a definition, so `annotation` would also fit, and a Business Ontology concept is the better home. It has no `entity_keys`. The EU Regulatory rule repeats the same definition inside its own text.

### 11. Proven Capability (procedural)
The data has no studio capability rating: say so first, then use a labelled proxy. A studio (`GAMES.DEVELOPER_NAME`) qualifies on any one of three criteria: an award win, a top-quartile revenue title (`NTILE(4)` at title level), or a game with 3+ fully matched genres. Report which criteria each studio meets. Most studios qualify, largely on the genre criterion, which is a low bar.

### 12. Emerging Genre (procedural)
State that there is no growth or demand data, then use `GENRE_WHITESPACE_ANALYSIS` as a labelled supply proxy. That table holds pairs of leaf genres, not single genres. Lead with `UNDERSERVED` pairs (1–2 games) and mention `WHITESPACE` pairs (0 games) only as a count, because almost all pairs are whitespace. The table's structure is documented in a table comment, which is the better home for the structural facts.

### 13. Breakout Hit Prediction (procedural)
Disclaimer first (a pattern match, not a forecast). A breakout hit is a game with a top-quartile revenue title or a won Game of the Year or Ultimate Game of the Year award. The award-winning formula counts genres (FULL only), mechanics and narrative structures separately among games that won any award, never as combinations. Indie games are compared against that formula. Disclaimer plus definition plus method.

### 14. Release Calendar Optimization (procedural)
The data has no upcoming releases, so the analysis is historical only. Remasters are excluded. Two releases conflict when they share a year and quarter and have `OVERLAP_TIER` MEDIUM or HIGH (both pair directions). "Major release" means a top-quartile title or a franchise with 3+ non-remaster games; conflicts involving a major release are listed first. Test, definition and ranking.

### 15. Accessibility Investment Priority (procedural)
Score = summed lifetime revenue of the games missing a feature (unmapped games count as 0), tie-broken by count and name. A separate second ranking covers Family games, defined as every rating having `MIN_AGE <= 10`. The score is a ranking only and is never presented as dollars of impact. A formula with mandatory caveats.

### 16. Audience Comparison (procedural)
For "do these games share an audience?", check `GAME_SIMILARITY_SCORES` first (both pair directions), cite `OVERLAP_TIER` and never re-derive it, then explain with genre, platform and narrative dimensions. Questions about a single game's audience are also inferred from those three dimensions, because the former Audience Profile Inference rule was merged here. "Check this first, then that" is ordering, which makes it procedural.

### 17. Engine Revenue (retrieval_steer)
Corrects a false "engine data unavailable" answer and points to `GAME_ENGINES` and `ENGINES` plus the xref path. Names the objects and the join path. It was kept as feedback when the other revenue rules moved to the revenue guide, because its main job is the steer ("engine data exists"); its revenue join sentence now repeats the guide.

## Rules removed: revenue moved to a knowledge-base document

Seven rules described how to calculate revenue. They were retired from the context (2 removed while active, 5 rejected while pending in the Inbox) and taken out of `RECORDS`. Their guidance now lives in [`stage_files/revenue_guide.md`](../stage_files/revenue_guide.md), a knowledge-base document with methods and no figures.

| Removed rule | Type | Now in the revenue guide |
|---|---|---|
| Revenue Analysis | retrieval_steer | Section 4, Revenue for a game, and section 5, Connecting sales to the catalog: digital only, the distinct product-code bridge, `'Unmapped'`, top earners as a simple ranked list |
| Genre Revenue | procedural | Section 6, Revenue by genre: full matches only, detailed vs. top-level genres, overlapping totals, game counts, `'No full genre match'` |
| Monthly Revenue Analysis | retrieval_steer | Section 7: sum `MONTHLY_INCOME` not `CUMULATIVE_INCOME`; `REVENUE_SOURCE` is the monetization type; lifecycle phases from months since release |
| Quarterly Revenue | retrieval_steer | Section 8: group by year and quarter; year over year compares the same quarter |
| Exclusivity Revenue | retrieval_steer | Section 9: currently exclusive titles, each title's income counted once |
| Revenue by Monetization Model | retrieval_steer | Section 10: title tags in `GAME_MONETIZATION`, not purchase types; totals overlap |
| Total Gross Revenue Is Company-Wide | procedural | Section 2: company revenue is the three streams summed separately and is never broken down per game |

**Why they moved:**
- **They were methods, not corrections.** Together they described one coherent topic, how revenue works, which reads better as a single document than as seven separate rules.
- **They kept colliding in the Inbox.** Because they shared tables and wording, the automatic feedback review flagged them against each other as duplicates or conflicts, holding most of them in `needs_feedback`, so they weren't served.
- **Some contained figures.** The Genre Revenue rule quoted amounts and counts. The guide deliberately has none, so it can't hand the eval its answers.

**How the agent gets the guidance now.** A document doesn't apply the moment it's recorded the way a feedback rule does. The context has to be rebuilt, and during the build Cortex Sense turns the guide into concepts in its ontology. For example, the guide's genre section became the **Genre Revenue** concept, with its rules and SQL, which the agent then retrieved to answer "What are the top 5 genres by lifetime revenue?" correctly. See [how-sense-uses-knowledge-base.md](how-sense-uses-knowledge-base.md). After the move, the Sense agent scored 10 of 10 on the demo eval, including every revenue question.

## How to decide the type, and what to check

### 1. Ask what the rule makes the agent do
- **It changes what the agent reports or how it answers** (order of steps, a threshold to apply, something it must say or never say): `procedural`.
- **It tells the agent where to look** (a table, view or join path to use or avoid): `retrieval_steer`.
- **It only states a fact about the data** (a column's type, how spellings differ, what a term means in dates): `annotation`.

### 2. Signals that point to `procedural`
- Ordered steps ("first check X, then Y").
- A threshold or a defined test (top quartile, overlap ≥ 0.3, tier MEDIUM or HIGH).
- A required disclaimer ("the data has no X, say so and offer a labelled proxy").
- Required output ("report which criteria each studio meets", "list unmapped revenue separately").
- A prohibition with a redirect ("never present this broken down by title; use digital revenue").

### 3. Signals that point to `retrieval_steer`
- The rule is mostly "use object X" or "do not use object Y".
- It corrects a wrong belief about availability ("engine data exists").
- A short pointer to a semantic view or view that already holds the detail.

### 4. Signals that point to `annotation`
- It would still be true with no question asked.
- It describes data shape or meaning, not a method.
- It has no ordering and no reporting duty.

### 5. When it should not be a feedback rule at all
- **A business definition, synonym or formula** (fiscal year, live-service, "major release"): a Business Ontology concept.
- **A calculation method that many questions share** (how revenue is computed, joined and reported): a knowledge-base document, which the build turns into concepts. This is where the seven revenue rules went.
- **A SQL fact about tables inside one semantic view** (join paths, double-counting traps, a risk definition): that view's `module_custom_instructions` and relationships. Rules that cross the sales and catalog schemas cannot move there, because the view has no cross-schema joins.
- **Structural facts about one table**: a table or column comment (as done for `GENRE_WHITESPACE_ANALYSIS`).
- **A fixed calculation the agent keeps getting wrong**: a view (for example, a studio-capability proxy view), leaving the rule to hold only the disclaimer.
- **A pure duplicate of the view's instructions**: delete it (Time Series was deleted this way, and Monthly Revenue was a candidate before it moved to the revenue guide).

### 6. Quality checklist for any rule, whatever its type
- **Define the grain** (game, title, studio, genre pair) and say how rows roll up.
- **Define every threshold once**, in one wording, and reuse it (the top-quartile rule is `NTILE(4)` over all titles). Several rules share it.
- **Say which tier or column to cite** and never re-derive it (`OVERLAP_TIER`).
- **Say how to avoid double counting**: distinct xref, one row per title, game-grain rollup before joining a many-per-game table, `SUM(DISTINCT)` never.
- **Disclose proxies**: when the data lacks demand, growth, capability or planned-release data, the rule must say so first.
- **Report what falls out**: unmapped titles and games with no genre match are reported, not dropped.
- **Set `entity_keys`** for every table the rule uses; many early rules had none.
- **Write `indexed_text` as the question** that should trigger the rule, with no object names, so retrieval matches user questions.
- **Keep `raw_feedback` in step with `feedback_rule`**: `raw_feedback` is the original text and is not what the agent is served, but it should not contradict it (the Exclusivity and Engine rules had drifted and were fixed).
- **Check overlap with other rules** before adding one, and merge instead (Audience Profile Inference into Audience Comparison). Rules that share tables and wording are likely to be held in the Inbox as duplicates or conflicts.
- **Leave figures out.** Amounts and counts in a rule become part of what the agent is served, and in this demo would leak eval answers.
- **Verify against the data** before settling thresholds: counts, grain and reconciliation to known totals.

### 7. Borderline calls in this file
- **Rating Equivalence** (annotation vs retrieval_steer) and **Live-Service Games** (procedural vs annotation) could reasonably be typed the other way.
- **Engine Revenue** mixes a steer with a revenue join path. It stays a `retrieval_steer` feedback rule because the steer ("engine data exists, never say it's unavailable") is its main job; the join path also lives in the revenue guide.
