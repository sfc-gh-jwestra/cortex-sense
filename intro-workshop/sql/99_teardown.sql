-- Teardown: drops the entire workshop schema and everything in it
-- (CUSTOMER, PRODUCT, ORDERS, ORDER_ITEM, SV_PET_STORE, and any other objects).
-- Leaves the CORTEX_SENSE_DEMO database and its other schemas untouched.
DROP SCHEMA IF EXISTS CORTEX_SENSE_DEMO.WORKSHOP CASCADE;
