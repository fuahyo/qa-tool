# qa_template.py
import sqlite3

class QATemplate:
    def __init__(self):
        self.queries = {
            "total_count": (
                "SELECT 'The total count in this new refresh CSV output is ' || "
                "COUNT(competitor_name) || ' products.' AS total_count FROM data;"
            ),
            "timestamp_check": (
                "SELECT CASE WHEN EXISTS (SELECT 1 FROM data WHERE scraped_at_timestamp NOT LIKE '____-__-__ __:__:__') "
                "THEN 'The scraped_at_timestamp is set correctly as per requirements.' "
                "ELSE 'There is an issue with the scraped_at_timestamp format.' END AS timestamp_check FROM data;"
            ),
            "competitor_name": (
                "SELECT 'The competitor_name is set to ' || "
                "(SELECT DISTINCT competitor_name FROM data LIMIT 1) AS competitor_name FROM data;"
            ),
            "competitor_type": (
                "SELECT CASE WHEN EXISTS (SELECT 1 FROM data WHERE competitor_type != 'dmart') "
                "THEN 'There is an issue with the competitor_type.' "
                "ELSE 'The competitor_type is set to dmart.' END AS competitor_type_check FROM data;"
            ),
            "columncheck": (
                "WITH expected_columns AS ("
                "  SELECT 'competitor_name' AS column_name, 1 AS position "
                "  UNION ALL SELECT 'competitor_type', 2 "
                "  UNION ALL SELECT 'store_name', 3 "
                "  -- add other columns as needed..."
                "), actual_columns AS ("
                "  SELECT name, ROW_NUMBER() OVER (ORDER BY cid) AS position "
                "  FROM pragma_table_info('data')"
                ") "
                "SELECT CASE WHEN NOT EXISTS ("
                "    SELECT 1 FROM expected_columns ec "
                "    WHERE NOT EXISTS (SELECT 1 FROM actual_columns ac WHERE ec.column_name = ac.name)"
                ") "
                "THEN CASE WHEN NOT EXISTS ("
                "        SELECT 1 FROM expected_columns ec JOIN actual_columns ac ON ec.column_name = ac.name "
                "        WHERE ec.position != ac.position"
                "     ) "
                "     THEN 'The required fields are ordered, aligned with the spec.' "
                "     ELSE 'There is an issue with the fields order.' "
                "     END "
                "ELSE 'There is an issue with the fields and order.' "
                "END AS columncheck;"
            ),
            "country_iso": (
                "SELECT CASE "
                "         WHEN EXISTS ("
                "           SELECT 1 FROM (SELECT DISTINCT country_iso FROM data) "
                "           WHERE LENGTH(country_iso) != 2 OR UPPER(country_iso) NOT GLOB '[A-Z][A-Z]'"
                "         ) "
                "         THEN 'The country value does not follow the ISO2 format.' "
                "         ELSE GROUP_CONCAT('The country ISO value is: ' || country_iso, ', ') "
                "       END AS iso2_check "
                "FROM (SELECT DISTINCT country_iso FROM data);"
            ),
            "language": (
                "SELECT CASE "
                "         WHEN EXISTS ("
                "           SELECT 1 FROM (SELECT DISTINCT language FROM data) "
                "           WHERE LENGTH(language) != 3 OR UPPER(language) NOT GLOB '[A-Z][A-Z][A-Z]'"
                "         ) "
                "         THEN 'The language value does not follow the ISO 639-2 format.' "
                "         ELSE GROUP_CONCAT('The language value is: ' || language, ', ') "
                "       END AS iso639_2_check "
                "FROM (SELECT DISTINCT language FROM data);"
            ),
            "currency": (
                "SELECT CASE "
                "         WHEN EXISTS ("
                "           SELECT 1 FROM (SELECT DISTINCT currency_code_lc FROM data) "
                "           WHERE LENGTH(currency_code_lc) != 3 OR UPPER(currency_code_lc) NOT GLOB '[A-Z][A-Z][A-Z]'"
                "         ) "
                "         THEN 'The currency value does not follow the ISO 4217 format.' "
                "         ELSE GROUP_CONCAT('The currency value is: ' || currency_code_lc, ', ') "
                "       END AS iso4217_check "
                "FROM (SELECT DISTINCT currency_code_lc FROM data);"
            ),
            "duplicate_id": (
                "SELECT CASE "
                "         WHEN COUNT(competitor_product_id) > COUNT(DISTINCT competitor_product_id) "
                "         THEN (COUNT(competitor_product_id) - COUNT(DISTINCT competitor_product_id)) || ' duplicates are found for competitor_product_id' "
                "         ELSE 'There is no duplication found on the competitor_product_id field. All products are listed with their unique IDs.' "
                "       END AS duplicate_status "
                "FROM data;"
            ),
            "url_duplicate": (
                "SELECT CASE "
                "         WHEN COUNT(url) > COUNT(DISTINCT url) "
                "         THEN (COUNT(url) - COUNT(DISTINCT url)) || ' duplicates are found in the URL' "
                "         ELSE 'No duplicates found in the URL' "
                "       END AS url_duplicate_status "
                "FROM data;"
            ),
            "url_check": (
                "SELECT CASE "
                "         WHEN EXISTS ("
                "           SELECT 1 FROM data WHERE crawled_source = 'APP' AND (url IS NOT NULL AND url != '')"
                "         ) "
                "         THEN 'ERROR: URL should be blank for APP' "
                "         WHEN EXISTS ("
                "           SELECT 1 FROM data WHERE crawled_source = 'WEB' AND (url IS NULL OR url = '')"
                "         ) "
                "         THEN 'ERROR: URL should not be blank for WEB' "
                "         ELSE 'URL condition is correct' "
                "       END AS url_check_status;"
            ),
            "category_count": (
                "SELECT 'There are ' || COUNT(DISTINCT category) || ' categories in the output' AS category_count "
                "FROM data;"
            ),
            "category_id": (
                "SELECT CASE "
                "         WHEN EXISTS ("
                "           SELECT 1 FROM data GROUP BY category HAVING COUNT(DISTINCT category_id) > 1"
                "         ) "
                "         THEN 'There is category that has multiple id' "
                "         ELSE 'The category_id aligned with the category' "
                "       END AS alignment_status;"
            ),
            "price_check": (
                "SELECT CASE "
                "         WHEN EXISTS ("
                "           SELECT 1 FROM data "
                "           WHERE (customer_price_lc LIKE '%,%' OR base_price_lc LIKE '%,%') "
                "             AND customer_price_lc > base_price_lc"
                "         ) "
                "         THEN 'There are products with commas in price fields and customer_price_lc above base_price_lc' "
                "         ELSE 'No issue found in customer_price_lc and base_price_lc' "
                "       END AS price_check_status;"
            ),
            "discount_check": (
                "SELECT CASE "
                "         WHEN COUNT(CASE "
                "                      WHEN (customer_price_lc < base_price_lc AND has_discount != true) "
                "                           OR (customer_price_lc >= base_price_lc AND has_discount != false) "
                "                      THEN 1 "
                "                      END) > 0 "
                "         THEN 'There are products with issues in has_discount' "
                "         ELSE 'The value is either TRUE or FALSE.' "
                "       END AS discount_check_status "
                "FROM data;"
            ),
            "discount_percentage_check": (
                "SELECT CASE "
                "         WHEN ABS(discount_percentage - ((base_price_lc - customer_price_lc) / base_price_lc) * 100) < 0.0000001 "
                "              AND LENGTH(SUBSTR(discount_percentage, INSTR(discount_percentage, '.') + 1)) <= 7 "
                "         THEN 'The discount percentage formula aligned with the spec correctly.' "
                "         ELSE 'There is an issue with the discount_percentage value' "
                "       END AS discount_percentage_check "
                "FROM data;"
            ),
            "private_label": (
                "SELECT COUNT(CASE WHEN is_private_label = 'TRUE' THEN 1 END) || ' products are being listed as TRUE. ' || "
                "       COUNT(CASE WHEN is_private_label = 'FALSE' THEN 1 END) || ' products are being listed as FALSE.' AS private_label_counts "
                "FROM data;"
            ),
            "available_check": (
                "SELECT CASE "
                "         WHEN EXISTS (SELECT 1 FROM data WHERE is_available IS NULL) "
                "         THEN 'Product availability is not captured correctly (contains Null values).' "
                "         ELSE 'The value is either TRUE or FALSE.' "
                "       END AS available_check "
                "FROM data;"
            ),
            "img_url_check": (
                "SELECT CASE "
                "         WHEN EXISTS ("
                "           SELECT 1 FROM data WHERE crawled_source = 'WEB' AND (img_url IS NULL OR img_url = '')"
                "         ) "
                "         THEN 'ERROR: Image URL should not be blank for WEB' "
                "         WHEN EXISTS ("
                "           SELECT 1 FROM data WHERE crawled_source = 'APP' AND (img_url IS NOT NULL AND img_url != '')"
                "         ) "
                "         THEN 'ERROR: Image URL should be blank for APP' "
                "         ELSE 'Image URL link is accessible.' "
                "       END AS img_url_check "
                "FROM data;"
            ),
            "sub_category_validation": (
                "SELECT 'There are ' || COUNT(DISTINCT sub_category) || ' sub-categories in the output.' AS sub_category_validation "
                "FROM data;"
            ),
            "sub_category_count": (
                "SELECT 'The count of sub-category in this output is ' || COUNT(DISTINCT sub_category) || ' sub-categories.' AS sub_category_count "
                "FROM data;"
            )
        }

    def run_all_checks(self, connection: sqlite3.Connection) -> dict:
        results = {}
        cursor = connection.cursor()
        for name, query in self.queries.items():
            cursor.execute(query)
            results[name] = cursor.fetchone()[0]
        return results