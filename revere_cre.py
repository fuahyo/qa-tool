"""
Revere Completeness Analysis Module (revere_cre)

This module analyzes field completeness for all available fields in uploaded JSON data.
It automatically detects all fields (including nested structures) and computes completeness metrics.
"""

import json
import pandas as pd
from typing import Dict, List, Any, Optional, Set
from collections import defaultdict


class RevereCompletenessAnalyzer:
    """
    Analyzes completeness of all fields in JSON Lines data.
    Automatically detects all fields including nested structures.
    """
    
    def __init__(self):
        self.field_stats = {}
    
    def _is_empty(self, value: Any) -> bool:
        """
        Check if a value is considered empty.
        Empty values include: None, empty string, empty dict, empty list.
        """
        if value is None:
            return True
        if isinstance(value, str) and value.strip() == "":
            return True
        if isinstance(value, (dict, list)) and len(value) == 0:
            return True
        return False
    
    def _flatten_dict(self, d: Dict, parent_key: str = "", sep: str = ".") -> Dict[str, Any]:
        """
        Flatten a nested dictionary structure.
        Example: {"a": {"b": 1}} -> {"a.b": 1}
        """
        items = []
        for k, v in d.items():
            new_key = f"{parent_key}{sep}{k}" if parent_key else k
            
            if isinstance(v, dict):
                items.extend(self._flatten_dict(v, new_key, sep=sep).items())
            elif isinstance(v, list):
                # For lists, we'll handle each element
                # If list contains dicts, flatten them with index notation
                if len(v) > 0 and isinstance(v[0], dict):
                    # Flatten first element as representative
                    items.extend(self._flatten_dict(v[0], f"{new_key}[0]", sep=sep).items())
                    # Also track the list itself
                    items.append((new_key, v))
                else:
                    items.append((new_key, v))
            else:
                items.append((new_key, v))
        
        return dict(items)
    
    def _extract_all_fields(self, records: List[Dict]) -> Set[str]:
        """
        Extract all unique field paths from a list of records.
        Handles nested structures and arrays.
        """
        all_fields = set()
        
        for record in records:
            flattened = self._flatten_dict(record)
            all_fields.update(flattened.keys())
        
        return all_fields
    
    def _get_field_value(self, record: Dict, field_path: str, sep: str = ".") -> Any:
        """
        Get value from a nested dictionary using dot notation path.
        Handles array indices like "addresses[0].city"
        """
        keys = field_path.split(sep)
        value = record
        
        for key in keys:
            if "[" in key and "]" in key:
                # Handle array access like "addresses[0]"
                field_name = key[:key.index("[")]
                index_str = key[key.index("[") + 1:key.index("]")]
                try:
                    index = int(index_str)
                    if isinstance(value, dict) and field_name in value:
                        if isinstance(value[field_name], list) and 0 <= index < len(value[field_name]):
                            value = value[field_name][index]
                        else:
                            return None
                    else:
                        return None
                except (ValueError, IndexError):
                    return None
            else:
                if isinstance(value, dict) and key in value:
                    value = value[key]
                elif isinstance(value, pd.Series):
                    # Handle pandas Series (from DataFrame rows)
                    if key in value:
                        value = value[key]
                    else:
                        return None
                else:
                    return None
        
        return value
    
    def analyze_completeness(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        Analyze completeness for all fields in the dataset.
        
        Args:
            data: DataFrame containing the data to analyze
            
        Returns:
            DataFrame with completeness metrics for each field
        """
        if data.empty:
            return pd.DataFrame(columns=[
                'Field', 'Total Records', 'Empty Records', 
                'Populated Records', 'Completeness Percentage',
                'All Values Equal', 'Unique Values'
            ])
        
        # Convert DataFrame to list of dictionaries
        # Handle cases where nested structures might be stored as strings
        records = []
        for _, row in data.iterrows():
            record = {}
            for col in data.columns:
                value = row[col]
                # If value is a string that looks like JSON, try to parse it
                if isinstance(value, str):
                    try:
                        # Try to parse as JSON
                        parsed = json.loads(value)
                        record[col] = parsed
                    except (json.JSONDecodeError, ValueError):
                        # Not JSON, use as-is
                        record[col] = value
                else:
                    record[col] = value
            records.append(record)
        
        if not records:
            return pd.DataFrame(columns=[
                'Field', 'Total Records', 'Empty Records', 
                'Populated Records', 'Completeness Percentage'
            ])
        
        # Extract all unique fields
        all_fields = self._extract_all_fields(records)
        
        # Also include top-level DataFrame columns
        for col in data.columns:
            all_fields.add(col)
        
        total_records = len(records)
        results = []
        
        # Analyze each field
        for field in sorted(all_fields):
            empty_count = 0
            populated_count = 0
            values = []
            
            for record in records:
                value = self._get_field_value(record, field)
                values.append(value)
                
                if self._is_empty(value):
                    empty_count += 1
                else:
                    populated_count += 1
            
            completeness_pct = (populated_count / total_records * 100) if total_records > 0 else 0
            
            # Check if all populated values are equal
            all_values_equal = False
            unique_count = 0
            if populated_count > 0:
                # Filter out empty values
                populated_values = [v for v in values if not self._is_empty(v)]
                if populated_values:
                    # Handle unhashable types (lists, dicts) by converting to strings
                    try:
                        unique_count = len(set(populated_values))
                    except TypeError:
                        # Convert to strings for comparison
                        unique_count = len(set(str(v) for v in populated_values))
                    all_values_equal = (unique_count == 1)
            
            results.append({
                'Field': field,
                'Total Records': total_records,
                'Empty Records': empty_count,
                'Populated Records': populated_count,
                'Completeness Percentage': round(completeness_pct, 2),
                'All Values Equal': all_values_equal,
                'Unique Values': unique_count
            })
        
        return pd.DataFrame(results)
    
    def analyze_completeness_from_jsonl(self, file_path: str) -> pd.DataFrame:
        """
        Load JSON Lines file and analyze completeness.
        
        Args:
            file_path: Path to JSON Lines file
            
        Returns:
            DataFrame with completeness metrics
        """
        records = []
        
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        records.append(json.loads(line))
                    except json.JSONDecodeError as e:
                        print(f"Warning: Skipping invalid JSON line: {e}")
                        continue
        
        if not records:
            return pd.DataFrame(columns=[
                'Field', 'Total Records', 'Empty Records', 
                'Populated Records', 'Completeness Percentage',
                'All Values Equal', 'Unique Values'
            ])
        
        # Convert to DataFrame for consistency
        df = pd.DataFrame(records)
        return self.analyze_completeness(df)
    
    def format_results(self, results_df: pd.DataFrame) -> str:
        """
        Format completeness results as a readable string.
        
        Args:
            results_df: DataFrame with completeness metrics
            
        Returns:
            Formatted string report
        """
        if results_df.empty:
            return "No data available for completeness analysis."
        
        output = []
        output.append("=" * 80)
        output.append("FIELD COMPLETENESS ANALYSIS REPORT")
        output.append("=" * 80)
        output.append("")
        
        # Summary statistics
        total_fields = len(results_df)
        fully_complete = len(results_df[results_df['Completeness Percentage'] == 100.0])
        partially_complete = len(results_df[
            (results_df['Completeness Percentage'] > 0) & 
            (results_df['Completeness Percentage'] < 100.0)
        ])
        completely_empty = len(results_df[results_df['Completeness Percentage'] == 0.0])
        
        output.append(f"Total Fields Analyzed: {total_fields}")
        output.append(f"Fully Complete (100%): {fully_complete}")
        output.append(f"Partially Complete (1-99%): {partially_complete}")
        output.append(f"Completely Empty (0%): {completely_empty}")
        output.append("")
        output.append("=" * 80)
        output.append("DETAILED FIELD COMPLETENESS METRICS")
        output.append("=" * 80)
        output.append("")
        
        # Sort by completeness percentage (descending)
        sorted_df = results_df.sort_values('Completeness Percentage', ascending=False)
        
        # Format each row
        for _, row in sorted_df.iterrows():
            field = row['Field']
            total = int(row['Total Records'])
            empty = int(row['Empty Records'])
            populated = int(row['Populated Records'])
            pct = row['Completeness Percentage']
            all_equal = row.get('All Values Equal', False)
            unique_count = int(row.get('Unique Values', 0))
            
            output.append(f"Field: {field}")
            output.append(f"  Total Records: {total}")
            output.append(f"  Empty Records: {empty}")
            output.append(f"  Populated Records: {populated}")
            output.append(f"  Completeness: {pct}%")
            if populated > 0:
                output.append(f"  Unique Values: {unique_count}")
                output.append(f"  All Values Equal: {all_equal}")
            output.append("")
        
        return "\n".join(output)


def analyze_completeness(data: pd.DataFrame) -> pd.DataFrame:
    """
    Convenience function to analyze completeness of a DataFrame.
    
    Args:
        data: DataFrame to analyze
        
    Returns:
        DataFrame with completeness metrics
    """
    analyzer = RevereCompletenessAnalyzer()
    return analyzer.analyze_completeness(data)


def analyze_completeness_from_jsonl(file_path: str) -> pd.DataFrame:
    """
    Convenience function to analyze completeness from a JSON Lines file.
    
    Args:
        file_path: Path to JSON Lines file
        
    Returns:
        DataFrame with completeness metrics
    """
    analyzer = RevereCompletenessAnalyzer()
    return analyzer.analyze_completeness_from_jsonl(file_path)

