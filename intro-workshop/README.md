# Cortex Sense Intro Workshop

PawPrime, an online pet-products retailer, keeps its sales data in one schema (`CORTEX_SENSE_DEMO.WORKSHOP`): customers, products, orders and order items, plus the `SV_PET_STORE` semantic view. Business users want to ask sales questions in plain English instead of waiting on SQL.

In this workshop you build a Cortex Sense context over that data, ask it questions, measure answer quality with an eval, and then fix what it gets wrong (counting returned orders as sales) with a procedural feedback rule.

## Labs

| Lab | What you do |
|---|---|
| [Lab 1: Set up the environment](lab-1-setup-environment.md) | Create the tables, synthetic data and `SV_PET_STORE` semantic view, then query it |
| [Lab 2: Build a Cortex Sense context](lab-2-cortex-sense.md) | Create the `pawprime-sales` context with `$context-builder`, build it, and ask questions. Note: the build runs in the background and can take minutes to hours |
| [Lab 3: Evaluate and improve the context](lab-3-evaluate-context.md) | Create an agent for the context, run a baseline eval, teach a rule with feedback, re-run and compare |

## Prerequisites

- A Snowflake account and a role that can create schemas in `CORTEX_SENSE_DEMO`
- A running warehouse
- The [Snowflake CLI](https://docs.snowflake.com/en/developer-guide/snowflake-cli/index) (`snow`)
- Cortex Code (CoCo) with the `context-builder` skill

## Files

| File | Purpose |
|---|---|
| `sql/01_create_tables.sql` | Schema, tables and synthetic data |
| `sql/02_create_semantic_view.sql` | `SV_PET_STORE` |
| `pawprime_sales_scope.yaml` | Scope for the `pawprime-sales` context |
| `sql/99_teardown.sql` | Drops the workshop schema and everything in it |
