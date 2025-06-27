class QATemplate:
    def mainWoltQueries(self):
        return {
            "total_record_count": """
                SELECT COUNT(DISTINCT STORE_UUID) FROM data;
            """,
            "total_city_count": """
                SELECT COUNT(DISTINCT SUBMARKET) FROM data;
            """,
            "store_uuid_continuity_check": """
                -- This check requires comparing with a previous data file (e.g., 'old_data' table).
                -- Assuming 'old_data' table contains 'STORE_UUID' from the previous refresh.
                -- SELECT CAST(COUNT(DISTINCT t1.STORE_UUID) AS REAL) * 100 / COUNT(DISTINCT t2.STORE_UUID)
                -- FROM data t1 JOIN old_data t2 ON t1.STORE_UUID = t2.STORE_UUID;
                SELECT 'Manual check or comparison with previous file needed for Store UUID continuity.' AS result;
            """,
            "date_format_check": """
                -- Check DATA_COLLECTION_DATE_LOCAL for YYYYMMDD HH:MM:SS format and non-null values
                SELECT STORE_UUID, DATA_COLLECTION_DATE_LOCAL FROM data
                WHERE DATA_COLLECTION_DATE_LOCAL IS NULL
                OR NOT (DATA_COLLECTION_DATE_LOCAL REGEXP '^\\d{{8}} \\d{{2}}:\\d{{2}}:\\d{{2}}$') LIMIT 10;
            """,
            "duplicate_store_uuid_check": """
                SELECT STORE_UUID, COUNT(*) as duplicate_count
                FROM data
                GROUP BY STORE_UUID
                HAVING COUNT(*) > 1 LIMIT 10;
            """,
            "duplicate_action_url_check": """
                SELECT ACTION_URL, COUNT(*) as duplicate_count
                FROM data
                WHERE ACTION_URL IS NOT NULL AND ACTION_URL != ''
                GROUP BY ACTION_URL
                HAVING COUNT(*) > 1 LIMIT 10;
            """,
            "total_column_header_check": """
                -- This check is for the number of columns in the CSV. SQL cannot directly count CSV columns.
                -- Requires manual verification or a tool that checks file schema.
                -- Expected: 40 columns based on the spec.
                SELECT 'Manual verification needed for total column/header count (expected 40)' AS result;
            """,
            "month_of_delivery_check": """
                -- This field is not explicitly provided in the new Wolt fields. Assuming related to DATA_COLLECTION_DATE_LOCAL.
                -- Manual check for logic around 'month_of_delivery' and 'DATA_COLLECTION_DATE_LOCAL' if applicable.
                SELECT 'Manual check needed for Month Of Delivery logic' AS result;
            """,
            "data_type_numeric_check": """
                -- Check if RATING, LATITUDE, LONGITUDE, DELIVERY_FEE, FEE_AMOUNT are numeric where not null.
                SELECT STORE_UUID, RATING, LATITUDE, LONGITUDE, DELIVERY_FEE, FEE_AMOUNT FROM data
                WHERE
                    (RATING IS NOT NULL AND RATING NOT REGEXP '^-?[0-9]+(\\.[0-9]+)?$') OR
                    (LATITUDE IS NOT NULL AND LATITUDE NOT REGEXP '^-?[0-9]+(\\.[0-9]+)?$') OR
                    (LONGITUDE IS NOT NULL AND LONGITUDE NOT REGEXP '^-?[0-9]+(\\.[0-9]+)?$') OR
                    (DELIVERY_FEE IS NOT NULL AND DELIVERY_FEE NOT REGEXP '^-?[0-9]+(\\.[0-9]+)?$') OR
                    (FEE_AMOUNT IS NOT NULL AND FEE_AMOUNT NOT REGEXP '^-?[0-9]+(\\.[0-9]+)?$') LIMIT 10;
            """,
            "field_order_schema_alignment_check": """
                -- This check requires knowledge of the expected column order and presence in the CSV file.
                -- SQL cannot directly check column order or full schema alignment without metadata.
                SELECT 'Manual verification needed for field order and schema alignment' AS result;
            """,
            "main_cuisine_check": """
                -- Fields like 'cuisine_name' or 'main_cuisine' are not directly provided. Assuming related to 'TYPE' or 'ANALYTICS_LABEL'.
                -- Manual check to ensure logic for main cuisine extraction is correct if applicable.
                SELECT 'Manual check needed for Main Cuisine logic' AS result;
            """,
            "cuisine_name_check": """
                -- Fields like 'cuisine_name' are not directly provided. Assuming related to 'TYPE' or 'ANALYTICS_LABEL'.
                -- Manual check for format and non-null status of cuisine name.
                SELECT 'Manual check needed for Cuisine Name format and non-null' AS result;
            """,
            "country_code_check": """
                -- Check if COUNTRY is a 3-letter uppercase code
                SELECT STORE_UUID, COUNTRY FROM data
                WHERE COUNTRY IS NULL OR NOT (COUNTRY REGEXP '^[A-Z]{3}$' ) LIMIT 10;
            """,
            "is_orderable_boolean_check": """
                -- Check if IS_ORDERABLE is a boolean value (true/false, 0/1)
                SELECT STORE_UUID, IS_ORDERABLE FROM data
                WHERE IS_ORDERABLE IS NULL OR (IS_ORDERABLE NOT IN ('true', 'false', 'True', 'False', 0, 1)) LIMIT 10;
            """,
            "missing_value_null_alignment_check": """
                -- This is a general principle. Individual field queries should check for IS NULL or empty strings.
                SELECT 'General principle: ensure missing values are NULL, check individual field queries' AS result;
            """,
            "missing_restaurant_address_check": """
                -- Check for empty or null BASE_DELIVERY_ADDRESS
                SELECT STORE_UUID, BASE_DELIVERY_ADDRESS FROM data WHERE BASE_DELIVERY_ADDRESS IS NULL OR TRIM(BASE_DELIVERY_ADDRESS) = '' LIMIT 10;
            """,
            "missing_store_name_check": """
                SELECT STORE_UUID, STORE_NAME FROM data WHERE STORE_NAME IS NULL OR TRIM(STORE_NAME) = '' LIMIT 10;
            """,
            "action_url_format_check": """
                -- Basic URL format check for ACTION_URL
                SELECT STORE_UUID, ACTION_URL FROM data
                WHERE ACTION_URL IS NOT NULL AND ACTION_URL != ''
                AND NOT (ACTION_URL REGEXP '^(http|https)://[a-zA-Z0-9\\-\\.]+\\.[a-zA-Z]{2,}(/\\S*)?$') LIMIT 10;
            """,
            "rating_value_check": """
                -- Check for non-zero or null RATING values where applicable
                SELECT STORE_UUID, RATING FROM data WHERE RATING IS NULL OR RATING = 0 LIMIT 10;
            """,
            "rating_text_non_empty_check": """
                -- Check if RATING_TEXT is not empty where RATING is present
                SELECT STORE_UUID, RATING, RATING_TEXT FROM data
                WHERE RATING IS NOT NULL AND (RATING_TEXT IS NULL OR TRIM(RATING_TEXT) = '') LIMIT 10;
            """,
            "latitude_longitude_check": """
                -- Check for empty or null LATITUDE/LONGITUDE or both being 0
                SELECT STORE_UUID, LATITUDE, LONGITUDE FROM data
                WHERE LATITUDE IS NULL OR LONGITUDE IS NULL OR (LATITUDE = 0 AND LONGITUDE = 0) LIMIT 10;
            """,
            "restaurant_delivery_currency_check": """
                -- No explicit currency field provided. Assuming related to FEE_AMOUNT if it implies currency.
                -- Manual check needed for currency field values (e.g., ISO 4217 codes like USD, EUR).
                SELECT 'Manual check needed for Restaurant Delivery Currency' AS result;
            """,
            "delivery_fee_empty_check": """
                -- Check for empty or null DELIVERY_FEE / FEE_AMOUNT
                SELECT STORE_UUID, DELIVERY_FEE, FEE_AMOUNT FROM data WHERE DELIVERY_FEE IS NULL OR TRIM(DELIVERY_FEE) = '' OR FEE_AMOUNT IS NULL OR TRIM(FEE_AMOUNT) = '' LIMIT 10;
            """,
            "delivery_minimum_order_value_check": """
                -- No explicit field provided. Manual check needed.
                SELECT 'Manual check needed for Restaurant Delivery Minimum Order Value' AS result;
            """,
            "self_delivery_boolean_check": """
                -- No explicit field provided. Manual check needed for boolean values if applicable.
                SELECT 'Manual check needed for Self-Delivery boolean value' AS result;
            """,
            "marketplace_boolean_check": """
                -- No explicit field provided. Manual check needed for boolean values if applicable.
                SELECT 'Manual check needed for Marketplace boolean value' AS result;
            """,
            "restaurant_full_address_check": """
                -- Ensuring BASE_DELIVERY_ADDRESS is not null/empty and formatted correctly (manual check).
                SELECT STORE_UUID, BASE_DELIVERY_ADDRESS FROM data WHERE BASE_DELIVERY_ADDRESS IS NULL OR TRIM(BASE_DELIVERY_ADDRESS) = '' LIMIT 10;
            """,
            "request_count_check": """
                -- No explicit field provided. Manual check needed for 'request_count' and non-null value.
                SELECT 'Manual check needed for Request Count and non-null value' AS result;
            """,
            "opening_hours_format_check": """
                -- This query is a placeholder. Actual validation of `STORE_AVAILABILITY` for opening hours
                -- would depend on its exact format (e.g., JSON string) and would require more advanced parsing logic
                -- which SQLite's built-in REGEXP might not fully support for complex cases.
                SELECT 'Manual check required for STORE_AVAILABILITY (opening hours) format and values' AS result;
            """
        }

    def woltAdditionalQueries(self):
        return {
            "unacceptable_characters_check": """
                -- This query is a placeholder for checking unacceptable characters.
                -- It would require specific regex patterns to identify nested quotations, curly quotes, and UTF-8 values.
                -- Example: SELECT column_name FROM data WHERE column_name REGEXP '[""'']' OR column_name LIKE '%\\xEF\\xBB\\xBF%';
                SELECT 'Manual check required for unacceptable characters in text fields (nested quotes, curly quotes, UTF-8 issues)' AS result;
            """
        } 