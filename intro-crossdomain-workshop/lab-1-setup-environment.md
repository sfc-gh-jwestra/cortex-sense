# Lab 1: Set Up Two Domains

## The storyline

You are on the analytics team at **PawPrime**, an online retailer of pet products. Customers shop on the web, through the mobile app, or with **Autoship** (recurring deliveries). The catalog covers dog, cat, fish, bird, small-animal and reptile supplies across eight categories: Food, Treats, Toys, Health, Grooming, Beds & Furniture, Aquarium and Habitats.

PawPrime's data is owned by two teams, each in its own schema:

| Domain | Owner | Schema | What it holds |
|---|---|---|---|
| Customers | Customer team | `CORTEX_SENSE_DEMO.WORKSHOP_CUSTOMERS` | Who the customer is: region, loyalty tier, pet type, Autoship enrollment |
| Commerce | Commerce team | `CORTEX_SENSE_DEMO.WORKSHOP_COMMERCE` | What was bought: orders, order lines, products |

Each team built a semantic view for its own domain. Neither team documented how the two domains connect. Business users, though, keep asking questions that cross the line: *net sales by customer region*, *average order value by loyalty tier*, *how many Gold customers bought aquarium gear*.

This workshop shows how a single **Cortex Sense context** over both domains answers single-domain questions out of the box, fails on cross-domain questions, and then answers them after you publish the order-to-customer relationship in a Business Ontology.

In this lab you build the data foundation:

| Object | Schema | What it holds |
|---|---|---|
| `CUSTOMER` | `WORKSHOP_CUSTOMERS` | 500 customers: name, email, state, region, signup date, loyalty tier, primary pet type, Autoship enrollment |
| `SV_CUSTOMERS` | `WORKSHOP_CUSTOMERS` | Semantic view over `CUSTOMER`: customer count and Autoship rate by region, tier, pet type, signup cohort |
| `PRODUCT` | `WORKSHOP_COMMERCE` | 60 products: name, category, pet type, brand, list price, unit cost, active flag |
| `ORDERS` | `WORKSHOP_COMMERCE` | 3,000 orders over two years: billing account, date, status, channel, shipping fee, discount |
| `ORDER_ITEM` | `WORKSHOP_COMMERCE` | ~7,500 order lines: product, quantity, unit price paid, line total |
| `SV_COMMERCE` | `WORKSHOP_COMMERCE` | Semantic view over orders, lines and products: gross and net sales, margin, units, order count, AOV |

The data is synthetic and deterministic, so everyone in the workshop sees the same numbers.

> The order table is named `ORDERS` because `ORDER` is a reserved word in SQL.

### Business rules baked into the data

- **Revenue** is `SUM(ORDER_ITEM.LINE_TOTAL)`. Never sum columns on `ORDERS` as revenue.
- **Net sales** exclude orders with `ORDER_STATUS = 'Cancelled'`. So do net order count, net units and **average order value** (net sales per non-cancelled order).
- **Gross margin** is `LINE_TOTAL - QUANTITY * PRODUCT.UNIT_COST`.
- Shipping is free on orders over $49.

### The gap

`ORDERS` has a column `BILL_TO_ID`, documented only as "Billing account reference". It holds the customer's `CUSTOMER_ID`, but nothing says so: not the column name, not a comment, not a semantic view relationship. That missing link is what you teach the context in Lab 3.

## Setup steps

### Prerequisites

