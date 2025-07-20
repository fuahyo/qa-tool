import sqlite3

class QATemplate:
    def __init__(self):
        self.deakinRankQueries = { 
            # "page_rank_cat_level_check": """
            #     SELECT
            #         CASE
            #             WHEN EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'PageNum') THEN
            #                 -- Logic for files with rank
            #                 CASE
            #                     WHEN COUNT(CASE WHEN PageNum IS NULL OR PageNum = '' OR Rank IS NULL OR Rank = '' OR "CatLevel" IS NULL OR "CatLevel" = '' THEN 1 END) > 0
            #                     THEN 'Missing page number, rank, or category level. IDs: ' || (
            #                         SELECT GROUP_CONCAT("Product code", ', ') FROM (
            #                             SELECT "Product code" FROM data WHERE PageNum IS NULL OR PageNum = '' OR Rank IS NULL OR Rank = '' OR "CatLevel" IS NULL OR "CatLevel" = '' LIMIT 10
            #                         )
            #                     ) || (CASE WHEN COUNT(CASE WHEN PageNum IS NULL OR PageNum = '' OR Rank IS NULL OR Rank = '' THEN 1 END) > 10 THEN ', ...' ELSE '' END)
            #                     WHEN EXISTS (
            #                         SELECT 1
            #                         FROM data
            #                         GROUP BY PageNum, "CatLevel", Rank
            #                         HAVING COUNT(*) > 1
            #                     )
            #                     THEN 'Duplicate rank within the same page and category level. IDs: ' || (
            #                         SELECT GROUP_CONCAT("Product code", ', ') FROM (
            #                             SELECT "Product code"
            #                             FROM data
            #                             GROUP BY PageNum, "CatLevel", Rank
            #                             HAVING COUNT(*) > 1
            #                             LIMIT 10
            #                         )
            #                     ) || (CASE WHEN COUNT(CASE WHEN PageNum IS NULL OR PageNum = '' OR Rank IS NULL OR Rank = '' THEN 1 END) > 10 THEN ', ...' ELSE '' END)
            #                     ELSE 'There is no missing rank and duplicates within the same page and category level.'
            #                 END
            #             ELSE
            #                 'N/A: Source has no PageNum, Rank, and CatLevel field.'
            #         END AS page_rank_cat_level_status
            #     FROM data;
            # """,
            # "select all name of data": """
            #     SELECT name FROM pragma_table_info('data');
            # """,
            "deakin_actual_table_info": """
                SELECT name, cid FROM pragma_table_info('data');
            """
        }

    def mainDeakinQueries(self, deakin_file_type=None):
        # Ensure deakin_file_type is a string for .lower() operation
        deakin_file_type = deakin_file_type if deakin_file_type is not None else "Without Rank"

        # Define expected columns based on deakin_file_type
        expected_columns_with_rank = [
            ('Date of data Extraction', 0),
            ('Brand', 1),
            ('Product name', 2),
            ('PageNum', 3),
            ('Rank', 4),
            ('CatLevel', 5),
            ('Category', 6),
            ('Category2', 7),
            ('Category3', 8),
            ('Pack size', 9),
            ('Serving size', 10),
            ('Servings per pack', 11),
            ('Product code', 12),
            ('Barcode', 13),
            ('Ingredients', 14),
            ('Energy per 100g (or 100ml)', 15),
            ('Protein per 100g (or 100ml)', 16),
            ('Total fat per 100g (or 100ml)', 17),
            ('Saturated fat per 100g (or 100ml)', 18),
            ('Carbohydrate per 100g (or 100ml)', 19),
            ('Sugars per 100g (or 100ml)', 20),
            ('Sodium per 100g (or 100ml)', 21),
            ('Price Type', 22),
            ('Original Price', 23),
            ('Price Promoted', 24),
            ('Price Promoted Price', 25),
            ('Multi Buy Special', 26),
            ('Multi Buy Special Details', 27),
            ('Multi Buy Price', 28),
            ('Alcohol Volume Percentage', 29),
            ('Standard Drinks', 30),
            ('URL', 31)
        ]

        expected_columns_without_rank = [
            ('Date of data Extraction', 0),
            ('Location', 1),
            ('Brand', 2),
            ('Product name', 3),
            ('Category', 4),
            ('Category2', 5),
            ('Category3', 6),
            ('Pack size', 7),
            ('Serving size', 8),
            ('Servings per pack', 9),
            ('Product code', 10),
            ('Barcode', 11),
            ('Ingredients', 12),
            ('Energy per 100g (or 100ml)', 13),
            ('Protein per 100g (or 100ml)', 14),
            ('Total fat per 100g (or 100ml)', 15),
            ('Saturated fat per 100g (or 100ml)', 16),
            ('Carbohydrate per 100g (or 100ml)', 17),
            ('Sugars per 100g (or 100ml)', 18),
            ('Sodium per 100g (or 100ml)', 19),
            ('available', 20),
            ('Price Type', 21),
            ('Original Price', 22),
            ('Price Promoted', 23),
            ('Price Promoted Price', 24),
            ('Multi Buy Special', 25),
            ('Multi Buy Special Details', 26),
            ('Multi Buy Price', 27),
            ('Alcohol Volume Percentage', 28),
            ('Standard Drinks', 29),
            ('URL', 30)
        ]

        expected_columns_ww = [
            ('Date of data Extraction', 0),
            ('Location', 1),
            ('Brand', 2),
            ('Product name', 3),
            ('Category', 4),
            ('Category2', 5),
            ('Category3', 6),
            ('Pack size', 7),
            ('Serving size', 8),
            ('Servings per pack', 9),
            ('Product code', 10),
            ('Barcode', 11),
            ('Ingredients', 12),
            ('Energy per 100g (or 100ml)', 13),
            ('Protein per 100g (or 100ml)', 14),
            ('Total fat per 100g (or 100ml)', 15),
            ('Saturated fat per 100g (or 100ml)', 16),
            ('Carbohydrate per 100g (or 100ml)', 17),
            ('Sugars per 100g (or 100ml)', 18),
            ('Sodium per 100g (or 100ml)', 19),
            ('available', 20),
            ('Price Type', 21),
            ('Original Price', 22),
            ('Price Promoted', 23),
            ('Price Promoted Price', 24),
            ('Multi Buy Special', 25),
            ('Multi Buy Special Details', 26),
            ('Multi Buy Price', 27),
            ('Alcohol %', 28), # Changed for WW
            ('Standard Drinks', 29),
            ('URL', 30)
        ]

        # Choose the correct expected columns based on deakin_file_type
        if deakin_file_type == "With Rank":
            selected_expected_columns = expected_columns_with_rank
        elif deakin_file_type == "WW":
            selected_expected_columns = expected_columns_ww
        else:
            selected_expected_columns = expected_columns_without_rank # Default to Without Rank

        # Convert the list of tuples to a UNION ALL string for the CTE
        expected_columns_union_sql = ' UNION ALL '.join([
            f"SELECT '{col_name}' AS column_name, {position} AS position"
            for col_name, position in selected_expected_columns
        ])

        # Determine the correct alcohol percentage column name based on deakin_file_type
        alcohol_percentage_col = "Alcohol %" if deakin_file_type == "WW" else "Alcohol Volume Percentage"

        queries = {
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
            "field_order_schema_alignment_check": f"""
                WITH expected_columns AS (
                    {expected_columns_union_sql}
                ), actual_columns AS (
                    SELECT name, cid AS position 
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
                    THEN 'The required fields for "{deakin_file_type.lower()}" are ordered, aligned with the spec.' 
                    ELSE 'There is an issue with the fields order for "{deakin_file_type.lower()}".' 
                    END 
                    ELSE 'There is an issue with the fields and order for "{deakin_file_type.lower()}". Missing or extra fields.' 
                END AS column_check_status;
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
                        (typeof(CAST(REPLACE("Price Promoted Price", ', ', '.') AS REAL)) NOT IN ('real', 'integer') AND "Price Promoted Price" IS NOT NULL AND "Price Promoted Price" != '')
                        OR
                        (typeof(CAST(REPLACE("Original Price", ', ', '.') AS REAL)) NOT IN ('real', 'integer') AND "Original Price" IS NOT NULL AND "Original Price" != '')
                        OR
                        (CAST(REPLACE("Price Promoted Price", ', ', '.') AS REAL) > CAST(REPLACE("Original Price", ', ', '.') AS REAL) AND CAST(REPLACE("Original Price", ', ', '.') AS REAL) IS NOT NULL AND CAST(REPLACE("Original Price", ', ', '.') AS REAL) IS NOT NULL)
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
                        WHEN COUNT(CASE WHEN "Multi Buy Special" = 'FALSE' AND ("Multi Buy Special Details" IS NOT NULL AND "Multi Buy Special Details" != '' OR CAST("Multi Buy Price" AS REAL) > 0) THEN 1 END) > 0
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
            "alcohol_consistency_check": f"""
                SELECT
                    CASE
                        WHEN EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'Category') AND
                             EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = '{alcohol_percentage_col}') AND
                             EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'Standard Drinks') THEN
                            (
                                WITH FilteredData AS (
                                    SELECT "Product code", Category, "{alcohol_percentage_col}" AS AlcoholPercentage, "Standard Drinks"
                                    FROM data
                                    WHERE Category = 'Liquorland' OR Category = 'Beer, Wine & Spirits'
                                )
                                SELECT
                                    CASE
                                        WHEN COUNT(CASE WHEN (AlcoholPercentage IS NOT NULL AND AlcoholPercentage != '') AND ("Standard Drinks" IS NULL OR "Standard Drinks" = '') THEN 1 END) > 0
                                        THEN 'Found products with "{alcohol_percentage_col}" but missing "Standard Drinks" in specified categories. IDs: ' || (
                                            SELECT GROUP_CONCAT("Product code", ', ')
                                            FROM (
                                                SELECT "Product code" FROM FilteredData
                                                WHERE (AlcoholPercentage IS NOT NULL AND AlcoholPercentage != '') AND ("Standard Drinks" IS NULL OR "Standard Drinks" = '')
                                                LIMIT 10
                                            )
                                        ) || (CASE WHEN (SELECT COUNT(*) FROM FilteredData WHERE (AlcoholPercentage IS NOT NULL AND AlcoholPercentage != '') AND ("Standard Drinks" IS NULL OR "Standard Drinks" = '')) > 10 THEN ', ...' ELSE '' END)
                                        ELSE 'No issue found in Alcohol fields for specified categories.'
                                    END
                                FROM FilteredData
                            )
                        WHEN (EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'Category') AND
                             (EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = '{alcohol_percentage_col}') OR
                              EXISTS (SELECT 1 FROM pragma_table_info('data') WHERE name = 'Standard Drinks'))) AND
                             NOT (SELECT GROUP_CONCAT(Category) FROM data WHERE Category NOT IN ('Liquorland', 'Beer, Wine & Spirits')) = '' THEN
                            'N/A: Missing "{alcohol_percentage_col}" or "Standard Drinks" for categories other than "Liquorland" or "Beer, Wine & Spirits".'
                        ELSE
                            'N/A: Missing Category, "{alcohol_percentage_col}", or "Standard Drinks" fields.'
                    END AS alcohol_consistency_status
                FROM data LIMIT 1;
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
                            FROM ((
                                SELECT "Product code" FROM data 
                                WHERE URL IN (SELECT URL FROM data GROUP BY URL HAVING COUNT(*) > 1) 
                                LIMIT 10
                            ))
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
                            'Found products with backslash characters in URL. IDs: ' || IFNULL(GROUP_CONCAT((SELECT "Product code" FROM BackslashIssues LIMIT 10), ', '), 'None') || (CASE WHEN (SELECT COUNT(*) FROM BackslashIssues) > 10 THEN ', ...' ELSE '' END) ||
                            '. Found products with missing or empty URL. IDs: ' || IFNULL(GROUP_CONCAT((SELECT "Product code" FROM MissingUrlIssues LIMIT 10), ', '), 'None') || (CASE WHEN (SELECT COUNT(*) FROM MissingUrlIssues) > 10 THEN ', ...' ELSE '' END)
                        WHEN (SELECT COUNT(*) FROM BackslashIssues) > 0 THEN
                            'Found products with backslash characters in URL. IDs: ' || IFNULL(GROUP_CONCAT((SELECT "Product code" FROM BackslashIssues LIMIT 10), ', '), 'None') || (CASE WHEN (SELECT COUNT(*) FROM BackslashIssues) > 10 THEN ', ...' ELSE '' END)
                        WHEN (SELECT COUNT(*) FROM MissingUrlIssues) > 0 THEN
                            'Found products with missing or empty URL. IDs: ' || IFNULL(GROUP_CONCAT((SELECT "Product code" FROM MissingUrlIssues LIMIT 10), ', '), 'None') || (CASE WHEN (SELECT COUNT(*) FROM MissingUrlIssues) > 10 THEN ', ...' ELSE '' END)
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

        # Conditionally add rank-related queries if deakin_file_type is 'With Rank'
        if deakin_file_type == "With Rank":
            queries["page_rank_cat_level_check"] = """
                SELECT
                            CASE
                                WHEN COUNT(CASE WHEN PageNum IS NULL OR PageNum = '' OR Rank IS NULL OR Rank = '' OR "CatLevel" IS NULL OR "CatLevel" = '' THEN 1 END) > 0
                        THEN 'Missing page number, rank, or category level. IDs: ' || (SELECT IFNULL(GROUP_CONCAT("Product code", ', '), 'None') FROM (SELECT "Product code" FROM data WHERE PageNum IS NULL OR PageNum = '' OR Rank IS NULL OR Rank = '' OR "CatLevel" IS NULL OR "CatLevel" = '' LIMIT 10)) || (CASE WHEN COUNT(CASE WHEN PageNum IS NULL OR PageNum = '' OR Rank IS NULL OR Rank = '' THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                                WHEN EXISTS (
                                    SELECT 1
                                    FROM data
                                    GROUP BY PageNum, "CatLevel", Rank
                                    HAVING COUNT(*) > 1
                                )
                        THEN 'Duplicate rank within the same page and category level. IDs: ' || (SELECT IFNULL(GROUP_CONCAT("Product code", ', '), 'None') FROM (SELECT "Product code" FROM data GROUP BY PageNum, "CatLevel", Rank HAVING COUNT(*) > 1 LIMIT 10)) || (CASE WHEN COUNT(CASE WHEN PageNum IS NULL OR PageNum = '' OR Rank IS NULL OR Rank = '' THEN 1 END) > 10 THEN ', ...' ELSE '' END)
                        ELSE 'There is no missing rank and duplicates within the same page and category level.'
                    END AS page_rank_cat_level_status
                FROM data;
            """


        if deakin_file_type == "Without Rank" or deakin_file_type == "WW":
            queries["location_check"] = """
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
            """
            queries["available_check"] = """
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
            """
        return queries
    def run_all_checks(self, connection: sqlite3.Connection) -> dict:
        results = {}
        cursor = connection.cursor()
        for name, query in self.mainDeakinQueries(None).items():
            try:
                cursor.execute(query)
                results[name] = cursor.fetchone()[0]
            except Exception as e:
                results[name] = f"Error executing check '{name}': {e}"
        return results 
    
    