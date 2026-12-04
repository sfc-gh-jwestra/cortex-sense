# Lab 3: Cross the Domains

## Overview

In Lab 2 the `PAWPRIME_360` context answered a customers question and a commerce question. Each one stayed inside a single domain. In this lab you ask questions that need **both** domains, see the context fail because nothing tells it how orders relate to customers, then teach it the join with one **feedback rule** and prove the fix with an eval.

You will:

1. Run an isolation test
2. Create a Cortex Agent for the context
3. Generate an eval set
4. Run a baseline eval and see the isolated outcome
5. Teach the cross-domain join with a feedback rule
6. Re-run the eval, compare the runs, and spot-check the SQL

### Prerequisites

- Lab 2 completed, and the build reports it is done:

  **Copy-this-Prompt:**

  > What is the build status of the PAWPRIME_360 cortex sense context?

All prompts below are typed into the CoCo chat panel.

## Step 1: Isolation test

First, ask the context directly how the domains connect.

**Copy-this-Prompt:**

> $cortex-sense query PAWPRIME_360 about how orders relate to customers

Expect the context to describe `ORDERS`, `ORDER_ITEM` and `PRODUCT` (and how they join to each other) and, separately, `CUSTOMER`, but **no** relationship between `ORDERS` and `CUSTOMER`. `ORDERS.BILL_TO_ID` is described only as a billing account reference.

Now ask a business question that needs both domains:

**Copy-this-Prompt:**

> Using the PAWPRIME_360 context, what were net sales by customer region in the first half of 2026?

Expect CoCo to say it can't find a link between orders and customer region, or to guess a join and show its uncertainty. Either way the answer isn't grounded. That's the isolated outcome: each domain is well understood on its own, but the context has no path between them.

> **Why it fails:** the region lives on `WORKSHOP_CUSTOMERS.CUSTOMER`, the sales live in `WORKSHOP_COMMERCE`, and no table comment, column name or semantic view relationship connects them.

## Step 2: Create a Cortex Agent for the context

The eval scores a live **Cortex Agent** that answers questions using the context.

**Copy-this-Prompt:**

> With /cortex-sense, set up an agent for the PAWPRIME_360 context. Create it in the CORTEX_SENSE_DEMO.WORKSHOP_COMMERCE schema.

CoCo proposes an agent spec: the agent name, where it's stored, the context it reads from (`PAWPRIME_360`) and the warehouse it runs on. Review it and confirm when asked. Write down the agent's fully qualified name; the eval runs against it.

## Step 3: Generate the eval set

An eval set is a list of business questions, each with a confirmed **expected answer**. The skill starts from the six example questions you gave at setup; add a seventh, *What was average order value by month in 2025?*, when it asks for more.

**Copy-this-Prompt:**

> $cortex-sense resume PAWPRIME_360 — generate eval

CoCo proposes an expected answer for each question and shows them in a review table. For each question:

- **Accept** it if the expected answer is right
- **Correct** it: `update golden q<n> "<answer>"`
- **Drop** it: `reject q<n>`

Expected answers must follow PawPrime's rules: net sales is `SUM(ORDER_ITEM.LINE_TOTAL)` excluding `Cancelled` orders, and AOV is net sales per non-cancelled order (`SV_COMMERCE`'s `net_sales` and `average_order_value` metrics). CoCo can't derive the cross-domain answers from the context yet, so correct them with the values below:

| # | Question | Domain | Expected answer |
|---|---|---|---|
| 1 | Net sales by customer region, H1 2026 | cross | South $27,629.34; West $24,774.03; Midwest $23,302.17; Northeast $20,145.09 |
| 2 | Net sales by loyalty tier, 2025 | cross | Bronze $98,902.48; Silver $54,326.87; Gold $23,224.96; Platinum $9,345.17 |
| 3 | Average order value by loyalty tier, 2025 | cross | Bronze $136.04; Gold $125.54; Platinum $122.96; Silver $121.54 |
| 4 | Gold-tier customers who bought Aquarium products in 2026 | cross | 7 distinct customers |
| 5 | Customers by loyalty tier | customers | Bronze 252; Silver 150; Gold 72; Platinum 26 |
| 6 | Net sales by product category, 2025 | commerce | Beds & Furniture $43,966.86; Food $31,859.82; Habitats $26,150.61; Health $25,918.86; Grooming $22,611.78; Toys $17,037.30; Treats $10,241.73; Aquarium $8,012.52 |
| 7 | Average order value by month, 2025 | commerce | 12 months, from $117.09 (Feb) to $138.44 (Jun); Jan $128.09, Dec $128.36 |

Questions 5-7 are **controls**: they stay inside one domain and should pass before and after the fix. Question 7 also checks that the agent uses the view's derived `average_order_value` metric.

> AOV here is net sales per order: total each order's lines first, then average across the tier's orders. Averaging line totals gives a different (wrong) number.

## Step 4: Run the baseline eval

**Copy-this-Prompt:**

> run eval

