#!/usr/bin/env python
# -*- coding: utf-8 -*-

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="aria2-downloader",
    version="0.1.0",
    author="Your Name",
    author_email="your.email@example.com",
    description="A desktop download manager based on PyQt5 and aria2c",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/aria2_downloader",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: End Users/Desktop",
        "Topic :: Internet :: WWW/HTTP",
        "Topic :: Utilities",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "aria2-downloader=main:main",
        ],
        "gui_scripts": [
            "aria2-downloader-gui=main:main",
        ],
    },
    include_package_data=True,
    package_data={
        "": [
            "resources/icons/*",
            "resources/styles/*",
            "resources/translations/*",
            "config/*.yaml",
            "config/*.conf",
        ],
    },
    data_files=[
        ("share/applications", ["aria2_downloader.desktop"]),
        ("share/icons", ["resources/icons/app.png"]),
    ],
    project_urls={
        "Bug Reports": "https://github.com/yourusername/aria2_downloader/issues",
        "Source": "https://github.com/yourusername/aria2_downloader",
    },
)
