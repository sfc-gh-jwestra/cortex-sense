# Lab 2: Build the PAWPRIME_360 Context

## Overview

In Lab 1 you built two domains, customers and commerce, each with its own semantic view. In this lab you build **one Cortex Sense context**, `PAWPRIME_360`, that covers both. A context is a grounded knowledge layer that tells CoCo what the tables mean, how they join, and how metrics are defined.

You will:

1. Create the `PAWPRIME_360` context with the `$context-builder` skill
2. Approve the scope and build it
3. Generate a `PAWPRIME_360` Business Ontology from the context
4. Ask one single-domain question on each side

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

> $context-builder set up a cortex sense context named PAWPRIME_360. Store the context in the CORTEX_SENSE_DEMO.WORKSHOP_COMMERCE schema. Scope it to the tables in CORTEX_SENSE_DEMO.WORKSHOP_CUSTOMERS and CORTEX_SENSE_DEMO.WORKSHOP_COMMERCE, and use the semantic views CORTEX_SENSE_DEMO.WORKSHOP_CUSTOMERS.SV_CUSTOMERS and CORTEX_SENSE_DEMO.WORKSHOP_COMMERCE.SV_COMMERCE. Set query_history = false (turn query history off). Only include those two schemas. Example questions are: What were net sales by customer region in H1 2026? What were net sales by loyalty tier in 2025? What is the average order value by loyalty tier in 2025? How many Gold-tier customers bought Aquarium products in 2026? How many customers are in each loyalty tier? What were net sales by product category in 2025?

CoCo runs a discovery scan, then shows a proposed scope with a description and build settings. Nothing is saved yet. If it asks about a managing Domain, choose to continue without one; you create the ontology Domain in Step 3. Expect something like (layout may vary by skill version):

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

  Next: reply with changes, or "done" to approve the scope,
  notifications and description and save.
```

Review the scope before approving it:

- **Only the two domain schemas should be in scope.** Discovery searches the whole account and may propose other schemas or semantic views. Remove anything else, for example:
  > exclude CORTEX_SENSE_DEMO.GAME_SALES.*
- **If query history shows as on**, turn it off:
  > turn query history off
- CoCo asks who else should receive processing-failure notifications. Reply `just me` unless others should get them.

## Step 2: Approve the scope and build

When the scope looks right:

**Copy-this-Prompt:**

> done

`done` approves the scope, notifications and the proposed description shown with it, and saves the scope. It does not start the build; CoCo asks separately, so confirm the build when asked.

The proposed description for the context Agents read it to decide whether to use the context, so check it describes both domains. Expect something like:

> Customer and commerce analytics for PawPrime, an online pet-products retailer. The customers domain (WORKSHOP_CUSTOMERS) covers region, loyalty tier, pet type and Autoship enrollment; the commerce domain (WORKSHOP_COMMERCE) covers orders, order lines and products, with net sales from ORDER_ITEM.LINE_TOTAL excluding cancelled orders.

Agents read it to decide whether to use the context, so check it covers both domains.

CoCo saves the scope and, once you confirm, queues the build. It runs on your warehouse in the background and can take minutes to hours; this scope is small, so it should be on the shorter end. You don't have to wait in the chat.

To check progress:

**Copy-this-Prompt:**

> What is the build status of the PAWPRIME_360 cortex sense context?

Continue once the build reports it is done.

## Step 3: Generate the Business Ontology

A Business Ontology holds the governed business meaning of your data: concepts such as Customer and Order, how they relate, and which tables represent them. The context is built from the tables and semantic views; the ontology is where you publish what the data doesn't say. In Lab 3 you add the missing order-to-customer relationship there.

**Copy-this-Prompt:**

> $context-builder create an ontology from my PAWPRIME_360 Sense context

CoCo shows one card for governing the existing context with a Business Ontology. It asks for (or proposes) a Domain name; use `PAWPRIME_360`. The card states what will happen and what it costs, roughly:

```
Govern PAWPRIME_360 with a Business Ontology

  Ontology Domain   PAWPRIME_360 (new)
  Workspace         <DB.SCHEMA.PAWPRIME_360>
  Compute           <WAREHOUSE> (the run uses warehouse credits)

The link between the Domain and the workspace is permanent. The run
proposes nodes, relationships and representations as drafts. Nothing is
published until a steward approves it, and a run may propose nothing.

Next: reply "generate", or tell me what to change.
```

Reply `generate`. CoCo creates the Domain, links it to the context and queues a generation run; wait for it to finish:

**Copy-this-Prompt:**

> check generation status for PAWPRIME_360

When it finishes, review and publish the drafts:

**Copy-this-Prompt:**

> review drafts for the PAWPRIME_360 domain

Expect draft concepts such as Customer, Order, Order Item and Product, with representations pointing at the Lab 1 tables. Approve the ones that are right and publish them (CoCo asks for separate confirmation for each decision and again to publish). Drafting is not approval: nothing is live until you confirm the publish.

> **Note:** the run reads the same tables and semantic views as the context, so it should not find a link between `ORDERS` and `CUSTOMER`. If it proposes one, reject or edit it so Lab 3 starts from the isolated outcome.

## Step 4: Ask one question per domain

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