If CoCo asks which agent to use, pick the one from Step 2. If prompted for a metric version, choose `v3_0`, and use only built-in metrics.

When the run finishes, CoCo shows a score per question and a Snowsight link with each produced answer and the judge's reasoning.

**Expect the isolated outcome:**

- Controls (q5-q7) **pass**: each domain answers its own questions.
- Cross-domain questions (q1-q4) **fail**: the agent declines, or it invents a join that doesn't match the expected answer.

Open one cross-domain failure in Snowsight and read the agent's SQL or its refusal. Write down the scores so you can compare them in Step 6.

To learn more about agent evaluations, see [Cortex Agent evaluations](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agents-evaluations).

## Step 5: Teach the cross-domain join

Feedback rules are standing instructions the context applies on top of what it learned from the build. The missing piece is a **relationship** between two business entities: an **order** (commerce domain) belongs to a **customer** (customers domain). You know it; the data doesn't say it.

> **How a relationship rule works.** A feedback rule is not a structured join like a semantic view `RELATIONSHIPS` clause. It's a short instruction the agent reads when a question matches it. So state the entity relationship first, in business terms ("every order belongs to one customer"), then the key the SQL needs (`BILL_TO_ID = CUSTOMER_ID`). The entity wording helps the rule match business questions; the key tells the agent how to write the join.

**Copy-this-Prompt:**

> $cortex-sense feedback PAWPRIME_360: record a relationship between orders and customers. Every order belongs to exactly one customer; a customer can have many orders. An order in WORKSHOP_COMMERCE.ORDERS is linked to its customer in WORKSHOP_CUSTOMERS.CUSTOMER by ORDERS.BILL_TO_ID = CUSTOMER.CUSTOMER_ID. This is the only link between the commerce and customers domains. Order lines (ORDER_ITEM) and products (PRODUCT) reach the customer through ORDERS. For order-level measures such as average order value, total each order's lines first, then join to CUSTOMER. Use this for questions about how orders relate to customers, and for sales, orders, AOV or buyers by customer region, loyalty tier, pet type, Autoship enrollment or signup date.

CoCo drafts the feedback record and shows a confirm card with:

- **Type:** relationship
- **Rule:** every order belongs to one customer; `ORDERS.BILL_TO_ID = CUSTOMER.CUSTOMER_ID`; `ORDER_ITEM` and `PRODUCT` reach the customer through `ORDERS`; aggregate to the order before joining for order-level measures
- **Matches questions like:** how orders relate to customers; sales, orders, AOV or buyers by customer region, tier, pet type, Autoship or signup
- **Tables:** `WORKSHOP_COMMERCE.ORDERS`, `WORKSHOP_CUSTOMERS.CUSTOMER`
- **Concepts:** order, customer

Check the rule says exactly what you meant, then confirm it. If CoCo asks whether it looks right, answer `looks right` to approve and store it.

If the rule is still waiting for approval and you own the context:

**Copy-this-Prompt:**

> Approve the cross-domain join feedback rule for the PAWPRIME_360 context.

Verify it's stored:

**Copy-this-Prompt:**

> List my feedback rules for the PAWPRIME_360 context

Expect one rule:

| Type | Rule | State |
|---|---|---|
| Relationship | Every order belongs to one customer: `WORKSHOP_COMMERCE.ORDERS.BILL_TO_ID` = `WORKSHOP_CUSTOMERS.CUSTOMER.CUSTOMER_ID`. ORDER_ITEM and PRODUCT reach the customer through ORDERS; aggregate to the order before joining CUSTOMER. | active |

If it shows `needs_feedback`, it hasn't been approved yet.

## Step 6: Re-run the eval and compare

**Copy-this-Prompt:**

> run eval

Then compare the two runs:

**Copy-this-Prompt:**

> diff eval

**Expect:**

- Cross-domain questions (q1-q4) **improve** to passing.
- Controls (q5-q7) stay passing, with no regressions.

If a cross-domain question still fails, open its Snowsight link. If the agent didn't use the join, the rule probably didn't match how the question was phrased; record the rule again with that phrasing added to the "use this for" sentence, then re-run.

### Spot-check in CoCo

Ask the isolation-test question again:

**Copy-this-Prompt:**

> Using the PAWPRIME_360 context, what were net sales by customer region in the first half of 2026?

The SQL should now join `WORKSHOP_COMMERCE.ORDERS` to `WORKSHOP_CUSTOMERS.CUSTOMER` on `BILL_TO_ID = CUSTOMER_ID`, exclude `Cancelled` orders, and return South $27,629.34 first. CoCo ends the answer with a Cortex Sense citation line, which includes your feedback rule.

One rule, recorded once, connected two domains that no table, comment or semantic view connected.

## Cleanup

The context, agent, eval dataset and feedback rule live in `CORTEX_SENSE_DEMO.WORKSHOP_COMMERCE`, so the Lab 1 teardown removes them with everything else:

```bash
snow sql -c CORTEX_SENSE_DEMO_CONN -f sql/99_teardown.sql
```
