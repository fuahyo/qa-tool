import sqlite3
import json

class QATemplate:
    def __init__(self):
        self.mainHeroQueries = {
            # 1. Total Count Check
            "total_count_check": """
                SELECT 'The total count in this new refresh CSV output is ' || 
                COUNT(lead_id) || ' restaurants.' AS total_count FROM data;
            """,
            # 2. Lead ID Continuity Check - (Simplified for single file. Full check requires previous file data)
            "lead_id_continuity_check": """
                SELECT 'Lead ID continuity check cannot be fully performed with a single file. This check is designed for comparing new data against a previous refresh to ensure at least 95% of old IDs are present.' AS status;
            """,
            # 3. Date Format Check
            "date_format_check": """
                SELECT 
                    CASE 
                        WHEN COUNT(CASE WHEN TRIM(date) NOT REGEXP '^[0-9]{8} [0-9]{2}:[0-9]{2}:[0-9]{2}$' THEN 1 END) > 0 
                        THEN 'Found products with incorrect date format in "date". IDs: ' || (SELECT GROUP_CONCAT(lead_id, ', ') FROM (SELECT lead_id FROM data WHERE TRIM(date) NOT REGEXP '^[0-9]{8} [0-9]{2}:[0-9]{2}:[0-9]{2}$' LIMIT 10)) || (CASE WHEN COUNT(CASE WHEN TRIM(date) NOT REGEXP '^[0-9]{8} [0-9]{2}:[0-9]{2}:[0-9]{2}$' THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                        ELSE 'The date is set correctly as per requirements and up to date.' 
                    END AS date_format_status
                FROM data;
            """,
            # 4. Lead ID Duplication Check
            "lead_id_duplication_check": """
                SELECT 
                    CASE 
                        WHEN COUNT(lead_id) > COUNT(DISTINCT lead_id) 
                        THEN 'Found duplicate lead_id. IDs: ' || (SELECT GROUP_CONCAT(lead_id, ', ') FROM (SELECT lead_id FROM data GROUP BY lead_id HAVING COUNT(*) > 1 LIMIT 10)) || (CASE WHEN COUNT(lead_id) > COUNT(DISTINCT lead_id) THEN ', ...' ELSE '' END)
                        ELSE 'No duplicates found in the lead_id.' 
                    END AS lead_id_duplication_status
                FROM data;
            """,
            # 5. URL Duplication Check
            "url_duplication_check": """
                SELECT 
                    CASE 
                        WHEN COUNT(url) > COUNT(DISTINCT url) 
                        THEN 'Found duplicate URLs. IDs: ' || (SELECT GROUP_CONCAT(lead_id, ', ') FROM (SELECT lead_id FROM data WHERE url IN (SELECT url FROM data GROUP BY url HAVING COUNT(*) > 1) LIMIT 10)) || (CASE WHEN COUNT(url) > COUNT(DISTINCT url) THEN ', ...' ELSE '' END)
                        ELSE 'No duplicates found in the url.' 
                    END AS url_duplication_status
                FROM data;
            """,
            # 6. Coordinates Validation
            "coordinates_validation": """
                SELECT
                    CASE
                        WHEN EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'restaurant_lat') AND
                             EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'restaurant_long') THEN
                            (SELECT
                                CASE
                                    WHEN COUNT(CASE WHEN CAST(restaurant_lat AS REAL) NOT BETWEEN -90.0 AND 90.0 THEN 1 END) > 0 THEN
                                        'Found invalid latitude values. IDs: ' || (SELECT GROUP_CONCAT(lead_id, ', ') FROM (SELECT lead_id FROM data WHERE CAST(restaurant_lat AS REAL) NOT BETWEEN -90.0 AND 90.0 LIMIT 10)) || (CASE WHEN COUNT(CASE WHEN CAST(restaurant_lat AS REAL) NOT BETWEEN -90.0 AND 90.0 THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                                    WHEN COUNT(CASE WHEN CAST(restaurant_long AS REAL) NOT BETWEEN -180.0 AND 180.0 THEN 1 END) > 0 THEN
                                        'Found invalid longitude values. IDs: ' || (SELECT GROUP_CONCAT(lead_id, ', ') FROM (SELECT lead_id FROM data WHERE CAST(restaurant_long AS REAL) NOT BETWEEN -180.0 AND 180.0 LIMIT 10)) || (CASE WHEN COUNT(CASE WHEN CAST(restaurant_long AS REAL) NOT BETWEEN -180.0 AND 180.0 THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                                    ELSE 'The restaurant coordinates are set correctly.'
                                END
                            )
                        ELSE
                            'N/A: Missing restaurant_lat or restaurant_long fields.'
                    END AS coordinates_status
                FROM data LIMIT 1;
            """,
            # 7. Data Type Format Check
            "data_type_format_check": """
                SELECT
                    CASE
                        WHEN EXISTS (
                            SELECT 1 FROM data
                            WHERE
                                (EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'input_lat') AND typeof(CAST(input_lat AS REAL)) NOT IN ('real', 'integer') AND input_lat IS NOT NULL AND input_lat != '') OR
                                (EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'input_long') AND typeof(CAST(input_long AS REAL)) NOT IN ('real', 'integer') AND input_long IS NOT NULL AND input_long != '') OR
                                (EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'item_price') AND typeof(CAST(item_price AS REAL)) NOT IN ('real', 'integer') AND item_price IS NOT NULL AND item_price != '') OR
                                (EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'restaurant_rating') AND typeof(CAST(restaurant_rating AS REAL)) NOT IN ('real', 'integer') AND restaurant_rating IS NOT NULL AND restaurant_rating != '') OR
                                (EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'restaurant_position') AND typeof(CAST(restaurant_position AS INTEGER)) NOT IN ('integer') AND restaurant_position IS NOT NULL AND restaurant_position != '') OR
                                (EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'number_of_ratings') AND typeof(CAST(number_of_ratings AS INTEGER)) NOT IN ('integer') AND number_of_ratings IS NOT NULL AND number_of_ratings != '')
                        ) THEN
                            'Found data type inconsistencies in float or integer fields. IDs: ' || (SELECT GROUP_CONCAT(lead_id, ', ') FROM (
                                SELECT lead_id FROM data
                                WHERE
                                    (EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'input_lat') AND typeof(CAST(input_lat AS REAL)) NOT IN ('real', 'integer') AND input_lat IS NOT NULL AND input_lat != '') OR
                                    (EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'input_long') AND typeof(CAST(input_long AS REAL)) NOT IN ('real', 'integer') AND input_long IS NOT NULL AND input_long != '') OR
                                    (EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'item_price') AND typeof(CAST(item_price AS REAL)) NOT IN ('real', 'integer') AND item_price IS NOT NULL AND item_price != '') OR
                                    (EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'restaurant_rating') AND typeof(CAST(restaurant_rating AS REAL)) NOT IN ('real', 'integer') AND restaurant_rating IS NOT NULL AND restaurant_rating != '') OR
                                    (EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'restaurant_position') AND typeof(CAST(restaurant_position AS INTEGER)) NOT IN ('integer') AND restaurant_position IS NOT NULL AND restaurant_position != '') OR
                                    (EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'number_of_ratings') AND typeof(CAST(number_of_ratings AS INTEGER)) NOT IN ('integer') AND number_of_ratings IS NOT NULL AND number_of_ratings != '')
                                LIMIT 10
                            )) || (CASE WHEN (SELECT COUNT(*) FROM data WHERE
                                (EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'input_lat') AND typeof(CAST(input_lat AS REAL)) NOT IN ('real', 'integer') AND input_lat IS NOT NULL AND input_lat != '') OR
                                (EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'input_long') AND typeof(CAST(input_long AS REAL)) NOT IN ('real', 'integer') AND input_long IS NOT NULL AND input_long != '') OR
                                (EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'item_price') AND typeof(CAST(item_price AS REAL)) NOT IN ('real', 'integer') AND item_price IS NOT NULL AND item_price != '') OR
                                (EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'restaurant_rating') AND typeof(CAST(restaurant_rating AS REAL)) NOT IN ('real', 'integer') AND restaurant_rating IS NOT NULL AND restaurant_rating != '') OR
                                (EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'restaurant_position') AND typeof(CAST(restaurant_position AS INTEGER)) NOT IN ('integer') AND restaurant_position IS NOT NULL AND restaurant_position != '') OR
                                (EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'number_of_ratings') AND typeof(CAST(number_of_ratings AS INTEGER)) NOT IN ('integer') AND number_of_ratings IS NOT NULL AND number_of_ratings != '')
                            ) > 10 THEN ', ...' ELSE '' END)
                        WHEN NOT EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'input_lat') AND
                             NOT EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'input_long') AND
                             NOT EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'item_price') AND
                             NOT EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'restaurant_rating') AND
                             NOT EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'restaurant_position') AND
                             NOT EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'number_of_ratings') THEN
                            'N/A: No relevant numeric fields found for data type format check.'
                        ELSE
                            'The data type for each field is correct.'
                    END AS data_type_format_status
                FROM data LIMIT 1;
            """,
            # 8. Field Order and Schema Alignment Check
            "field_order_schema_alignment_check": """
                WITH ExpectedColumns AS (
                    SELECT 'date' AS column_name, 1 AS position UNION ALL
                    SELECT 'input_lat', 2 AS position UNION ALL
                    SELECT 'input_long', 3 AS position UNION ALL
                    SELECT 'is_permanently_closed', 4 AS position UNION ALL
                    SELECT 'lead_id', 5 AS position UNION ALL
                    SELECT 'main_cuisine', 6 AS position UNION ALL
                    SELECT 'number_of_ratings', 7 AS position UNION ALL
                    SELECT 'phone_number', 8 AS position UNION ALL
                    SELECT 'restaurant_address', 9 AS position UNION ALL
                    SELECT 'restaurant_area', 10 AS position UNION ALL
                    SELECT 'restaurant_city', 11 AS position UNION ALL
                    SELECT 'restaurant_country', 12 AS position UNION ALL
                    SELECT 'restaurant_delivers', 13 AS position UNION ALL
                    SELECT 'restaurant_lat', 14 AS position UNION ALL
                    SELECT 'restaurant_long', 15 AS position UNION ALL
                    SELECT 'restaurant_name', 16 AS position UNION ALL
                    SELECT 'restaurant_position', 17 AS position UNION ALL
                    SELECT 'restaurant_post_code', 18 AS position UNION ALL
                    SELECT 'restaurant_rating', 19 AS position UNION ALL
                    SELECT 'url', 20 AS position UNION ALL
                    SELECT 'cuisine_name', 21 AS position UNION ALL
                    SELECT 'free_field', 22 AS position UNION ALL
                    SELECT 'opening_hours', 23 AS position UNION ALL
                    SELECT 'restaurant_delivery_zones', 24 AS position UNION ALL
                    SELECT 'restaurant_tags', 25 AS position UNION ALL
                    SELECT 'currency', 26 AS position UNION ALL
                    SELECT 'item_description', 27 AS position UNION ALL
                    SELECT 'item_id', 28 AS position UNION ALL
                    SELECT 'item_is_promoted', 29 AS position UNION ALL
                    SELECT 'item_name', 30 AS position UNION ALL
                    SELECT 'item_price', 31 AS position UNION ALL
                    SELECT 'menu_category', 32 AS position UNION ALL
                    SELECT 'menu_item_image_url', 33 AS position UNION ALL
                    SELECT 'original_price', 34 AS position
                ),
                ActualColumns AS (
                    SELECT name AS column_name, ROW_NUMBER() OVER (ORDER BY cid) AS position
                    FROM pragma_table_info('data')
                )
                SELECT
                    CASE
                        WHEN (SELECT COUNT(*) FROM ExpectedColumns) != (SELECT COUNT(*) FROM ActualColumns)
                        THEN 'There is an issue with the fields and order. Missing or extra fields.'
                        WHEN COUNT(CASE WHEN e.position != a.position OR e.column_name != a.column_name THEN 1 END) > 0
                        THEN 'There is an issue with the fields order or names.'
                        ELSE 'The required fields are ordered, aligned with the spec.'
                    END AS field_order_status
                FROM
                    ActualColumns AS a
                LEFT JOIN
                    ExpectedColumns AS e ON a.column_name = e.column_name AND a.position = e.position;
            """,
            # 9. Main Cuisine Check
            "main_cuisine_check": """
                SELECT
                    CASE
                        WHEN EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'main_cuisine') AND
                             EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'cuisine_name') THEN
                            (SELECT
                                CASE
                                    WHEN COUNT(CASE WHEN main_cuisine IS NULL OR main_cuisine = '' THEN 1 END) > 0 THEN
                                        'Found null or empty main_cuisine. IDs: ' || (SELECT GROUP_CONCAT(lead_id, ', ') FROM (SELECT lead_id FROM data WHERE main_cuisine IS NULL OR main_cuisine = '' LIMIT 10)) || (CASE WHEN COUNT(CASE WHEN main_cuisine IS NULL OR main_cuisine = '' THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                                    WHEN COUNT(CASE WHEN json_valid(cuisine_name) AND json_array_length(cuisine_name) > 0 AND main_cuisine != json_extract(cuisine_name, '$[0]') THEN 1 END) > 0 THEN
                                        'Found main_cuisine not matching the first item in cuisine_name. IDs: ' || (SELECT GROUP_CONCAT(lead_id, ', ') FROM (SELECT lead_id FROM data WHERE json_valid(cuisine_name) AND json_array_length(cuisine_name) > 0 AND main_cuisine != json_extract(cuisine_name, '$[0]') LIMIT 10)) || (CASE WHEN COUNT(CASE WHEN json_valid(cuisine_name) AND json_array_length(cuisine_name) > 0 AND main_cuisine != json_extract(cuisine_name, '$[0]') THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                                    ELSE 'The main cuisine has only one cuisine (captured from the first item in cuisine_name list).'
                                END
                            )
                        ELSE
                            'N/A: Missing main_cuisine or cuisine_name fields.'
                    END AS main_cuisine_status
                FROM data LIMIT 1;
            """,
            # 10. Restaurant Country Code Check
            "restaurant_country_code_check": """
                SELECT
                    CASE
                        WHEN EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'restaurant_country') THEN
                            (SELECT
                                CASE
                                    WHEN COUNT(CASE WHEN restaurant_country NOT REGEXP '^[A-Z]{2}$' THEN 1 END) > 0 THEN
                                        'Found invalid restaurant_country codes (not uppercase two letters). IDs: ' || (SELECT GROUP_CONCAT(lead_id, ', ') FROM (SELECT lead_id FROM data WHERE restaurant_country NOT REGEXP '^[A-Z]{2}$' LIMIT 10)) || (CASE WHEN COUNT(CASE WHEN restaurant_country NOT REGEXP '^[A-Z]{2}$' THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                                    ELSE 'The restaurant country ISO value is correct.'
                                END
                            )
                        ELSE
                            'N/A: Missing restaurant_country field.'
                    END AS restaurant_country_code_status
                FROM data LIMIT 1;
            """,
            # 11. Restaurant Delivers Check
            "restaurant_delivers_check": """
                SELECT
                    CASE
                        WHEN EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'restaurant_delivers') THEN
                            (SELECT
                                CASE
                                    WHEN COUNT(CASE WHEN restaurant_delivers NOT IN ('TRUE', 'FALSE', 'True', 'False', 0, 1) THEN 1 END) > 0 THEN
                                        'Found non-boolean values in restaurant_delivers. IDs: ' || (SELECT GROUP_CONCAT(lead_id, ', ') FROM (SELECT lead_id FROM data WHERE restaurant_delivers NOT IN ('TRUE', 'FALSE', 'True', 'False', 0, 1) LIMIT 10)) || (CASE WHEN COUNT(CASE WHEN restaurant_delivers NOT IN ('TRUE', 'FALSE', 'True', 'False', 0, 1) THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                                    ELSE 'The value of restaurant_delivers is either true or false.'
                                END
                            )
                        ELSE
                            'N/A: Missing restaurant_delivers field.'
                    END AS restaurant_delivers_status
                FROM data LIMIT 1;
            """,
            # 12. Null Values Alignment
            "null_values_alignment_check": """
                SELECT
                    CASE
                        WHEN EXISTS (
                            SELECT 1 FROM data
                            WHERE
                                (date = '' OR date = '{}' OR date IS NULL) AND date IS NOT NULL OR
                                (input_lat = '' OR input_lat = '{}' OR input_lat IS NULL) AND input_lat IS NOT NULL OR
                                (input_long = '' OR input_long = '{}' OR input_long IS NULL) AND input_long IS NOT NULL OR
                                (is_permanently_closed = '' OR is_permanently_closed = '{}' OR is_permanently_closed IS NULL) AND is_permanently_closed IS NOT NULL OR
                                (lead_id = '' OR lead_id = '{}' OR lead_id IS NULL) AND lead_id IS NOT NULL OR
                                (main_cuisine = '' OR main_cuisine IS NULL) AND main_cuisine IS NOT NULL OR -- cuisine_name can be {}
                                (number_of_ratings = '' OR number_of_ratings = '{}' OR number_of_ratings IS NULL) AND number_of_ratings IS NOT NULL OR
                                (phone_number = '' OR phone_number = '{}' OR phone_number IS NULL) AND phone_number IS NOT NULL OR
                                (restaurant_address = '' OR restaurant_address = '{}' OR restaurant_address IS NULL) AND restaurant_address IS NOT NULL OR
                                (restaurant_area = '' OR restaurant_area = '{}' OR restaurant_area IS NULL) AND restaurant_area IS NOT NULL OR
                                (restaurant_city = '' OR restaurant_city = '{}' OR restaurant_city IS NULL) AND restaurant_city IS NOT NULL OR
                                (restaurant_country = '' OR restaurant_country = '{}' OR restaurant_country IS NULL) AND restaurant_country IS NOT NULL OR
                                (restaurant_delivers = '' OR restaurant_delivers = '{}' OR restaurant_delivers IS NULL) AND restaurant_delivers IS NOT NULL OR
                                (restaurant_lat = '' OR restaurant_lat = '{}' OR restaurant_lat IS NULL) AND restaurant_lat IS NOT NULL OR
                                (restaurant_long = '' OR restaurant_long = '{}' OR restaurant_long IS NULL) AND restaurant_long IS NOT NULL OR
                                (restaurant_name = '' OR restaurant_name = '{}' OR restaurant_name IS NULL) AND restaurant_name IS NOT NULL OR
                                (restaurant_position = '' OR restaurant_position = '{}' OR restaurant_position IS NULL) AND restaurant_position IS NOT NULL OR
                                (restaurant_post_code = '' OR restaurant_post_code = '{}' OR restaurant_post_code IS NULL) AND restaurant_post_code IS NOT NULL OR
                                (restaurant_rating = '' OR restaurant_rating = '{}' OR restaurant_rating IS NULL) AND restaurant_rating IS NOT NULL OR
                                (url = '' OR url = '{}' OR url IS NULL) AND url IS NOT NULL OR
                                (TRIM(free_field) = '' OR free_field = '{}' OR free_field IS NULL) AND free_field IS NOT NULL OR
                                (opening_hours = '' OR opening_hours = '{}' OR opening_hours IS NULL) AND opening_hours IS NOT NULL OR
                                (restaurant_delivery_zones = '' OR restaurant_delivery_zones = '{}' OR restaurant_delivery_zones IS NULL) AND restaurant_delivery_zones IS NOT NULL OR
                                (restaurant_tags = '' OR restaurant_tags = '{}' OR restaurant_tags IS NULL) AND restaurant_tags IS NOT NULL OR
                                (currency = '' OR currency = '{}' OR currency IS NULL) AND currency IS NOT NULL OR
                                (item_description = '' OR item_description = '{}' OR item_description IS NULL) AND item_description IS NOT NULL OR
                                (item_id = '' OR item_id = '{}' OR item_id IS NULL) AND item_id IS NOT NULL OR
                                (item_is_promoted = '' OR item_is_promoted = '{}' OR item_is_promoted IS NULL) AND item_is_promoted IS NOT NULL OR
                                (item_name = '' OR item_name = '{}' OR item_name IS NULL) AND item_name IS NOT NULL OR
                                (item_price = '' OR item_price = '{}' OR item_price IS NULL) AND item_price IS NOT NULL OR
                                (menu_category = '' OR menu_category = '{}' OR menu_category IS NULL) AND menu_category IS NOT NULL OR
                                (menu_item_image_url = '' OR menu_item_image_url = '{}' OR menu_item_image_url IS NULL) AND menu_item_image_url IS NOT NULL OR
                                (original_price = '' OR original_price = '{}' OR original_price IS NULL) AND original_price IS NOT NULL
                        ) THEN
                            'Found fields with empty string or empty object values instead of NULL. IDs: ' || (SELECT GROUP_CONCAT(lead_id, ', ') FROM (
                                SELECT lead_id FROM data
                                WHERE
                                    (date = '' OR date = '{}' OR date IS NULL) AND date IS NOT NULL OR
                                    (input_lat = '' OR input_lat = '{}' OR input_lat IS NULL) AND input_lat IS NOT NULL OR
                                    (input_long = '' OR input_long = '{}' OR input_long IS NULL) AND input_long IS NOT NULL OR
                                    (is_permanently_closed = '' OR is_permanently_closed = '{}' OR is_permanently_closed IS NULL) AND is_permanently_closed IS NOT NULL OR
                                    (lead_id = '' OR lead_id = '{}' OR lead_id IS NULL) AND lead_id IS NOT NULL OR
                                    (main_cuisine = '' OR main_cuisine IS NULL) AND main_cuisine IS NOT NULL OR
                                    (number_of_ratings = '' OR number_of_ratings = '{}' OR number_of_ratings IS NULL) AND number_of_ratings IS NOT NULL OR
                                    (phone_number = '' OR phone_number = '{}' OR phone_number IS NULL) AND phone_number IS NOT NULL OR
                                    (restaurant_address = '' OR restaurant_address = '{}' OR restaurant_address IS NULL) AND restaurant_address IS NOT NULL OR
                                    (restaurant_area = '' OR restaurant_area = '{}' OR restaurant_area IS NULL) AND restaurant_area IS NOT NULL OR
                                    (restaurant_city = '' OR restaurant_city = '{}' OR restaurant_city IS NULL) AND restaurant_city IS NOT NULL OR
                                    (restaurant_country = '' OR restaurant_country = '{}' OR restaurant_country IS NULL) AND restaurant_country IS NOT NULL OR
                                    (restaurant_delivers = '' OR restaurant_delivers = '{}' OR restaurant_delivers IS NULL) AND restaurant_delivers IS NOT NULL OR
                                    (restaurant_lat = '' OR restaurant_lat = '{}' OR restaurant_lat IS NULL) AND restaurant_lat IS NOT NULL OR
                                    (restaurant_long = '' OR restaurant_long = '{}' OR restaurant_long IS NULL) AND restaurant_long IS NOT NULL OR
                                    (restaurant_name = '' OR restaurant_name = '{}' OR restaurant_name IS NULL) AND restaurant_name IS NOT NULL OR
                                    (restaurant_position = '' OR restaurant_position = '{}' OR restaurant_position IS NULL) AND restaurant_position IS NOT NULL OR
                                    (restaurant_post_code = '' OR restaurant_post_code = '{}' OR restaurant_post_code IS NULL) AND restaurant_post_code IS NOT NULL OR
                                    (restaurant_rating = '' OR restaurant_rating = '{}' OR restaurant_rating IS NULL) AND restaurant_rating IS NOT NULL OR
                                    (url = '' OR url = '{}' OR url IS NULL) AND url IS NOT NULL OR
                                    (TRIM(free_field) = '' OR free_field = '{}' OR free_field IS NULL) AND free_field IS NOT NULL OR
                                    (opening_hours = '' OR opening_hours = '{}' OR opening_hours IS NULL) AND opening_hours IS NOT NULL OR
                                    (restaurant_delivery_zones = '' OR restaurant_delivery_zones = '{}' OR restaurant_delivery_zones IS NULL) AND restaurant_delivery_zones IS NOT NULL OR
                                    (restaurant_tags = '' OR restaurant_tags = '{}' OR restaurant_tags IS NULL) AND restaurant_tags IS NOT NULL OR
                                    (currency = '' OR currency = '{}' OR currency IS NULL) AND currency IS NOT NULL OR
                                    (item_description = '' OR item_description = '{}' OR item_description IS NULL) AND item_description IS NOT NULL OR
                                    (item_id = '' OR item_id = '{}' OR item_id IS NULL) AND item_id IS NOT NULL OR
                                    (item_is_promoted = '' OR item_is_promoted = '{}' OR item_is_promoted IS NULL) AND item_is_promoted IS NOT NULL OR
                                    (item_name = '' OR item_name = '{}' OR item_name IS NULL) AND item_name IS NOT NULL OR
                                    (item_price = '' OR item_price = '{}' OR item_price IS NULL) AND item_price IS NOT NULL OR
                                    (menu_category = '' OR menu_category = '{}' OR menu_category IS NULL) AND menu_category IS NOT NULL OR
                                    (menu_item_image_url = '' OR menu_item_image_url = '{}' OR menu_item_image_url IS NULL) AND menu_item_image_url IS NOT NULL OR
                                    (original_price = '' OR original_price = '{}' OR original_price IS NULL) AND original_price IS NOT NULL
                                LIMIT 10
                            )) || (CASE WHEN (SELECT COUNT(*) FROM data WHERE
                                (date = '' OR date = '{}' OR date IS NULL) AND date IS NOT NULL OR
                                (input_lat = '' OR input_lat = '{}' OR input_lat IS NULL) AND input_lat IS NOT NULL OR
                                (input_long = '' OR input_long = '{}' OR input_long IS NULL) AND input_long IS NOT NULL OR
                                (is_permanently_closed = '' OR is_permanently_closed = '{}' OR is_permanently_closed IS NULL) AND is_permanently_closed IS NOT NULL OR
                                (lead_id = '' OR lead_id = '{}' OR lead_id IS NULL) AND lead_id IS NOT NULL OR
                                (main_cuisine = '' OR main_cuisine IS NULL) AND main_cuisine IS NOT NULL OR
                                (number_of_ratings = '' OR number_of_ratings = '{}' OR number_of_ratings IS NULL) AND number_of_ratings IS NOT NULL OR
                                (phone_number = '' OR phone_number = '{}' OR phone_number IS NULL) AND phone_number IS NOT NULL OR
                                (restaurant_address = '' OR restaurant_address = '{}' OR restaurant_address IS NULL) AND restaurant_address IS NOT NULL OR
                                (restaurant_area = '' OR restaurant_area = '{}' OR restaurant_area IS NULL) AND restaurant_area IS NOT NULL OR
                                (restaurant_city = '' OR restaurant_city = '{}' OR restaurant_city IS NULL) AND restaurant_city IS NOT NULL OR
                                (restaurant_country = '' OR restaurant_country = '{}' OR restaurant_country IS NULL) AND restaurant_country IS NOT NULL OR
                                (restaurant_delivers = '' OR restaurant_delivers = '{}' OR restaurant_delivers IS NULL) AND restaurant_delivers IS NOT NULL OR
                                (restaurant_lat = '' OR restaurant_lat = '{}' OR restaurant_lat IS NULL) AND restaurant_lat IS NOT NULL OR
                                (restaurant_long = '' OR restaurant_long = '{}' OR restaurant_long IS NULL) AND restaurant_long IS NOT NULL OR
                                (restaurant_name = '' OR restaurant_name = '{}' OR restaurant_name IS NULL) AND restaurant_name IS NOT NULL OR
                                (restaurant_position = '' OR restaurant_position = '{}' OR restaurant_position IS NULL) AND restaurant_position IS NOT NULL OR
                                (restaurant_post_code = '' OR restaurant_post_code = '{}' OR restaurant_post_code IS NULL) AND restaurant_post_code IS NOT NULL OR
                                (restaurant_rating = '' OR restaurant_rating = '{}' OR restaurant_rating IS NULL) AND restaurant_rating IS NOT NULL OR
                                (url = '' OR url = '{}' OR url IS NULL) AND url IS NOT NULL OR
                                (TRIM(free_field) = '' OR free_field = '{}' OR free_field IS NULL) AND free_field IS NOT NULL OR
                                (opening_hours = '' OR opening_hours = '{}' OR opening_hours IS NULL) AND opening_hours IS NOT NULL OR
                                (restaurant_delivery_zones = '' OR restaurant_delivery_zones = '{}' OR restaurant_delivery_zones IS NULL) AND restaurant_delivery_zones IS NOT NULL OR
                                (restaurant_tags = '' OR restaurant_tags = '{}' OR restaurant_tags IS NULL) AND restaurant_tags IS NOT NULL OR
                                (currency = '' OR currency = '{}' OR currency IS NULL) AND currency IS NOT NULL OR
                                (item_description = '' OR item_description = '{}' OR item_description IS NULL) AND item_description IS NOT NULL OR
                                (item_id = '' OR item_id = '{}' OR item_id IS NULL) AND item_id IS NOT NULL OR
                                (item_is_promoted = '' OR item_is_promoted = '{}' OR item_is_promoted IS NULL) AND item_is_promoted IS NOT NULL OR
                                (item_name = '' OR item_name = '{}' OR item_name IS NULL) AND item_name IS NOT NULL OR
                                (item_price = '' OR item_price = '{}' OR item_price IS NULL) AND item_price IS NOT NULL OR
                                (menu_category = '' OR menu_category = '{}' OR menu_category IS NULL) AND menu_category IS NOT NULL OR
                                (menu_item_image_url = '' OR menu_item_image_url = '{}' OR menu_item_image_url IS NULL) AND menu_item_image_url IS NOT NULL OR
                                (original_price = '' OR original_price = '{}' OR original_price IS NULL) AND original_price IS NOT NULL
                            ) > 10 THEN ', ...' ELSE '' END)
                        ELSE
                            'The missing value is set to null.'
                    END AS null_values_alignment_status
                FROM data LIMIT 1;
            """,
            # 13. Ranking and Total Restaurant Ranking Check
            "ranking_consistency_check": """
                SELECT
                    CASE
                        WHEN EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'ranking') AND
                             EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'total_restaurants_ranking') THEN
                            (SELECT
                                CASE
                                    WHEN COUNT(CASE WHEN (ranking IS NULL OR ranking = '') AND (total_restaurants_ranking IS NOT NULL AND total_restaurants_ranking != '') THEN 1 END) > 0 THEN
                                        'Found cases where ranking is null/empty but total_restaurants_ranking is not. IDs: ' || (SELECT GROUP_CONCAT(lead_id, ', ') FROM (SELECT lead_id FROM data WHERE (ranking IS NULL OR ranking = '') AND (total_restaurants_ranking IS NOT NULL AND total_restaurants_ranking != '') LIMIT 10)) || (CASE WHEN COUNT(CASE WHEN (ranking IS NULL OR ranking = '') AND (total_restaurants_ranking IS NOT NULL AND total_restaurants_ranking != '') THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                                    WHEN COUNT(CASE WHEN (ranking IS NOT NULL AND ranking != '') AND (total_restaurants_ranking IS NULL OR total_restaurants_ranking = '') THEN 1 END) > 0 THEN
                                        'Found cases where ranking is not null/empty but total_restaurants_ranking is null/empty. IDs: ' || (SELECT GROUP_CONCAT(lead_id, ', ') FROM (SELECT lead_id FROM data WHERE (ranking IS NOT NULL AND ranking != '') AND (total_restaurants_ranking IS NULL OR total_restaurants_ranking = '') LIMIT 10)) || (CASE WHEN COUNT(CASE WHEN (ranking IS NOT NULL AND ranking != '') AND (total_restaurants_ranking IS NULL OR total_restaurants_ranking = '') THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                                    ELSE 'The total_restaurants_ranking and ranking are set correctly.'
                                END
                            )
                        WHEN (EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'ranking') AND
                             NOT EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'total_restaurants_ranking')) THEN
                            'N/A: Missing total_restaurants_ranking field.'
                        WHEN (NOT EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'ranking') AND
                             EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'total_restaurants_ranking')) THEN
                            'N/A: Missing ranking field.'
                        ELSE
                            'N/A: Missing ranking or total_restaurants_ranking fields.'
                    END AS ranking_consistency_status
                FROM data LIMIT 1;
            """,
            # 14. Item Coverage Check (A1 and A3 comparison) - Placeholder for multi-file comparison
            "item_coverage_check": """
                SELECT 'Item coverage check requires comparison between A1 and A3 files. This cannot be fully performed with a single file.' AS status;
            """,
            # 15. Item ID Duplication Check
            "item_id_duplication_check": """
                SELECT
                    CASE
                        WHEN EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'item_id') THEN
                            (SELECT
                                CASE
                                    WHEN COUNT(item_id) > COUNT(DISTINCT item_id) THEN
                                        'Found duplicate item_id. IDs: ' || (SELECT GROUP_CONCAT(lead_id, ', ') FROM (SELECT lead_id FROM data WHERE item_id IN (SELECT item_id FROM data GROUP BY item_id HAVING COUNT(*) > 1) LIMIT 10)) || (CASE WHEN COUNT(item_id) > COUNT(DISTINCT item_id) THEN ', ...' ELSE '' END)
                                    ELSE 'No duplicates found in the item_id.'
                                END
                            )
                        ELSE
                            'N/A: Missing item_id field.'
                    END AS item_id_duplication_status
                FROM data LIMIT 1;
            """,
            # 16. Currency Code Check
            "currency_code_check": """
                SELECT
                    CASE
                        WHEN EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'currency') THEN
                            (SELECT
                                CASE
                                    WHEN COUNT(CASE WHEN TRIM(currency) NOT REGEXP '^[A-Z]{3}$' THEN 1 END) > 0 THEN
                                        'Found invalid currency codes (not three uppercase letters). IDs: ' || (SELECT GROUP_CONCAT(lead_id, ', ') FROM (SELECT lead_id FROM data WHERE TRIM(currency) NOT REGEXP '^[A-Z]{3}$' LIMIT 10)) || (CASE WHEN COUNT(CASE WHEN TRIM(currency) NOT REGEXP '^[A-Z]{3}$' THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                                    ELSE 'The currency value is correct (ISO 4217 format).'
                                END
                            )
                        ELSE
                            'N/A: Missing currency field.'
                    END AS currency_code_status
                FROM data LIMIT 1;
            """,
            # 17. URL Condition Check
            "url_condition_check": """
                SELECT
                    CASE
                        WHEN EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'crawled_source') AND
                             EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'url') THEN
                            (SELECT
                                CASE
                                    WHEN COUNT(CASE WHEN (crawled_source = 'APP' AND (url IS NOT NULL AND url != '')) OR (crawled_source = 'WEB' AND (url IS NULL OR url = '')) THEN 1 END) > 0 THEN
                                        'Found products with inconsistent URL based on crawled_source. IDs: ' || (SELECT GROUP_CONCAT(lead_id, ', ') FROM (SELECT lead_id FROM data WHERE (crawled_source = 'APP' AND (url IS NOT NULL AND url != '')) OR (crawled_source = 'WEB' AND (url IS NULL OR url = '')) LIMIT 10)) || (CASE WHEN COUNT(CASE WHEN (crawled_source = 'APP' AND (url IS NOT NULL AND url != '')) OR (crawled_source = 'WEB' AND (url IS NULL OR url = '')) THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                                    ELSE 'URL condition is correct.'
                                END
                            )
                        WHEN EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'crawled_source') AND
                             NOT EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'url') THEN
                            'N/A: Missing url field.'
                        WHEN NOT EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'crawled_source') AND
                             EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'url') THEN
                            'N/A: Missing crawled_source field.'
                        ELSE
                            'N/A: Missing crawled_source or url fields.'
                    END AS url_condition_status
                FROM data LIMIT 1;
            """,
            # 18. Price Field Consistency Check
            "price_field_consistency_check": """
                SELECT
                    CASE
                        WHEN EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'item_price') AND
                             EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'original_price') THEN
                            (SELECT
                                CASE
                                    WHEN COUNT(CASE WHEN CAST(REPLACE(original_price, ',', '.') AS REAL) < CAST(REPLACE(item_price, ',', '.') AS REAL) AND original_price IS NOT NULL AND original_price != '' THEN 1 END) > 0 THEN
                                        'Found products where original_price is less than item_price. IDs: ' || (SELECT GROUP_CONCAT(lead_id, ', ') FROM (SELECT lead_id FROM data WHERE CAST(REPLACE(original_price, ',', '.') AS REAL) < CAST(REPLACE(item_price, ',', '.') AS REAL) AND original_price IS NOT NULL AND original_price != '' LIMIT 10)) || (CASE WHEN COUNT(CASE WHEN CAST(REPLACE(original_price, ',', '.') AS REAL) < CAST(REPLACE(item_price, ',', '.') AS REAL) AND original_price IS NOT NULL AND original_price != '' THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                                    ELSE 'No issue found in item_price and original_price.'
                                END
                            )
                        ELSE
                            'N/A: Missing item_price or original_price fields.'
                    END AS price_field_consistency_status
                FROM data LIMIT 1;
            """,
            # 19. Discounted Item Consistency Check
            "discounted_item_consistency_check": """
                SELECT
                    CASE
                        WHEN EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'item_is_promoted') AND
                             EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'original_price') AND
                             EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'item_price') THEN
                            (SELECT
                                CASE
                                    WHEN COUNT(CASE WHEN (item_is_promoted = 'TRUE' OR item_is_promoted = 1) AND (original_price IS NULL OR original_price = '' OR CAST(REPLACE(original_price, ',', '.') AS REAL) <= CAST(REPLACE(item_price, ',', '.') AS REAL)) THEN 1 END) > 0 THEN
                                        'Found promoted items without a valid discount (original_price <= item_price or missing). IDs: ' || (SELECT GROUP_CONCAT(lead_id, ', ') FROM (SELECT lead_id FROM data WHERE (item_is_promoted = 'TRUE' OR item_is_promoted = 1) AND (original_price IS NULL OR original_price = '' OR CAST(REPLACE(original_price, ',', '.') AS REAL) <= CAST(REPLACE(item_price, ',', '.') AS REAL)) LIMIT 10)) || (CASE WHEN COUNT(CASE WHEN (item_is_promoted = 'TRUE' OR item_is_promoted = 1) AND (original_price IS NULL OR original_price = '' OR CAST(REPLACE(original_price, ',', '.') AS REAL) <= CAST(REPLACE(item_price, ',', '.') AS REAL)) THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                                    ELSE 'No issue found in item_is_promoted consistency.'
                                END
                            )
                        ELSE
                            'N/A: Missing item_is_promoted, original_price, or item_price fields.'
                    END AS discounted_item_consistency_status
                FROM data LIMIT 1;
            """,
            # 20. Restaurant Name + City + Address Duplication Check
            "restaurant_location_duplication_check": """
                SELECT
                    CASE
                        WHEN EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'restaurant_name') AND
                             EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'restaurant_city') AND
                             EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'restaurant_address') THEN
                            (SELECT
                                CASE
                                    WHEN COUNT(restaurant_name || restaurant_city || restaurant_address) > COUNT(DISTINCT restaurant_name || restaurant_city || restaurant_address) THEN
                                        'Found duplicate restaurant_name + city + address combinations. IDs: ' || (SELECT GROUP_CONCAT(lead_id, ', ') FROM (SELECT lead_id FROM data GROUP BY restaurant_name, restaurant_city, restaurant_address HAVING COUNT(*) > 1 LIMIT 10)) || (CASE WHEN COUNT(restaurant_name || restaurant_city || restaurant_address) > COUNT(DISTINCT restaurant_name || restaurant_city || restaurant_address) THEN ', ...' ELSE '' END)
                                    ELSE 'No duplicates found in restaurant_name + city + address.'
                                END
                            )
                        ELSE
                            'N/A: Missing restaurant_name, restaurant_city, or restaurant_address fields.'
                    END AS restaurant_location_duplication_status
                FROM data LIMIT 1;
            """,
            # 21. Boolean Values Check (Common boolean fields: is_permanently_closed, restaurant_delivers, item_is_promoted)
            "boolean_values_check": """
                SELECT
                    CASE
                        WHEN (EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'is_permanently_closed') AND
                             EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'restaurant_delivers') AND
                             EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'item_is_promoted')) THEN
                            (SELECT
                                CASE
                                    WHEN COUNT(CASE WHEN is_permanently_closed NOT IN ('TRUE', 'FALSE', 'True', 'False', 0, 1) AND is_permanently_closed IS NOT NULL AND is_permanently_closed != '' THEN 1 END) > 0 OR
                                         COUNT(CASE WHEN restaurant_delivers NOT IN ('TRUE', 'FALSE', 'True', 'False', 0, 1) AND restaurant_delivers IS NOT NULL AND restaurant_delivers != '' THEN 1 END) > 0 OR
                                         COUNT(CASE WHEN item_is_promoted NOT IN ('TRUE', 'FALSE', 'True', 'False', 0, 1) AND item_is_promoted IS NOT NULL AND item_is_promoted != '' THEN 1 END) > 0 THEN
                                        'Found non-boolean values in boolean fields. IDs: ' || (SELECT GROUP_CONCAT(lead_id, ', ') FROM (
                                            SELECT lead_id FROM data
                                            WHERE
                                                (is_permanently_closed NOT IN ('TRUE', 'FALSE', 'True', 'False', 0, 1) AND is_permanently_closed IS NOT NULL AND is_permanently_closed != '') OR
                                                (restaurant_delivers NOT IN ('TRUE', 'FALSE', 'True', 'False', 0, 1) AND restaurant_delivers IS NOT NULL AND restaurant_delivers != '') OR
                                                (item_is_promoted NOT IN ('TRUE', 'FALSE', 'True', 'False', 0, 1) AND item_is_promoted IS NOT NULL AND item_is_promoted != '')
                                            LIMIT 10
                                        )) || (CASE WHEN (SELECT COUNT(*) FROM data WHERE
                                            (is_permanently_closed NOT IN ('TRUE', 'FALSE', 'True', 'False', 0, 1) AND is_permanently_closed IS NOT NULL AND is_permanently_closed != '') OR
                                            (restaurant_delivers NOT IN ('TRUE', 'FALSE', 'True', 'False', 0, 1) AND restaurant_delivers IS NOT NULL AND restaurant_delivers != '') OR
                                            (item_is_promoted NOT IN ('TRUE', 'FALSE', 'True', 'False', 0, 1) AND item_is_promoted IS NOT NULL AND item_is_promoted != '')
                                        ) > 10 THEN ', ...' ELSE '' END)
                                    ELSE 'There is no issue in all boolean fields.'
                                END
                            )
                        WHEN NOT EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'is_permanently_closed') AND
                             NOT EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'restaurant_delivers') AND
                             NOT EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'item_is_promoted') THEN
                            'N/A: No common boolean fields found.'
                        ELSE
                            'N/A: Some boolean fields are missing.'
                    END AS boolean_values_status
                FROM data LIMIT 1;
            """,
            # 22. Main Cuisine and Cuisine Name Values Check (A1 and A2 comparison) - Placeholder for multi-file comparison
            "main_cuisine_cuisine_name_values_check": """
                SELECT 'Main cuisine and cuisine name values check requires comparison between A1 and A2 files. This cannot be fully performed with a single file.' AS status;
            """,
            # 23. Opening Hours Check
            "opening_hours_check": """
                SELECT
                    CASE
                        WHEN NOT EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'opening_hours') THEN
                            'N/A: Source has no "opening_hours" field.'
                        WHEN COUNT(CASE WHEN NOT json_valid(opening_hours) THEN 1 END) > 0 THEN
                            'Found products with invalid JSON in opening_hours.'
                        WHEN EXISTS (
                            SELECT 1
                            FROM data AS d, json_each(d.opening_hours) AS days_obj
                            WHERE
                                json_valid(d.opening_hours) AND
                                NOT (typeof(days_obj.value) = 'text' AND days_obj.value LIKE '["%"]')
                        ) THEN
                            'Found products where a day''s opening hours is not a JSON array.'
                        WHEN EXISTS (
                            SELECT 1
                            FROM data AS d, json_each(d.opening_hours) AS days_obj, json_each(days_obj.value) AS time_slots
                            WHERE
                                json_valid(d.opening_hours) AND
                                typeof(days_obj.value) = 'text' AND days_obj.value LIKE '["%"]' AND
                                NOT (typeof(time_slots.value) = 'text' AND time_slots.value REGEXP '^([01]?[0-9]|2[0-3]):[0-5][0-9]-([01]?[0-9]|2[0-3]):[0-5][0-9]$')
                        ) THEN
                            'Found products with malformed time format in opening_hours. E.g., not HH:MM-HH:MM.'
                        ELSE
                            'The opening hours format is set correctly.'
                    END AS opening_hours_status
                FROM data LIMIT 1;
            """
        }
        self.restaurantCityQueries = {        
            "select all field name": """
                SELECT name FROM pragma_table_info('data');
            """,  
            
        }

    def run_all_checks(self, connection: sqlite3.Connection) -> dict:
        results = {}
        cursor = connection.cursor()
        for name, query in self.queries.items():
            cursor.execute(query)
            results[name] = cursor.fetchone()[0]
        return results