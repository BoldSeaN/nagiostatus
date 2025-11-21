"""Table definitions for Livestatus."""

from typing import Dict, List, Any, Callable, Optional
from dataclasses import dataclass


@dataclass
class Column:
    """Column definition."""
    name: str
    type: str  # int, float, string, list, time
    description: str = ""


@dataclass
class Table:
    """Table definition."""
    name: str
    columns: List[Column]
    data_source: Callable  # Function that returns list of dicts


class TableRegistry:
    """Registry of available tables."""

    def __init__(self, nagios_reader):
        """Initialize table registry with Nagios reader."""
        self.nagios_reader = nagios_reader
        self.tables = {}
        self._register_tables()

    def _register_tables(self):
        """Register all available tables."""
        # Hosts table
        self.tables['hosts'] = Table(
            name='hosts',
            columns=[
                Column('name', 'string', 'Host name'),
                Column('host_name', 'string', 'Host name (alias)'),
                Column('alias', 'string', 'Host alias'),
                Column('address', 'string', 'IP address'),
                Column('state', 'int', 'Current state (0=UP, 1=DOWN, 2=UNREACHABLE)'),
                Column('current_state', 'int', 'Current state'),
                Column('has_been_checked', 'int', 'Whether host has been checked'),
                Column('check_type', 'int', 'Check type (0=active, 1=passive)'),
                Column('plugin_output', 'string', 'Output from last check'),
                Column('long_plugin_output', 'string', 'Long output from last check'),
                Column('perf_data', 'string', 'Performance data'),
                Column('last_check', 'time', 'Time of last check'),
                Column('next_check', 'time', 'Scheduled time of next check'),
                Column('last_state_change', 'time', 'Time of last state change'),
                Column('last_hard_state_change', 'time', 'Time of last hard state change'),
                Column('last_time_up', 'time', 'Last time host was UP'),
                Column('last_time_down', 'time', 'Last time host was DOWN'),
                Column('last_time_unreachable', 'time', 'Last time host was UNREACHABLE'),
                Column('current_attempt', 'int', 'Current check attempt'),
                Column('max_check_attempts', 'int', 'Max check attempts'),
                Column('notifications_enabled', 'int', 'Whether notifications are enabled'),
                Column('active_checks_enabled', 'int', 'Whether active checks are enabled'),
                Column('passive_checks_enabled', 'int', 'Whether passive checks are enabled'),
                Column('acknowledged', 'int', 'Whether problem is acknowledged'),
                Column('scheduled_downtime_depth', 'int', 'Downtime depth'),
                Column('latency', 'float', 'Check latency'),
                Column('execution_time', 'float', 'Check execution time'),
                Column('check_command', 'string', 'Check command'),
                Column('groups', 'list', 'Hostgroups'),
                Column('contacts', 'list', 'Contacts'),
            ],
            data_source=self._get_hosts_data
        )

        # Services table
        self.tables['services'] = Table(
            name='services',
            columns=[
                Column('host_name', 'string', 'Host name'),
                Column('description', 'string', 'Service description'),
                Column('service_description', 'string', 'Service description (alias)'),
                Column('state', 'int', 'Current state (0=OK, 1=WARNING, 2=CRITICAL, 3=UNKNOWN)'),
                Column('current_state', 'int', 'Current state'),
                Column('has_been_checked', 'int', 'Whether service has been checked'),
                Column('check_type', 'int', 'Check type (0=active, 1=passive)'),
                Column('plugin_output', 'string', 'Output from last check'),
                Column('long_plugin_output', 'string', 'Long output from last check'),
                Column('perf_data', 'string', 'Performance data'),
                Column('last_check', 'time', 'Time of last check'),
                Column('next_check', 'time', 'Scheduled time of next check'),
                Column('last_state_change', 'time', 'Time of last state change'),
                Column('last_hard_state_change', 'time', 'Time of last hard state change'),
                Column('last_time_ok', 'time', 'Last time service was OK'),
                Column('last_time_warning', 'time', 'Last time service was WARNING'),
                Column('last_time_critical', 'time', 'Last time service was CRITICAL'),
                Column('last_time_unknown', 'time', 'Last time service was UNKNOWN'),
                Column('current_attempt', 'int', 'Current check attempt'),
                Column('max_check_attempts', 'int', 'Max check attempts'),
                Column('notifications_enabled', 'int', 'Whether notifications are enabled'),
                Column('active_checks_enabled', 'int', 'Whether active checks are enabled'),
                Column('passive_checks_enabled', 'int', 'Whether passive checks are enabled'),
                Column('acknowledged', 'int', 'Whether problem is acknowledged'),
                Column('scheduled_downtime_depth', 'int', 'Downtime depth'),
                Column('latency', 'float', 'Check latency'),
                Column('execution_time', 'float', 'Check execution time'),
                Column('check_command', 'string', 'Check command'),
                Column('groups', 'list', 'Servicegroups'),
                Column('contacts', 'list', 'Contacts'),
            ],
            data_source=self._get_services_data
        )

        # Hostgroups table
        self.tables['hostgroups'] = Table(
            name='hostgroups',
            columns=[
                Column('name', 'string', 'Hostgroup name'),
                Column('hostgroup_name', 'string', 'Hostgroup name (alias)'),
                Column('alias', 'string', 'Hostgroup alias'),
                Column('members', 'list', 'Host members'),
                Column('num_hosts', 'int', 'Number of hosts'),
                Column('num_hosts_up', 'int', 'Number of UP hosts'),
                Column('num_hosts_down', 'int', 'Number of DOWN hosts'),
                Column('num_hosts_unreach', 'int', 'Number of UNREACHABLE hosts'),
            ],
            data_source=self._get_hostgroups_data
        )

        # Servicegroups table
        self.tables['servicegroups'] = Table(
            name='servicegroups',
            columns=[
                Column('name', 'string', 'Servicegroup name'),
                Column('servicegroup_name', 'string', 'Servicegroup name (alias)'),
                Column('alias', 'string', 'Servicegroup alias'),
                Column('members', 'list', 'Service members'),
                Column('num_services', 'int', 'Number of services'),
                Column('num_services_ok', 'int', 'Number of OK services'),
                Column('num_services_warn', 'int', 'Number of WARNING services'),
                Column('num_services_crit', 'int', 'Number of CRITICAL services'),
                Column('num_services_unknown', 'int', 'Number of UNKNOWN services'),
            ],
            data_source=self._get_servicegroups_data
        )

        # Contacts table
        self.tables['contacts'] = Table(
            name='contacts',
            columns=[
                Column('name', 'string', 'Contact name'),
                Column('contact_name', 'string', 'Contact name (alias)'),
                Column('alias', 'string', 'Contact alias'),
                Column('email', 'string', 'Email address'),
                Column('pager', 'string', 'Pager number'),
                Column('host_notifications_enabled', 'int', 'Host notifications enabled'),
                Column('service_notifications_enabled', 'int', 'Service notifications enabled'),
            ],
            data_source=self._get_contacts_data
        )

        # Contactgroups table
        self.tables['contactgroups'] = Table(
            name='contactgroups',
            columns=[
                Column('name', 'string', 'Contactgroup name'),
                Column('contactgroup_name', 'string', 'Contactgroup name (alias)'),
                Column('alias', 'string', 'Contactgroup alias'),
                Column('members', 'list', 'Contact members'),
            ],
            data_source=self._get_contactgroups_data
        )

        # Timeperiods table
        self.tables['timeperiods'] = Table(
            name='timeperiods',
            columns=[
                Column('name', 'string', 'Timeperiod name'),
                Column('timeperiod_name', 'string', 'Timeperiod name (alias)'),
                Column('alias', 'string', 'Timeperiod alias'),
                Column('in', 'int', 'Whether we are currently in this period'),
            ],
            data_source=self._get_timeperiods_data
        )

        # Downtimes table
        self.tables['downtimes'] = Table(
            name='downtimes',
            columns=[
                Column('id', 'int', 'Downtime ID'),
                Column('downtime_id', 'int', 'Downtime ID (alias)'),
                Column('host_name', 'string', 'Host name'),
                Column('service_description', 'string', 'Service description (empty for host downtimes)'),
                Column('author', 'string', 'Author of downtime'),
                Column('comment', 'string', 'Comment'),
                Column('start_time', 'time', 'Start time'),
                Column('end_time', 'time', 'End time'),
                Column('fixed', 'int', 'Whether downtime is fixed (1) or flexible (0)'),
                Column('duration', 'int', 'Duration in seconds'),
            ],
            data_source=self._get_downtimes_data
        )

        # Comments table
        self.tables['comments'] = Table(
            name='comments',
            columns=[
                Column('id', 'int', 'Comment ID'),
                Column('comment_id', 'int', 'Comment ID (alias)'),
                Column('host_name', 'string', 'Host name'),
                Column('service_description', 'string', 'Service description (empty for host comments)'),
                Column('author', 'string', 'Author of comment'),
                Column('comment', 'string', 'Comment text'),
                Column('entry_time', 'time', 'Time comment was created'),
                Column('entry_type', 'int', 'Entry type'),
            ],
            data_source=self._get_comments_data
        )

        # Status table (program status)
        self.tables['status'] = Table(
            name='status',
            columns=[
                Column('nagios_pid', 'int', 'Nagios process ID'),
                Column('program_start', 'time', 'Program start time'),
                Column('program_version', 'string', 'Nagios version'),
                Column('notifications_enabled', 'int', 'Global notifications enabled'),
                Column('active_service_checks_enabled', 'int', 'Active service checks enabled'),
                Column('passive_service_checks_enabled', 'int', 'Passive service checks enabled'),
                Column('active_host_checks_enabled', 'int', 'Active host checks enabled'),
                Column('passive_host_checks_enabled', 'int', 'Passive host checks enabled'),
            ],
            data_source=self._get_status_data
        )

    def get_table(self, table_name: str) -> Optional[Table]:
        """Get table by name."""
        return self.tables.get(table_name)

    def get_table_names(self) -> List[str]:
        """Get list of all table names."""
        return list(self.tables.keys())

    # Data source methods

    def _get_hosts_data(self) -> List[Dict[str, Any]]:
        """Get hosts data."""
        hosts = self.nagios_reader.get_hosts()
        result = []
        for host_name, host_data in hosts.items():
            row = host_data.copy()
            # Ensure 'name' column exists
            if 'name' not in row:
                row['name'] = host_name
            if 'host_name' not in row:
                row['host_name'] = host_name
            result.append(row)
        return result

    def _get_services_data(self) -> List[Dict[str, Any]]:
        """Get services data."""
        services = self.nagios_reader.get_services()
        result = []
        for (host_name, description), service_data in services.items():
            row = service_data.copy()
            # Ensure key columns exist
            if 'host_name' not in row:
                row['host_name'] = host_name
            if 'description' not in row:
                row['description'] = description
            if 'service_description' not in row:
                row['service_description'] = description
            result.append(row)
        return result

    def _get_hostgroups_data(self) -> List[Dict[str, Any]]:
        """Get hostgroups data."""
        hostgroups = self.nagios_reader.get_hostgroups()
        result = []
        for group_name, group_data in hostgroups.items():
            row = group_data.copy()
            if 'name' not in row:
                row['name'] = group_name
            result.append(row)
        return result

    def _get_servicegroups_data(self) -> List[Dict[str, Any]]:
        """Get servicegroups data."""
        servicegroups = self.nagios_reader.get_servicegroups()
        result = []
        for group_name, group_data in servicegroups.items():
            row = group_data.copy()
            if 'name' not in row:
                row['name'] = group_name
            result.append(row)
        return result

    def _get_contacts_data(self) -> List[Dict[str, Any]]:
        """Get contacts data."""
        contacts = self.nagios_reader.get_contacts()
        result = []
        for contact_name, contact_data in contacts.items():
            row = contact_data.copy()
            if 'name' not in row:
                row['name'] = contact_name
            result.append(row)
        return result

    def _get_contactgroups_data(self) -> List[Dict[str, Any]]:
        """Get contactgroups data."""
        contactgroups = self.nagios_reader.get_contactgroups()
        result = []
        for group_name, group_data in contactgroups.items():
            row = group_data.copy()
            if 'name' not in row:
                row['name'] = group_name
            result.append(row)
        return result

    def _get_timeperiods_data(self) -> List[Dict[str, Any]]:
        """Get timeperiods data."""
        timeperiods = self.nagios_reader.get_timeperiods()
        result = []
        for tp_name, tp_data in timeperiods.items():
            row = tp_data.copy()
            if 'name' not in row:
                row['name'] = tp_name
            result.append(row)
        return result

    def _get_downtimes_data(self) -> List[Dict[str, Any]]:
        """Get downtimes data."""
        downtimes = self.nagios_reader.get_downtimes()
        result = []
        for dt_id, dt_data in downtimes.items():
            row = dt_data.copy()
            if 'id' not in row:
                row['id'] = dt_id
            result.append(row)
        return result

    def _get_comments_data(self) -> List[Dict[str, Any]]:
        """Get comments data."""
        comments = self.nagios_reader.get_comments()
        result = []
        for comment_id, comment_data in comments.items():
            row = comment_data.copy()
            if 'id' not in row:
                row['id'] = comment_id
            result.append(row)
        return result

    def _get_status_data(self) -> List[Dict[str, Any]]:
        """Get program status data."""
        status = self.nagios_reader.get_program_status()
        return [status] if status else []
