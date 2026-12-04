# Lab 2: Build the PAWPRIME_360 Context

## Overview

In Lab 1 you built two domains, customers and commerce, each with its own semantic view. In this lab you build **one Cortex Sense context**, `PAWPRIME_360`, that covers both. A context is a grounded knowledge layer that tells CoCo what the tables mean, how they join, and how metrics are defined.

You will:

1. Create the `PAWPRIME_360` context with the `/cortex-sense` skill
2. Build it
3. Ask one single-domain question on each side

In Lab 3 you'll find out what the context can't do yet: answer questions that cross the two domains.

The context is stored in `CORTEX_SENSE_DEMO.WORKSHOP_COMMERCE`, so the Lab 1 teardown removes it.

### Prerequisites

- Lab 1 completed
- Cortex Code (CoCo) connected to the same account and role you used in Lab 1
- A warehouse the build can run on

All prompts below are typed into the CoCo chat panel.

## Step 1: Create the `PAWPRIME_360` context

Give the skill everything it needs in one prompt: the context name, where to store it, the two domains and their semantic views, and sample questions. Query history is turned off so the context learns only from the two domains' metadata.

**Copy-this-Prompt:**

> /cortex-sense set up a cortex sense context for the domain PAWPRIME_360. Store the context in the CORTEX_SENSE_DEMO.WORKSHOP_COMMERCE schema. Scope it to the tables in CORTEX_SENSE_DEMO.WORKSHOP_CUSTOMERS and CORTEX_SENSE_DEMO.WORKSHOP_COMMERCE, and use the semantic views CORTEX_SENSE_DEMO.WORKSHOP_CUSTOMERS.SV_CUSTOMERS and CORTEX_SENSE_DEMO.WORKSHOP_COMMERCE.SV_COMMERCE. Turn query history off. Only include those two schemas. Example questions are: What were net sales by customer region in H1 2026? What were net sales by loyalty tier in 2025? What is the average order value by loyalty tier in 2025? How many Gold-tier customers bought Aquarium products in 2026? How many customers are in each loyalty tier? What were net sales by product category in 2025?

CoCo runs a discovery scan, then shows a proposed scope card. Expect something like:

```
─── PAWPRIME_360 · scope ───────────────────────────────────  proposed

  INCLUDE — pulled into scope
    Tables
      CORTEX_SENSE_DEMO.WORKSHOP_CUSTOMERS.*   │ 1  CUSTOMER
      CORTEX_SENSE_DEMO.WORKSHOP_COMMERCE.*    │ 3  ORDERS, ORDER_ITEM, PRODUCT
    Semantic Views
      CORTEX_SENSE_DEMO.WORKSHOP_CUSTOMERS.SV_CUSTOMERS │ 1
      CORTEX_SENSE_DEMO.WORKSHOP_COMMERCE.SV_COMMERCE   │ 1

  EXCLUDE — kept out of every answer
    Query history        off (builder request)

  build · include <pattern> · exclude <pattern> · deeper
```

Review the scope before building:

- **Only the two domain schemas should be in scope.** Discovery searches the whole account and may propose other schemas or semantic views. Remove anything else, for example:
  > exclude CORTEX_SENSE_DEMO.GAME_SALES.*
- **If query history shows as on**, turn it off:
  > turn query history off
- CoCo asks who else should receive processing-failure notifications. Reply `just me` unless others should get them.

## Step 2: Build

When the scope looks right:

**Copy-this-Prompt:**

> build

CoCo shows a proposed description for the context. Agents read it to decide whether to use the context, so check it describes both domains. Expect something like:

> Customer and commerce analytics for PawPrime, an online pet-products retailer. The customers domain (WORKSHOP_CUSTOMERS) covers region, loyalty tier, pet type and Autoship enrollment; the commerce domain (WORKSHOP_COMMERCE) covers orders, order lines and products, with net sales from ORDER_ITEM.LINE_TOTAL excluding cancelled orders.

Type **yes** to accept it, or write your own.

CoCo saves the context and queues the build. It runs on your warehouse in the background and can take minutes to hours; this scope is small, so it should be on the shorter end. You don't have to wait in the chat.

To check progress:

**Copy-this-Prompt:**

> What is the build status of the PAWPRIME_360 cortex sense context?

Continue once the build reports it is done.

## Step 3: Ask one question per domain

### Customers domain

**Copy-this-Prompt:**

> Using the PAWPRIME_360 context, how many customers are in each loyalty tier?

Expect Bronze 252, Silver 150, Gold 72, Platinum 26, from `WORKSHOP_CUSTOMERS.CUSTOMER` (or `SV_CUSTOMERS`).

### Commerce domain

**Copy-this-Prompt:**

> Using the PAWPRIME_360 context, what were net sales by product category in 2025?

Expect the answer to use `SV_COMMERCE`'s `net_sales` metric (or sum `ORDER_ITEM.LINE_TOTAL` joined to `ORDERS` and `PRODUCT`) and exclude `Cancelled` orders. Beds & Furniture should be first at about $43,967 and Aquarium last at about $8,013.

Both answers come from a single domain, and the context handles both: it learned each domain's tables, joins and metric rules from the build. In [Lab 3](lab-3-cross-domain-join.md) you ask a question that needs both domains at once.

## Cleanup

If you're continuing to Lab 3, skip this. Otherwise run the Lab 1 teardown, which drops both schemas, including the context:

```bash
snow sql -c CORTEX_SENSE_DEMO_CONN -f sql/99_teardown.sql
```
