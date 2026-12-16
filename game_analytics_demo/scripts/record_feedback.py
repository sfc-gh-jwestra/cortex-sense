"""
Record the GAME_ANALYTICS_CTX business rules as durable feedback records
via SYSTEM$CORTEX_AGENT_CORTEX_CONTEXT_BUILDER record-feedback.

Each record is a feedback record with:
  - type: procedural | retrieval_steer | annotation (the only types the
    context-builder skill accepts; business meaning belongs in a Business Ontology)
  - feedback_rule: the imperative instruction
  - indexed_text: the question this should match against (no FQNs)
  - raw_feedback: the original rule text verbatim

RECORDS is the source of truth for the rules. A full install records all of them through
install/08-record-feedback.sql (generated from RECORDS by scripts/generate_install_sql.py).
This script records them directly, which is handy for adding one new rule to a live context:

Usage: python3 scripts/record_feedback.py [--context <name>] [--only "concept1,concept2"]
"""
import json
import subprocess
import tempfile
import os
import sys
import time

DB = "CORTEX_SENSE_DEMO"
SCHEMA = "CONTEXTS"
CONTEXT = "GAME_ANALYTICS_CTX"  # override with --context <name>
CONNECTION = os.environ.get("SNOWFLAKE_CONNECTION_NAME", "CORTEX_SENSE_DEMO_CONN")

