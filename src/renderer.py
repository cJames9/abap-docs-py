# -*- coding: utf-8 -*-
"""
Created on Mon Feb 19 21:01:25 2024

@author: Cleison
"""


class Renderer:
    def __init__(self, contents: list = []):
        self.contents = []

    def render_syntax_block(self, elements: list):
        block = []
        block.append('<pre><code class="hljs abap abap-docs-syntax-block">')

        # index starts at 1 so we skip header
        for element in elements:
            block.append(element)

        block.append('</code></pre>')

        self.contents.append(''.join(block))

    def render_title(self, text: str):
        self.contents.append(f'# {text}')

    def render_h2(self, text: str):
        self.contents.append(f'## {text}')

    def render_h3(self, text: str):
        self.contents.append(f'### {text}')

    def render_h4(self, text: str):
        self.contents.append(f'#### {text}')

    def render_code_block(self, code: str):
        self.contents.append(f'```abap\n{code}\n```')

    def render_text(self, text: str):
        self.contents.append(text)

    def get_contents(self) -> str:
        return '\n'.join(self.contents)