- A Snowflake role that can create schemas in `CORTEX_SENSE_DEMO` (for example `ACCOUNTADMIN` or `SYSADMIN`) and a running warehouse
- The [Snowflake CLI](https://docs.snowflake.com/en/developer-guide/snowflake-cli/index) (`snow`) with a connection configured
- Cortex Code (CoCo) connected to the same account and role

The commands below use the connection `CORTEX_SENSE_DEMO_CONN` and are run from this workshop folder. Swap in your own connection name.

### Step 1: Create both domains

```bash
snow sql -c CORTEX_SENSE_DEMO_CONN --enable-templating NONE -f sql/01_create_domains.sql
```

This script:

1. Creates the `CORTEX_SENSE_DEMO` database if needed, and the `WORKSHOP_CUSTOMERS` and `WORKSHOP_COMMERCE` schemas
2. Creates `CUSTOMER` in the customers domain and `PRODUCT`, `ORDERS`, `ORDER_ITEM` in the commerce domain, with comments on every table and column
3. Loads synthetic data using `GENERATOR` with seeded randomness

It is rerunnable: each run recreates the tables with the same data.

### Step 2: Create the semantic views

```bash
snow sql -c CORTEX_SENSE_DEMO_CONN --enable-templating NONE -f sql/02_create_semantic_views.sql
```

This creates one semantic view per domain:

- `WORKSHOP_CUSTOMERS.SV_CUSTOMERS`: dimensions region, state, loyalty tier, primary pet type, Autoship flag, signup date/month/year; metrics `customer_count`, `autoship_customer_count`, and the derived `autoship_rate`
- `WORKSHOP_COMMERCE.SV_COMMERCE`: relationships `ORDER_ITEM -> ORDERS` and `ORDER_ITEM -> PRODUCT`; gross metrics `revenue`, `units_sold`, `order_count`, `gross_margin`, `total_discounts`, `total_shipping`; net metrics (Cancelled excluded) `net_sales`, `net_units_sold`, `net_order_count`; derived metrics `average_order_value`, `units_per_order`, `gross_margin_pct`

> **Derived metrics** have no table prefix. They're defined on the whole view and combine metrics from different tables: `average_order_value` is `net_sales` (from order lines) divided by `net_order_count` (from orders).

> Neither view relates orders to customers. That's intentional.

### Step 3: Verify

```sql
SELECT
  (SELECT COUNT(*) FROM CORTEX_SENSE_DEMO.WORKSHOP_CUSTOMERS.CUSTOMER)  AS customers,
  (SELECT COUNT(*) FROM CORTEX_SENSE_DEMO.WORKSHOP_COMMERCE.PRODUCT)    AS products,
  (SELECT COUNT(*) FROM CORTEX_SENSE_DEMO.WORKSHOP_COMMERCE.ORDERS)     AS orders,
  (SELECT COUNT(*) FROM CORTEX_SENSE_DEMO.WORKSHOP_COMMERCE.ORDER_ITEM) AS order_items;

SHOW SEMANTIC VIEWS IN SCHEMA CORTEX_SENSE_DEMO.WORKSHOP_CUSTOMERS;
SHOW SEMANTIC VIEWS IN SCHEMA CORTEX_SENSE_DEMO.WORKSHOP_COMMERCE;
```

Expect 500 customers, 60 products, 3,000 orders, 7,559 order items, and one semantic view in each schema.

## Ask each domain a question

Each semantic view answers its own domain's questions. Snowflake works out the joins inside the view.

**Customers:** how many customers are in each loyalty tier?

```sql
SELECT *
FROM SEMANTIC_VIEW(
    CORTEX_SENSE_DEMO.WORKSHOP_CUSTOMERS.SV_CUSTOMERS
    DIMENSIONS customers.loyalty_tier
    METRICS customers.customer_count
)
ORDER BY customer_count DESC;
```

Expect Bronze 252, Silver 150, Gold 72, Platinum 26.

**Commerce:** what were net sales by product category in 2025?

```sql
SELECT *
FROM SEMANTIC_VIEW(
    CORTEX_SENSE_DEMO.WORKSHOP_COMMERCE.SV_COMMERCE
    DIMENSIONS products.category
    METRICS order_items.net_sales
    WHERE orders.order_year = 2025
)
ORDER BY net_sales DESC;
```

Expect Beds & Furniture first at about $43,967 and Aquarium last at about $8,013. `net_sales` already excludes Cancelled orders, so the query needs no status filter.

**Commerce, derived metric:** what was average order value by month in 2025?

```sql
SELECT *
FROM SEMANTIC_VIEW(
    CORTEX_SENSE_DEMO.WORKSHOP_COMMERCE.SV_COMMERCE
    DIMENSIONS orders.order_month
    METRICS average_order_value
    WHERE orders.order_year = 2025
)
ORDER BY order_month;
```

Expect 12 rows, from about $117.09 in February to about $138.44 in June.

Now try *net sales by customer region*. There's no view, or relationship in either view, that can answer it. In Lab 2 you build a context over both domains; in Lab 3 you teach it how they connect.

## Teardown

When the workshop is over, drop both domain schemas and everything in them (tables, semantic views, the context, agent and eval data from Labs 2-3):

```bash
snow sql -c CORTEX_SENSE_DEMO_CONN -f sql/99_teardown.sql
```

The `CORTEX_SENSE_DEMO` database and its other schemas are left in place.
