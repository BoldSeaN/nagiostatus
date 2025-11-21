"""Nagios status and objects file reader."""

import os
import re
import time
import logging
from typing import Dict, List, Any, Optional
from pathlib import Path


logger = logging.getLogger(__name__)


class NagiosReader:
    """Reads and parses Nagios status and objects files."""

    def __init__(self, status_file: str, objects_file: str, refresh_interval: int = 1):
        """
        Initialize Nagios reader.

        Args:
            status_file: Path to status.dat
            objects_file: Path to objects.cache
            refresh_interval: How often to refresh data (seconds)
        """
        self.status_file = Path(status_file)
        self.objects_file = Path(objects_file)
        self.refresh_interval = refresh_interval

        # Cached data
        self.hosts = {}
        self.services = {}
        self.hostgroups = {}
        self.servicegroups = {}
        self.contacts = {}
        self.contactgroups = {}
        self.timeperiods = {}
        self.commands = {}
        self.downtimes = {}
        self.comments = {}
        self.program_status = {}
        self.log_entries = []

        # Metadata
        self.last_refresh = 0
        self.objects_last_modified = 0
        self.status_last_modified = 0

    def needs_refresh(self) -> bool:
        """Check if data needs to be refreshed."""
        if time.time() - self.last_refresh < self.refresh_interval:
            return False

        # Check if files have been modified
        try:
            status_mtime = self.status_file.stat().st_mtime
            objects_mtime = self.objects_file.stat().st_mtime

            if (status_mtime != self.status_last_modified or
                objects_mtime != self.objects_last_modified):
                return True
        except OSError:
            pass

        return time.time() - self.last_refresh >= self.refresh_interval

    def refresh(self):
        """Refresh data from Nagios files."""
        logger.info("Refreshing Nagios data")

        try:
            # Read objects file (configuration)
            if self.objects_file.exists():
                self._read_objects_file()

            # Read status file (runtime status)
            if self.status_file.exists():
                self._read_status_file()

            self.last_refresh = time.time()
            self.status_last_modified = self.status_file.stat().st_mtime
            self.objects_last_modified = self.objects_file.stat().st_mtime

            logger.info(f"Loaded {len(self.hosts)} hosts, {len(self.services)} services")

        except Exception as e:
            logger.error(f"Error refreshing Nagios data: {e}", exc_info=True)

    def _read_objects_file(self):
        """Read and parse objects.cache file."""
        with open(self.objects_file, 'r') as f:
            content = f.read()

        # Parse object definitions
        objects = self._parse_nagios_format(content)

        for obj in objects:
            obj_type = obj.get('type')

            if obj_type == 'host':
                host_name = obj.get('host_name')
                if host_name:
                    if host_name not in self.hosts:
                        self.hosts[host_name] = {}
                    self.hosts[host_name].update(obj)

            elif obj_type == 'service':
                host_name = obj.get('host_name')
                description = obj.get('service_description')
                if host_name and description:
                    key = (host_name, description)
                    if key not in self.services:
                        self.services[key] = {}
                    self.services[key].update(obj)

            elif obj_type == 'hostgroup':
                group_name = obj.get('hostgroup_name')
                if group_name:
                    self.hostgroups[group_name] = obj

            elif obj_type == 'servicegroup':
                group_name = obj.get('servicegroup_name')
                if group_name:
                    self.servicegroups[group_name] = obj

            elif obj_type == 'contact':
                contact_name = obj.get('contact_name')
                if contact_name:
                    self.contacts[contact_name] = obj

            elif obj_type == 'contactgroup':
                group_name = obj.get('contactgroup_name')
                if group_name:
                    self.contactgroups[group_name] = obj

            elif obj_type == 'timeperiod':
                name = obj.get('timeperiod_name')
                if name:
                    self.timeperiods[name] = obj

            elif obj_type == 'command':
                name = obj.get('command_name')
                if name:
                    self.commands[name] = obj

    def _read_status_file(self):
        """Read and parse status.dat file."""
        with open(self.status_file, 'r') as f:
            content = f.read()

        # Parse status definitions
        objects = self._parse_nagios_format(content)

        for obj in objects:
            obj_type = obj.get('type')

            if obj_type == 'hoststatus':
                host_name = obj.get('host_name')
                if host_name:
                    if host_name not in self.hosts:
                        self.hosts[host_name] = {}
                    self.hosts[host_name].update(obj)

            elif obj_type == 'servicestatus':
                host_name = obj.get('host_name')
                description = obj.get('service_description')
                if host_name and description:
                    key = (host_name, description)
                    if key not in self.services:
                        self.services[key] = {}
                    self.services[key].update(obj)

            elif obj_type == 'programstatus':
                self.program_status = obj

            elif obj_type == 'servicecomment' or obj_type == 'hostcomment':
                comment_id = obj.get('comment_id')
                if comment_id:
                    self.comments[comment_id] = obj

            elif obj_type == 'servicedowntime' or obj_type == 'hostdowntime':
                downtime_id = obj.get('downtime_id')
                if downtime_id:
                    self.downtimes[downtime_id] = obj

    def _parse_nagios_format(self, content: str) -> List[Dict[str, Any]]:
        """
        Parse Nagios configuration/status file format.

        Format is:
        define <type> {
            key1=value1
            key2=value2
        }

        Or for status:
        <type> {
            key1=value1
            key2=value2
        }
        """
        objects = []
        current_obj = None
        current_type = None

        # Match object definitions
        lines = content.split('\n')

        for line in lines:
            line = line.strip()

            # Start of object
            if '{' in line:
                # Extract type
                match = re.match(r'(?:define\s+)?(\w+)\s*\{', line)
                if match:
                    current_type = match.group(1)
                    current_obj = {'type': current_type}

            # End of object
            elif '}' in line:
                if current_obj:
                    objects.append(current_obj)
                    current_obj = None
                    current_type = None

            # Property line
            elif '=' in line and current_obj is not None:
                key, value = line.split('=', 1)
                key = key.strip()
                value = value.strip()

                # Convert numeric values
                if value.isdigit():
                    value = int(value)
                elif value.replace('.', '', 1).isdigit():
                    try:
                        value = float(value)
                    except ValueError:
                        pass

                current_obj[key] = value

        return objects

    def get_hosts(self) -> Dict[str, Dict[str, Any]]:
        """Get all hosts."""
        if self.needs_refresh():
            self.refresh()
        return self.hosts

    def get_services(self) -> Dict[tuple, Dict[str, Any]]:
        """Get all services."""
        if self.needs_refresh():
            self.refresh()
        return self.services

    def get_hostgroups(self) -> Dict[str, Dict[str, Any]]:
        """Get all hostgroups."""
        if self.needs_refresh():
            self.refresh()
        return self.hostgroups

    def get_servicegroups(self) -> Dict[str, Dict[str, Any]]:
        """Get all servicegroups."""
        if self.needs_refresh():
            self.refresh()
        return self.servicegroups

    def get_contacts(self) -> Dict[str, Dict[str, Any]]:
        """Get all contacts."""
        if self.needs_refresh():
            self.refresh()
        return self.contacts

    def get_contactgroups(self) -> Dict[str, Dict[str, Any]]:
        """Get all contactgroups."""
        if self.needs_refresh():
            self.refresh()
        return self.contactgroups

    def get_timeperiods(self) -> Dict[str, Dict[str, Any]]:
        """Get all timeperiods."""
        if self.needs_refresh():
            self.refresh()
        return self.timeperiods

    def get_downtimes(self) -> Dict[str, Dict[str, Any]]:
        """Get all downtimes."""
        if self.needs_refresh():
            self.refresh()
        return self.downtimes

    def get_comments(self) -> Dict[str, Dict[str, Any]]:
        """Get all comments."""
        if self.needs_refresh():
            self.refresh()
        return self.comments

    def get_program_status(self) -> Dict[str, Any]:
        """Get program status."""
        if self.needs_refresh():
            self.refresh()
        return self.program_status
