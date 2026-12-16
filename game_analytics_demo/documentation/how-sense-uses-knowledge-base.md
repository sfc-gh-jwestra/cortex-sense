# How Cortex Sense turns knowledge-base documents into concepts

When you add a document to a Cortex Sense context's knowledge base, the agent doesn't simply search the document's text at question time. During the context build, Cortex Sense **reads the document and turns what it says into concepts**: named business metrics and entities, each with a description, hard rules, the tables involved and, where the document gives one, a working SQL implementation. These concepts join the context's internal ontology, its graph of business concepts and how they relate. When a question comes in, the agent retrieves the concepts that match it and follows their rules.

This page walks through one real example from this project: how [`stage_files/revenue_guide.md`](../stage_files/revenue_guide.md) became the **Genre Revenue** concept, and how the Sense agent used that concept to answer the demo question "What are the top 5 genres by lifetime revenue?" (S01).

## The flow

```mermaid
flowchart LR
  Doc["revenue_guide.md on the KNOWLEDGE_BASE stage"] --> Build["Context build: knowledge-base article extractor"]
  Build --> Concept["Genre Revenue concept: description, rules, SQL"]
  Concept --> Graph["Ontology: linked to Game Genre, Catalog Game, Digital Game Title"]
  Question["Question: top 5 genres by lifetime revenue"] --> Lookup["Agent calls cortex_sense"]
  Graph --> Lookup
  Lookup --> SQL["Agent writes SQL following the concept's rules"]
  SQL --> Answer["Answer with overlap caveat and game counts"]
```

1. **Upload.** The guide is uploaded to `@CORTEX_SENSE_DEMO.CONTEXTS.KNOWLEDGE_BASE` (install step 06). The context's scope includes that stage through its `stage_files` source, and the source's description tells the build what the document covers.
2. **Build.** When the context is rebuilt, the knowledge-base article extractor reads each document and produces concepts from it. The guide's section on genre revenue became a concept named **Genre Revenue**.
3. **Link.** The build connects the concept to the rest of the ontology. Genre Revenue *measures* Game Genre, Catalog Game and Digital Game Title, so a question about any of those can lead to it.
4. **Retrieve.** At question time the agent calls the `cortex_sense` tool with the question. The lookup returns matching concepts, table documents, verified queries and active feedback corrections.
5. **Answer.** The agent writes its SQL from the concept's rules and implementation, runs it, and explains the result using the concept's caveats.

The original document is not returned to the agent as a document of its own. What the agent sees is the structured concept built from it.

## How we know the concept came from the guide

The Genre Revenue concept's record shows where it came from in two ways:

- **Its source** is the knowledge-base article extractor (`kb.raw_kb_article_extractor`), the part of the build that reads knowledge-base documents.
- **Its implementation SQL is the guide's section 6 query, word for word.** That includes the guide's own comments, `-- detailed genres` and `-- top-level genres instead:`, and the commented-out roll-up line. Only `revenue_guide.md` contains that exact query.

The concept's rules restate the guide almost verbatim:

| Rule in the Genre Revenue concept | Where it comes from in the guide |
|---|---|
| Use a LEFT JOIN, and report titles with no catalog game as `'Unmapped'`, "so that the breakdown still adds up to the revenue total" | Section 5, Connecting sales to the catalog |
| Reduce the product-code list to one row per title first, because a game released on several PlayStation platforms has one code per platform | Section 5 |
| Join by ID, never by name: SIE vs. Sony Interactive Entertainment, spaces vs. underscores in studio names; display developers with `REPLACE(DEVELOPER_NAME, '_', ' ')` | Section 5 |
| Don't use `TITLES.CATALOG_GAME_ID`: it's "empty for some titles that do have a catalog game", so their revenue would "silently disappear" | Section 5 |
| Only a `FULL` match counts as genre membership; `PARTIAL`, `NONE` and `UNEVALUABLE` don't | Section 6, Revenue by genre |
| Genre totals overlap: never sum them or show them as shares of total revenue, say so whenever genre revenue is shown, and report the number of games per genre | Section 6 |
| Detailed genres are the default; top-level genres are used only when the question asks for broad ones | Section 6 |

The extractor did more than copy text. It split the guide's prose into separate, typed rules (for example *population rule*, *computation rule*, *identity matching*, *governance*), stated the scope each rule applies to, and kept the SQL as the concept's implementation.

## How the agent used it to answer S01

For "What are the top 5 genres by lifetime revenue?", the Sense agent:

1. **Looked up the context** with the question. Genre Revenue came back alongside related concepts (Game Genre, Genre Level) and table documents for `GAME_REVENUE`, `GAME_GENRE_CLASSIFICATION` and `VW_GAME_GENRE_ROLLUP`.
2. **Stated its plan** in the concept's terms: "Detailed genres, FULL match, dedup xref."
3. **Ran one query** that follows the concept's implementation: lifetime revenue from `GAME_REVENUE`, mapped to catalog games through the distinct product-code list, joined to fully matched detailed genres, with a distinct game count per genre.
4. **Explained the result** with the concept's caveats: the revenue is digital only, a game counts in every genre it fully matches, and the totals overlap, so they can't be added up or read as shares of total revenue.

The answer matched the expected result. In the run before the guide was added, the agent had used top-level genres instead and scored 0. The guide's rule that detailed genres are the default is what fixed it.

None of the feedback corrections returned for this question were about genres or revenue. The revenue rules had been retired from feedback, so the genre guidance came entirely from the concept built from the guide.

## Other sources build concepts too

The knowledge base isn't the only source of concepts. In the same lookup, related concepts came from different parts of the context's scope:

| Concept | Built from |
|---|---|
| Genre Revenue | `stage_files/revenue_guide.md` (knowledge-base document) |
| Annual Genre Revenue | `stage_files/query_samples/02_revenue_by_toplevel_genre_one_to_many.md` (knowledge-base query sample) |
| Genre Revenue by Year | The game sales dashboard's code (Streamlit app) |
| Game Revenue | `SV_GAME_SALES` (semantic view) |

So the same business idea, here revenue by genre, can be described by several sources. Keep them consistent: if a dashboard or query sample contradicts the guide, the agent sees conflicting concepts.

## What this means for authoring knowledge-base documents

- **Write the method, not the numbers.** The extractor captures definitions, rules and SQL. A document with figures in it would turn those figures into concept content too, which for this demo would leak eval answers. The revenue guide deliberately has none.
- **State rules plainly and give a working query.** Clear "always" and "never" statements become hard rules, and a complete SQL example becomes the concept's implementation.
- **Changes need a rebuild.** Unlike feedback rules, which apply as soon as they're recorded, a new or edited document only reaches the agent after the context is rebuilt. Upload it (install step 06), make sure the scope's `stage_files` source covers it and describes it, then rebuild.
- **Check the result by asking the question.** Run the question against the agent and look at what its `cortex_sense` lookup returned, to confirm the concept was built and is retrieved.
