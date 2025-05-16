import sqlite3

class QATemplate:
    def __init__(self):
        self.mainHeroQueries = {
            "total_count": """
                SELECT 'The total count in this new refresh output is ' || 
                COUNT(lead_id) || ' restaurants. Compared to the last refresh __. Validated []' AS total_count FROM data;
            """
        }
        self.restaurantCityQueries = {
            "smalles_count_restaurant_city": """
                SELECT 'The smalles count restaurant city value is: "' || restaurant_city || '" with total count is: ' || COUNT(restaurant_city) AS restaurant_city_count
                FROM data
                GROUP BY restaurant_city
                ORDER BY COUNT(*) ASC
                LIMIT 1;
            """, 
            
        }

    def run_all_checks(self, connection: sqlite3.Connection) -> dict:
        results = {}
        cursor = connection.cursor()
        for name, query in self.queries.items():
            cursor.execute(query)
            results[name] = cursor.fetchone()[0]
        return results