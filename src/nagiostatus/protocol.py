"""Livestatus Query Language (LQL) protocol parser."""

import re
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field


@dataclass
class Query:
    """Represents a parsed Livestatus query."""

    command: str  # GET or COMMAND
    table: Optional[str] = None  # Table name for GET queries
    columns: List[str] = field(default_factory=list)  # Requested columns
    filters: List[Dict[str, Any]] = field(default_factory=list)  # Filter conditions
    stats: List[Dict[str, Any]] = field(default_factory=list)  # Statistics aggregations
    output_format: str = "csv"  # Output format (csv, json, wrapped_json, python)
    limit: Optional[int] = None  # Result limit
    offset: Optional[int] = None  # Result offset
    sort: List[Dict[str, str]] = field(default_factory=list)  # Sort specifications
    response_header: str = "fixed16"  # Response header format
    column_headers: str = "off"  # Include column headers (on/off)
    keep_alive: str = "off"  # Keep connection alive (on/off)
    auth_user: Optional[str] = None  # Authentication user
    wait_condition: Optional[Dict[str, Any]] = None  # Wait conditions
    wait_trigger: Optional[str] = None  # Wait trigger
    wait_timeout: int = 0  # Wait timeout in milliseconds
    wait_object: Optional[str] = None  # Wait object
    localtime: Optional[int] = None  # Client local time
    command_text: Optional[str] = None  # Full COMMAND text for COMMAND queries


class ProtocolError(Exception):
    """Raised when protocol parsing fails."""
    pass


