-- One semantic view per domain. Neither crosses domains: there is no ORDERS -> CUSTOMER relationship.

-- ── Customers domain ─────────────────────────────────────────────
CREATE OR REPLACE SEMANTIC VIEW CORTEX_SENSE_DEMO.WORKSHOP_CUSTOMERS.SV_CUSTOMERS
  TABLES (
    customers AS CORTEX_SENSE_DEMO.WORKSHOP_CUSTOMERS.CUSTOMER PRIMARY KEY (CUSTOMER_ID)
      WITH SYNONYMS = ('members', 'shoppers')
      COMMENT = 'Customers of the online pet store, one row per customer account'
  )
  DIMENSIONS (
    customers.customer_id AS CUSTOMER_ID COMMENT = 'Unique customer identifier',
    customers.customer_name AS FIRST_NAME || ' ' || LAST_NAME WITH SYNONYMS = ('customer') COMMENT = 'Customer full name',
    customers.state AS STATE WITH SYNONYMS = ('state code') COMMENT = 'US state code of the shipping address',
    customers.region AS REGION WITH SYNONYMS = ('sales region') COMMENT = 'US sales region: West, Midwest, South, Northeast',
    customers.signup_date AS SIGNUP_DATE WITH SYNONYMS = ('join date', 'account created date') COMMENT = 'Date the customer created an account',
    customers.signup_month AS DATE_TRUNC('MONTH', SIGNUP_DATE) COMMENT = 'Month the customer signed up',
    customers.signup_year AS YEAR(SIGNUP_DATE) COMMENT = 'Year the customer signed up (cohort year)',
    customers.loyalty_tier AS LOYALTY_TIER WITH SYNONYMS = ('tier', 'membership level') COMMENT = 'Loyalty program tier: Bronze, Silver, Gold, Platinum',
    customers.primary_pet_type AS PRIMARY_PET_TYPE WITH SYNONYMS = ('pet type', 'species') COMMENT = 'Pet type reported at signup: Dog, Cat, Fish, Bird, Small Animal, Reptile',
    customers.is_autoship AS IS_AUTOSHIP WITH SYNONYMS = ('subscriber', 'autoship member') COMMENT = 'TRUE if enrolled in recurring Autoship delivery'
  )
  METRICS (
    customers.customer_count AS COUNT(customers.customer_id) WITH SYNONYMS = ('number of customers', 'signups') COMMENT = 'Count of customers',
    customers.autoship_customer_count AS COUNT_IF(customers.is_autoship) WITH SYNONYMS = ('subscribers') COMMENT = 'Customers enrolled in Autoship',
    -- Derived metric: view-scoped (no table prefix), built from the two metrics above
    autoship_rate AS DIV0(customers.autoship_customer_count, customers.customer_count)
      WITH SYNONYMS = ('autoship penetration', 'subscription rate') COMMENT = 'Derived: share of customers enrolled in Autoship (0-1)'
  )
  COMMENT = 'Customer domain: segmentation, loyalty tier, region, signup cohort and Autoship enrollment'
  -- Verified queries use plain SQL over the logical tables: table names get a "__" prefix
  -- (customers -> __customers) and columns are the logical dimension/fact names above.
  -- "Customers by loyalty tier" is left out on purpose: it is a Lab 3 eval control.
  AI_VERIFIED_QUERIES (
    autoship_rate_by_region AS (
      QUESTION 'What share of customers are on Autoship in each region?'
      ONBOARDING_QUESTION TRUE
      SQL 'SELECT region, DIV0(COUNT_IF(is_autoship), COUNT(customer_id)) AS autoship_rate FROM __customers GROUP BY region ORDER BY autoship_rate DESC'
    ),
    signups_by_year AS (
      QUESTION 'How many customers signed up each year?'
      SQL 'SELECT signup_year, COUNT(customer_id) AS customer_count FROM __customers GROUP BY signup_year ORDER BY signup_year'
    ),
    platinum_by_pet_type AS (
      QUESTION 'Which pet type has the most Platinum customers?'
      SQL 'SELECT primary_pet_type, COUNT(customer_id) AS customer_count FROM __customers WHERE loyalty_tier = ''Platinum'' GROUP BY primary_pet_type ORDER BY customer_count DESC'
    ),
    autoship_customers_west AS (
      QUESTION 'How many Autoship customers are in the West region?'
      SQL 'SELECT COUNT_IF(is_autoship) AS autoship_customer_count FROM __customers WHERE region = ''West'''
    ),
    signups_by_month_2025 AS (
      QUESTION 'How many customers signed up each month in 2025?'
      SQL 'SELECT signup_month, COUNT(customer_id) AS customer_count FROM __customers WHERE signup_year = 2025 GROUP BY signup_month ORDER BY signup_month'
    ),
    top_states_by_customers AS (
      QUESTION 'What are the top 5 states by number of customers?'
      SQL 'SELECT state, COUNT(customer_id) AS customer_count FROM __customers GROUP BY state ORDER BY customer_count DESC LIMIT 5'
    )
  );

