-- Teardown: drops both workshop domain schemas and everything in them
-- (tables, semantic views, the PAWPRIME_360 context, agent, eval datasets and feedback).
-- Leaves the CORTEX_SENSE_DEMO database and its other schemas untouched.
DROP SCHEMA IF EXISTS CORTEX_SENSE_DEMO.WORKSHOP_COMMERCE CASCADE;
DROP SCHEMA IF EXISTS CORTEX_SENSE_DEMO.WORKSHOP_CUSTOMERS CASCADE;
