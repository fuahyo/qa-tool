import sqlite3

class QATemplate:
    def __init__(self):
        self.mainDrbQueries = {
            "total_count": """
                SELECT 'The total count in this new refresh CSV output is ' || 
                COUNT(competitor_name) || ' products. Compared to the last refresh __. Validated []' AS total_count FROM data;
            """,
            "timestamp_check": """
                SELECT CASE 
                    WHEN EXISTS (SELECT 1 FROM data WHERE scraped_at_timestamp NOT LIKE '____-__-__ __:__:__') 
                    THEN (
                        WITH bad_timestamps AS (
                            SELECT competitor_product_id FROM data 
                            WHERE scraped_at_timestamp NOT LIKE '____-__-__ __:__:__' 
                            LIMIT 11
                        )
                        SELECT CASE 
                            WHEN (SELECT COUNT(*) FROM bad_timestamps) > 10
                            THEN (SELECT GROUP_CONCAT(competitor_product_id, ', ') FROM (SELECT competitor_product_id FROM bad_timestamps LIMIT 10)) || ', ...'
                            ELSE (SELECT GROUP_CONCAT(competitor_product_id, ', ') FROM bad_timestamps)
                        END
                    )
                    ELSE 'The scraped_at_timestamp is set correctly as per requirements.' 
                END AS timestamp_check 
                FROM data LIMIT 1;
            """,
            "competitor_name": """
                SELECT 'The competitor_name is set to ' || 
                (SELECT DISTINCT competitor_name FROM data LIMIT 1) AS competitor_name FROM data LIMIT 1;
            """,
            "competitor_type": """
                SELECT CASE 
                    WHEN EXISTS (SELECT 1 FROM data WHERE competitor_type != 'dmart')
                    THEN 'Here the list of competitor_type where not set as "DMART": ' || (
                        SELECT 
                            CASE 
                                WHEN COUNT(*) > 10 THEN 
                                    (SELECT GROUP_CONCAT(competitor_product_id, ', ') || ', ...'
                                    FROM (SELECT competitor_product_id FROM data 
                                        WHERE competitor_type != 'dmart' LIMIT 10))
                                ELSE 
                                    (SELECT GROUP_CONCAT(competitor_product_id, ', ')
                                    FROM (SELECT competitor_product_id FROM data 
                                        WHERE competitor_type != 'dmart'))
                            END
                        FROM data WHERE competitor_type != 'dmart'
                    )
                    ELSE 'The competitor_type is set to dmart.' 
                END AS competitor_type_check FROM data LIMIT 1;
            """,
            "columncheck": """
                WITH expected_columns AS (
                    SELECT 'competitor_name' AS column_name, 1 AS position 
                    UNION ALL SELECT 'competitor_type', 2 
                    UNION ALL SELECT 'store_name', 3 
                    UNION ALL SELECT 'store_id', 4 
                    UNION ALL SELECT 'country_iso', 5 
                    UNION ALL SELECT 'language', 6 
                    UNION ALL SELECT 'currency_code_lc', 7 
                    UNION ALL SELECT 'scraped_at_timestamp', 8 
                    UNION ALL SELECT 'competitor_product_id', 9 
                    UNION ALL SELECT 'name', 10 
                    UNION ALL SELECT 'brand', 11 
                    UNION ALL SELECT 'category_id', 12 
                    UNION ALL SELECT 'category', 13 
                    UNION ALL SELECT 'sub_category', 14 
                    UNION ALL SELECT 'customer_price_lc', 15 
                    UNION ALL SELECT 'base_price_lc', 16 
                    UNION ALL SELECT 'has_discount', 17 
                    UNION ALL SELECT 'discount_percentage', 18 
                    UNION ALL SELECT 'rank_in_listing', 19 
                    UNION ALL SELECT 'page_number', 20
                    UNION ALL SELECT 'product_pieces', 21 
                    UNION ALL SELECT 'size_std', 22 
                    UNION ALL SELECT 'size_unit_std', 23 
                    UNION ALL SELECT 'description', 24 
                    UNION ALL SELECT 'img_url', 25 
                    UNION ALL SELECT 'barcode', 26 
                    UNION ALL SELECT 'sku', 27 
                    UNION ALL SELECT 'url', 28 
                    UNION ALL SELECT 'is_available', 29 
                    UNION ALL SELECT 'crawled_source', 30 
                    UNION ALL SELECT 'is_promoted', 31 
                    UNION ALL SELECT 'type_of_promotion', 32 
                    UNION ALL SELECT 'promo_attributes', 33 
                    UNION ALL SELECT 'is_private_label', 34 
                    UNION ALL SELECT 'latitude', 35 
                    UNION ALL SELECT 'longitude', 36 
                    UNION ALL SELECT 'reviews', 37 
                    UNION ALL SELECT 'store_reviews', 38 
                    UNION ALL SELECT 'item_attributes', 39 
                    UNION ALL SELECT 'item_identifiers', 40
                    UNION ALL SELECT 'country_of_origin', 41
                    UNION ALL SELECT 'variants', 42 
                    UNION ALL SELECT 'allergens', 43 
                    UNION ALL SELECT 'nutrition_facts', 44 
                    UNION ALL SELECT 'ingredients', 45 
                    UNION ALL SELECT 'dimensions', 46 
                    UNION ALL SELECT 'img_url_2', 47 
                    UNION ALL SELECT 'img_url_3', 48 
                    UNION ALL SELECT 'img_url_4', 49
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
                    THEN 'The required fields are ordered, aligned with the spec.' 
                    ELSE 'There is an issue with the fields order.' 
                    END 
                    ELSE 'There is an issue with the fields and order.' 
                END AS columncheck;
            """,
            "country_iso": """
                SELECT CASE 
                    WHEN EXISTS (
                        SELECT 1 FROM data 
                        WHERE LENGTH(country_iso) != 2 OR UPPER(country_iso) NOT GLOB '[A-Z][A-Z]'
                    ) 
                    THEN (SELECT GROUP_CONCAT(competitor_product_id) FROM data 
                        WHERE LENGTH(country_iso) != 2 OR UPPER(country_iso) NOT GLOB '[A-Z][A-Z]' LIMIT 10)
                    ELSE (SELECT GROUP_CONCAT('The country ISO value is: ' || country_iso, ', ') 
                        FROM (SELECT DISTINCT country_iso FROM data))  
                END AS iso2_check 
                FROM data 
                LIMIT 1;
            """,
            "language": """
                SELECT CASE 
                         WHEN EXISTS (
                           SELECT 1 FROM data 
                           WHERE LENGTH(language) != 3 OR UPPER(language) NOT GLOB '[A-Z][A-Z][A-Z]'
                         ) 
                         THEN (SELECT GROUP_CONCAT(competitor_product_id) FROM data 
                               WHERE LENGTH(language) != 3 OR UPPER(language) NOT GLOB '[A-Z][A-Z][A-Z]' LIMIT 10)
                         ELSE (SELECT GROUP_CONCAT('The language value is: ' || language, ', ') FROM (SELECT DISTINCT language FROM data))  
                       END AS iso639_2_check 
                FROM data LIMIT 1;
            """,
            "currency": """
                SELECT CASE 
                    WHEN EXISTS (
                        SELECT 1 FROM data 
                        WHERE LENGTH(currency_code_lc) != 3 OR UPPER(currency_code_lc) NOT GLOB '[A-Z][A-Z][A-Z]'
                    ) 
                    THEN (SELECT GROUP_CONCAT(competitor_product_id) FROM data 
                          WHERE LENGTH(currency_code_lc) != 3 OR UPPER(currency_code_lc) NOT GLOB '[A-Z][A-Z][A-Z]' LIMIT 10)
                    ELSE (SELECT GROUP_CONCAT('The currency value is: ' || currency_code_lc, ', ') FROM (SELECT DISTINCT currency_code_lc FROM data)) 
                    END AS iso4217_check 
                FROM data LIMIT 1;
            """,
            "duplicate_id": """
                SELECT CASE 
                    WHEN COUNT(competitor_product_id) > COUNT(DISTINCT competitor_product_id) 
                    THEN (
                        SELECT GROUP_CONCAT(competitor_product_id) FROM (
                            SELECT competitor_product_id FROM data 
                            GROUP BY competitor_product_id HAVING COUNT(*) > 1 LIMIT 10
                        )
                    ) 
                    ELSE 'There is no duplication found on the competitor_product_id field. All products are listed with their unique IDs.' 
                END AS duplicate_status 
                FROM data LIMIT 1;
            """,
            "url_duplicate": """
                SELECT CASE 
                    WHEN COUNT(url) > COUNT(DISTINCT url) 
                    THEN 'Here are the competitor Ids that failed this validation:'
                    || (
                        SELECT GROUP_CONCAT(competitor_product_id) FROM (
                            SELECT competitor_product_id FROM data 
                            WHERE url IN (
                                SELECT url FROM data 
                                GROUP BY url HAVING COUNT(*) > 1
                            ) LIMIT 10
                        )
                    )
                    ELSE 'No duplicates found in the URL' 
                END AS url_duplicate_status 
                FROM data LIMIT 1;
            """,
            "url_check": """
                SELECT CASE 
                    WHEN EXISTS (
                        SELECT 1 FROM data WHERE crawled_source = 'APP' AND (url IS NOT NULL AND url != '')
                    ) 
                    THEN (
                        WITH unexpected_app_url AS (
                            SELECT competitor_product_id FROM data 
                            WHERE crawled_source = 'APP' AND (url IS NOT NULL AND url != '')
                            LIMIT 11
                        )
                        SELECT CASE 
                            WHEN (SELECT COUNT(*) FROM unexpected_app_url) > 10
                            THEN (SELECT GROUP_CONCAT(competitor_product_id, ', ') FROM (SELECT competitor_product_id FROM unexpected_app_url LIMIT 10)) || ', ...'
                            ELSE (SELECT GROUP_CONCAT(competitor_product_id, ', ') FROM unexpected_app_url)
                        END
                    )
                    WHEN EXISTS (
                        SELECT 1 FROM data WHERE crawled_source = 'WEB' AND (url IS NULL OR url = '')
                    ) 
                    THEN (
                        WITH missing_web_url AS (
                            SELECT competitor_product_id FROM data 
                            WHERE crawled_source = 'WEB' AND (url IS NULL OR url = '')
                            LIMIT 11
                        )
                        SELECT CASE 
                            WHEN (SELECT COUNT(*) FROM missing_web_url) > 10
                            THEN (SELECT GROUP_CONCAT(competitor_product_id, ', ') FROM (SELECT competitor_product_id FROM missing_web_url LIMIT 10)) || ', ...'
                            ELSE (SELECT GROUP_CONCAT(competitor_product_id, ', ') FROM missing_web_url)
                        END
                    )
                    ELSE 'URL condition is correct' 
                END AS url_check_status 
                FROM data LIMIT 1;
            """,
            "category_count": """
                SELECT 
                    GROUP_CONCAT(category_count, '\n') AS category_count 
                FROM (
                    SELECT 
                        'Store_name ' || COALESCE(store_name, 'Unknown') ||  
                        ' : There are ' || COUNT(DISTINCT category) || 
                        ' categories in the output. Compared to the last refresh __. Validated []' AS category_count 
                    FROM 
                        data 
                    GROUP BY 
                        store_name
                );
            """,  
            "category_id": """
                SELECT 
                    CASE 
                        WHEN EXISTS (
                            SELECT 1 
                            FROM data 
                            GROUP BY  store_name,category 
                            HAVING COUNT(DISTINCT category_id) > 1
                        ) 
                        THEN 
                            (SELECT 
                                CASE 
                                    WHEN COUNT(*) > 10 THEN  
                                        (SELECT 
                                            GROUP_CONCAT(category_duplicate_message, '\n') || ', ...' AS category_duplicate_message
                                        FROM (
                                            SELECT 
                                                'Category ' || category || ' on category ID ' || MIN(category_id) || ' store ' || MIN(store_name) || 
                                                ' has the same value on category ID ' || MAX(category_id) || ' store ' || MAX(store_name) AS category_duplicate_message
                                            FROM 
                                                data 
                                            GROUP BY 
                                                store_name,category 
                                            HAVING 
                                                COUNT(DISTINCT category_id) > 1
                                            LIMIT 10
                                        ))
                                    ELSE 
                                        (SELECT 
                                            GROUP_CONCAT(category_duplicate_message, '\n') AS category_duplicate_message 
                                        FROM (
                                            SELECT 
                                                'Category ' || category || ' on category ID ' || MIN(category_id) || ' store ' || MIN(store_name) || 
                                                ' has the same value on category ID ' || MAX(category_id) || ' store ' || MAX(store_name) AS category_duplicate_message
                                            FROM 
                                                data 
                                            GROUP BY 
                                                store_name,category 
                                            HAVING 
                                                COUNT(DISTINCT category_id) > 1 
                                        ))
                                END
                            )
                        ELSE 
                            'The category_id aligned with the category' 
                    END AS alignment_status 
                FROM 
                    (SELECT DISTINCT category FROM data) AS subquery
                LIMIT 1;
            """, 
            "sub_category_count": """ 
                SELECT 
                    GROUP_CONCAT(sub_category_count, '\n') AS sub_category_count 
                FROM (
                    SELECT 
                        'Store_name ' || COALESCE(store_name, 'Unknown') || 
                        ' : There are ' || COUNT(DISTINCT sub_category) || 
                        ' sub-categories in the output. Compared to the last refresh ' || 
                        CURRENT_TIMESTAMP || '. Validated []' AS sub_category_count 
                    FROM 
                        data 
                    GROUP BY 
                        store_name
                ) AS subquery; 
            """,    
            "price_check": """
                SELECT CASE 
                    WHEN EXISTS (
                        SELECT 1 FROM data 
                            WHERE (customer_price_lc LIKE '%,%' OR base_price_lc LIKE '%,%') 
                            AND customer_price_lc > base_price_lc
                    ) 
                    THEN (SELECT GROUP_CONCAT(competitor_product_id) FROM data 
                          WHERE (customer_price_lc LIKE '%,%' OR base_price_lc LIKE '%,%') 
                          AND customer_price_lc > base_price_lc LIMIT 10)
                    ELSE 'No issue found in customer_price_lc and base_price_lc' 
                END AS price_check_status 
                FROM data LIMIT 1;
            """,
            "discount_check": """
                SELECT CASE 
                    WHEN EXISTS (
                        SELECT 1 FROM data 
                        WHERE (customer_price_lc < base_price_lc AND has_discount != 1) 
                        OR (customer_price_lc >= base_price_lc AND has_discount != 0)
                    )
                    THEN (SELECT GROUP_CONCAT(competitor_product_id) FROM data 
                          WHERE (customer_price_lc < base_price_lc AND has_discount != 1) 
                          OR (customer_price_lc >= base_price_lc AND has_discount != 0) LIMIT 10)
                    ELSE 'The value is either TRUE or FALSE.' 
                END AS discount_check_status 
                FROM data LIMIT 1;
            """,
            "discount_percentage_check": """
                SELECT CASE 
                    WHEN EXISTS (
                        SELECT 1 FROM data 
                        WHERE ABS(discount_percentage - ROUND((CAST(base_price_lc AS FLOAT) - CAST(customer_price_lc AS FLOAT)) / CAST(base_price_lc AS FLOAT) * 100, 7)) >= 0.0000001 
                        OR LENGTH(SUBSTR(discount_percentage, INSTR(discount_percentage, '.') + 1)) > 7
                    )
                    THEN (SELECT 'These following competitor_product_id: ' || GROUP_CONCAT(competitor_product_id) FROM data 
                          WHERE ABS(discount_percentage - ROUND((CAST(base_price_lc AS FLOAT) - CAST(customer_price_lc AS FLOAT)) / CAST(base_price_lc AS FLOAT) * 100, 7)) >= 0.0000001 
                          OR LENGTH(SUBSTR(discount_percentage, INSTR(discount_percentage, '.') + 1)) > 7 LIMIT 10) || 'have not match result between discount_percentage with calculation base_price_lc and customer_price_lc'
                    ELSE 'The discount percentage formula aligned with the spec correctly.' 
                END AS discount_percentage_check 
                FROM data LIMIT 1;
            """, 
            "size_std_check": """
                SELECT 
                    CASE 
                        WHEN COUNT(CASE WHEN size_std IS NOT NULL AND size_std != '' THEN 1 END) > 0 AND COUNT(CASE WHEN size_std IS NULL OR size_std = '' THEN 1 END) = 0 
                        THEN 'All products appear with size std.' 
                        WHEN COUNT(CASE WHEN size_std IS NOT NULL AND size_std != '' THEN 1 END) = 0 AND COUNT(CASE WHEN size_std IS NULL OR size_std = '' THEN 1 END) > 0 
                        THEN 'All products have size_std as null or empty.' 
                        ELSE 
                            COUNT(CASE WHEN size_std IS NOT NULL AND size_std != '' THEN 1 END) || ' products appear with size std. ' || 
                            COUNT(CASE WHEN size_std IS NULL OR size_std = '' THEN 1 END) || ' products are null or empty.' 
                    END AS size_std_status
                FROM data;
            """,
            "size_unit_std_check": """
                SELECT 
                    CASE 
                        WHEN COUNT(CASE WHEN size_unit_std IS NOT NULL AND size_unit_std != '' THEN 1 END) > 0 AND COUNT(CASE WHEN size_unit_std IS NULL OR size_unit_std = '' THEN 1 END) = 0 
                        THEN 'All products appear with size unit std.' 
                        WHEN COUNT(CASE WHEN size_unit_std IS NOT NULL AND size_unit_std != '' THEN 1 END) = 0 AND COUNT(CASE WHEN size_unit_std IS NULL OR size_unit_std = '' THEN 1 END) > 0 
                        THEN 'All products have size_unit_std as null or empty.' 
                        ELSE 
                            COUNT(CASE WHEN size_unit_std IS NOT NULL AND size_unit_std != '' THEN 1 END) || ' products appear with size unit std. ' || 
                            COUNT(CASE WHEN size_unit_std IS NULL OR size_unit_std = '' THEN 1 END) || ' products are null or empty.'  
                    END AS size_unit_std_status
                FROM data;
            """,
            "store_id_check": """
                SELECT 
                    CASE 
                        WHEN COUNT(CASE WHEN store_id IS NULL OR store_id = '' THEN 1 END) = 0 
                        THEN 'All products have a store_id.' 
                        ELSE 
                            COUNT(CASE WHEN store_id IS NULL OR store_id = '' THEN 1 END) || ' products have no store_id. IDs: ' || (
                                SELECT GROUP_CONCAT(competitor_product_id, ', ') FROM (SELECT competitor_product_id FROM data WHERE store_id IS NULL OR store_id = '' LIMIT 10)
                            ) || (CASE WHEN COUNT(CASE WHEN store_id IS NULL OR store_id = '' THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                    END AS store_id_status
                FROM data;
            """,
            "promo_attributes_check": """
                SELECT 
                    CASE 
                        WHEN COUNT(CASE WHEN (is_promoted = 1 OR type_of_promotion IS NOT NULL AND type_of_promotion != '') AND (promo_attributes IS NULL OR promo_attributes = '') THEN 1 END) > 0 
                        THEN 'Found products with promotion flags but missing promo_attributes. IDs: ' || (
                            SELECT GROUP_CONCAT(competitor_product_id, ', ') FROM (
                                SELECT competitor_product_id FROM data WHERE (is_promoted = 1 OR type_of_promotion IS NOT NULL AND type_of_promotion != '') AND (promo_attributes IS NULL OR promo_attributes = '') LIMIT 10
                            )
                        ) || (CASE WHEN COUNT(CASE WHEN (is_promoted = 1 OR type_of_promotion IS NOT NULL AND type_of_promotion != '') AND (promo_attributes IS NULL OR promo_attributes = '') THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                        WHEN COUNT(CASE WHEN (is_promoted = 0 OR type_of_promotion IS NULL OR type_of_promotion = '') AND (promo_attributes IS NOT NULL AND promo_attributes != '') THEN 1 END) > 0 
                        THEN 'Found products without promotion flags but with promo_attributes. IDs: ' || (
                            SELECT GROUP_CONCAT(competitor_product_id, ', ') FROM (
                                SELECT competitor_product_id FROM data WHERE (is_promoted = 0 OR type_of_promotion IS NULL OR type_of_promotion = '') AND (promo_attributes IS NOT NULL AND promo_attributes != '') LIMIT 10
                            )
                        ) || (CASE WHEN COUNT(CASE WHEN (is_promoted = 0 OR type_of_promotion IS NULL OR type_of_promotion = '') AND (promo_attributes IS NOT NULL AND promo_attributes != '') THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                        ELSE 'Promotion attributes are consistent with promotion flags.'
                    END AS promo_attributes_status
                FROM data;
            """,
            "item_attributes_check": """
                SELECT 
                    CASE 
                        WHEN COUNT(CASE WHEN item_attributes IS NOT NULL AND item_attributes != '' THEN 1 END) = 0 
                        THEN 'No products appear with attributes.' 
                        ELSE 
                            COUNT(CASE WHEN item_attributes IS NOT NULL AND item_attributes != '' THEN 1 END) || ' products appear with attributes. ' || 
                            COUNT(CASE WHEN item_attributes IS NULL OR item_attributes = '' THEN 1 END) || ' products have no attributes.'
                    END AS item_attributes_status
                FROM data;
            """,
            "nutrition_facts_check": """
                SELECT 
                    CASE 
                        WHEN COUNT(CASE WHEN nutrition_facts IS NOT NULL AND nutrition_facts != '' THEN 1 END) = 0 
                        THEN 'No products appear with nutrition information.' 
                        ELSE 
                            COUNT(CASE WHEN nutrition_facts IS NOT NULL AND nutrition_facts != '' THEN 1 END) || ' products appear with nutrition information in the output.' || 
                            CASE WHEN COUNT(CASE WHEN nutrition_facts IS NULL OR nutrition_facts = '' THEN 1 END) > 0 THEN ' Missing IDs: ' || (
                                SELECT GROUP_CONCAT(competitor_product_id, ', ') 
                                FROM (SELECT competitor_product_id FROM data WHERE nutrition_facts IS NULL OR nutrition_facts = '' LIMIT 10)
                            ) || (CASE WHEN COUNT(CASE WHEN nutrition_facts IS NULL OR nutrition_facts = '' THEN 1 END) > 10 THEN ', ...' ELSE '' END) ELSE '' END
                    END AS nutrition_facts_status
                FROM data;
            """,
            "ingredients_check": """
                SELECT 
                    CASE 
                        WHEN COUNT(CASE WHEN ingredients IS NOT NULL AND ingredients != '' THEN 1 END) = 0 
                        THEN 'No products appear with ingredients.' 
                        ELSE 
                            COUNT(CASE WHEN ingredients IS NOT NULL AND ingredients != '' THEN 1 END) || ' products appear with ingredients in the output.' || 
                            CASE WHEN COUNT(CASE WHEN ingredients IS NULL OR ingredients = '' THEN 1 END) > 0 THEN ' Missing IDs: ' || (
                                SELECT GROUP_CONCAT(competitor_product_id, ', ') 
                                FROM (SELECT competitor_product_id FROM data WHERE ingredients IS NULL OR ingredients = '' LIMIT 10)
                            ) || (CASE WHEN COUNT(CASE WHEN ingredients IS NULL OR ingredients = '' THEN 1 END) > 10 THEN ', ...' ELSE '' END) ELSE '' END
                    END AS ingredients_status
                FROM data;
            """,
            "dimensions_check": """
                SELECT 
                    CASE 
                        WHEN COUNT(CASE WHEN dimensions IS NOT NULL AND dimensions != '' THEN 1 END) = 0 
                        THEN 'No products appear with dimensions.' 
                        ELSE 
                            COUNT(CASE WHEN dimensions IS NOT NULL AND dimensions != '' THEN 1 END) || ' products appear with dimensions in the output.' || 
                            CASE WHEN COUNT(CASE WHEN dimensions IS NULL OR dimensions = '' THEN 1 END) > 0 THEN ' Missing IDs: ' || (
                                SELECT GROUP_CONCAT(competitor_product_id, ', ') 
                                FROM (SELECT competitor_product_id FROM data WHERE dimensions IS NULL OR dimensions = '' LIMIT 10)
                            ) || (CASE WHEN COUNT(CASE WHEN dimensions IS NULL OR dimensions = '' THEN 1 END) > 10 THEN ', ...' ELSE '' END) ELSE '' END
                    END AS dimensions_status
                FROM data;
            """,
            "additional_image_url_check": """
                SELECT 
                    CASE 
                        WHEN COUNT(CASE WHEN crawled_source = 'WEB' AND (img_url_2 IS NULL OR img_url_2 = '') AND (img_url_3 IS NULL OR img_url_3 = '') AND (img_url_4 IS NULL OR img_url_4 = '') THEN 1 END) > 0 
                        THEN 'Missing additional image URLs for web crawled products. IDs: ' || (
                            SELECT GROUP_CONCAT(competitor_product_id, ', ') 
                            FROM (SELECT competitor_product_id FROM data WHERE crawled_source = 'WEB' AND (img_url_2 IS NULL OR img_url_2 = '') AND (img_url_3 IS NULL OR img_url_3 = '') AND (img_url_4 IS NULL OR img_url_4 = '') LIMIT 10)
                        ) || (CASE WHEN COUNT(CASE WHEN crawled_source = 'WEB' AND (img_url_2 IS NULL OR img_url_2 = '') AND (img_url_3 IS NULL OR img_url_3 = '') AND (img_url_4 IS NULL OR img_url_4 = '') THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                        ELSE 
                            'Image URL link is accessible. ' || 
                            COUNT(CASE WHEN crawled_source = 'WEB' AND (img_url_2 IS NOT NULL AND img_url_2 != '') AND (img_url_3 IS NULL OR img_url_3 = '') AND (img_url_4 IS NULL OR img_url_4 = '') THEN 1 END) || ' products appear with img_url_2, ' ||
                            COUNT(CASE WHEN crawled_source = 'WEB' AND (img_url_2 IS NOT NULL AND img_url_2 != '') AND (img_url_3 IS NOT NULL AND img_url_3 != '') AND (img_url_4 IS NULL OR img_url_4 = '') THEN 1 END) || ' with img_url_2 & img_url_3, and ' ||
                            COUNT(CASE WHEN crawled_source = 'WEB' AND (img_url_2 IS NOT NULL AND img_url_2 != '') AND (img_url_3 IS NOT NULL AND img_url_3 != '') AND (img_url_4 IS NOT NULL AND img_url_4 != '') THEN 1 END) || ' with all three additional image URLs.'
                    END AS additional_image_url_status
                FROM data;
            """,
            "size_cross_validation": """
                WITH LimitedIDs AS (
                    SELECT competitor_product_id
                    FROM data
                    WHERE (size_std IS NOT NULL OR size_std != '') AND (size_unit_std IS NULL OR size_unit_std = '')
                       OR (size_std IS NULL OR size_std = '') AND (size_unit_std IS NOT NULL OR size_unit_std != '')
                    LIMIT 10
                ),
                TotalCount AS (
                    SELECT COUNT(*) AS total_issues
                    FROM data
                    WHERE  (size_std IS NOT NULL OR size_std != '') AND (size_unit_std IS NULL OR size_unit_std = '')
                       OR (size_std IS NULL OR size_std = '') AND (size_unit_std IS NOT NULL OR size_unit_std != '')
                )
                SELECT 
                    CASE 
                        WHEN T.total_issues > 0
                        THEN T.total_issues || ' products found where size_std and size_unit_std are not consistently paired. Competitor Product IDs: ' ||
                            (SELECT GROUP_CONCAT(L.competitor_product_id, ', ') FROM LimitedIDs AS L)
                            || CASE WHEN T.total_issues > 10 THEN ', ...' ELSE '' END
                        ELSE 'The size_std and size_unit_std are correctly set.'
                    END AS size_cross_validation_status
                FROM TotalCount AS T;
            """, 
            "product_name_null_check": """
                SELECT 
                    CASE 
                        WHEN COUNT(CASE WHEN name IS NULL OR name = '' THEN 1 END) = 0 
                        THEN 'No null values found in product_name.' 
                        ELSE 
                            'There are ' || COUNT(CASE WHEN name IS NULL OR name = '' THEN 1 END) || ' null values in product_name. Review IDs: ' || (
                                SELECT GROUP_CONCAT(competitor_product_id, ', ') 
                                FROM (SELECT competitor_product_id FROM data WHERE name IS NULL OR name = '' LIMIT 10)
                            ) || (CASE WHEN COUNT(CASE WHEN name IS NULL OR name = '' THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                    END AS product_name_null_status
                FROM data;
            """,
            "customer_price_greater_than_base_price_check": """
                SELECT 
                    CASE 
                        WHEN COUNT(CASE WHEN CAST(customer_price_lc AS REAL) > CAST(base_price_lc AS REAL) THEN 1 END) > 0 
                        THEN 
                            COUNT(CASE WHEN CAST(customer_price_lc AS REAL) > CAST(base_price_lc AS REAL) THEN 1 END) || 
                            ' products found where customer_price_lc > base_price_lc — please review pricing logic. IDs: ' || (
                                SELECT GROUP_CONCAT(competitor_product_id, ', ') 
                                FROM (SELECT competitor_product_id FROM data WHERE CAST(customer_price_lc AS REAL) > CAST(base_price_lc AS REAL) LIMIT 10)
                            ) || (CASE WHEN COUNT(CASE WHEN CAST(customer_price_lc AS REAL) > CAST(base_price_lc AS REAL) THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                        ELSE 
                            'No issues found with customer_price_lc not being greater than base_price_lc.' 
                    END AS price_comparison_status
                FROM data;
            """,
            "private_label": """
                SELECT 
                    COUNT(CASE 
                        WHEN is_private_label IN ('TRUE', 'True', 'TRUE', 1) THEN 1 
                    END) || ' products are being listed as TRUE. \n' || 
                    COUNT(CASE 
                        WHEN is_private_label IN ('FALSE', 'False', 'FALSE', 0) THEN 1 
                    END) || ' products are being listed as FALSE. \n' ||
                    COUNT(CASE 
                        WHEN is_private_label IS NULL OR 
                            (LOWER(is_private_label) NOT IN ('true', 'false') AND is_private_label NOT IN (0, 1)) 
                        THEN 1 
                    END) || ' products are null or not in true/false.' AS private_label_counts 
                FROM 
                    data 
                LIMIT 1;
            """,
            "available_check": """
                SELECT CASE 
                    WHEN EXISTS (SELECT 1 FROM data WHERE is_available IS NULL) 
                    THEN (SELECT 
                            CASE 
                                WHEN COUNT(*) > 10 THEN 
                                    (SELECT GROUP_CONCAT(competitor_product_id || ', ...') 
                                    FROM (SELECT competitor_product_id FROM data 
                                        WHERE is_available IS NULL 
                                        LIMIT 10))
                                ELSE 
                                    (SELECT GROUP_CONCAT(competitor_product_id) 
                                    FROM data WHERE is_available IS NULL LIMIT 10)
                            END
                        FROM data WHERE is_available IS NULL)
                    ELSE 'The value is either TRUE or FALSE.' 
                END AS available_check 
                FROM data LIMIT 1;
            """,
            "img_url_check": """
                SELECT CASE 
                    WHEN EXISTS (
                        SELECT 1 FROM data WHERE crawled_source = 'WEB' AND (img_url IS NULL OR img_url = '')
                    ) 
                    THEN (
                        WITH missing_web_img AS (
                            SELECT competitor_product_id FROM data 
                            WHERE crawled_source = 'WEB' AND (img_url IS NULL OR img_url = '')
                            LIMIT 11
                        )
                        SELECT CASE 
                            WHEN (SELECT COUNT(*) FROM missing_web_img) > 10
                            THEN (SELECT 'These following competitor_product_id: ' || GROUP_CONCAT(competitor_product_id, ', ') FROM (SELECT competitor_product_id FROM missing_web_img LIMIT 10)) || ', ... have NULL img_url value'
                            ELSE (SELECT 'These following competitor_product_id: ' || GROUP_CONCAT(competitor_product_id, ', ') FROM missing_web_img) || '. have NULL img_url'
                        END
                    )
                    WHEN EXISTS (
                        SELECT 1 FROM data WHERE crawled_source = 'APP' AND (img_url IS NULL OR img_url = '')
                    ) 
                    THEN (
                        WITH unexpected_app_img AS (
                            SELECT competitor_product_id FROM data 
                            WHERE crawled_source = 'APP' AND (img_url IS NULL OR img_url = '')
                            LIMIT 11
                        )
                        SELECT CASE 
                            WHEN (SELECT COUNT(*) FROM unexpected_app_img) > 10
                            THEN (SELECT 'These following competitor_product_id: ' || GROUP_CONCAT(competitor_product_id, ', ') FROM (SELECT competitor_product_id FROM unexpected_app_img LIMIT 10)) || ', ... have NULL img_url value'
                            ELSE (SELECT 'These following competitor_product_id: ' || GROUP_CONCAT(competitor_product_id, ', ') FROM unexpected_app_img) || '. have NULL img_url'
                        END
                    )
                    ELSE 'Image URL link is accessible.' 
                END AS img_url_check 
                FROM data LIMIT 1;
            """, 
        }
        self.drbBrandQueries = {
            "smalles_count_brand": """
                SELECT 'The smalles count brand value is: "' || brand || '" with total count is: ' || COUNT(brand) AS brand_count
                FROM data
                GROUP BY brand
                ORDER BY COUNT(*) ASC
                LIMIT 1;
            """,
            "largest_count_brand": """
                SELECT 'The largest count brand value is: "' || brand || '" with total count is: ' || COUNT(brand) AS brand_count
                FROM data
                GROUP BY brand
                ORDER BY COUNT(brand) DESC
                LIMIT 1;
            """,
            "random_count_brand": """
                SELECT 'brand: "' || brand || '" --> total count: ' || COUNT(*) AS brand_count  
                FROM data
                GROUP BY brand
                ORDER BY RANDOM()
                LIMIT 3;
            """
            
        }

    def run_all_checks(self, connection: sqlite3.Connection) -> dict:
        results = {}
        cursor = connection.cursor()
        for name, query in self.queries.items():
            cursor.execute(query)
            results[name] = cursor.fetchone()[0]
        return results