"""Main entry point for the ABAP documentation converter.

Processes SAP documentation files and converts them to Markdown format.
"""

import sys
import os
from pathlib import Path
import shutil
from colorama import Fore, Style

from src.parser import Parser
from src.sap_docs_files_loader import SapDocsFilesLoader
from src.renderer import Renderer
from src.sap_doc_file import SapDocFile


def main() -> None:
    """Main execution function."""
    # Parse command-line arguments
    debug = '--debug' in sys.argv
    debug = True

    # Get the directory of this script
    script_dir = os.path.dirname(os.path.abspath(__file__))

    versions = ['7.55']

    # Load all documentation files
    loader = SapDocsFilesLoader(script_dir)

    all_files: list[SapDocFile] = []


    def parse_files(version: str) -> None:
        """Parse and render files for a specific ABAP version.

        Args:
            version: The ABAP version to process
        """
        try:
            for file in all_files:
                # Debug mode: only process specific files
                if debug:
                    allowed_files = {
                        'abapread_table_key',
                        'abapmethods_general',
                        'abapappend',
                        'abapdata_options',
                        'abapread_table'
                    }
                    if file.name not in allowed_files:
                        continue

                # Only process files for the current version
                if file.version != version:
                    continue

                print(f'processing {Fore.BLUE}{file.path}{Style.RESET_ALL}')

                parser = Parser(file, Renderer(), all_files)
                contents = parser.parse()

                # Create output directory and file
                output_dir = os.path.join(script_dir, f'docs/{version}')
                output_file = os.path.join(output_dir, f'{file.name}.md')

                os.makedirs(output_dir, exist_ok=True)

                with open(output_file, 'w', encoding='utf-8') as f:
                    f.write(contents)

        except Exception as err:
            sys.stderr.write(f'{Fore.RED}Error: {err}{Style.RESET_ALL}\n')
            sys.exit(1)

    # Process each version
    for version in versions:
        all_files.extend(loader.load_files(version))

        output_dir = os.path.join(script_dir, f'docs/{version}')

        # Clear the output directory
        if os.path.exists(output_dir):
            pass
            # shutil.rmtree(output_dir)
        os.makedirs(output_dir, exist_ok=True)

        parse_files(version)

        # Copy configuration files
        try:
            base_mkdocs = os.path.join(script_dir, 'base-mkdocs.yml')
            mkdocs_dest = os.path.join(script_dir, 'mkdocs.yml')
            if os.path.exists(base_mkdocs):
                shutil.copy(base_mkdocs, mkdocs_dest)
                print(f'{Fore.GREEN}Copied mkdocs.yml{Style.RESET_ALL}')

            base_pages = os.path.join(script_dir, 'base-pages.yml')
            for version in versions:
                pages_dest = os.path.join(script_dir, f'docs/{version}/.pages')
                if os.path.exists(base_pages):
                    os.makedirs(os.path.dirname(pages_dest), exist_ok=True)
                    shutil.copy(base_pages, pages_dest)

            print(f'{Fore.GREEN}Copied .pages files{Style.RESET_ALL}')
            print(f'{Fore.GREEN}Success{Style.RESET_ALL}')

        except Exception as err:
            sys.stderr.write(f'{Fore.RED}Error copying files: {err}{Style.RESET_ALL}\n')
            sys.exit(1)


if __name__ == '__main__':
    main()
