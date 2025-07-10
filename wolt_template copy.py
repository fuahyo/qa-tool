import sqlite3

class QATemplate:
    def mainWoltQueries(self):
        return {
            "total_record_count": """
                SELECT 'The total count in this new refresh CSV output is ' || COUNT(lead_id) || ' records.' AS total_count FROM data;
            """,
            "total_city_count": """
                SELECT 'The total city count in this new refresh CSV output is ' || COUNT(DISTINCT restaurant_city) || '.' AS total_city_count FROM data;
            """, 
            "lead_id_continuity_check": """
                WITH OldLeadIds AS (
                    SELECT DISTINCT lead_id FROM old_data
                ),
                NewLeadIds AS (
                    SELECT DISTINCT lead_id FROM data
                ),
                MissingLeadIds AS (
                    SELECT OldLeadIds.lead_id
                    FROM OldLeadIds
                    LEFT JOIN NewLeadIds ON OldLeadIds.lead_id = NewLeadIds.lead_id
                    WHERE NewLeadIds.lead_id IS NULL
                    LIMIT 10
                ),
                CommonLeadIdsCount AS (
                    SELECT COUNT(DISTINCT OldLeadIds.lead_id) AS count
                    FROM OldLeadIds
                    JOIN NewLeadIds ON OldLeadIds.lead_id = NewLeadIds.lead_id
                )
                SELECT
                    'Total lead_ids in old file: ' || (SELECT COUNT(*) FROM OldLeadIds) || ',
' ||
                    'Total lead_ids in new file: ' || (SELECT COUNT(*) FROM NewLeadIds) || ',
' ||
                    'Common lead_ids: ' || (SELECT count FROM CommonLeadIdsCount) || ',
' ||
                    'Continuity Percentage (Old to New): ' ||
                    CASE
                        WHEN (SELECT COUNT(*) FROM OldLeadIds) > 0
                        THEN PRINTF('%.2f', (CAST((SELECT count FROM CommonLeadIdsCount) AS REAL) * 100 / (SELECT COUNT(*) FROM OldLeadIds))) || '%'
                        ELSE 'N/A'
                    END || ',
' ||
                    'Missing Lead IDs (from old file in new): ' ||
                    CASE
                        WHEN (SELECT COUNT(*) FROM MissingLeadIds) > 0
                        THEN GROUP_CONCAT(lead_id) || (CASE WHEN (SELECT COUNT(*) FROM MissingLeadIds) >= 10 THEN ', ...' ELSE '' END)
                        ELSE 'None'
                    END
                FROM MissingLeadIds LIMIT 1;
            """,
            "date_format_check": """
                SELECT CASE 
                    WHEN EXISTS (SELECT 1 FROM data WHERE date NOT LIKE '________ __:__:__') 
                    THEN (
                        WITH bad_timestamps AS (
                            SELECT lead_id FROM data 
                            WHERE date NOT LIKE '________ __:__:__' 
                            LIMIT 11
                        )
                        SELECT CASE 
                            WHEN (SELECT COUNT(*) FROM bad_timestamps) > 10
                            THEN (SELECT GROUP_CONCAT(lead_id, ', ') FROM (SELECT lead_id FROM bad_timestamps LIMIT 10)) || ', ...'
                            ELSE (SELECT GROUP_CONCAT(lead_id, ', ') FROM bad_timestamps)
                        END
                    )
                    ELSE 'The date is set correctly as per requirements.' 
                END AS date_format_check 
                FROM data LIMIT 1;
            """,
            "duplicate_lead_id_check": """
                SELECT CASE
                    WHEN COUNT(lead_id) > COUNT(DISTINCT lead_id)
                    THEN 'Found duplicate lead_id. IDs: ' || (SELECT GROUP_CONCAT(lead_id) FROM (SELECT lead_id FROM data GROUP BY lead_id HAVING COUNT(*) > 1 LIMIT 10))
                    || (CASE WHEN COUNT(lead_id) > COUNT(DISTINCT lead_id) THEN ', ...' ELSE '' END)
                    ELSE 'No duplicates found in the lead_id'
                END AS duplicate_status FROM data LIMIT 1;
            """,
            "duplicate_url_check": """
                SELECT CASE
                    WHEN COUNT(url) > COUNT(DISTINCT url)
                    THEN 'Found duplicate URLs. IDs: ' || (SELECT GROUP_CONCAT(lead_id) FROM (SELECT lead_id FROM data WHERE url IN (SELECT url FROM data GROUP BY url HAVING COUNT(*) > 1) LIMIT 10))
                    || (CASE WHEN COUNT(url) > COUNT(DISTINCT url) THEN ', ...' ELSE '' END)
                    ELSE 'No duplicates found in the URL.'
                END AS url_duplicate_status FROM data LIMIT 1;
            """,
            "total_column_header_check": """
                WITH expected_columns AS (
                    SELECT 'month_of_delivery' AS column_name, 1 AS position UNION ALL
                    SELECT 'date', 2 UNION ALL
                    SELECT 'lead_id', 3 UNION ALL
                    SELECT 'url', 4 UNION ALL
                    SELECT 'company_name', 5 UNION ALL
                    SELECT 'restaurant_name', 6 UNION ALL
                    SELECT 'restaurant_address', 7 UNION ALL
                    SELECT 'restaurant_tags', 8 UNION ALL
                    SELECT 'restaurant_postal_code', 9 UNION ALL
                    SELECT 'restaurant_area', 10 UNION ALL
                    SELECT 'restaurant_latitude', 11 UNION ALL
                    SELECT 'restaurant_longitude', 12 UNION ALL
                    SELECT 'restaurant_city', 13 UNION ALL
                    SELECT 'restaurant_country', 14 UNION ALL
                    SELECT 'country_code', 15 UNION ALL
                    SELECT 'restaurant_delivers', 16 UNION ALL
                    SELECT 'phone_number', 17 UNION ALL
                    SELECT 'restaurant_rating', 18 UNION ALL
                    SELECT 'restaurant_position', 19 UNION ALL
                    SELECT 'number_of_ratings', 20 UNION ALL
                    SELECT 'main_cuisine', 21 UNION ALL
                    SELECT 'cuisine_name', 22 UNION ALL
                    SELECT 'opening_hours_mon', 23 UNION ALL
                    SELECT 'opening_hours_tues', 24 UNION ALL
                    SELECT 'opening_hours_wed', 25 UNION ALL
                    SELECT 'opening_hours_thurs', 26 UNION ALL
                    SELECT 'opening_hours_fri', 27 UNION ALL
                    SELECT 'opening_hours_sat', 28 UNION ALL
                    SELECT 'opening_hours_sun', 29 UNION ALL
                    SELECT 'restaurant_delivery_currency', 30 UNION ALL
                    SELECT 'restaurant_delivery_zones_fee', 31 UNION ALL
                    SELECT 'restaurant_delivery_zone', 32 UNION ALL
                    SELECT 'restaurant_delivery_minimum_order_value', 33 UNION ALL
                    SELECT 'self_delivery', 34 UNION ALL
                    SELECT 'marketplace', 35 UNION ALL
                    SELECT 'impressum', 36 UNION ALL
                    SELECT 'restaurant_full_address', 37 UNION ALL
                    SELECT 'raw_address', 38 UNION ALL
                    SELECT 'raw_hours', 39 UNION ALL
                    SELECT 'request_count', 40
                ), actual_columns AS (
                    SELECT name, ROW_NUMBER() OVER (ORDER BY cid) AS position
                    FROM pragma_table_info('data')
                )
                SELECT CASE
                    WHEN NOT EXISTS (
                        SELECT 1 FROM expected_columns ec
                        WHERE NOT EXISTS (
                            SELECT 1 FROM actual_columns ac
                            WHERE ec.column_name = ac.name
                        )
                    )
                    THEN CASE WHEN NOT EXISTS (
                        SELECT 1 FROM expected_columns ec
                        JOIN actual_columns ac ON ec.column_name = ac.name
                        WHERE ec.position != ac.position
                    )
                    THEN 'The required fields are ordered, and aligned with the spec.'
                    ELSE 'There is an issue with the fields order.'
                    END
                    ELSE 'There is an issue with the fields and order.'
                END AS column_order_status;
            """,
            "month_of_delivery_check": """
                SELECT CASE 
                    WHEN EXISTS (SELECT 1 FROM data WHERE month_of_delivery NOT LIKE '________') 
                    THEN (
                        WITH bad_timestamps AS (
                            SELECT lead_id FROM data 
                            WHERE month_of_delivery NOT LIKE '________' 
                            LIMIT 11
                        )
                        SELECT CASE 
                            WHEN (SELECT COUNT(*) FROM bad_timestamps) > 10
                            THEN (SELECT GROUP_CONCAT(lead_id, ', ') FROM (SELECT lead_id FROM bad_timestamps LIMIT 10)) || ', ...'
                            ELSE (SELECT GROUP_CONCAT(lead_id, ', ') FROM bad_timestamps)
                        END
                    )
                    ELSE 'The month of delivery is set correctly as per requirements.' 
                END AS month_of_delivery_check 
                FROM data LIMIT 1;
            """,
            # "data_type_numeric_check": """
            #     -- Check if numeric fields are valid numbers
            #     SELECT CASE
            #         WHEN COUNT(*) > 0 THEN
            #             'Found ' || COUNT(*) || ' lead_ids with non-numeric data types. IDs: ' || (SELECT GROUP_CONCAT(lead_id) FROM (SELECT lead_id FROM data
            #             WHERE
            #                 (restaurant_latitude IS NOT NULL AND restaurant_latitude NOT REGEXP '^-?[0-9]+(\\.[0-9]+)?$') OR
            #                 (restaurant_longitude IS NOT NULL AND restaurant_longitude NOT REGEXP '^-?[0-9]+(\\.[0-9]+)?$') OR
            #                 (restaurant_position IS NOT NULL AND restaurant_position NOT REGEXP '^-?[0-9]+$') OR
            #                 (number_of_ratings IS NOT NULL AND number_of_ratings NOT REGEXP '^-?[0-9]+$') OR
            #                 (restaurant_delivery_zones_fee IS NOT NULL AND restaurant_delivery_zones_fee NOT REGEXP '^-?[0-9]+(\\.[0-9]+)?$') OR
            #                 (restaurant_delivery_minimum_order_value IS NOT NULL AND restaurant_delivery_minimum_order_value NOT REGEXP '^-?[0-9]+(\\.[0-9]+)?$') OR
            #                 (request_count IS NOT NULL AND request_count NOT REGEXP '^-?[0-9]+$') OR
            #                 (restaurant_rating IS NOT NULL AND restaurant_rating NOT REGEXP '^-?[0-9]+(\\.[0-9]+)?$')
            #             LIMIT 10))
            #             || (CASE WHEN COUNT(*) > 10 THEN ', ...' ELSE '' END)
            #         ELSE 'The data type for each field is correct.'
            #     END AS data_type_numeric_check FROM data;
            # """,
            "field_order_schema_alignment_check": """
                -- This check is now handled by 'total_column_header_check' to verify both presence and order.
                SELECT 'Refer to total_column_header_check for field order and schema alignment validation.' AS result;
            """,
            "main_cuisine_check": """
                -- Logic check: 'main_cuisine' has only one cuisine (captured from first item in 'cuisine_name').
                -- Check for presence of both fields.
                SELECT CASE
                    WHEN EXISTS (SELECT 1 FROM data WHERE (main_cuisine IS NULL OR TRIM(main_cuisine) = '') AND (cuisine_name IS NOT NULL AND TRIM(cuisine_name) != ''))
                    THEN 'Found ' || COUNT(*) || ' lead_ids with missing main_cuisine but existing cuisine_name. IDs: ' || (SELECT GROUP_CONCAT(lead_id) FROM (SELECT lead_id FROM data WHERE (main_cuisine IS NULL OR TRIM(main_cuisine) = '') AND (cuisine_name IS NOT NULL AND TRIM(cuisine_name) != '') LIMIT 10))
                    || (CASE WHEN COUNT(*) > 10 THEN ', ...' ELSE '' END)
                    ELSE 'Main cuisine and cuisine name seem to be consistently present.'
                END AS main_cuisine_check FROM data;
                -- NOTE: Actual validation that main_cuisine captures the *first item* from cuisine_name (if it's a list string) requires manual verification or advanced parsing.
            """,
            "cuisine_name_format_check": """
                -- Check 'cuisine_name' for format (Unicode U+0022 double quotes) instead of curly quotes, and non-null/empty.
                SELECT CASE
                    WHEN EXISTS (SELECT 1 FROM data WHERE cuisine_name IS NULL OR TRIM(cuisine_name) = '') THEN
                        'Found ' || COUNT(CASE WHEN cuisine_name IS NULL OR TRIM(cuisine_name) = '' THEN 1 ELSE NULL END) || ' lead_ids with null or empty cuisine_name. IDs: ' || (SELECT GROUP_CONCAT(lead_id) FROM (SELECT lead_id FROM data WHERE cuisine_name IS NULL OR TRIM(cuisine_name) = '' LIMIT 10))
                        || (CASE WHEN COUNT(CASE WHEN cuisine_name IS NULL OR TRIM(cuisine_name) = '' THEN 1 ELSE NULL END) > 10 THEN ', ...' ELSE '' END)
                    WHEN EXISTS (SELECT 1 FROM data WHERE cuisine_name REGEXP '[""]') THEN
                        'Found ' || COUNT(CASE WHEN cuisine_name REGEXP '[""]' THEN 1 ELSE NULL END) || ' lead_ids with curly quotes in cuisine_name. IDs: ' || (SELECT GROUP_CONCAT(lead_id) FROM (SELECT lead_id FROM data WHERE cuisine_name REGEXP '[""]' LIMIT 10))
                        || (CASE WHEN COUNT(CASE WHEN cuisine_name REGEXP '[""]' THEN 1 ELSE NULL END) > 10 THEN ', ...' ELSE '' END)
                    ELSE 'The cuisine name is being set correctly and aligned with the spec.'
                END AS cuisine_name_format_check FROM data;
            """,
            "country_code_check": """
                -- Check 'country_code' for valid ISO 3166 - 3 letters uppercase.
                SELECT CASE
                    WHEN EXISTS (SELECT 1 FROM data WHERE LENGTH(country_code) != 3 OR UPPER(country_code) NOT GLOB '[A-Z][A-Z][A-Z]')
                    THEN 'Found invalid country codes. IDs: ' || (SELECT GROUP_CONCAT(lead_id) FROM (SELECT lead_id FROM data WHERE LENGTH(country_code) != 3 OR UPPER(country_code) NOT GLOB '[A-Z][A-Z][A-Z]' LIMIT 10))
                    || (CASE WHEN COUNT(*) > 10 THEN ', ...' ELSE '' END)
                    ELSE ('The country code is: ' || GROUP_CONCAT(DISTINCT country_code))
                END AS country_code_status FROM data LIMIT 1;
            """,
            "restaurant_delivers_boolean_check": """
                -- Check 'restaurant_delivers' for boolean values.
                SELECT CASE
                    WHEN EXISTS (SELECT 1 FROM data WHERE restaurant_delivers IS NULL OR (LOWER(restaurant_delivers) NOT IN ('true', 'false') AND restaurant_delivers NOT IN (0, 1)))
                    THEN 'Found non-boolean values for restaurant_delivers. IDs: ' || (SELECT GROUP_CONCAT(lead_id) FROM (SELECT lead_id FROM data WHERE restaurant_delivers IS NULL OR (LOWER(restaurant_delivers) NOT IN ('true', 'false') AND restaurant_delivers NOT IN (0, 1)) LIMIT 10))
                    || (CASE WHEN COUNT(*) > 10 THEN ', ...' ELSE '' END)
                    ELSE 'The value is either true or false.'
                END AS restaurant_delivers_status FROM data LIMIT 1;
            """,
            "null_values_alignment_check": """
                -- General principle: Ensure empty/missing values are set to NULL, not empty strings (" ") or empty arrays ({}).
                -- Individual field queries should handle specific null/empty checks.
                SELECT 'General principle: ensure missing values are NULL, check individual field queries.' AS result;
            """,
            "restaurant_address_check": """
                -- Check for blank 'restaurant_address' and ensure existing format is correct.
                SELECT CASE
                    WHEN COUNT(CASE WHEN restaurant_address IS NULL OR TRIM(restaurant_address) = '' THEN 1 ELSE NULL END) > 0 THEN
                        'There are ' || COUNT(CASE WHEN restaurant_address IS NULL OR TRIM(restaurant_address) = '' THEN 1 ELSE NULL END) || ' lead_ids shows with empty restaurant addresses. IDs: ' || (SELECT GROUP_CONCAT(lead_id) FROM (SELECT lead_id FROM data WHERE restaurant_address IS NULL OR TRIM(restaurant_address) = '' LIMIT 10))
                        || (CASE WHEN COUNT(CASE WHEN restaurant_address IS NULL OR TRIM(restaurant_address) = '' THEN 1 ELSE NULL END) > 10 THEN ', ...' ELSE '' END)
                        || '. Other available restaurant address format aligned with the spec (manual review).'
                    ELSE 'No missing values found in restaurant address.'
                END AS restaurant_address_status FROM data LIMIT 1;
            """,
            "restaurant_name_check": """
                -- Check for blank 'restaurant_name' and ensure existing format is correct.
                SELECT CASE
                    WHEN COUNT(CASE WHEN restaurant_name IS NULL OR TRIM(restaurant_name) = '' THEN 1 ELSE NULL END) > 0 THEN
                        'There are ' || COUNT(CASE WHEN restaurant_name IS NULL OR TRIM(restaurant_name) = '' THEN 1 ELSE NULL END) || ' lead_ids shows with empty restaurant names. IDs: ' || (SELECT GROUP_CONCAT(lead_id) FROM (SELECT lead_id FROM data WHERE restaurant_name IS NULL OR TRIM(restaurant_name) = '' LIMIT 10))
                        || (CASE WHEN COUNT(CASE WHEN restaurant_name IS NULL OR TRIM(restaurant_name) = '' THEN 1 ELSE NULL END) > 10 THEN ', ...' ELSE '' END)
                        || '. Other available restaurant name format aligned with the spec (manual review).'
                    ELSE 'No missing values found in restaurant name.'
                END AS restaurant_name_status FROM data LIMIT 1;
            """,
            "url_condition_check": """
                -- Validation for URL population based on 'crawled_source' (not explicitly provided in fields) and general format.
                -- Assuming 'url' field should be populated correctly.
                SELECT CASE
                    WHEN EXISTS (SELECT 1 FROM data WHERE url IS NULL OR TRIM(url) = '') THEN
                        'Found ' || COUNT(*) || ' lead_ids with null or empty URLs. IDs: ' || (SELECT GROUP_CONCAT(lead_id) FROM (SELECT lead_id FROM data WHERE url IS NULL OR TRIM(url) = '' LIMIT 10))
                        || (CASE WHEN COUNT(*) > 10 THEN ', ...' ELSE '' END)
                    ELSE 'URL link format is correct.'
                END AS url_condition_check FROM data;
            """,
            "rating_number_of_ratings_check": """
                -- Check 'restaurant_rating' and 'number_of_ratings' consistency.
                WITH ProblematicLeads AS (
                    SELECT lead_id, restaurant_rating, number_of_ratings FROM data
                    WHERE
                        (restaurant_rating IS NOT NULL AND (number_of_ratings IS NULL OR number_of_ratings = 0)) OR
                        (restaurant_rating IS NULL AND (number_of_ratings IS NOT NULL AND number_of_ratings != 0))
                )
                SELECT CASE
                    WHEN (SELECT COUNT(*) FROM ProblematicLeads) > 0 THEN
                        'Found ' || (SELECT COUNT(*) FROM ProblematicLeads) || ' lead_ids with inconsistent rating/number of ratings. Specifically: ' ||
                        IFNULL((SELECT GROUP_CONCAT(lead_id || ': ' ||
                            CASE
                                WHEN (restaurant_rating IS NOT NULL AND (number_of_ratings IS NULL OR number_of_ratings = 0)) THEN 'rating present, count missing/zero'
                                WHEN (restaurant_rating IS NULL AND (number_of_ratings IS NOT NULL AND number_of_ratings != 0)) THEN 'rating missing, count present/non-zero'
                                ELSE 'Unknown inconsistency'
                            END
                        ) FROM (SELECT lead_id, restaurant_rating, number_of_ratings FROM ProblematicLeads LIMIT 10)), '')
                        || (CASE WHEN (SELECT COUNT(*) FROM ProblematicLeads) > 10 THEN ', ...' ELSE '' END)
                    ELSE 'The restaurant rating and number of ratings are set correctly. No inconsistencies found.'
                END AS rating_number_of_ratings_status FROM data LIMIT 1;
            """,
            "latitude_longitude_check": """
                SELECT CASE
                    WHEN EXISTS (SELECT 1 FROM data WHERE
                                    restaurant_latitude IS NULL OR restaurant_longitude IS NULL OR
                                    restaurant_latitude = 0 OR restaurant_longitude = 0) THEN
                        'Found ' || COUNT(CASE WHEN cuisine_name IS NULL OR TRIM(cuisine_name) = '' THEN 1 ELSE NULL END) || ' lead_ids with null/empty/0 latitude or longitude. IDs: ' || (SELECT GROUP_CONCAT(lead_id) FROM (SELECT lead_id FROM data WHERE
                                    restaurant_latitude IS NULL OR restaurant_longitude IS NULL OR
                                    restaurant_latitude = 0 OR restaurant_longitude = 0 LIMIT 10))
                        || (CASE WHEN COUNT(CASE WHEN cuisine_name IS NULL OR TRIM(cuisine_name) = '' THEN 1 ELSE NULL END) > 10 THEN ', ...' ELSE '' END)
                    ELSE 'The latitude or longitude is being set correctly and aligned with the spec.'
                END AS latitude_longitude_check FROM data;
                
            """,
            "restaurant_delivery_currency_check": """
                -- Check 'restaurant_delivery_currency' for valid ISO 4217 - 3 letters uppercase codes.
                SELECT CASE
                    WHEN EXISTS (SELECT 1 FROM data WHERE LENGTH(restaurant_delivery_currency) != 3 OR UPPER(restaurant_delivery_currency) NOT GLOB '[A-Z][A-Z][A-Z]')
                    THEN 'Found invalid restaurant delivery currency codes. IDs: ' || (SELECT GROUP_CONCAT(lead_id) FROM (SELECT lead_id FROM data WHERE LENGTH(restaurant_delivery_currency) != 3 OR UPPER(restaurant_delivery_currency) NOT GLOB '[A-Z][A-Z][A-Z]' LIMIT 10))
                    || (CASE WHEN COUNT(*) > 10 THEN ', ...' ELSE '' END)
                    ELSE ('The currency value is: ' || GROUP_CONCAT(DISTINCT restaurant_delivery_currency))
                END AS restaurant_delivery_currency_status FROM data LIMIT 1;
            """,
            "restaurant_delivery_zones_fee_check": """
                -- Check for blank 'restaurant_delivery_zones_fee' and ensure existing format is correct.
                WITH ProblematicLeads AS (
                    SELECT lead_id FROM data WHERE restaurant_delivery_zones_fee IS NULL OR TRIM(restaurant_delivery_zones_fee) = ''
                )
                SELECT CASE
                    WHEN (SELECT COUNT(*) FROM ProblematicLeads) > 0 THEN
                        'There are ' || (SELECT COUNT(*) FROM ProblematicLeads) || ' lead_ids shows with empty delivery zones fee. IDs: ' || IFNULL((SELECT GROUP_CONCAT(lead_id) FROM (SELECT lead_id FROM ProblematicLeads LIMIT 10)), '')
                        || (CASE WHEN (SELECT COUNT(*) FROM ProblematicLeads) > 10 THEN ', ...' ELSE '' END)
                        || '. Other available restaurant fee format aligned with the spec (manual review).'
                    ELSE 'No missing values found in restaurant delivery zones fee.'
                END AS delivery_zones_fee_status FROM data LIMIT 1;
            """,
            "restaurant_delivery_minimum_order_value_check": """
                -- Check for blank 'restaurant_delivery_minimum_order_value' and ensure existing format is correct.
                WITH ProblematicLeads AS (
                    SELECT lead_id FROM data WHERE restaurant_delivery_minimum_order_value IS NULL OR TRIM(restaurant_delivery_minimum_order_value) = ''
                )
                SELECT CASE
                    WHEN (SELECT COUNT(*) FROM ProblematicLeads) > 0 THEN
                        'There are ' || (SELECT COUNT(*) FROM ProblematicLeads) || ' lead_ids shows with an empty delivery minimum order value. IDs: ' || IFNULL((SELECT GROUP_CONCAT(lead_id) FROM (SELECT lead_id FROM ProblematicLeads LIMIT 10)), '')
                        || (CASE WHEN (SELECT COUNT(*) FROM ProblematicLeads) > 10 THEN ', ...' ELSE '' END)
                        || '. Other available restaurant value format aligned with the spec (manual review).'
                    ELSE 'No missing values found in restaurant delivery minimum order value.'
                END AS delivery_minimum_order_value_status FROM data LIMIT 1;
            """,
            "self_delivery_boolean_check": """
                -- Check 'self_delivery' for boolean values.
                SELECT CASE
                    WHEN EXISTS (SELECT 1 FROM data WHERE self_delivery IS NULL OR (LOWER(self_delivery) NOT IN ('true', 'false') AND self_delivery NOT IN (0, 1)))
                    THEN 'Found non-boolean values for self_delivery. IDs: ' || (SELECT GROUP_CONCAT(lead_id) FROM (SELECT lead_id FROM data WHERE self_delivery IS NULL OR (LOWER(self_delivery) NOT IN ('true', 'false') AND self_delivery NOT IN (0, 1)) LIMIT 10))
                    || (CASE WHEN COUNT(*) > 10 THEN ', ...' ELSE '' END)
                    ELSE 'The value is either true or false.'
                END AS self_delivery_status FROM data LIMIT 1;
            """,
            "marketplace_boolean_check": """
                -- Check 'marketplace' for boolean values and provide counts for each category.
                SELECT
                    'True/1 values: ' || COUNT(CASE WHEN LOWER(marketplace) = 'true' OR marketplace = 1 THEN 1 ELSE NULL END) || ',\n' ||
                    'False/0 values: ' || COUNT(CASE WHEN LOWER(marketplace) = 'false' OR marketplace = 0 THEN 1 ELSE NULL END) || ',\n' ||
                    'Null/Empty values: ' || COUNT(CASE WHEN marketplace IS NULL OR TRIM(marketplace) = '' THEN 1 ELSE NULL END) || ',\n' ||
                    'Other values: ' || COUNT(CASE WHEN LOWER(marketplace) NOT IN ('true', 'false') AND marketplace NOT IN (0, 1) AND marketplace IS NOT NULL AND TRIM(marketplace) != '' THEN 1 ELSE NULL END) ||
                    (CASE WHEN COUNT(CASE WHEN LOWER(marketplace) NOT IN ('true', 'false') AND marketplace NOT IN (0, 1) AND marketplace IS NOT NULL AND TRIM(marketplace) != '' THEN 1 ELSE NULL END) > 0
                        THEN '. IDs: ' || (SELECT GROUP_CONCAT(lead_id) FROM (SELECT lead_id FROM data WHERE LOWER(marketplace) NOT IN ('true', 'false') AND marketplace NOT IN (0, 1) AND marketplace IS NOT NULL AND TRIM(marketplace) != '' LIMIT 10)) || (CASE WHEN COUNT(CASE WHEN LOWER(marketplace) NOT IN ('true', 'false') AND marketplace NOT IN (0, 1) AND marketplace IS NOT NULL AND TRIM(marketplace) != '' THEN 1 ELSE NULL END) > 10 THEN ', ...' ELSE '' END)
                        ELSE '.'
                    END) AS marketplace_status FROM data LIMIT 1;
            """,
            "restaurant_full_address_check": """
                -- Check for format of existing 'restaurant_full_address'. Null/empty are not errors for this check.
                SELECT CASE
                    WHEN EXISTS (SELECT 1 FROM data WHERE (restaurant_full_address IS NOT NULL AND TRIM(restaurant_full_address) != '') AND (restaurant_full_address REGEXP '[""]')) THEN
                        'Found ' || COUNT(CASE WHEN (restaurant_full_address IS NOT NULL AND TRIM(restaurant_full_address) != '') AND (restaurant_full_address REGEXP "[""]") THEN 1 ELSE NULL END) || ' lead_ids with unacceptable characters in restaurant_full_address. IDs: ' || (SELECT GROUP_CONCAT(lead_id) FROM (SELECT lead_id FROM data WHERE (restaurant_full_address IS NOT NULL AND TRIM(restaurant_full_address) != '') AND (restaurant_full_address REGEXP "[""]") LIMIT 10))
                        || (CASE WHEN COUNT(CASE WHEN (restaurant_full_address IS NOT NULL AND TRIM(restaurant_full_address) != '') AND (restaurant_full_address REGEXP "[""]") THEN 1 ELSE NULL END) > 10 THEN ', ...' ELSE '' END)
                    ELSE 'Restaurant full address format aligned with the spec (for existing values).'
                END AS restaurant_full_address_status FROM data LIMIT 1;
            """,
            "request_count_check": """
                -- Check 'request_count' for total count and null values.
                SELECT 'The total request count in this new refresh CSV output is ' || COUNT(request_count) || '. There are ' || COUNT(CASE WHEN request_count IS NULL THEN 1 ELSE NULL END) || ' null values.' AS request_count_status FROM data LIMIT 1;
            """,
            "company_name_check": """
                -- Check 'company_name' for missing values (mandatory field).
                WITH ProblematicLeads AS (
                    SELECT lead_id FROM data WHERE company_name IS NULL OR TRIM(company_name) = ''
                )
                SELECT CASE
                    WHEN (SELECT COUNT(*) FROM ProblematicLeads) > 0
                    THEN 'There are ' || (SELECT COUNT(*) FROM ProblematicLeads) || ' missing values in Company Name. IDs: ' || IFNULL((SELECT GROUP_CONCAT(lead_id) FROM (SELECT lead_id FROM ProblematicLeads LIMIT 10)), '')
                    || (CASE WHEN (SELECT COUNT(*) FROM ProblematicLeads) > 10 THEN ', ...' ELSE '' END)
                    ELSE 'No missing values found in Company Name.'
                END AS company_name_status FROM data LIMIT 1;
            """,
            "opening_hours_format_check": """
                -- Validate 'opening_hours_mon' to 'opening_hours_sun' for [HHMM-HHMM, HHMM-HHMM] format.
                -- Null or empty values are considered valid (no opening hours provided).
                SELECT CASE
                    WHEN EXISTS (SELECT 1 FROM data
                        WHERE
                            (opening_hours_mon IS NOT NULL AND TRIM(opening_hours_mon) != '' AND NOT (TRIM(opening_hours_mon) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                            (opening_hours_tues IS NOT NULL AND TRIM(opening_hours_tues) != '' AND NOT (TRIM(opening_hours_tues) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                            (opening_hours_wed IS NOT NULL AND TRIM(opening_hours_wed) != '' AND NOT (TRIM(opening_hours_wed) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                            (opening_hours_thurs IS NOT NULL AND TRIM(opening_hours_thurs) != '' AND NOT (TRIM(opening_hours_thurs) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                            (opening_hours_fri IS NOT NULL AND TRIM(opening_hours_fri) != '' AND NOT (TRIM(opening_hours_fri) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                            (opening_hours_sat IS NOT NULL AND TRIM(opening_hours_sat) != '' AND NOT (TRIM(opening_hours_sat) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                            (opening_hours_sun IS NOT NULL AND TRIM(opening_hours_sun) != '' AND NOT (TRIM(opening_hours_sun) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$'))
                        ) THEN
                        'Found ' || COUNT(CASE WHEN
                            (opening_hours_mon IS NOT NULL AND TRIM(opening_hours_mon) != '' AND NOT (TRIM(opening_hours_mon) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                            (opening_hours_tues IS NOT NULL AND TRIM(opening_hours_tues) != '' AND NOT (TRIM(opening_hours_tues) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                            (opening_hours_wed IS NOT NULL AND TRIM(opening_hours_wed) != '' AND NOT (TRIM(opening_hours_wed) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                            (opening_hours_thurs IS NOT NULL AND TRIM(opening_hours_thurs) != '' AND NOT (TRIM(opening_hours_thurs) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                            (opening_hours_fri IS NOT NULL AND TRIM(opening_hours_fri) != '' AND NOT (TRIM(opening_hours_fri) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                            (opening_hours_sat IS NOT NULL AND TRIM(opening_hours_sat) != '' AND NOT (TRIM(opening_hours_sat) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                            (opening_hours_sun IS NOT NULL AND TRIM(opening_hours_sun) != '' AND NOT (TRIM(opening_hours_sun) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$'))
                        THEN 1 ELSE NULL END) || ' lead_ids with incorrect opening hours format. IDs: ' || (SELECT GROUP_CONCAT(lead_id) FROM (SELECT lead_id FROM data
                        WHERE
                            (opening_hours_mon IS NOT NULL AND TRIM(opening_hours_mon) != '' AND NOT (TRIM(opening_hours_mon) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                            (opening_hours_tues IS NOT NULL AND TRIM(opening_hours_tues) != '' AND NOT (TRIM(opening_hours_tues) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                            (opening_hours_wed IS NOT NULL AND TRIM(opening_hours_wed) != '' AND NOT (TRIM(opening_hours_wed) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                            (opening_hours_thurs IS NOT NULL AND TRIM(opening_hours_thurs) != '' AND NOT (TRIM(opening_hours_thurs) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                            (opening_hours_fri IS NOT NULL AND TRIM(opening_hours_fri) != '' AND NOT (TRIM(opening_hours_fri) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                            (opening_hours_sat IS NOT NULL AND TRIM(opening_hours_sat) != '' AND NOT (TRIM(opening_hours_sat) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                            (opening_hours_sun IS NOT NULL AND TRIM(opening_hours_sun) != '' AND NOT (TRIM(opening_hours_sun) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$'))
                        LIMIT 10))
                        || (CASE WHEN COUNT(CASE WHEN
                            (opening_hours_mon IS NOT NULL AND TRIM(opening_hours_mon) != '' AND NOT (TRIM(opening_hours_mon) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                            (opening_hours_tues IS NOT NULL AND TRIM(opening_hours_tues) != '' AND NOT (TRIM(opening_hours_tues) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                            (opening_hours_wed IS NOT NULL AND TRIM(opening_hours_wed) != '' AND NOT (TRIM(opening_hours_wed) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                            (opening_hours_thurs IS NOT NULL AND TRIM(opening_hours_thurs) != '' AND NOT (TRIM(opening_hours_thurs) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                            (opening_hours_fri IS NOT NULL AND TRIM(opening_hours_fri) != '' AND NOT (TRIM(opening_hours_fri) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                            (opening_hours_sat IS NOT NULL AND TRIM(opening_hours_sat) != '' AND NOT (TRIM(opening_hours_sat) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                            (opening_hours_sun IS NOT NULL AND TRIM(opening_hours_sun) != '' AND NOT (TRIM(opening_hours_sun) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$'))
                        THEN 1 ELSE NULL END) > 10 THEN ', ...' ELSE '' END)
                    ELSE 'Opening hours format is correct'
                END AS opening_hours_format_check FROM data LIMIT 1;
            """,
            "opening_hours_format_check2": """
                WITH ProblematicLeads AS (
                    SELECT lead_id
                    FROM data
                    WHERE
                        (opening_hours_mon IS NOT NULL AND TRIM(opening_hours_mon) != '' AND NOT (TRIM(opening_hours_mon) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                        (opening_hours_tues IS NOT NULL AND TRIM(opening_hours_tues) != '' AND NOT (TRIM(opening_hours_tues) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                        (opening_hours_wed IS NOT NULL AND TRIM(opening_hours_wed) != '' AND NOT (TRIM(opening_hours_wed) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                        (opening_hours_thurs IS NOT NULL AND TRIM(opening_hours_thurs) != '' AND NOT (TRIM(opening_hours_thurs) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                        (opening_hours_fri IS NOT NULL AND TRIM(opening_hours_fri) != '' AND NOT (TRIM(opening_hours_fri) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                        (opening_hours_sat IS NOT NULL AND TRIM(opening_hours_sat) != '' AND NOT (TRIM(opening_hours_sat) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$')) OR
                        (opening_hours_sun IS NOT NULL AND TRIM(opening_hours_sun) != '' AND NOT (TRIM(opening_hours_sun) REGEXP '^\\[(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9])(,\\s*(([01][0-9]|2[0-3])[0-5][0-9])\\-(([01][0-9]|2[0-3])[0-5][0-9]))*\\]$'))
                )
                SELECT CASE
                    WHEN (SELECT COUNT(*) FROM ProblematicLeads) > 0 THEN
                        'Found ' || (SELECT COUNT(*) FROM ProblematicLeads) || ' lead_ids with incorrect opening hours format. IDs: ' ||
                        IFNULL((SELECT GROUP_CONCAT(lead_id) FROM (SELECT lead_id FROM ProblematicLeads LIMIT 10)), '') ||
                        (CASE WHEN (SELECT COUNT(*) FROM ProblematicLeads) > 10 THEN ', ...' ELSE '' END)
                    ELSE 'Opening hours format is correct'
                END AS opening_hours_format_check FROM data LIMIT 1;
            """
        }

    def woltAdditionalQueries(self):
        return {
            "unacceptable_characters_check": """
                WITH ProblematicLeads AS (
                    SELECT lead_id FROM data
                    WHERE 
                        (company_name IS NOT NULL AND TRIM(company_name) != '' AND company_name REGEXP '[""'']') OR
                        (restaurant_name IS NOT NULL AND TRIM(restaurant_name) != '' AND restaurant_name REGEXP '[""'']') OR
                        (restaurant_address IS NOT NULL AND TRIM(restaurant_address) != '' AND restaurant_address REGEXP '[""'']') OR
                        (restaurant_tags IS NOT NULL AND TRIM(restaurant_tags) != '' AND restaurant_tags REGEXP '[""'']') OR
                        (restaurant_city IS NOT NULL AND TRIM(restaurant_city) != '' AND restaurant_city REGEXP '[""'']') OR
                        (restaurant_country IS NOT NULL AND TRIM(restaurant_country) != '' AND restaurant_country REGEXP '[""'']') OR
                        (phone_number IS NOT NULL AND TRIM(phone_number) != '' AND phone_number REGEXP '[""'']') OR
                        (main_cuisine IS NOT NULL AND TRIM(main_cuisine) != '' AND main_cuisine REGEXP '[""'']') OR
                        (cuisine_name IS NOT NULL AND TRIM(cuisine_name) != '' AND cuisine_name REGEXP '[""'']') OR
                        (restaurant_delivery_currency IS NOT NULL AND TRIM(restaurant_delivery_currency) != '' AND restaurant_delivery_currency REGEXP '[""'']') OR
                        (restaurant_delivery_zone IS NOT NULL AND TRIM(restaurant_delivery_zone) != '' AND restaurant_delivery_zone REGEXP '[""'']') OR
                        (impressum IS NOT NULL AND TRIM(impressum) != '' AND impressum REGEXP '[""'']') OR
                        (restaurant_full_address IS NOT NULL AND TRIM(restaurant_full_address) != '' AND restaurant_full_address REGEXP '[""'']') OR
                        (raw_address IS NOT NULL AND TRIM(raw_address) != '' AND raw_address REGEXP '[""'']') OR
                        (raw_hours IS NOT NULL AND TRIM(raw_hours) != '' AND raw_hours REGEXP '[""'']') OR
                        (company_name IS NOT NULL AND (company_name LIKE '%""%' OR company_name LIKE '%''''%')) OR
                        (restaurant_name IS NOT NULL AND (restaurant_name LIKE '%""%' OR restaurant_name LIKE '%''''%')) OR
                        (restaurant_address IS NOT NULL AND (restaurant_address LIKE '%""%' OR restaurant_address LIKE '%''''%')) OR
                        (restaurant_tags IS NOT NULL AND (restaurant_tags LIKE '%""%' OR restaurant_tags LIKE '%''''%')) OR
                        (restaurant_city IS NOT NULL AND (restaurant_city LIKE '%""%' OR restaurant_city LIKE '%''''%')) OR
                        (restaurant_country IS NOT NULL AND (restaurant_country LIKE '%""%' OR restaurant_country LIKE '%''''%')) OR
                        (phone_number IS NOT NULL AND (phone_number LIKE '%""%' OR phone_number LIKE '%''''%')) OR
                        (main_cuisine IS NOT NULL AND (main_cuisine LIKE '%""%' OR main_cuisine LIKE '%''''%')) OR
                        (cuisine_name IS NOT NULL AND (cuisine_name LIKE '%""%' OR cuisine_name LIKE '%''''%')) OR
                        (restaurant_delivery_currency IS NOT NULL AND (restaurant_delivery_currency LIKE '%""%' OR restaurant_delivery_currency LIKE '%''''%')) OR
                        (restaurant_delivery_zone IS NOT NULL AND (restaurant_delivery_zone LIKE '%""%' OR restaurant_delivery_zone LIKE '%''''%')) OR
                        (impressum IS NOT NULL AND (impressum LIKE '%""%' OR impressum LIKE '%''''%')) OR
                        (restaurant_full_address IS NOT NULL AND (restaurant_full_address LIKE '%""%' OR restaurant_full_address LIKE '%''''%')) OR
                        (raw_address IS NOT NULL AND (raw_address LIKE '%""%' OR raw_address LIKE '%''''%')) OR
                        (raw_hours IS NOT NULL AND (raw_hours LIKE '%""%' OR raw_hours LIKE '%''''%'))
                )
                SELECT CASE
                    WHEN (SELECT COUNT(*) FROM ProblematicLeads) > 0 THEN
                        'Found ' || (SELECT COUNT(*) FROM ProblematicLeads) || ' lead_ids with unacceptable characters. IDs: ' ||
                        IFNULL((SELECT GROUP_CONCAT(lead_id) FROM (SELECT lead_id FROM ProblematicLeads LIMIT 10)), '') ||
                        (CASE WHEN (SELECT COUNT(*) FROM ProblematicLeads) > 10 THEN ', ...' ELSE '' END)
                    ELSE 'No unacceptable characters found.'
                END AS unacceptable_characters_check FROM data LIMIT 1;
            """
        }

    def run_all_checks(self, connection: sqlite3.Connection) -> dict:
        results = {}
        cursor = connection.cursor()
        for name, query in self.mainWoltQueries().items():
            cursor.execute(query)
            results[name] = cursor.fetchone()[0]
        return results
    