-- ── Commerce domain ──────────────────────────────────────────────
-- Net = excluding Cancelled orders. Gross metrics (revenue, order_count) keep every status.
CREATE OR REPLACE SEMANTIC VIEW CORTEX_SENSE_DEMO.WORKSHOP_COMMERCE.SV_COMMERCE
  TABLES (
    products AS CORTEX_SENSE_DEMO.WORKSHOP_COMMERCE.PRODUCT PRIMARY KEY (PRODUCT_ID)
      WITH SYNONYMS = ('catalog', 'SKUs') COMMENT = 'Pet supplies product catalog, one row per product',
    orders AS CORTEX_SENSE_DEMO.WORKSHOP_COMMERCE.ORDERS PRIMARY KEY (ORDER_ID)
      WITH SYNONYMS = ('purchases', 'transactions') COMMENT = 'Order headers, one row per order',
    order_items AS CORTEX_SENSE_DEMO.WORKSHOP_COMMERCE.ORDER_ITEM PRIMARY KEY (ORDER_ITEM_ID)
      WITH SYNONYMS = ('order lines', 'line items') COMMENT = 'Order line items, one row per product on an order'
  )
  RELATIONSHIPS (
    items_to_orders AS order_items (ORDER_ID) REFERENCES orders,
    items_to_products AS order_items (PRODUCT_ID) REFERENCES products
  )
  FACTS (
    orders.is_net_order AS IFF(ORDER_STATUS = 'Cancelled', 0, 1) COMMENT = '1 if the order is not Cancelled, else 0',
    orders.shipping_fee AS SHIPPING_FEE COMMENT = 'Shipping fee charged in USD (free over $49)',
    orders.discount_amount AS DISCOUNT_AMOUNT COMMENT = 'Order-level promo discount in USD',
    order_items.line_total AS LINE_TOTAL COMMENT = 'Line revenue in USD: quantity x price paid, before order-level discount',
    order_items.net_line_total AS order_items.line_total * orders.is_net_order COMMENT = 'Line revenue in USD, zero for Cancelled orders',
    order_items.quantity AS QUANTITY COMMENT = 'Units on the line',
    order_items.net_quantity AS order_items.quantity * orders.is_net_order COMMENT = 'Units on the line, zero for Cancelled orders',
    order_items.unit_price_paid AS UNIT_PRICE COMMENT = 'Price per unit paid at time of order in USD',
    order_items.line_cost AS order_items.quantity * products.unit_cost COMMENT = 'Line cost in USD at current unit cost',
    products.unit_cost AS UNIT_COST COMMENT = 'Current unit cost in USD',
    products.list_price AS UNIT_PRICE COMMENT = 'Current list price in USD'
  )
  DIMENSIONS (
    products.product_id AS PRODUCT_ID COMMENT = 'Unique product identifier (SKU)',
    products.product_name AS PRODUCT_NAME WITH SYNONYMS = ('item', 'SKU') COMMENT = 'Product display name',
    products.category AS CATEGORY WITH SYNONYMS = ('product category') COMMENT = 'Food, Treats, Toys, Health, Grooming, Beds & Furniture, Aquarium, Habitats',
    products.pet_type AS PET_TYPE WITH SYNONYMS = ('product pet type') COMMENT = 'Pet type the product is for: Dog, Cat, Fish, Bird, Small Animal, Reptile',
    products.brand AS BRAND COMMENT = 'Product brand',
    products.is_active AS IS_ACTIVE COMMENT = 'FALSE if the product is discontinued',
    orders.order_id AS ORDER_ID COMMENT = 'Unique order identifier',
    orders.order_date AS ORDER_DATE WITH SYNONYMS = ('purchase date') COMMENT = 'Date the order was placed',
    orders.order_month AS DATE_TRUNC('MONTH', ORDER_DATE) COMMENT = 'Month the order was placed',
    orders.order_quarter AS DATE_TRUNC('QUARTER', ORDER_DATE) COMMENT = 'Quarter the order was placed',
    orders.order_year AS YEAR(ORDER_DATE) COMMENT = 'Year the order was placed',
    orders.order_status AS ORDER_STATUS COMMENT = 'Delivered, Shipped, Processing, Cancelled, Returned',
    orders.channel AS CHANNEL WITH SYNONYMS = ('purchase channel', 'sales channel') COMMENT = 'Purchase channel: Web, Mobile App, Autoship',
    -- Join keys, exposed so verified queries can join the logical tables
    order_items.order_id AS ORDER_ID COMMENT = 'Order this line belongs to',
    order_items.product_id AS PRODUCT_ID COMMENT = 'Product purchased on this line'
  )
  METRICS (
    order_items.revenue AS SUM(order_items.line_total)
      WITH SYNONYMS = ('gross sales', 'gross revenue') COMMENT = 'Product revenue in USD, all order statuses including Cancelled',
    order_items.net_sales AS SUM(order_items.net_line_total)
      WITH SYNONYMS = ('sales', 'net revenue') COMMENT = 'Product revenue in USD excluding Cancelled orders',
    order_items.units_sold AS SUM(order_items.quantity) WITH SYNONYMS = ('gross units') COMMENT = 'Units on all orders including Cancelled',
    order_items.net_units_sold AS SUM(order_items.net_quantity) WITH SYNONYMS = ('units', 'quantity sold') COMMENT = 'Units excluding Cancelled orders',
    order_items.gross_margin AS SUM(order_items.line_total) - SUM(order_items.line_cost) WITH SYNONYMS = ('margin', 'profit') COMMENT = 'Revenue minus cost at current unit cost, all statuses',
    orders.order_count AS COUNT(orders.order_id) WITH SYNONYMS = ('gross orders') COMMENT = 'All orders including Cancelled',
    orders.net_order_count AS SUM(orders.is_net_order) WITH SYNONYMS = ('number of orders', 'net orders') COMMENT = 'Orders excluding Cancelled',
    orders.total_discounts AS SUM(orders.discount_amount) WITH SYNONYMS = ('promo discounts'),
    orders.total_shipping AS SUM(orders.shipping_fee) WITH SYNONYMS = ('shipping revenue'),
    -- Derived metrics: view-scoped (no table prefix), combining metrics across logical tables
    average_order_value AS DIV0(order_items.net_sales, orders.net_order_count)
      WITH SYNONYMS = ('AOV', 'average basket size')
      COMMENT = 'Derived: net sales per non-cancelled order (before discounts, excluding shipping)',
    units_per_order AS DIV0(order_items.net_units_sold, orders.net_order_count)
      COMMENT = 'Derived: average units per non-cancelled order',
    gross_margin_pct AS DIV0(order_items.gross_margin, order_items.revenue)
      WITH SYNONYMS = ('margin rate', 'margin percent') COMMENT = 'Derived: gross margin as a share of revenue (0-1)'
  )
  COMMENT = 'Commerce domain: orders, order items and products. Net metrics exclude Cancelled orders.'
  -- Verified queries: plain SQL over the logical tables (__orders, __order_items, __products) and
  -- their logical columns. Net = order_status <> 'Cancelled'. None repeats a Lab 3 eval question;
  -- AOV is left out so the AOV control gets no hint.
  AI_VERIFIED_QUERIES (
    net_sales_by_channel_2026 AS (
      QUESTION 'What were net sales by sales channel in 2026?'
      ONBOARDING_QUESTION TRUE
      SQL 'SELECT o.channel, SUM(i.line_total) AS net_sales FROM __order_items AS i JOIN __orders AS o ON i.order_id = o.order_id WHERE o.order_status <> ''Cancelled'' AND o.order_year = 2026 GROUP BY o.channel ORDER BY net_sales DESC'
    ),
    top_products_net_sales_2025 AS (
      QUESTION 'What were the top 5 products by net sales in 2025?'
      SQL 'SELECT p.product_name, SUM(i.line_total) AS net_sales FROM __order_items AS i JOIN __orders AS o ON i.order_id = o.order_id JOIN __products AS p ON i.product_id = p.product_id WHERE o.order_status <> ''Cancelled'' AND o.order_year = 2025 GROUP BY p.product_name ORDER BY net_sales DESC LIMIT 5'
    ),
    gross_margin_pct_by_category AS (
      QUESTION 'What is the gross margin percentage by product category?'
      ONBOARDING_QUESTION TRUE
      SQL 'SELECT p.category, DIV0(SUM(i.line_total) - SUM(i.quantity * p.unit_cost), SUM(i.line_total)) AS gross_margin_pct FROM __order_items AS i JOIN __products AS p ON i.product_id = p.product_id GROUP BY p.category ORDER BY gross_margin_pct DESC'
    ),
    cancelled_orders_by_channel_2025 AS (
      QUESTION 'How many orders were cancelled in 2025, by channel?'
      SQL 'SELECT channel, COUNT(order_id) AS cancelled_order_count FROM __orders WHERE order_status = ''Cancelled'' AND order_year = 2025 GROUP BY channel ORDER BY cancelled_order_count DESC'
    ),
    net_sales_by_quarter_2026 AS (
      QUESTION 'What were net sales and net orders by quarter in 2026 (data through October)?'
      SQL 'SELECT o.order_quarter, SUM(i.line_total) AS net_sales, COUNT(DISTINCT o.order_id) AS net_order_count FROM __order_items AS i JOIN __orders AS o ON i.order_id = o.order_id WHERE o.order_status <> ''Cancelled'' AND o.order_year = 2026 GROUP BY o.order_quarter ORDER BY o.order_quarter'
    ),
    net_units_by_pet_type_2025 AS (
      QUESTION 'How many units were sold for each pet type in 2025?'
      SQL 'SELECT p.pet_type, SUM(i.quantity) AS net_units_sold FROM __order_items AS i JOIN __orders AS o ON i.order_id = o.order_id JOIN __products AS p ON i.product_id = p.product_id WHERE o.order_status <> ''Cancelled'' AND o.order_year = 2025 GROUP BY p.pet_type ORDER BY net_units_sold DESC'
    )
  );
