# Cortex Sense Cross-Domain Workshop

PawPrime, an online pet-products retailer, keeps its data in two domains owned by different teams:

- **Customers** (`CORTEX_SENSE_DEMO.WORKSHOP_CUSTOMERS`): who the customer is
- **Commerce** (`CORTEX_SENSE_DEMO.WORKSHOP_COMMERCE`): what was bought

Nothing in either domain says how orders relate to customers. In this workshop you build one Cortex Sense context over both domains and watch it answer single-domain questions, fail on cross-domain ones, and then answer them once you publish the missing order-to-customer relationship in a Business Ontology.

## Labs

| Lab | What you do |
|---|---|
| [Lab 1: Set up two domains](lab-1-setup-environment.md) | Create both schemas, tables and semantic views, then query each domain |
| [Lab 2: Build the PAWPRIME_360 context](lab-2-build-context.md) | Build one context over both domains with `$context-builder`, generate a Business Ontology from it, and ask one question per domain. Note: the initial context build can take 4-6 hours |
| [Lab 3: Cross the domains](lab-3-cross-domain-join.md) | Isolation test, baseline eval, author the cross-domain relationship in the ontology, re-run and compare |

## Prerequisites

- A Snowflake account and a role that can create schemas in `CORTEX_SENSE_DEMO`
- A running warehouse
- The [Snowflake CLI](https://docs.snowflake.com/en/developer-guide/snowflake-cli/index) (`snow`)
- Cortex Code (CoCo) with the `context-builder` skill
- Privileges to create a Business Ontology Domain in your account (see the Business Ontology documentation)

## Files

| File | Purpose |
|---|---|
| `sql/01_create_domains.sql` | Both schemas, tables and synthetic data |
| `sql/02_create_semantic_views.sql` | `SV_CUSTOMERS` and `SV_COMMERCE` |
| `sql/99_teardown.sql` | Drops both schemas and everything in them |
