import sqlite3

class QATemplate:
    def __init__(self):
        self.mainDeakinQueries = {
            "date_format_check": """
                SELECT 
                    CASE 
                        WHEN COUNT(CASE WHEN TRIM("Date of data Extraction") NOT REGEXP '^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\\.[0-9]{1,3}[+-][0-9]{2}:[0-9]{2}$' THEN 1 END) > 0 
                        THEN 'Found products with incorrect date format in "Date of data Extraction". IDs: ' || (SELECT GROUP_CONCAT("Product code", ', ') FROM (SELECT "Product code" FROM data WHERE TRIM("Date of data Extraction") NOT REGEXP '^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\\.[0-9]{1,3}[+-][0-9]{2}:[0-9]{2}$' LIMIT 10)) || (CASE WHEN COUNT(CASE WHEN TRIM("Date of data Extraction") NOT REGEXP '^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\\.[0-9]{1,3}[+-][0-9]{2}:[0-9]{2}$' THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                        ELSE 'The date is set correctly as per requirements and up to date.' 
                    END AS date_format_status
                FROM data;
            """,
            "brand_null_check": """
                SELECT 
                    CASE 
                        WHEN COUNT(CASE WHEN Brand IS NULL OR Brand = '' THEN 1 END) = 0 
                        THEN 'No null values found in Brand.' 
                        ELSE 
                            'There are ' || COUNT(CASE WHEN Brand IS NULL OR Brand = '' THEN 1 END) || ' null values in Brand. Review IDs: ' || (
                                SELECT GROUP_CONCAT("Product code", ', ') 
                                FROM (SELECT "Product code" FROM data WHERE Brand IS NULL OR Brand = '' LIMIT 10)
                            ) || (CASE WHEN COUNT(CASE WHEN Brand IS NULL OR Brand = '' THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                    END AS brand_null_status
                FROM data;
            """,   
            "total_count_check": """
                SELECT 'The total count in this new refresh CSV output is ' || COUNT("Product code") || ' products.' AS total_count FROM data;
            """,
            "location_check": """
                SELECT CASE 
                    WHEN EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'Location') THEN
                        CASE 
                            WHEN COUNT(CASE WHEN Location NOT IN ('Pagewood, NSW', '2036') THEN 1 END) > 0
                            THEN 'Found products with incorrect location. IDs: ' || (
                                SELECT GROUP_CONCAT("Product code", ', ') FROM (
                                    SELECT "Product code" FROM data WHERE Location NOT IN ('Pagewood, NSW', '2036') LIMIT 10
                                )
                            ) || (CASE WHEN COUNT(CASE WHEN Location NOT IN ('Pagewood, NSW', '2036') THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                            ELSE 'The set location used is correct.'
                        END
                    ELSE
                        'N/A: Source has no "Location" field.'
                END AS location_check 
                FROM data;
            """,
            "product_name_null_check": """
                SELECT 
                    CASE 
                        WHEN COUNT(CASE WHEN "Product name" IS NULL OR "Product name" = '' THEN 1 END) = 0 
                        THEN 'No null values found in "Product name".' 
                        ELSE 
                            'There are ' || COUNT(CASE WHEN "Product name" IS NULL OR "Product name" = '' THEN 1 END) || ' null values in "Product name". Review IDs: ' || (
                                SELECT GROUP_CONCAT("Product code", ', ') 
                                FROM (SELECT "Product code" FROM data WHERE "Product name" IS NULL OR "Product name" = '' LIMIT 10)
                            ) || (CASE WHEN COUNT(CASE WHEN "Product name" IS NULL OR "Product name" = '' THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                    END AS product_name_null_status
                FROM data;
            """,
            "product_code_numeric_check": """
                SELECT 
                    CASE 
                        WHEN COUNT(CASE WHEN "Product code" NOT GLOB '*[0-9]*' THEN 1 END) > 0 
                        THEN 'Found products with non-numeric "Product code". IDs: ' || (
                            SELECT GROUP_CONCAT("Product code", ', ') 
                            FROM (SELECT "Product code" FROM data WHERE "Product code" NOT GLOB '*[0-9]*' LIMIT 10)
                        ) || (CASE WHEN COUNT(CASE WHEN "Product code" NOT GLOB '*[0-9]*' THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                        ELSE 'The "Product code" format is correct (all numeric).' 
                    END AS product_code_numeric_status
                FROM data;
            """,
            "field_order_schema_alignment_check": """
                SELECT 
                    CASE 
                        WHEN EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'PageNum') THEN
                            -- Logic for "source with rank"
                            (
                                SELECT 
                                    CASE 
                                        WHEN COUNT(ec.column_name) != (SELECT COUNT(*) FROM (SELECT name, ROW_NUMBER() OVER (ORDER BY cid) AS position FROM pragma_table_info('data')) AS ac) THEN 'There is an issue with the fields and order for "with rank". Missing or extra fields.'
                                        WHEN COUNT(CASE WHEN ec.position != ac.position THEN 1 END) > 0 THEN 'There is an issue with the fields order for "with rank".'
                                        ELSE 'The required fields for "with rank" are ordered, aligned with the spec.'
                                    END
                                FROM (
                                    SELECT 'Date of data Extraction' AS column_name, 1 AS position UNION ALL
                                    SELECT 'Brand', 2 AS position UNION ALL
                                    SELECT 'Product name', 3 AS position UNION ALL
                                    SELECT 'PageNum', 4 AS position UNION ALL
                                    SELECT 'Rank', 5 AS position UNION ALL
                                    SELECT 'CatLevel', 6 AS position UNION ALL
                                    SELECT 'Category', 7 AS position UNION ALL
                                    SELECT 'Category2', 8 AS position UNION ALL
                                    SELECT 'Category3', 9 AS position UNION ALL
                                    SELECT 'Pack size', 10 AS position UNION ALL
                                    SELECT 'Serving size', 11 AS position UNION ALL
                                    SELECT 'Servings per pack', 12 AS position UNION ALL
                                    SELECT 'Product code', 13 AS position UNION ALL
                                    SELECT 'Barcode', 14 AS position UNION ALL
                                    SELECT 'Ingredients', 15 AS position UNION ALL
                                    SELECT 'Energy per 100g (or 100ml)', 16 AS position UNION ALL
                                    SELECT 'Protein per 100g (or 100ml)', 17 AS position UNION ALL
                                    SELECT 'Total fat per 100g (or 100ml)', 18 AS position UNION ALL
                                    SELECT 'Saturated fat per 100g (or 100ml)', 19 AS position UNION ALL
                                    SELECT 'Carbohydrate per 100g (or 100ml)', 20 AS position UNION ALL
                                    SELECT 'Sugars per 100g (or 100ml)', 21 AS position UNION ALL
                                    SELECT 'Sodium per 100g (or 100ml)', 22 AS position UNION ALL
                                    SELECT 'Price Type', 23 AS position UNION ALL
                                    SELECT 'Original Price', 24 AS position UNION ALL
                                    SELECT 'Price Promoted', 25 AS position UNION ALL
                                    SELECT 'Price Promoted Price', 26 AS position UNION ALL
                                    SELECT 'Multi Buy Special', 27 AS position UNION ALL
                                    SELECT 'Multi Buy Special Details', 28 AS position UNION ALL
                                    SELECT 'Multi Buy Price', 29 AS position UNION ALL
                                    SELECT 'Alcohol Volume Percentage', 30 AS position UNION ALL
                                    SELECT 'Standard Drinks', 31 AS position UNION ALL
                                    SELECT 'URL', 32 AS position
                                ) AS ec
                                LEFT JOIN (
                                    SELECT name, ROW_NUMBER() OVER (ORDER BY cid) AS position 
                                    FROM pragma_table_info('data')
                                ) AS ac ON ec.column_name = ac.name
                                WHERE ac.name IS NULL OR ec.position != ac.position
                                HAVING COUNT(ec.column_name) != (SELECT COUNT(*) FROM (SELECT name, ROW_NUMBER() OVER (ORDER BY cid) AS position FROM pragma_table_info('data')) AS actual_columns) OR COUNT(CASE WHEN ec.position != ac.position THEN 1 END) > 0
                            ) 
                        ELSE
                            -- Logic for "source without rank"
                            (
                                SELECT 
                                    CASE 
                                        WHEN COUNT(ec.column_name) != (SELECT COUNT(*) FROM (SELECT name, ROW_NUMBER() OVER (ORDER BY cid) AS position FROM pragma_table_info('data')) AS ac) THEN 'There is an issue with the fields and order for "without rank". Missing or extra fields.'
                                        WHEN COUNT(CASE WHEN ec.position != ac.position THEN 1 END) > 0 THEN 'There is an issue with the fields order for "without rank".'
                                        ELSE 'The required fields for "without rank" are ordered, aligned with the spec.'
                                    END
                                FROM (
                                    SELECT 'Date of data Extraction' AS column_name, 1 AS position UNION ALL
                                    SELECT 'Location', 2 AS position UNION ALL
                                    SELECT 'Brand', 3 AS position UNION ALL
                                    SELECT 'Product name', 4 AS position UNION ALL
                                    SELECT 'Category', 5 AS position UNION ALL
                                    SELECT 'Category2', 6 AS position UNION ALL
                                    SELECT 'Category3', 7 AS position UNION ALL
                                    SELECT 'Pack size', 8 AS position UNION ALL
                                    SELECT 'Serving size', 9 AS position UNION ALL
                                    SELECT 'Servings per pack', 10 AS position UNION ALL
                                    SELECT 'Product code', 11 AS position UNION ALL
                                    SELECT 'Barcode', 12 AS position UNION ALL
                                    SELECT 'Ingredients', 13 AS position UNION ALL
                                    SELECT 'Energy per 100g (or 100ml)', 14 AS position UNION ALL
                                    SELECT 'Protein per 100g (or 100ml)', 15 AS position UNION ALL
                                    SELECT 'Total fat per 100g (or 100ml)', 16 AS position UNION ALL
                                    SELECT 'Saturated fat per 100g (or 100ml)', 17 AS position UNION ALL
                                    SELECT 'Carbohydrate per 100g (or 100ml)', 18 AS position UNION ALL
                                    SELECT 'Sugars per 100g (or 100ml)', 19 AS position UNION ALL
                                    SELECT 'Sodium per 100g (or 100ml)', 20 AS position UNION ALL
                                    SELECT 'available', 21 AS position UNION ALL
                                    SELECT 'Price Type', 22 AS position UNION ALL
                                    SELECT 'Original Price', 23 AS position UNION ALL
                                    SELECT 'Price Promoted', 24 AS position UNION ALL
                                    SELECT 'Price Promoted Price', 25 AS position UNION ALL
                                    SELECT 'Multi Buy Special', 26 AS position UNION ALL
                                    SELECT 'Multi Buy Special Details', 27 AS position UNION ALL
                                    SELECT 'Multi Buy Price', 28 AS position UNION ALL
                                    SELECT 'Alcohol Volume Percentage', 29 AS position UNION ALL
                                    SELECT 'Standard Drinks', 30 AS position UNION ALL
                                    SELECT 'URL', 31 AS position
                                ) AS ec
                                LEFT JOIN (
                                    SELECT name, ROW_NUMBER() OVER (ORDER BY cid) AS position 
                                    FROM pragma_table_info('data')
                                ) AS ac ON ec.column_name = ac.name
                                WHERE ac.name IS NULL OR ec.position != ac.position
                                HAVING COUNT(ec.column_name) != (SELECT COUNT(*) FROM (SELECT name, ROW_NUMBER() OVER (ORDER BY cid) AS position FROM pragma_table_info('data')) AS actual_columns) OR COUNT(CASE WHEN ec.position != ac.position THEN 1 END) > 0
                            )
                        END AS column_check_status
                FROM data LIMIT 1;
            """,
            "available_check": """
                SELECT 
                    CASE 
                        WHEN EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'available') THEN
                            CASE 
                                WHEN COUNT(CASE WHEN available NOT IN ('TRUE', 'FALSE', 'True', 'False', 0, 1) THEN 1 END) > 0 
                                THEN 'Found products with non-boolean values in available. IDs: ' || (
                                    SELECT GROUP_CONCAT("Product code", ', ') 
                                    FROM (SELECT "Product code" FROM data WHERE available NOT IN ('TRUE', 'FALSE', 'True', 'False', 0, 1) LIMIT 10)
                                ) || (CASE WHEN COUNT(CASE WHEN available NOT IN ('TRUE', 'FALSE', 'True', 'False', 0, 1) THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                                ELSE 'The value of available is either true or false.' 
                            END
                        ELSE
                            'N/A: Source has no "available" field.'
                    END AS available_status
                FROM data;
            """,
            "price_field_consistency_check": """
                SELECT 
                    CASE 
                        WHEN COUNT(CASE WHEN CAST("Original Price" AS REAL) < CAST("Price Promoted Price" AS REAL) THEN 1 END) > 0 
                        THEN 'Found products where Original Price is less than Price Promoted Price. IDs: ' || (
                            SELECT GROUP_CONCAT("Product code", ', ') 
                            FROM (SELECT "Product code" FROM data WHERE CAST("Original Price" AS REAL) < CAST("Price Promoted Price" AS REAL) LIMIT 10)
                        ) || (CASE WHEN COUNT(CASE WHEN CAST("Original Price" AS REAL) < CAST("Price Promoted Price" AS REAL) THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                        ELSE 'No issue found in Original Price and Price Promoted Price.' 
                    END AS price_field_consistency_status
                FROM data;
            """,
            "price_promoted_consistency_check": """
                WITH ProblematicPrices AS (
                    SELECT "Product code"
                    FROM data
                    WHERE
                        (typeof(CAST(REPLACE("Price Promoted Price", ',', '.') AS REAL)) NOT IN ('real', 'integer') AND "Price Promoted Price" IS NOT NULL AND "Price Promoted Price" != '')
                        OR
                        (typeof(CAST(REPLACE("Original Price", ',', '.') AS REAL)) NOT IN ('real', 'integer') AND "Original Price" IS NOT NULL AND "Original Price" != '')
                        OR
                        (CAST(REPLACE("Price Promoted Price", ',', '.') AS REAL) > CAST(REPLACE("Original Price", ',', '.') AS REAL) AND CAST(REPLACE("Original Price", ',', '.') AS REAL) IS NOT NULL AND CAST(REPLACE("Original Price", ',', '.') AS REAL) IS NOT NULL)
                )
                SELECT
                    CASE
                        WHEN EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'Price Promoted Price') AND
                             EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'Original Price') THEN
                            CASE
                                WHEN (SELECT COUNT(*) FROM ProblematicPrices) > 0
                                THEN 'Found promoted products with non-numeric, missing, or invalid price relationship. IDs: ' || (SELECT GROUP_CONCAT("Product code", ', ') FROM ProblematicPrices LIMIT 10) || (CASE WHEN (SELECT COUNT(*) FROM ProblematicPrices) > 10 THEN ', ...' ELSE '' END)
                                ELSE 'No issue found in Price Promoted.'
                            END
                        ELSE
                            'N/A: "Price Promoted Price" or "Original Price" fields not found.'
                    END AS price_promoted_consistency_status
                FROM data LIMIT 1;
            """,
            "multi_buy_consistency_check": """
                SELECT
                    CASE
                        WHEN COUNT(CASE WHEN "Multi Buy Special" = 'TRUE' AND ("Multi Buy Special Details" IS NULL OR "Multi Buy Special Details" = '' OR CAST("Multi Buy Price" AS REAL) <= 0) THEN 1 END) > 0
                        THEN 'Found products with "Multi Buy Special" TRUE but missing details or invalid price. IDs: ' || (
                            SELECT GROUP_CONCAT("Product code", ', ')
                            FROM (
                                SELECT "Product code" FROM data
                                WHERE "Multi Buy Special" = 'TRUE' AND ("Multi Buy Special Details" IS NULL OR "Multi Buy Special Details" = '' OR CAST("Multi Buy Price" AS REAL) <= 0)
                                LIMIT 10
                            )
                        ) || (CASE WHEN COUNT(CASE WHEN "Multi Buy Special" = 'TRUE' AND ("Multi Buy Special Details" IS NULL OR "Multi Buy Special Details" = '' OR CAST("Multi Buy Price" AS REAL) <= 0) THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                        WHEN COUNT(CASE WHEN "Multi Buy Special" = 'FALSE' AND ("Multi Buy Special Details" IS NOT NULL AND "Multi Buy Details" != '' OR CAST("Multi Buy Price" AS REAL) > 0) THEN 1 END) > 0
                        THEN 'Found products with "Multi Buy Special" FALSE but with details or valid price. IDs: ' || (
                            SELECT GROUP_CONCAT("Product code", ', ')
                            FROM (
                                SELECT "Product code" FROM data
                                WHERE "Multi Buy Special" = 'FALSE' AND ("Multi Buy Special Details" IS NOT NULL AND "Multi Buy Special Details" != '' OR CAST("Multi Buy Price" AS REAL) > 0)
                                LIMIT 10
                            )
                        ) || (CASE WHEN COUNT(CASE WHEN "Multi Buy Special" = 'FALSE' AND ("Multi Buy Special Details" IS NOT NULL AND "Multi Buy Special Details" != '' OR CAST("Multi Buy Price" AS REAL) > 0) THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                        ELSE 'No issue found in Multi Buy fields.'
                    END AS multi_buy_consistency_status
                FROM data;
            """,
            "alcohol_consistency_check": """
                SELECT
                    CASE
                        WHEN EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'Category') AND
                             EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'Alcohol Volume Percentage') AND
                             EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'Standard Drinks') THEN
                            (
                                WITH FilteredData AS (
                                    SELECT "Product code", Category, "Alcohol Volume Percentage", "Standard Drinks"
                                    FROM data
                                    WHERE Category = 'Liquorland' OR Category = 'Beer, Wine & Spirits'
                                )
                                SELECT
                                    CASE
                                        WHEN COUNT(CASE WHEN ("Alcohol Volume Percentage" IS NOT NULL AND "Alcohol Volume Percentage" != '') AND ("Standard Drinks" IS NULL OR "Standard Drinks" = '') THEN 1 END) > 0
                                        THEN 'Found products with "Alcohol Volume Percentage" but missing "Standard Drinks" in specified categories. IDs: ' || (
                                            SELECT GROUP_CONCAT("Product code", ', ')
                                            FROM (
                                                SELECT "Product code" FROM FilteredData
                                                WHERE ("Alcohol Volume Percentage" IS NOT NULL AND "Alcohol Volume Percentage" != '') AND ("Standard Drinks" IS NULL OR "Standard Drinks" = '')
                                                LIMIT 10
                                            )
                                        ) || (CASE WHEN (SELECT COUNT(*) FROM FilteredData WHERE ("Alcohol Volume Percentage" IS NOT NULL AND "Alcohol Volume Percentage" != '') AND ("Standard Drinks" IS NULL OR "Standard Drinks" = '')) > 10 THEN ', ...' ELSE '' END)
                                        ELSE 'No issue found in Alcohol fields for specified categories.'
                                    END
                                FROM FilteredData
                            )
                        WHEN (EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'Category') AND
                             (EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'Alcohol Volume Percentage') OR
                              EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'Standard Drinks'))) THEN
                            'N/A: Missing "Alcohol Volume Percentage" or "Standard Drinks" for categories other than "Liquorland" or "Beer, Wine & Spirits".'
                        ELSE
                            'N/A: Missing Category, "Alcohol Volume Percentage", or "Standard Drinks" fields.'
                    END AS alcohol_consistency_status
                FROM data;
            """,
            "duplication_check": """
                SELECT
                    CASE
                        WHEN COUNT("Product code") > COUNT(DISTINCT "Product code")
                        THEN 'Found duplicate "Product code"s. IDs: ' || (
                            SELECT GROUP_CONCAT("Product code", ', ')
                            FROM (SELECT "Product code" FROM data GROUP BY "Product code" HAVING COUNT(*) > 1 LIMIT 10)
                        ) || (CASE WHEN COUNT("Product code") > COUNT(DISTINCT "Product code") THEN ', ...' ELSE '' END)
                        ELSE 'No duplicates found in the output file.'
                    END AS duplication_status
                FROM data;
            """,
            "url_duplication_check": """
                SELECT 
                    CASE 
                        WHEN COUNT(URL) > COUNT(DISTINCT URL) 
                        THEN 'Found duplicate URLs. IDs: ' || (
                            SELECT GROUP_CONCAT("Product code", ', ') 
                            FROM (
                                SELECT "Product code" FROM data 
                                WHERE URL IN (SELECT URL FROM data GROUP BY URL HAVING COUNT(*) > 1) 
                                LIMIT 10
                            )
                        ) || (CASE WHEN COUNT(URL) > COUNT(DISTINCT URL) THEN ', ...' ELSE '' END)
                        ELSE 'No duplicates found in the URL.' 
                    END AS url_duplication_status
                FROM data;
            """,
            "url_condition_check": """
                WITH BackslashIssues AS (
                    SELECT "Product code"
                    FROM data
                    WHERE url LIKE '%\\%'
                ), MissingUrlIssues AS (
                    SELECT "Product code"
                    FROM data
                    WHERE URL IS NULL OR URL = ''
                )
                SELECT
                    CASE
                        WHEN (SELECT COUNT(*) FROM BackslashIssues) > 0 AND (SELECT COUNT(*) FROM MissingUrlIssues) > 0 THEN
                            'Found products with backslash characters in URL. IDs: ' || (SELECT GROUP_CONCAT("Product code", ', ') FROM (SELECT "Product code" FROM BackslashIssues LIMIT 10)) || (CASE WHEN (SELECT COUNT(*) FROM BackslashIssues) > 10 THEN ', ...' ELSE '' END) ||
                            '. Found products with missing or empty URL. IDs: ' || (SELECT GROUP_CONCAT("Product code", ', ') FROM (SELECT "Product code" FROM MissingUrlIssues LIMIT 10)) || (CASE WHEN (SELECT COUNT(*) FROM MissingUrlIssues) > 10 THEN ', ...' ELSE '' END)
                        WHEN (SELECT COUNT(*) FROM BackslashIssues) > 0 THEN
                            'Found products with backslash characters in URL. IDs: ' || (SELECT GROUP_CONCAT("Product code", ', ') FROM (SELECT "Product code" FROM BackslashIssues LIMIT 10)) || (CASE WHEN (SELECT COUNT(*) FROM BackslashIssues) > 10 THEN ', ...' ELSE '' END)
                        WHEN (SELECT COUNT(*) FROM MissingUrlIssues) > 0 THEN
                            'Found products with missing or empty URL. IDs: ' || (SELECT GROUP_CONCAT("Product code", ', ') FROM (SELECT "Product code" FROM MissingUrlIssues LIMIT 10)) || (CASE WHEN (SELECT COUNT(*) FROM MissingUrlIssues) > 10 THEN ', ...' ELSE '' END)
                        ELSE 'URLs are valid and available (no backslashes or missing/empty values).'
                    END AS url_condition_check
                FROM data LIMIT 1;
            """,
            "category_count_validation": """
                SELECT
                    CASE 
                        WHEN EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'Category') THEN
                            'There are ' || COUNT(DISTINCT Category) || ' categories in the output.'
                        ELSE
                            'N/A: Source has no "Category" field for category count validation.'
                    END AS category_count_status
                FROM data;
            """,
            "category_alignment_check": """
                WITH CategoryInconsistencies AS (
                    SELECT "Product code"
                    FROM data
                    WHERE
                        -- Category2 exists but Category is missing/empty
                        (TRIM(Category2) != '' AND TRIM(Category) = '')
                        OR
                        -- Category3 exists but Category2 is missing/empty
                        (TRIM(Category3) != '' AND TRIM(Category2) = '')
                )
                SELECT
                    CASE
                        WHEN EXISTS (SELECT 1 FROM CategoryInconsistencies) THEN
                            'Found products with category hierarchy inconsistencies (e.g., Category2 without Category, or Category3 without Category2). IDs: ' || (SELECT GROUP_CONCAT("Product code", ', ') FROM CategoryInconsistencies LIMIT 10) || (CASE WHEN (SELECT COUNT(*) FROM CategoryInconsistencies) > 10 THEN ', ...' ELSE '' END)
                        WHEN NOT EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'Category') AND
                             NOT EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'Category2') AND
                             NOT EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'Category3') THEN
                            'N/A: No category fields (Category, Category2, Category3) found.'
                        ELSE
                            'The categories (Category, Category2, Category3) are consistently aligned.'
                    END AS category_alignment_status
                FROM data LIMIT 1;
            """
        }
        self.deakinRankQueries = { 
            "page_rank_cat_level_check": """
                SELECT
                    CASE
                        WHEN EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'PageNum') THEN
                            -- Logic for files with rank
                            CASE
                                WHEN COUNT(CASE WHEN PageNum IS NULL OR PageNum = '' OR Rank IS NULL OR Rank = '' OR "CatLevel" IS NULL OR "CatLevel" = '' THEN 1 END) > 0
                                THEN 'Missing page number, rank, or category level. IDs: ' || (
                                    SELECT GROUP_CONCAT("Product code", ', ') FROM (
                                        SELECT "Product code" FROM data WHERE PageNum IS NULL OR PageNum = '' OR Rank IS NULL OR Rank = '' OR "CatLevel" IS NULL OR "CatLevel" = '' LIMIT 10
                                    )
                                ) || (CASE WHEN COUNT(CASE WHEN PageNum IS NULL OR PageNum = '' OR Rank IS NULL OR Rank = '' THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                                WHEN EXISTS (
                                    SELECT 1
                                    FROM data
                                    GROUP BY PageNum, "CatLevel", Rank
                                    HAVING COUNT(*) > 1
                                )
                                THEN 'Duplicate rank within the same page and category level. IDs: ' || (
                                    SELECT GROUP_CONCAT("Product code", ', ') FROM (
                                        SELECT "Product code"
                                        FROM data
                                        GROUP BY PageNum, "CatLevel", Rank
                                        HAVING COUNT(*) > 1
                                        LIMIT 10
                                    )
                                ) || (CASE WHEN COUNT(CASE WHEN PageNum IS NULL OR PageNum = '' OR Rank IS NULL OR Rank = '' THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                                ELSE 'There is no missing rank and duplicates within the same page and category level.'
                            END
                        ELSE
                            'N/A: Source has no PageNum, Rank, and CatLevel field.'
                    END AS page_rank_cat_level_status
                FROM data;
            """,          
            "select all name of data": """
                SELECT name FROM pragma_table_info('data');
            """,          
        }
    def run_all_checks(self, connection: sqlite3.Connection) -> dict:
        results = {}
        cursor = connection.cursor()
        for name, query in self.mainDeakinQueries.items():
            cursor.execute(query)
            results[name] = cursor.fetchone()[0]
        return results 