class LQLParser:
    """Parser for Livestatus Query Language."""

    # Filter operators mapping
    OPERATORS = {
        '=': 'eq',
        '!=': 'ne',
        '~': 'regex',
        '!~': 'not_regex',
        '=~': 'regex_case',
        '!=~': 'not_regex_case',
        '<': 'lt',
        '>': 'gt',
        '<=': 'lte',
        '>=': 'gte',
    }

    def __init__(self):
        """Initialize the parser."""
        self.reset()

    def reset(self):
        """Reset parser state."""
        self.query = None
        self.or_depth = 0
        self.and_depth = 0
        self.stats_and_depth = 0
        self.stats_or_depth = 0

    def parse(self, query_text: str) -> Query:
        """
        Parse a Livestatus query string.

        Args:
            query_text: Raw query string

        Returns:
            Parsed Query object

        Raises:
            ProtocolError: If query is malformed
        """
        self.reset()

        lines = query_text.strip().split('\n')
        if not lines:
            raise ProtocolError("Empty query")

        # Parse first line (GET or COMMAND)
        first_line = lines[0].strip()
        if first_line.startswith('GET '):
            parts = first_line.split(None, 1)
            if len(parts) < 2:
                raise ProtocolError("GET command requires a table name")
            self.query = Query(command='GET', table=parts[1])
        elif first_line.startswith('COMMAND '):
            command_text = first_line[8:].strip()  # Remove 'COMMAND '
            self.query = Query(command='COMMAND', command_text=command_text)
        else:
            raise ProtocolError(f"Unknown command: {first_line}")

        # Parse headers
        for line in lines[1:]:
            line = line.strip()
            if not line:
                continue

            self._parse_header(line)

        return self.query

    def _parse_header(self, line: str):
        """Parse a single header line."""
        # Split on first colon
        if ':' not in line:
            # Some headers don't have colons (like Or:, And:)
            header = line.strip()
            value = ''
        else:
            header, value = line.split(':', 1)
            header = header.strip()
            value = value.strip()

        # Route to appropriate handler
        handler_name = f'_parse_{header.lower()}'
        handler = getattr(self, handler_name, None)

        if handler:
            handler(value)
        else:
            # Unknown header - ignore for forward compatibility
            pass

    def _parse_columns(self, value: str):
        """Parse Columns header."""
        if value:
            self.query.columns = value.split()

    def _parse_filter(self, value: str):
        """Parse Filter header."""
        filter_obj = self._parse_filter_expression(value)
        if filter_obj:
            self.query.filters.append(filter_obj)

    def _parse_filter_expression(self, expr: str) -> Optional[Dict[str, Any]]:
        """
        Parse a filter expression.

        Format: <column> <operator> <value>
        """
        # Try to match operator
        for op_str, op_name in sorted(self.OPERATORS.items(), key=lambda x: -len(x[0])):
            if op_str in expr:
                parts = expr.split(op_str, 1)
                if len(parts) == 2:
                    column = parts[0].strip()
                    value = parts[1].strip()
                    return {
                        'column': column,
                        'operator': op_name,
                        'value': value,
                        'and_depth': self.and_depth,
                        'or_depth': self.or_depth,
                    }

        # No operator found - might be a simple existence check
        return None

    def _parse_stats(self, value: str):
        """Parse Stats header."""
        stats_obj = self._parse_stats_expression(value)
        if stats_obj:
            self.query.stats.append(stats_obj)

    def _parse_stats_expression(self, expr: str) -> Optional[Dict[str, Any]]:
        """Parse a stats expression."""
        # Stats can be aggregate functions or filter expressions
        # Stats: state = 0
        # StatsAnd: 2  (combine last 2 stats with AND)
        # StatsOr: 2   (combine last 2 stats with OR)

        filter_obj = self._parse_filter_expression(expr)
        if filter_obj:
            filter_obj['stats_and_depth'] = self.stats_and_depth
            filter_obj['stats_or_depth'] = self.stats_or_depth
            return filter_obj

        return None

    def _parse_or(self, value: str):
        """Parse Or header - combines N filters with OR."""
        try:
            count = int(value) if value else 2
            self.or_depth += 1
            # Mark last N filters as part of OR group
            if len(self.query.filters) >= count:
                for i in range(count):
                    self.query.filters[-(i+1)]['or_depth'] = self.or_depth
        except ValueError:
            pass

    def _parse_and(self, value: str):
        """Parse And header - combines N filters with AND."""
        try:
            count = int(value) if value else 2
            self.and_depth += 1
            # Mark last N filters as part of AND group
            if len(self.query.filters) >= count:
                for i in range(count):
                    self.query.filters[-(i+1)]['and_depth'] = self.and_depth
        except ValueError:
            pass

    def _parse_statsor(self, value: str):
        """Parse StatsOr header."""
        try:
            count = int(value) if value else 2
            self.stats_or_depth += 1
        except ValueError:
            pass

    def _parse_statsand(self, value: str):
        """Parse StatsAnd header."""
        try:
            count = int(value) if value else 2
            self.stats_and_depth += 1
        except ValueError:
            pass

    def _parse_outputformat(self, value: str):
        """Parse OutputFormat header."""
        value = value.lower()
        if value in ['csv', 'json', 'python', 'python3', 'wrapped_json']:
            self.query.output_format = value

    def _parse_limit(self, value: str):
        """Parse Limit header."""
        try:
            self.query.limit = int(value)
        except ValueError:
            pass

    def _parse_offset(self, value: str):
        """Parse Offset header."""
        try:
            self.query.offset = int(value)
        except ValueError:
            pass

    def _parse_sort(self, value: str):
        """Parse Sort header."""
        # Format: <column> <asc|desc>
        parts = value.split()
        if parts:
            column = parts[0]
            direction = parts[1] if len(parts) > 1 else 'asc'
            self.query.sort.append({
                'column': column,
                'direction': direction.lower()
            })

    def _parse_responseheader(self, value: str):
        """Parse ResponseHeader header."""
        if value.lower() in ['off', 'fixed16']:
            self.query.response_header = value.lower()

    def _parse_columnheaders(self, value: str):
        """Parse ColumnHeaders header."""
        if value.lower() in ['on', 'off']:
            self.query.column_headers = value.lower()

    def _parse_keepalive(self, value: str):
        """Parse KeepAlive header."""
        if value.lower() in ['on', 'off']:
            self.query.keep_alive = value.lower()

    def _parse_authuser(self, value: str):
        """Parse AuthUser header."""
        self.query.auth_user = value

    def _parse_localtime(self, value: str):
        """Parse Localtime header."""
        try:
            self.query.localtime = int(value)
        except ValueError:
            pass

    def _parse_waittrigger(self, value: str):
        """Parse WaitTrigger header."""
        self.query.wait_trigger = value

    def _parse_waittimeout(self, value: str):
        """Parse WaitTimeout header."""
        try:
            self.query.wait_timeout = int(value)
        except ValueError:
            pass

    def _parse_waitobject(self, value: str):
        """Parse WaitObject header."""
        self.query.wait_object = value

    def _parse_waitcondition(self, value: str):
        """Parse WaitCondition header."""
        condition = self._parse_filter_expression(value)
        if condition:
            self.query.wait_condition = condition
