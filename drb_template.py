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