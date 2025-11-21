#!/usr/bin/env python3
"""Setup script for NagiosStatus."""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="nagiostatus",
    version="0.1.0",
    author="NagiosStatus Contributors",
    description="Pure Python Livestatus implementation for Nagios with Thruk compatibility",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/BoldSeaN/nagiostatus",
    package_dir={"": "src"},
    packages=find_packages(where="src"),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: System Administrators",
        "Topic :: System :: Monitoring",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.8",
    install_requires=[
        # No external dependencies - pure Python stdlib
    ],
    extras_require={
        "dev": [
            "pytest>=7.0",
            "pytest-asyncio>=0.20",
            "pytest-cov>=4.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "nagiostatus-daemon=nagiostatus.server:main",
        ],
    },
)
