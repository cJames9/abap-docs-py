# -*- coding: utf-8 -*-
"""
Created on Tue Feb 20 17:34:22 2024

@author: cleisonp
"""

import os
import bs4
from functools import reduce
from builtins import FileNotFoundError


class SapDocFile:
    def __init__(self, version: str, path: str, name: str, soup: bs4.BeautifulSoup):
        self.version = version
        self.path = path
        self.name = name
        self.soup = soup


class SapDocsFilesLoader:
    """Loads SAP documentation files from the local file system."""

    def __init__(self, root_path: str) -> None:
        """Initialize the loader with the root path.

        Args:
            root_path: The root directory path containing the sapdocs folder

        Raises:
            SystemExit: If the sapdocs folder is not found
        """
        self.path = os.path.join(root_path, 'sapdocs')
        self.files = []

        # Exit gracefully if the path doesn't exist
        if not os.path.exists(self.path):
            sys.stderr.write(
                f'{Fore.RED}sapdocs folder not found at {self.path}{Style.RESET_ALL}\n'
            )
            sys.exit(1)

    def load_files(self, version: str) -> list[SapDocFile]:
        """Load all SAP documentation files for a specific version.

        Args:
            version: The ABAP version to load ('7.54', '7.40', or '7.31')

        Returns:
            A list of SapDocFile objects for the specified version
        """
        files: list[SapDocFile] = []
        
        # Determine the version-specific path
        version_path_map = {
            '7.54': '/abapdocu_754_index_htm/7.54/en-US',
            '7.40': '/abapdocu_740_index_htm/7.40/en-US',
            '7.31': '/abapdocu_731_index_htm/7.31/en-US',
        }

        version_subpath = version_path_map.get(version)
        if not version_subpath:
            return files

        version_path = os.path.join(self.path, version_subpath)
        if not os.path.exists(version_path):
            return files

        # Read all HTML files in the version directory
        for file in os.listdir(version_path):
            name_parts = file.rsplit('.', 1)
            if len(name_parts) != 2:
                continue

            filename, extension = name_parts
            if extension.lower() not in ('htm', 'html'):
                continue

            file_path = os.path.join(version_path, file)

            # Load the HTML file with BeautifulSoup
            with open(file_path, 'r', encoding='utf-8') as f:
                soup = BeautifulSoup(f.read(), 'html.parser')

            files.append(SapDocFile(
                version=version,
                path=file_path,
                name=filename,
                soup=soup
            ))

        return files
