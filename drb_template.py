import sqlite3

class QATemplate:
    def __init__(self):
        self.queries = {
            "total_count": """
                SELECT 'The total count in this new refresh CSV output is ' || 
                COUNT(competitor_name) || ' products.' AS total_count FROM data;
            """,
            "timestamp_check": """
                SELECT CASE 
                    WHEN EXISTS (SELECT 1 FROM data WHERE scraped_at_timestamp NOT LIKE '____-__-__ __:__:__')
                    THEN (SELECT GROUP_CONCAT(competitor_product_id) FROM data 
                          WHERE scraped_at_timestamp NOT LIKE '____-__-__ __:__:__' LIMIT 10)
                    ELSE 'The scraped_at_timestamp is set correctly as per requirements.' 
                END AS timestamp_check FROM data LIMIT 1;
            """,
            "competitor_name": """
                SELECT 'The competitor_name is set to ' || 
                (SELECT DISTINCT competitor_name FROM data LIMIT 1) AS competitor_name FROM data LIMIT 1;
            """,
            "competitor_type": """
                SELECT CASE 
                    WHEN EXISTS (SELECT 1 FROM data WHERE competitor_type != 'dmart')
                    THEN (SELECT GROUP_CONCAT(competitor_product_id) FROM data 
                          WHERE competitor_type != 'dmart' LIMIT 10)
                    ELSE 'The competitor_type is set to dmart.' 
                END AS competitor_type_check FROM data LIMIT 1;
            """,
            "columncheck": """
                WITH expected_columns AS (
                    SELECT 'competitor_name' AS column_name, 1 AS position 
                    UNION ALL SELECT 'competitor_type', 2 
                    UNION ALL SELECT 'store_name', 3 
                    -- add other columns as needed...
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
                    THEN (SELECT GROUP_CONCAT(competitor_product_id) FROM data 
                          WHERE crawled_source = 'APP' AND (url IS NOT NULL AND url != '') LIMIT 10)
                    WHEN EXISTS (
                        SELECT 1 FROM data WHERE crawled_source = 'WEB' AND (url IS NULL OR url = '')
                    ) 
                    THEN (SELECT GROUP_CONCAT(competitor_product_id) FROM data 
                          WHERE crawled_source = 'WEB' AND (url IS NULL OR url = '') LIMIT 10)
                    ELSE 'URL condition is correct' 
                END AS url_check_status 
                FROM data LIMIT 1;
            """,
            "category_count": """
                SELECT 'There are ' || COUNT(DISTINCT category) || ' categories in the output' AS category_count 
                FROM data LIMIT 1;
            """,
            "category_id": """
                SELECT CASE 
                    WHEN EXISTS (
                        SELECT 1 FROM data GROUP BY category HAVING COUNT(DISTINCT category_id) > 1
                    ) 
                    THEN (
                        SELECT GROUP_CONCAT(competitor_product_id) FROM data 
                        WHERE category IN (
                            SELECT category FROM data 
                            GROUP BY category HAVING COUNT(DISTINCT category_id) > 1
                        ) LIMIT 10
                    )
                    ELSE 'The category_id aligned with the category' 
                END AS alignment_status 
                FROM data LIMIT 1;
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
                        WHERE ABS(discount_percentage - ((base_price_lc - customer_price_lc) / base_price_lc) * 100) >= 0.0000001 
                        OR LENGTH(SUBSTR(discount_percentage, INSTR(discount_percentage, '.') + 1)) > 7
                    )
                    THEN (SELECT GROUP_CONCAT(competitor_product_id) FROM data 
                          WHERE ABS(discount_percentage - ((base_price_lc - customer_price_lc) / base_price_lc) * 100) >= 0.0000001 
                          OR LENGTH(SUBSTR(discount_percentage, INSTR(discount_percentage, '.') + 1)) > 7 LIMIT 10)
                    ELSE 'The discount percentage formula aligned with the spec correctly.' 
                END AS discount_percentage_check 
                FROM data LIMIT 1;
            """,
            "private_label": """
                SELECT COUNT(CASE WHEN is_private_label = 'TRUE' THEN 1 END) || ' products are being listed as TRUE. ' || 
                       COUNT(CASE WHEN is_private_label = 'FALSE' THEN 1 END) || ' products are being listed as FALSE.' AS private_label_counts 
                FROM data LIMIT 1;
            """,
            "available_check": """
                SELECT CASE 
                    WHEN EXISTS (SELECT 1 FROM data WHERE is_available IS NULL) 
                    THEN (SELECT GROUP_CONCAT(competitor_product_id) FROM data 
                          WHERE is_available IS NULL LIMIT 10)
                    ELSE 'The value is either TRUE or FALSE.' 
                END AS available_check 
                FROM data LIMIT 1;
            """,
            "img_url_check": """
                SELECT CASE 
                    WHEN EXISTS (
                        SELECT 1 FROM data WHERE crawled_source = 'WEB' AND (img_url IS NULL OR img_url = '')
                    ) 
                    THEN (SELECT GROUP_CONCAT(competitor_product_id) FROM data 
                          WHERE crawled_source = 'WEB' AND (img_url IS NULL OR img_url = '') LIMIT 10)
                    WHEN EXISTS (
                        SELECT 1 FROM data WHERE crawled_source = 'APP' AND (img_url IS NOT NULL AND img_url != '')
                    ) 
                    THEN (SELECT GROUP_CONCAT(competitor_product_id) FROM data 
                          WHERE crawled_source = 'APP' AND (img_url IS NOT NULL AND img_url != '') LIMIT 10)
                    ELSE 'Image URL link is accessible.' 
                END AS img_url_check 
                FROM data LIMIT 1;
            """,
            "sub_category_validation": """
                SELECT 'There are ' || COUNT(DISTINCT sub_category) || ' sub-categories in the output.' AS sub_category_validation 
                FROM data LIMIT 1;
            """,
            "sub_category_count": """
                SELECT 'The count of sub-category in this output is ' || COUNT(DISTINCT sub_category) || ' sub-categories.' AS sub_category_count 
                FROM data LIMIT 1;
            """
        }
        self.brandQueries = {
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