RECORDS = [
    # ── Fiscal Year ──
    {
        "type": "annotation",
        "raw_feedback": 'FISCAL YEAR: Fiscal year equals calendar year (January 1 through December 31). "This fiscal year" = YEAR(CURRENT_DATE()). "Next fiscal year" = YEAR(CURRENT_DATE()) + 1. "Last fiscal year" = YEAR(CURRENT_DATE()) - 1.',
        "feedback_rule": "Fiscal year equals calendar year (January 1 through December 31). This fiscal year = YEAR(CURRENT_DATE()). Next fiscal year = YEAR(CURRENT_DATE()) + 1. Last fiscal year = YEAR(CURRENT_DATE()) - 1.",
        "indexed_text": "User is asking about fiscal year, this year, next year, last year, annual periods, or year-based time ranges for filtering games or revenue. The fiscal year aligns with the calendar year from January through December.",
        "concepts": ["fiscal year"],
    },
    # ── Release Date ──
    {
        "type": "annotation",
        "raw_feedback": "RELEASE DATE: GAMES.RELEASE_DATE is a DATE column. Use it directly in date functions like YEAR(), QUARTER(), DATEDIFF() without TRY_TO_DATE(). Use RELEASE_DATE for time-based filtering.",
        "feedback_rule": "CORTEX_SENSE_DEMO.GAME_CATALOG.GAMES.RELEASE_DATE is a DATE column. Use it directly in date functions like YEAR(), QUARTER(), DATEDIFF() without TRY_TO_DATE(). Use RELEASE_DATE for all time-based filtering of games.",
        "indexed_text": "User is asking about game release dates, when games launched, filtering games by date or time period, or using date functions on game data. The release date column is already a proper DATE type and needs no conversion.",
        "entity_keys": ["CORTEX_SENSE_DEMO.GAME_CATALOG.GAMES"],
        "concepts": ["release date"],
    },
    # ── Publisher and Studio Names Across Schemas ──
    {
        "type": "annotation",
        "raw_feedback": "PUBLISHER AND STUDIO NAMES: Sales and catalog spell the same publisher and studios differently. Sales uses SIE and studio names with spaces; the catalog uses Sony Interactive Entertainment and developer names with underscores. Join by ID, not by name.",
        "feedback_rule": "Publisher and studio names differ between schemas. CORTEX_SENSE_DEMO.GAME_SALES.TITLES.PUBLISHER_LABEL = 'SIE' and CORTEX_SENSE_DEMO.GAME_CATALOG.GAMES.PUBLISHER_NAME = 'Sony Interactive Entertainment' are the same publisher. TITLES.STUDIO uses spaces ('Naughty Dog') and GAMES.DEVELOPER_NAME uses underscores ('Naughty_Dog') for the same studio. To combine sales and catalog data, join by ID through SELECT DISTINCT TITLE_ID, CATALOG_GAME_ID FROM CORTEX_SENSE_DEMO.GAME_SALES.TITLE_CODE_XREF, then CATALOG_GAME_ID = GAMES.GAME_ID; never join PUBLISHER_LABEL to PUBLISHER_NAME or STUDIO to DEVELOPER_NAME. When a user names a publisher or studio, filter each schema using its own form: 'Sony', 'SIE' or 'Sony Interactive Entertainment' means PUBLISHER_LABEL = 'SIE' in GAME_SALES and PUBLISHER_NAME = 'Sony Interactive Entertainment' in GAME_CATALOG; a studio name is used as typed for TITLES.STUDIO and with spaces replaced by underscores for GAMES.DEVELOPER_NAME. Display developer names with REPLACE(DEVELOPER_NAME, '_', ' '). All titles in this data belong to Sony Interactive Entertainment, so there are no competitor publishers to compare against; say so if asked.",
        "indexed_text": "User is asking about a publisher or studio by name, Sony or SIE, a specific developer studio, combining sales revenue with catalog attributes for a publisher or studio, or comparing a publisher against competitors. Names are spelled differently in the sales and catalog data, so data must be linked by ID.",
        "entity_keys": ["CORTEX_SENSE_DEMO.GAME_SALES.TITLES", "CORTEX_SENSE_DEMO.GAME_CATALOG.GAMES", "CORTEX_SENSE_DEMO.GAME_SALES.TITLE_CODE_XREF"],
        "concepts": ["publisher names", "Sony Interactive Entertainment", "SIE", "studio names"],
    },
    # ── Content Rating Risk ──
    {
        "type": "procedural",
        "raw_feedback": "CONTENT RATING RISK: A game poses a content rating risk when it carries a mature age rating (MIN_AGE >= 16 in any rating system), or has violent, gory, or romantic/sexual themes. The descriptor table is gone, so infer content type from genre, theme, and gameplay. Include romance even though no games are tagged with it yet.",
        "feedback_rule": "A game poses a content rating risk when ANY of these apply: (1) MATURE RATING: MIN_AGE >= 16 in CORTEX_SENSE_DEMO.GAME_CATALOG.AGE_RATINGS via CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_RATINGS (ESRB M/AO, PEGI 16/18, CERO D/Z); (2) VIOLENCE: a FULL match (MATCH_STATUS = 'FULL') for GENRE in ('Gore', 'Shooter', 'FPS', 'TPS', 'Fighting', 'Horror', 'SurvivalHorror') in CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_GENRE_CLASSIFICATION, or a 'Grotesque' theme (CONTEXT_NAME in ('monster_invasion', 'zombies_invasion') in CORTEX_SENSE_DEMO.GAME_CATALOG.CONTEXTS via CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_CONTEXTS) combined with 'Combat' gameplay (GAMEPLAY_TYPE_NAME in ('agonistic', 'corpo_a_corpo', 'free_shooting') in CORTEX_SENSE_DEMO.GAME_CATALOG.GAMEPLAY_TYPES via CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_GAMEPLAY); (3) ROMANTIC OR SEXUAL CONTENT: CONTEXT_NAME = 'romance' via GAME_CONTEXTS, GAMEPLAY_TYPE_NAME = 'romance_based' via GAME_GAMEPLAY, or a FULL match for GENRE = 'DatingSim'. Report which of the three criteria each game meets. There is no content-descriptor data, so violence and romance are inferred from genre, theme and gameplay, not stated; PEGI 16/18 descriptions mix violence and sexual content and cannot separate them. If no games meet the romance criterion, say so rather than inferring sexual content from the rating alone.",
        "indexed_text": "User is asking about content rating risk, mature-rated games, games with violent, gory, sexual or romantic content, adult content, or regulatory risk from game content ratings. A game is at risk when it has a mature age rating or its genre, themes or gameplay indicate violence or romance.",
        "entity_keys": ["CORTEX_SENSE_DEMO.GAME_CATALOG.AGE_RATINGS", "CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_RATINGS", "CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_GENRE_CLASSIFICATION", "CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_CONTEXTS", "CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_GAMEPLAY"],
        "concepts": ["content rating risk", "mature rating", "violent content", "romantic content"],
    },
    # ── EU Regulatory Risk Assessment ──
    {
        "type": "procedural",
        "raw_feedback": "EU REGULATORY RISK: Assess EU risk using the tiers in the EU loot box regulatory brief (eu_regulatory_brief_loot_boxes.md). Find live-service games first, apply HIGH, ELEVATED, WATCH in order, name the trigger and the regulation, say plainly when nothing is HIGH, and note the brief is not legal advice.",
        "feedback_rule": "To assess EU regulatory risk, retrieve eu_regulatory_brief_loot_boxes.md and use it as the only source for the risk tiers, the conditions for each tier, the regulations and the required mitigations; do not answer from memory. Steps: (1) Identify live-service games first: ONLINE_REQUIRED = TRUE in CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_MODES AND recurring monetization (MONETIZATION_NAME in ('battle_pass', 'microtransactions', 'subscription', 'loot_boxes') in CORTEX_SENSE_DEMO.GAME_CATALOG.MONETIZATION_TYPES via CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_MONETIZATION). (2) Apply the brief's tiers in order (HIGH, then ELEVATED, then WATCH) and give each game the first tier it meets. (3) Name the condition that triggered each tier and the regulation from the brief it relates to. (4) If no live-service game meets HIGH, say so plainly before reporting lower tiers. (5) Report the brief's required mitigations for each tier. (6) State that the brief is a simplified internal summary, not legal advice. To evaluate the brief's terms in the data: 'PEGI 18' = RATING_SYSTEM = 'PEGI' AND MIN_AGE >= 18 in CORTEX_SENSE_DEMO.GAME_CATALOG.AGE_RATINGS via CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_RATINGS; 'paid loot boxes' = MONETIZATION_NAME = 'loot_boxes'; 'paid DLC' = MONETIZATION_NAME = 'dlc'; 'available on mobile' = PLATFORM_NAME in ('Android', 'Apple') in CORTEX_SENSE_DEMO.GAME_CATALOG.PLATFORMS via CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_PLATFORMS. There is no content-descriptor data.",
        "indexed_text": "User is asking about EU regulatory risk, loot box regulation, EU risk tiers (HIGH, ELEVATED, WATCH, LOW), required mitigations, or which live-service or monetized games are exposed to EU, Belgium, Netherlands, DSA, consumer protection or PEGI rules.",
        "entity_keys": ["CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_MODES", "CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_MONETIZATION", "CORTEX_SENSE_DEMO.GAME_CATALOG.MONETIZATION_TYPES", "CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_RATINGS", "CORTEX_SENSE_DEMO.GAME_CATALOG.AGE_RATINGS", "CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_PLATFORMS", "CORTEX_SENSE_DEMO.GAME_CATALOG.PLATFORMS"],
        "concepts": ["EU regulatory risk", "loot boxes", "EU risk tier", "live-service"],
    },
    # ── Rating Equivalence ──
    {
        "type": "annotation",
        "raw_feedback": "RATING EQUIVALENCE: To find equivalent ratings across systems, join AGE_RATINGS to itself matching on MIN_AGE ranges.",
        "feedback_rule": "To find equivalent ratings across ESRB, PEGI, CERO, and other systems, self-join CORTEX_SENSE_DEMO.GAME_CATALOG.AGE_RATINGS matching on MIN_AGE ranges.",
        "indexed_text": "User is asking about rating equivalence, converting between ESRB and PEGI ratings, comparing age rating systems, or finding the PEGI equivalent of an ESRB rating. Self-join the age ratings table matching on minimum age thresholds.",
        "entity_keys": ["CORTEX_SENSE_DEMO.GAME_CATALOG.AGE_RATINGS"],
        "concepts": ["rating equivalence", "ESRB", "PEGI", "CERO"],
    },
    # ── Awards ──
    {
        "type": "retrieval_steer",
        "raw_feedback": "AWARDS: Use GAME_AWARDS joined to AWARDS. Filter WON_OR_NOMINATED = 'won' for wins only. Group by AWARDING_BODY for cross-award-show analysis.",
        "feedback_rule": "For award analysis, use CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_AWARDS joined to CORTEX_SENSE_DEMO.GAME_CATALOG.AWARDS. Filter WON_OR_NOMINATED = 'won' for wins only. Group by AWARDING_BODY for cross-award-show analysis.",
        "indexed_text": "User is asking about game awards, award winners, award nominations, Game of the Year, BAFTA, DICE awards, Golden Joystick, or which games or studios have won the most awards. Filter for wins versus nominations and group by awarding body.",
        "entity_keys": ["CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_AWARDS", "CORTEX_SENSE_DEMO.GAME_CATALOG.AWARDS"],
        "concepts": ["awards", "Game of the Year", "BAFTA"],
    },
    # ── Accessibility ──
    {
        "type": "retrieval_steer",
        "raw_feedback": "ACCESSIBILITY: ACCESSIBILITY_GAPS (VW_ACCESSIBILITY_GAPS) provides a complete matrix of games x features. IS_SUPPORTED = FALSE means the game lacks that feature.",
        "feedback_rule": "For accessibility analysis, use CORTEX_SENSE_DEMO.GAME_CATALOG.VW_ACCESSIBILITY_GAPS which provides a complete game-by-feature matrix. IS_SUPPORTED = FALSE means the game lacks that feature. Group by FEATURE_CATEGORY (visual, audio, motor) for category-level analysis.",
        "indexed_text": "User is asking about accessibility features, which games support accessibility, missing accessibility features, accessibility gaps, colorblind mode, subtitle options, control remapping, or inclusive design coverage. The accessibility gaps view shows a complete matrix of supported and missing features per game.",
        "entity_keys": ["CORTEX_SENSE_DEMO.GAME_CATALOG.VW_ACCESSIBILITY_GAPS"],
        "concepts": ["accessibility", "accessibility gaps"],
    },
    # ── Franchise Cannibalization ──
    {
        "type": "procedural",
        "raw_feedback": "FRANCHISE CANNIBALIZATION: When two franchises under the same publisher have WEIGHTED_OVERLAP >= 0.3 (from GAME_SIMILARITY_SCORES), evaluate: CONSOLIDATE when both share 3+ genres and one has declining performance. SUNSET when one franchise has <2 titles and the other covers its footprint. REPOSITION when overlap is concentrated in a single dimension. When none clearly apply, present the overlap data and flag for strategic review.",
        "feedback_rule": "Franchise cannibalization exists when same-publisher franchises have WEIGHTED_OVERLAP >= 0.3 in CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_SIMILARITY_SCORES. Recommend CONSOLIDATE when both share 3+ genres and one has declining performance. SUNSET when one has <2 titles and the other covers its footprint. REPOSITION when overlap is in a single dimension. Otherwise flag for strategic review. Use CORTEX_SENSE_DEMO.GAME_CATALOG.VW_CANNIBALIZATION_CANDIDATES for pre-filtered pairs.",
        "indexed_text": "User is asking about franchise cannibalization, whether franchises compete with each other internally, portfolio overlap, or whether to consolidate, sunset, or reposition a franchise. Same-publisher franchises with high similarity overlap are cannibalization candidates.",
        "entity_keys": ["CORTEX_SENSE_DEMO.GAME_CATALOG.VW_CANNIBALIZATION_CANDIDATES"],
        "concepts": ["franchise cannibalization", "consolidate", "sunset", "reposition"],
    },
    # ── Live-Service Games ──
    {
        "type": "procedural",
        "raw_feedback": "LIVE-SERVICE GAMES: A game is live-service when ONLINE_REQUIRED = TRUE in GAME_MODES AND uses recurring monetization (battle_pass, microtransactions, subscription, or loot_boxes in MONETIZATION_TYPES via GAME_MONETIZATION).",
        "feedback_rule": "A game is live-service when ONLINE_REQUIRED = TRUE in CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_MODES AND uses recurring monetization (battle_pass, microtransactions, subscription, or loot_boxes) from CORTEX_SENSE_DEMO.GAME_CATALOG.MONETIZATION_TYPES via CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_MONETIZATION.",
        "indexed_text": "User is asking about live-service games, games-as-a-service, GaaS, online-required games, or games with recurring monetization models. A game qualifies as live-service when it requires online connection and uses recurring monetization like battle passes or microtransactions.",
        "concepts": ["live-service", "GaaS", "recurring monetization"],
    },
    # ── Proven Capability ──
    {
        "type": "procedural",
        "raw_feedback": "PROVEN CAPABILITY: The data has no studio capability rating. Say so, then offer a labelled proxy. A studio (GAMES.DEVELOPER_NAME) meets the proxy when ANY one of these holds: it has an award-winning game, it has a title in the top quartile of revenue across all titles, or it has a game with 3+ genre classifications with MATCH_STATUS = 'FULL'.",
        "feedback_rule": "The data has no studio capability rating or development timeline data. When asked about proven capability, state this first, then use a clearly labelled proxy at studio grain, where a studio is CORTEX_SENSE_DEMO.GAME_CATALOG.GAMES.DEVELOPER_NAME (display with REPLACE(DEVELOPER_NAME, '_', ' ')). A studio meets the proxy when ANY ONE of these criteria holds (they are alternatives, not all required): (1) AWARDS: at least one of its games has WON_OR_NOMINATED = 'won' in CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_AWARDS; (2) REVENUE: at least one of its titles is in the top quartile of INCOME in CORTEX_SENSE_DEMO.GAME_SALES.GAME_REVENUE, ranked across all titles (NTILE(4) OVER (ORDER BY INCOME DESC) = 1 at title level), not across studios; (3) GENRE BREADTH: at least one of its games has 3 or more genres with MATCH_STATUS = 'FULL' in CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_GENRE_CLASSIFICATION (counted per game, not pooled across the studio). Report which criteria each studio meets. Revenue tables in CORTEX_SENSE_DEMO.GAME_SALES are keyed by TITLE_ID; map them to catalog games with SELECT DISTINCT TITLE_ID, CATALOG_GAME_ID FROM CORTEX_SENSE_DEMO.GAME_SALES.TITLE_CODE_XREF, then CATALOG_GAME_ID = GAME_ID. Never present the proxy as an established fact.",
        "indexed_text": "User is asking about studio capability, proven studios, which developers can deliver quality titles, studio track record, or matching studios to opportunities. Proven capability is a proxy: a studio qualifies with any one of award wins, a top-quartile revenue title, or a game with broad full genre coverage.",
        "entity_keys": ["CORTEX_SENSE_DEMO.GAME_CATALOG.GAMES", "CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_AWARDS", "CORTEX_SENSE_DEMO.GAME_SALES.GAME_REVENUE", "CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_GENRE_CLASSIFICATION", "CORTEX_SENSE_DEMO.GAME_SALES.TITLE_CODE_XREF"],
        "concepts": ["proven capability", "studio capability"],
    },
    # ── Emerging Genre ──
    {
        "type": "procedural",
        "raw_feedback": "EMERGING GENRE: The data has no market-growth or trend data for genres. Say so, then offer a labelled proxy from GENRE_WHITESPACE_ANALYSIS, which holds genre combinations (pairs of leaf genres), not single genres. Lead with UNDERSERVED pairs (1-2 fully classified games); mention WHITESPACE pairs (0 games) only as untried combinations. It measures supply, not demand.",
        "feedback_rule": "The data has no genre market-growth or demand data. When asked about emerging genres, state this first, then use a clearly labelled proxy from CORTEX_SENSE_DEMO.GAME_CATALOG.GENRE_WHITESPACE_ANALYSIS. That table holds genre combinations, not single genres: one row per pair of leaf genres (GENRE_A, GENRE_B), excluding pairs marked incompatible by DISJOINT_WITH in CORTEX_SENSE_DEMO.GAME_CATALOG.GENRE_RULES, with GAME_COUNT = games FULL-matched to both genres. Report results as genre pairs. Lead with MARKET_STATUS = 'UNDERSERVED' (1-2 games), the closest proxy for emerging, ordered by GAME_COUNT. Mention MARKET_STATUS = 'WHITESPACE' (0 games) only as untried combinations with a count; do not list them as emerging genres, because almost all valid pairs are whitespace. Explain that this measures low game supply, not proven demand.",
        "indexed_text": "User is asking about emerging genres, underserved markets, genre whitespace, untapped genre opportunities, or which genres or genre combinations have few games. The whitespace analysis covers pairs of genres: underserved combinations have one or two fully classified games and whitespace combinations have none.",
        "entity_keys": ["CORTEX_SENSE_DEMO.GAME_CATALOG.GENRE_WHITESPACE_ANALYSIS", "CORTEX_SENSE_DEMO.GAME_CATALOG.GENRE_RULES"],
        "concepts": ["emerging genre", "whitespace", "underserved genre"],
    },
    # ── Breakout Hit Prediction ──
    {
        "type": "procedural",
        "raw_feedback": 'BREAKOUT HIT PREDICTION: The data has no predictive model, so say this is a pattern match against past hits, not a forecast. A breakout hit is a game with a top-quartile revenue title or a won Game of the Year or Ultimate Game of the Year award from any awarding body. The award-winning formula is the most common fully matched genres, mechanics and narrative structures among games that won any award, each counted separately. This top-quartile threshold applies only to breakout hits, not to "top revenue earners".',
        "feedback_rule": "The data has no predictive model. When asked to predict breakout hits, state first that this is a pattern match against past hits, not a forecast, and never present it as one. Work at catalog game grain (CORTEX_SENSE_DEMO.GAME_CATALOG.GAMES.GAME_ID); revenue tables in CORTEX_SENSE_DEMO.GAME_SALES are keyed by TITLE_ID, so map them with SELECT DISTINCT TITLE_ID, CATALOG_GAME_ID FROM CORTEX_SENSE_DEMO.GAME_SALES.TITLE_CODE_XREF, then CATALOG_GAME_ID = GAME_ID. BREAKOUT HIT: a game is a breakout hit when EITHER (1) at least one of its titles is in the top quartile of INCOME in CORTEX_SENSE_DEMO.GAME_SALES.GAME_REVENUE, ranked across all titles (NTILE(4) OVER (ORDER BY INCOME DESC) = 1 at title level), OR (2) it won a Game of the Year award: CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_AWARDS joined to CORTEX_SENSE_DEMO.GAME_CATALOG.AWARDS on AWARD_ID with WON_OR_NOMINATED = 'won' AND AWARDS.AWARD_NAME IN ('Game_of_the_Year', 'Ultimate_Game_of_the_Year'), from any AWARDING_BODY. Nominations never count. AWARD_NAME is in AWARDS, not GAME_AWARDS. This top-quartile threshold applies only to breakout hits; do not use it for 'top revenue earners'. AWARD-WINNING FORMULA: take games that won ANY award (GAME_AWARDS.WON_OR_NOMINATED = 'won', any AWARD_NAME), then count, separately for each dimension, how many of those games have each value: genres from CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_GENRE_CLASSIFICATION with MATCH_STATUS = 'FULL' only; mechanics from CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_MECHANICS joined to CORTEX_SENSE_DEMO.GAME_CATALOG.MECHANICS on MECHANIC_ID (use MECHANIC_NAME); narrative structure from GAMES.NARRATIVE_STRUCTURE_ID = CORTEX_SENSE_DEMO.GAME_CATALOG.NARRATIVE_STRUCTURES.STRUCTURE_ID (use STRUCTURE_NAME; one per game). Use COUNT(DISTINCT GAME_ID) per value and report the top 5 values per dimension with their count out of the number of award-winning games. Do not build genre x mechanic x narrative combinations; games have several genres and mechanics, so combinations multiply and almost none repeat. INDIE COMPARISON: for indie games (GAMES.DEVELOPER_IS_INDIE = TRUE), report how many of the formula's top genres, mechanics and narrative structure each game shares, and whether it is already a breakout hit. Label the result a similarity to past winners, not a likelihood of success.",
        "indexed_text": "User is asking about breakout hits, predicting which games or studios will succeed, the award-winning formula, what makes a hit game, or identifying indie studios likely to produce top games. Breakout hits are games with a top-quartile revenue title or a Game of the Year win; the formula is the most common genres, mechanics and narrative structures among award winners. The data has no predictive model.",
        "entity_keys": ["CORTEX_SENSE_DEMO.GAME_CATALOG.GAMES", "CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_AWARDS", "CORTEX_SENSE_DEMO.GAME_CATALOG.AWARDS", "CORTEX_SENSE_DEMO.GAME_SALES.GAME_REVENUE", "CORTEX_SENSE_DEMO.GAME_SALES.TITLE_CODE_XREF", "CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_GENRE_CLASSIFICATION", "CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_MECHANICS", "CORTEX_SENSE_DEMO.GAME_CATALOG.MECHANICS", "CORTEX_SENSE_DEMO.GAME_CATALOG.NARRATIVE_STRUCTURES"],
        "concepts": ["breakout hit", "award-winning formula"],
    },
    # ── Release Calendar Optimization ──
    {
        "type": "procedural",
        "raw_feedback": "RELEASE CALENDAR OPTIMIZATION: The data has no upcoming or planned releases, so say the analysis covers historical conflicts only. Two releases conflict when they fall in the same year and quarter AND their GAME_SIMILARITY_SCORES OVERLAP_TIER is MEDIUM or HIGH. Remasters do not count. Major release means a top-quartile revenue title or a franchise with 3+ catalog games; list conflicts involving a major release first. This threshold applies only to release planning.",
        "feedback_rule": "The data has no upcoming or planned releases (every game in CORTEX_SENSE_DEMO.GAME_CATALOG.GAMES is already released), so state first that this analyzes historical release conflicts only and cannot schedule future titles. Exclude remasters everywhere: use only games with GAMES.STATUS <> 'REMASTERED'. Group CORTEX_SENSE_DEMO.GAME_CATALOG.GAMES.RELEASE_DATE (a DATE column) by YEAR(RELEASE_DATE) and QUARTER(RELEASE_DATE). Two releases conflict when they share the same YEAR and the same QUARTER AND their pair in CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_SIMILARITY_SCORES has OVERLAP_TIER IN ('MEDIUM', 'HIGH'); cite OVERLAP_TIER and WEIGHTED_OVERLAP, never re-derive the tier from a threshold. Each pair is stored in one direction only, so match GAME_A_ID/GAME_B_ID both ways. MAJOR RELEASE: a game is a major release when EITHER (1) at least one of its titles is in the top quartile of INCOME in CORTEX_SENSE_DEMO.GAME_SALES.GAME_REVENUE, ranked across all titles (NTILE(4) OVER (ORDER BY INCOME DESC) = 1 at title level), OR (2) its GAMES.FRANCHISE_NAME has 3 or more non-remaster catalog games in GAMES. Revenue tables in CORTEX_SENSE_DEMO.GAME_SALES are keyed by TITLE_ID; map them to catalog games with SELECT DISTINCT TITLE_ID, CATALOG_GAME_ID FROM CORTEX_SENSE_DEMO.GAME_SALES.TITLE_CODE_XREF, then CATALOG_GAME_ID = GAME_ID. Take franchise names from GAMES.FRANCHISE_NAME; no join to GAME_FRANCHISES is needed. This major-release threshold applies only to release planning, not to 'top revenue earners'. Report every conflicting pair with year, quarter, both games and franchises, OVERLAP_TIER and WEIGHTED_OVERLAP, and whether each game is a major release. Rank conflicts involving at least one major release first, then by WEIGHTED_OVERLAP descending; do not drop conflicts between non-major releases.",
        "indexed_text": "User is asking about release calendar optimization, scheduling conflicts, whether two releases compete for the same audience in the same quarter, or how to avoid internal competition on the release schedule. Conflicts are past releases in the same year and quarter with medium or high audience overlap, excluding remasters, ranked with major releases first. There is no upcoming release data.",
        "entity_keys": ["CORTEX_SENSE_DEMO.GAME_CATALOG.GAMES", "CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_SIMILARITY_SCORES", "CORTEX_SENSE_DEMO.GAME_SALES.GAME_REVENUE", "CORTEX_SENSE_DEMO.GAME_SALES.TITLE_CODE_XREF"],
        "concepts": ["release calendar", "scheduling conflicts"],
    },
    # ── Accessibility Investment Priority ──
    {
        "type": "procedural",
        "raw_feedback": "ACCESSIBILITY INVESTMENT PRIORITY: Rank accessibility features by a relative priority score: the summed lifetime revenue of the games missing the feature (games with no revenue count as 0). This is a ranking proxy only. The data has no market-size, player-disability, or implementation-cost data, so say so and never present the score as dollars of market or revenue impact. Group by FEATURE_CATEGORY (visual, audio, motor). Also give a separate Family ranking over games whose every age rating is MIN_AGE <= 10.",
        "feedback_rule": "Rank accessibility features by a relative priority score. Steps: (1) Roll revenue up to catalog games: map titles with SELECT DISTINCT TITLE_ID, CATALOG_GAME_ID FROM CORTEX_SENSE_DEMO.GAME_SALES.TITLE_CODE_XREF, join CATALOG_GAME_ID = GAME_ID, and SUM(INCOME) from CORTEX_SENSE_DEMO.GAME_SALES.GAME_REVENUE per GAME_ID; never average title rows. (2) For each feature in CORTEX_SENSE_DEMO.GAME_CATALOG.VW_ACCESSIBILITY_GAPS (one row per GAME_ID and FEATURE_ID), take the games with IS_SUPPORTED = FALSE and LEFT JOIN their game revenue, treating games with no revenue mapping as 0. (3) Score = SUM of that game revenue across the games missing the feature (equivalently, count of games missing it times their average revenue with unmapped games as 0). Rank by score descending, then by count of games missing it, then by FEATURE_NAME. Report per feature: FEATURE_CATEGORY, games missing it, how many of those have no revenue mapping, and the rank. Group or subtotal by FEATURE_CATEGORY (visual, audio, motor). (4) FAMILY PRIORITY: also give a separate second ranking computed the same way over Family/All-ages games only, defined as games whose every rating in CORTEX_SENSE_DEMO.GAME_CATALOG.AGE_RATINGS (via CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_RATINGS on RATING_ID) has MIN_AGE <= 10 (HAVING MAX(MIN_AGE) <= 10); games with no rating are not Family. Call out features that rank higher in the Family ranking than overall. Present both as relative rankings only: state that the data has no market-size, player-disability or implementation-cost data, and never report the score as dollar market or revenue impact, because the top scores approach total revenue when nearly every game lacks a feature.",
        "indexed_text": "User is asking about accessibility investment strategy, which accessibility features to prioritize, ROI of accessibility, maximizing addressable market through inclusive design, or budget allocation for accessibility improvements. Features are ranked by the revenue of games missing them, with a separate ranking for family and all-ages games; the score is a relative ranking, not dollars of impact.",
        "entity_keys": ["CORTEX_SENSE_DEMO.GAME_CATALOG.VW_ACCESSIBILITY_GAPS", "CORTEX_SENSE_DEMO.GAME_SALES.GAME_REVENUE", "CORTEX_SENSE_DEMO.GAME_SALES.TITLE_CODE_XREF", "CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_RATINGS", "CORTEX_SENSE_DEMO.GAME_CATALOG.AGE_RATINGS"],
        "concepts": ["accessibility investment", "inclusive design ROI"],
    },
    # ── Audience Comparison ──
    {
        "type": "procedural",
        "raw_feedback": "AUDIENCE COMPARISON: When comparing whether two games target the same audience, always check GAME_SIMILARITY_SCORES for their WEIGHTED_OVERLAP score first, in both pair directions. Cite the score and the OVERLAP_TIER column value (HIGH >= 0.6, MEDIUM 0.3 to under 0.6, LOW < 0.3); never re-derive the tier. Then supplement with audience dimension analysis (genre clusters, platform reach, narrative style) to explain why they overlap or differ. Audience is not stored directly; for target audience, player segment or audience profile questions, infer the profile from those same three dimensions.",
        "feedback_rule": "When comparing whether two games target the same audience, ALWAYS check CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_SIMILARITY_SCORES for their WEIGHTED_OVERLAP score first. Each pair is stored in one direction only, so match GAME_A/GAME_B both ways. Cite the score and the OVERLAP_TIER column value (HIGH >= 0.6, MEDIUM 0.3 to under 0.6, LOW < 0.3); never re-derive the tier from thresholds. 'Highly cannibalized' means OVERLAP_TIER = 'HIGH'. Then supplement with audience dimension analysis from CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_GENRE_CLASSIFICATION where MATCH_STATUS = 'FULL' (genre clusters), CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_PLATFORMS joined to CORTEX_SENSE_DEMO.GAME_CATALOG.PLATFORMS (platform reach), and CORTEX_SENSE_DEMO.GAME_CATALOG.NARRATIVE_STRUCTURES.STRUCTURE_NAME (narrative style) to explain WHY they overlap or differ. Audience is not stored as a direct attribute: for questions about a game's target audience, player segments or audience profile, infer the profile from these same three dimensions.",
        "indexed_text": "User is asking whether two games target the same audience, comparing audiences between games, audience similarity, do these games compete for the same players, or whether two titles overlap in their target market, as well as a game's target audience, player segments, audience overlap or audience profiling. Check pre-computed similarity scores first, then explain the overlap dimensions; audience is inferred from genre classification, platform availability and narrative structure, not stored directly.",
        "entity_keys": ["CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_SIMILARITY_SCORES"],
        "concepts": ["audience comparison", "audience similarity", "weighted overlap", "audience profile", "player segments", "audience overlap"],
    },
    {
        "type": "retrieval_steer",
        "raw_feedback": "ENGINE REVENUE: The engine data exists. Games link to engines through GAME_CATALOG.GAME_ENGINES, with engine names in GAME_CATALOG.ENGINES. For engine revenue, map sales titles to catalog games through the distinct title-code xref (revenue is keyed by TITLE_ID), then join GAME_ENGINES on GAME_ID and ENGINES on ENGINE_ID, and sum GAME_REVENUE income by engine. Never say engine data is unavailable.",
        "feedback_rule": "Game engine data exists: CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_ENGINES maps each game to its engine (GAME_ID, ENGINE_ID, ENGINE_VERSION, CUSTOM_FORK), and CORTEX_SENSE_DEMO.GAME_CATALOG.ENGINES holds ENGINE_NAME. For game counts by engine, join CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_ENGINES to CORTEX_SENSE_DEMO.GAME_CATALOG.ENGINES on ENGINE_ID and COUNT(DISTINCT GAME_ID) by ENGINE_NAME. For revenue by engine, revenue tables in CORTEX_SENSE_DEMO.GAME_SALES are keyed by TITLE_ID; map them to catalog games with SELECT DISTINCT TITLE_ID, CATALOG_GAME_ID FROM CORTEX_SENSE_DEMO.GAME_SALES.TITLE_CODE_XREF, then CATALOG_GAME_ID = GAME_ID. Join that to GAME_ENGINES and ENGINES, then SUM(CORTEX_SENSE_DEMO.GAME_SALES.GAME_REVENUE.INCOME) grouped by ENGINE_NAME. Never say engine data is unavailable.",
        "indexed_text": "User is asking about game engines: which engines power the most revenue, games per engine, engine adoption, which engine a game uses, or revenue by engine.",
        "entity_keys": ["CORTEX_SENSE_DEMO.GAME_CATALOG.GAME_ENGINES", "CORTEX_SENSE_DEMO.GAME_CATALOG.ENGINES", "CORTEX_SENSE_DEMO.GAME_SALES.TITLE_CODE_XREF"],
        "concepts": ["engine revenue", "game engines"],
    },
]


