# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2025-11-21

### Added
- Initial implementation of Livestatus protocol for Nagios
- Full Livestatus Query Language (LQL) parser
- Support for GET queries with filters, sorting, limits, offsets
- Support for COMMAND queries
- Async socket server (Unix and TCP)
- Multiple output formats: JSON, CSV, wrapped_json, Python
- Nagios status.dat and objects.cache file reader
- Support for all major tables: hosts, services, hostgroups, servicegroups, contacts, contactgroups, downtimes, comments, timeperiods, status
- Query engine with filtering, sorting, statistics
- Command handler for Nagios external commands
- Comprehensive documentation and examples
- Unit tests for core functionality
- Full Thruk compatibility

### Technical Details
- Pure Python implementation (Python 3.8+)
- No external dependencies (stdlib only)
- Async I/O for high performance
- Automatic data refresh
- Configurable via .conf file

### Known Limitations
- Log table not yet implemented
- OR/AND filter grouping uses simplified logic
- No authentication/authorization yet
- No SSL/TLS support for TCP socket yet
