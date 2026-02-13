# -*- coding: utf-8 -*-
"""
Created on Mon Feb 19 21:53:33 2024

@author: Cleison

Parser module for converting SAP documentation to Markdown.
"""

import re
from html import unescape
from typing import Callable, List, Optional
from dataclasses import dataclass

from bs4 import BeautifulSoup, Tag, NavigableString

from src.renderer import Renderer
from src.sap_doc_file import SapDocFile


@dataclass
class Header:
    """Represents a document header."""
    title: str
    is_main_title: bool
    render: Callable[['Renderer'], None]


class Parser:
    """Parser for SAP documentation HTML files."""

    def __init__(
        self,
        file: SapDocFile,
        renderer: Renderer,
        all_files: List[SapDocFile]
    ) -> None:
        """Initialize the Parser.

        Args:
            file: The SAP documentation file to parse
            renderer: The renderer to output results
            all_files: List of all available SAP documentation files
        """
        self.soup: BeautifulSoup = file.soup
        self.file = file
        self.renderer = renderer
        self.all_files = all_files

    def parse(self) -> str:
        """Parse the document and return the rendered output.

        Returns:
            The rendered markdown content
        """
        path = self.soup.select_one('.path')
        if path:
            self.parse_path(path)

        root = self.soup.select_one('.all')

        if root is None:
            # If there isn't a .all root, it's probably an old page.
            # Just parse everything as is
            body = self.soup.find('body')
            if body and body.decode_contents():
                self.parse_text(body.decode_contents())
        else:
            for child in root.children:
                if isinstance(child, Tag) and self.is_block(child):
                    self.parse_block(child)
                    break

        return self.renderer.get_contents()

    def parse_path(self, path: Tag) -> None:
        """Parse the document path element.

        Args:
            path: The path element to parse
        """
        path_html = path.decode_contents()

        # Remove last arrow
        path_parts = path_html.rsplit('\xa0→\xa0', 1)
        path_html = ''.join(path_parts)
        self.parse_text(f'<small>{path_html}</small>')

    def parse_block(self, element: Tag) -> None:
        """Parse a block of elements.

        Args:
            element: The block element to parse
        """
        block_elements: List[Tag] = [element]
        next_elem = element.next_sibling

        while True:
            if next_elem is None:
                break
            if self.is_block(next_elem):
                break
            if isinstance(next_elem, Tag):
                block_elements.append(next_elem)
            next_elem = next_elem.next_sibling

        self.parse_block_elements(block_elements)

        # Continue with the next block if it exists
        if next_elem and isinstance(next_elem, Tag) and self.is_block(next_elem):
            self.parse_block(next_elem)

    def parse_block_elements(self, block_elements: List[Tag]) -> None:
        """Parse a list of block elements.

        Args:
            block_elements: List of block elements to parse
        """
        if not block_elements:
            return

        header = self.determine_header(block_elements[0])

        if header.title in ('Syntax', 'Addition'):
            header.render(self.renderer)
            self.parse_syntax_block(block_elements)
        elif header.title in ('Note', 'Notes'):
            self.parse_admonition('note', header.title, block_elements)
        elif header.title == 'Example':
            self.parse_admonition('example', header.title, block_elements)
        elif header.title in ('Catchable Exceptions', 'Non-Catchable Exceptions'):
            self.parse_admonition('tip', header.title, block_elements)
        else:
            header.render(self.renderer)
            self.regular_parse_block_elements(block_elements)

        if header.is_main_title:
            self.parse_versioning()

    def parse_versioning(self) -> None:
        """Parse and render version information.

        Example:
            Versions: <u>7.31</u> [7.40](../cds) [7.54](../cds)
        """
        version_731 = self.render_version(
            '7.31',
            self.find_file('7.31'),
            f'../../7.31/{self.file.name}'
        )
        version_740 = self.render_version(
            '7.40',
            self.find_file('7.40'),
            f'../../7.40/{self.file.name}'
        )
        version_754 = self.render_version(
            '7.54',
            self.find_file('7.54'),
            f'../../7.54/{self.file.name}'
        )
        versioning = f'Other versions: \n {version_731} | {version_740} | {version_754}\n'
        self.renderer.render_text(versioning)

        #versioning = "Other versions: \n "
        #for version in self.allVersions:
        #    text = self.renderVersion(version, self.findFile(version), f'../../{version}/{self.file.name}')
        #    versioning = versioning + text + " | "
        #versioning = versioning[:-1]
        #self.renderer.renderText(versioning)

    def find_file(self, version: str) -> int:
        """Find a file by version number.

        Args:
            version: The version to search for

        Returns:
            The index of the file, or -1 if not found
        """
        for index, file in enumerate(self.all_files):
            if file.version == version and file.name == self.file.name:
                return index
        return -1

        #fileName = self.file.name
        #try:
        #    index = self.allFiles[version].index(fileName)
        #except ValueError:
        #    index = -1
        #return index

    def render_version(self, version: str, index: int, link: str) -> str:
        """Render a version link.

        Args:
            version: The version string
            index: The file index (-1 if not found)
            link: The link URL

        Returns:
            The formatted version string
        """
        if version == self.file.version:
            return f'<b>{version}</b>'
        if index == -1:
            return f'<s><i>{version}</i></s>'
        return f'[{version}]({link})'

    def parse_admonition(
        self,
        admonition_type: str,
        title: str,
        contents: List[Tag]
    ) -> None:
        """Parse an admonition block (note, example, etc.).

        Args:
            admonition_type: Type of admonition (note, example, tip)
            title: Title of the admonition
            contents: Content elements of the admonition
        """
        # This break line before an admonition is necessary, otherwise they get
        # wrongly merged by mkdocs. display: block is to reduce its size
        self.parse_text('<br style="display: block">')
        self.parse_text(f'<div markdown="span" class="admonition {admonition_type}">')
        self.parse_text(f'<p class="admonition-title">{title}</p>')
        self.regular_parse_block_elements(contents)
        self.parse_text('</div>')

    def parse_syntax_block(self, block_elements: List[Tag]) -> None:
        """Parse a syntax block.

        Args:
            block_elements: List of block elements in the syntax block
        """
        parsed_elements: List[str] = []

        for index, element in enumerate(block_elements):
            html = element.decode_contents() or ''

            html = self.replace_javascript_links(html)
            html = re.sub(r'<br><br>', '', html)

            if index == 0 and html == '':
                continue
            if index == len(block_elements) - 1 and html == '':
                continue

            parsed_elements.append(html)

        self.renderer.render_syntax_block(parsed_elements)

    def regular_parse_block_elements(self, block_elements: List[Tag]) -> None:
        """Parse regular block elements.

        Args:
            block_elements: List of block elements to parse
        """
        for element in block_elements[1:]:
            if element.name == 'ul':
                self.parse_list(element)
            elif element.name == 'table':
                self.parse_table(element)
            elif 'qtext' in element.get('class', []):
                self.parse_code_example(element)
            #elif 'qtext400' in element.get_attribute_list('class'):
            #    self.parse_code_example(element)
            #elif 'qtextml1' in element.get_attribute_list('class'):
            #    self.parse_code_example(element)
            elif element.name == 'a':
                # Parse outer HTML
                outer_html = str(element)
                self.parse_text(outer_html)
            elif element.name == 'br':
                self.parse_text('\n')
            else:
                self.parse_text(element.decode_contents())

    def parse_table(self, element: Tag) -> None:
        """Parse an HTML table.

        Args:
            element: The table element to parse
        """
        table_body = element.find('tbody')
        if not table_body:
            return

        table_header_parsed = False
        table_width = 0

        for row_index, table_row in enumerate(table_body.find_all('tr')):
            row_cells = table_row.find_all(('td', 'th'))
            table_width = len(row_cells)

            markdown_row = ''

            for table_cell in row_cells:
                markdown_row += '|'
                # Don't use HTML in the header, so that we have pure text
                # (e.g. sy-subrc is in a span)
                if table_header_parsed:
                    cell_content = table_cell.decode_contents()
                else:
                    cell_content = table_cell.get_text()

                cell_content = cell_content or ''

                # Remove new lines so that markdown tables do not break
                cell_content = re.sub(r'(\r\n|\n|\r)', '', cell_content)
                markdown_row += cell_content

            # Close row
            markdown_row += '|'
            self.parse_text(markdown_row)

            if not table_header_parsed:
                markdown_row = ''
                for _ in range(table_width):
                    markdown_row += '|'
                    markdown_row += '----'
                markdown_row += '|'
                table_header_parsed = True
                self.parse_text(markdown_row)

    def parse_list(self, element: Tag) -> None:
        """Parse an HTML unordered list.

        Args:
            element: The list element to parse
        """
        ul_tag = '<ul>'

        # Standard ABAP documentation doesn't nest UL,
        # so we need to apply the same CSS style to indent
        if 'circlem2' in element.get('class', []):
            ul_tag = '<ul class="circlem2">'

        self.parse_text(ul_tag)

        html = element.decode_contents()
        if html:
            # Remove extra line break
            html = re.sub(r'<br>\n<br>', '\n', html)
            html = re.sub(r'<br><br></li>', '</li>', html)

        self.parse_text(html)
        self.parse_text('</ul>')

    def parse_text(self, text: str) -> None:
        """Parse and render text content.

        Args:
            text: The text to parse
        """
        if not text:
            return

        parsed_text = text

        # https://regex101.com/r/1mionM/3
        # Show inline code
        # TODO: incluir outras classes qtext no regex
        parsed_text = re.sub(
            r'<span class="qtext">.*?</span>',
            lambda m: f'<code style="display: inline;">{m.group(0)}</code>',
            parsed_text,
            flags=re.MULTILINE
        )
        # Remove extra line break
        parsed_text = re.sub(r'<br><br>', ' \n ', parsed_text)

        parsed_text = self.replace_javascript_links(parsed_text)

        self.renderer.render_text(parsed_text)

    def determine_header(self, element: Tag) -> Header:
        """Determine the header type and content of an element.

        Args:
            element: The element to analyze

        Returns:
            A Header object with the determined header information
        """
        header = Header(
            title='',
            is_main_title=False,
            render=lambda renderer: None
        )

        # Check for h1
        header_elem = element.find(class_='h1')
        header_title = header_elem.get_text().strip() if header_elem else ''
        if header_title:
            header.title = header_title
            header.is_main_title = True
            header.render = lambda renderer: renderer.render_title(header_title)
            return header

        # Check for h2
        header_elem = element.find(class_='h2')
        if header_elem:
            header_link = header_elem.find('a')
            header_link_html = str(header_link) if header_link else ''
            header_title = header_elem.get_text().strip().replace(':', '')
            if header_title:
                header.title = header_title
                header.render = lambda renderer, html=header_link_html, title=header_title: (
                    renderer.render_text(html),
                    renderer.render_h2(title)
                )
                return header

        # Check for h3
        header_elem = element.find(class_='h3')
        if header_elem:
            header_title = header_elem.get_text().strip().replace(':', '')
            if header_title:
                header.title = header_title
                header.render = lambda renderer, title=header_title: renderer.render_h3(title)
                return header

        # Check for h4
        header_elem = element.find(class_='h4')
        if header_elem:
            header_title = header_elem.get_text().strip().replace(':', '')
            if header_title:
                header.title = header_title
                header.render = lambda renderer, title=header_title: renderer.render_h3(title)
                return header

        # Check if element itself has h4 class
        if 'h4' in element.get('class', []):
            header_title = element.get_text().strip().replace(':', '')
            if header_title:
                header.title = header_title
                header.render = lambda renderer, title=header_title: renderer.render_h3(title)
                return header

        # Check for bold
        header_elem = element.find(class_='bold')
        if header_elem:
            header_title = header_elem.get_text().strip().replace(':', '')
            if header_title:
                header.title = header_title
                header.render = lambda renderer, title=header_title: renderer.render_h3(title)
                return header

        if header_elem.a and header_elem.a.has_attr('href'):
            header.link = header_elem.a.get('href')
        else:
            header.link = ''

        return header

    def is_block(self, element: Tag) -> bool:
        """Check if an element is a block element.

        Args:
            element: The element to check

        Returns:
            True if the element is a block element
        """
        if not isinstance(element, Tag):
            return False

        if self.is_header(element):
            return True

        children = element.children if element else []
        return any([self.is_header(child) for child in children if isinstance(child, Tag)])

    def is_header(self, element: Optional[Tag]) -> bool:
        """Check if an element is a header.

        Args:
            element: The element to check

        Returns:
            True if the element is a header
        """
        if not isinstance(element, Tag):
            return False

        classes = element.get('class', [])
        header_classes = {'h1', 'h2', 'h3', 'h4', 'h5', 'bold'}
        return any([cls for cls in header_classes if cls in classes])

    def parse_h2(self, element: Tag) -> None:
        """Parse an h2 element.

        Args:
            element: The h2 element to parse
        """
        text_elem = element.find(class_='bold')
        if text_elem:
            self.renderer.render_h2(text_elem.get_text())
        self.parse_block(element)

    def parse_code_example(self, element: Tag) -> None:
        """Parse a code example element.

        Args:
            element: The code example element to parse
        """
        #TODO: verificar outras classes qtext*
        #span = span or element if any([class_ in element.get_attribute_list('class') for class_ in ['qtext', 'qtext400', 'qtextml1']]) else None
        span = element.find(class_='qtext')
        if not span:
            return

        code = span.decode_contents()
        code = unescape(code)
        code = re.sub(r'(\r\n|\n|\r)', '', code, flags=re.MULTILINE)
        code = code.replace('<br>', '\n')

        self.renderer.render_code_block(code)

    def replace_javascript_links(self, text: str) -> str:
        """Replace bad ABAP docs JavaScript links with relative links.

        Args:
            text: The text containing links to replace

        Returns:
            The text with replaced links
        """
        if not text:
            return ''

        # https://regex101.com/r/rvTc8y/8
        # Replace bad ABAP docs js links with relative links
        pattern = r'javascript:call_link\((?:&apos;|\')(.*?)\.(?:html|htm)(?:&apos;\)\"|\'\))'
        replaced_text = re.sub(pattern, r'../\g<1>.md', text)

        return replaced_text