def record_feedback(record):
    payload = {
        "action": "record-feedback",
        "parameters": {
            "name": CONTEXT,
            "database_name": DB,
            "schema_name": SCHEMA,
            "type": record["type"],
            "raw_feedback": record["raw_feedback"],
            "feedback_rule": record["feedback_rule"],
            "indexed_text": record["indexed_text"],
        }
    }
    if "entity_keys" in record:
        payload["parameters"]["entity_keys"] = record["entity_keys"]
    if "concepts" in record:
        payload["parameters"]["concepts"] = record["concepts"]

    payload_json = json.dumps(payload, ensure_ascii=False)

    # Check for $$ in payload which would break dollar quoting
    if "$$" in payload_json:
        return None, "Payload contains $$ which breaks dollar quoting"

    sql = f"SELECT SYSTEM$CORTEX_AGENT_CORTEX_CONTEXT_BUILDER($${payload_json}$$) AS result;"

    fd, sql_path = tempfile.mkstemp(suffix=".sql")
    with os.fdopen(fd, "w") as f:
        f.write(sql)

    try:
        result = subprocess.run(
            ["snow", "sql", "-c", CONNECTION, "--enable-templating", "NONE", "--format", "json", "-f", sql_path],
            capture_output=True, text=True, timeout=60
        )
        os.unlink(sql_path)
        if result.returncode != 0:
            return None, result.stderr.strip()
        return result.stdout.strip(), None
    except Exception as e:
        os.unlink(sql_path)
        return None, str(e)


def main():
    global CONTEXT
    if "--context" in sys.argv:
        CONTEXT = sys.argv[sys.argv.index("--context") + 1]
    # Optional: --only "label1,label2" records just the records whose first concept matches
    records = RECORDS
    if "--only" in sys.argv:
        wanted = set(sys.argv[sys.argv.index("--only") + 1].split(","))
        records = [r for r in RECORDS if r.get("concepts", [""])[0] in wanted]
    print(f"Recording {len(records)} feedback records for {CONTEXT}...")
    success = 0
    errors = 0

    for i, record in enumerate(records, 1):
        concept_label = record.get("concepts", [""])[0] if record.get("concepts") else record["type"]
        stdout, err = record_feedback(record)
        if err:
            print(f"  [{i}/{len(records)}] ERROR ({concept_label}): {err[:200]}")
            errors += 1
        else:
            print(f"  [{i}/{len(records)}] OK ({concept_label})")
            success += 1
        time.sleep(0.5)  # small delay to avoid rate limiting

    print(f"\nDone: {success} succeeded, {errors} failed out of {len(records)} total")
    return 0 if errors == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
