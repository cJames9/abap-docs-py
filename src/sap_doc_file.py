"""Data class for SAP documentation file metadata."""

from dataclasses import dataclass
from bs4 import BeautifulSoup


@dataclass
class SapDocFile:
    """Represents a SAP documentation file.

    Attributes:
        version: The ABAP version (e.g., '7.54', '7.40', '7.31')
        path: The file system path to the HTML file
        name: The name of the documentation file (without extension)
        soup: BeautifulSoup object for parsing the HTML
    """
    version: str
    path: str
    name: str
    soup: BeautifulSoup
