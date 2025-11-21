"""Query engine for processing Livestatus queries."""

import re
import logging
from typing import List, Dict, Any, Optional
from .protocol import Query
from .tables import TableRegistry


logger = logging.getLogger(__name__)


class QueryEngine:
    """Engine for executing Livestatus queries."""

    def __init__(self, table_registry: TableRegistry):
        """
        Initialize query engine.

        Args:
            table_registry: Table registry instance
        """
        self.table_registry = table_registry

    def execute(self, query: Query) -> List[Dict[str, Any]]:
        """
        Execute a query and return results.

        Args:
            query: Parsed query object

        Returns:
            List of result rows

        Raises:
            ValueError: If table doesn't exist or query is invalid
        """
        if query.command == 'COMMAND':
            # COMMAND queries don't return data
            return []

        # Get table
        table = self.table_registry.get_table(query.table)
        if not table:
            raise ValueError(f"Unknown table: {query.table}")

        # Get data from table
        data = table.data_source()

        # Apply filters
        if query.filters:
            data = self._apply_filters(data, query.filters)

        # Apply sorting
        if query.sort:
            data = self._apply_sorting(data, query.sort)

        # Apply offset
        if query.offset:
            data = data[query.offset:]

        # Apply limit
        if query.limit:
            data = data[:query.limit]

        # Handle statistics
        if query.stats:
            data = self._apply_stats(data, query.stats)
            return data

        # Select columns
        if query.columns:
            data = self._select_columns(data, query.columns)

        return data

    def _apply_filters(self, data: List[Dict[str, Any]], filters: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Apply filters to data."""
        if not filters:
            return data

        result = []
        for row in data:
            if self._evaluate_filters(row, filters):
                result.append(row)

        return result

    def _evaluate_filters(self, row: Dict[str, Any], filters: List[Dict[str, Any]]) -> bool:
        """
        Evaluate filters against a row.

        Filters can be combined with AND/OR using or_depth and and_depth.
        """
        if not filters:
            return True

        # Group filters by OR/AND depth
        # For simplicity, we'll evaluate left to right with proper precedence
        results = []

        for filter_obj in filters:
            result = self._evaluate_single_filter(row, filter_obj)
            results.append(result)

        # Combine results (simple AND for now)
        # TODO: Implement proper OR/AND grouping based on or_depth/and_depth
        return all(results)

    def _evaluate_single_filter(self, row: Dict[str, Any], filter_obj: Dict[str, Any]) -> bool:
        """Evaluate a single filter condition."""
        column = filter_obj['column']
        operator = filter_obj['operator']
        filter_value = filter_obj['value']

        # Get actual value from row
        row_value = row.get(column)

        # Handle None values
        if row_value is None:
            row_value = ''

        # Convert to string for comparison
        row_value_str = str(row_value)
        filter_value_str = str(filter_value)

        # Apply operator
        if operator == 'eq':
            return row_value_str == filter_value_str
        elif operator == 'ne':
            return row_value_str != filter_value_str
        elif operator == 'lt':
            try:
                return float(row_value_str) < float(filter_value_str)
            except (ValueError, TypeError):
                return row_value_str < filter_value_str
        elif operator == 'gt':
            try:
                return float(row_value_str) > float(filter_value_str)
            except (ValueError, TypeError):
                return row_value_str > filter_value_str
        elif operator == 'lte':
            try:
                return float(row_value_str) <= float(filter_value_str)
            except (ValueError, TypeError):
                return row_value_str <= filter_value_str
        elif operator == 'gte':
            try:
                return float(row_value_str) >= float(filter_value_str)
            except (ValueError, TypeError):
                return row_value_str >= filter_value_str
        elif operator == 'regex':
            try:
                return bool(re.search(filter_value_str, row_value_str))
            except re.error:
                return False
        elif operator == 'not_regex':
            try:
                return not bool(re.search(filter_value_str, row_value_str))
            except re.error:
                return True
        elif operator == 'regex_case':
            try:
                return bool(re.search(filter_value_str, row_value_str, re.IGNORECASE))
            except re.error:
                return False
        elif operator == 'not_regex_case':
            try:
                return not bool(re.search(filter_value_str, row_value_str, re.IGNORECASE))
            except re.error:
                return True

        return False

    def _apply_sorting(self, data: List[Dict[str, Any]], sort_specs: List[Dict[str, str]]) -> List[Dict[str, Any]]:
        """Apply sorting to data."""
        if not sort_specs:
            return data

        # Sort by each spec in reverse order (last sort is primary)
        for sort_spec in reversed(sort_specs):
            column = sort_spec['column']
            direction = sort_spec['direction']
            reverse = (direction == 'desc')

            # Sort with proper handling of None values
            data = sorted(
                data,
                key=lambda row: (row.get(column) is None, row.get(column, '')),
                reverse=reverse
            )

        return data

    def _select_columns(self, data: List[Dict[str, Any]], columns: List[str]) -> List[Dict[str, Any]]:
        """Select specific columns from data."""
        result = []
        for row in data:
            new_row = {}
            for col in columns:
                new_row[col] = row.get(col)
            result.append(new_row)
        return result

    def _apply_stats(self, data: List[Dict[str, Any]], stats: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Apply statistics aggregation.

        Stats queries return aggregate counts instead of individual rows.
        """
        results = []

        for stat in stats:
            column = stat['column']
            operator = stat['operator']
            value = stat['value']

            # Count rows matching the condition
            count = 0
            for row in data:
                if self._evaluate_single_filter(row, stat):
                    count += 1

            results.append(count)

        # Return as single row with counts
        return [{'stats': results}]
