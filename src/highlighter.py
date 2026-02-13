"""Syntax highlighter for code blocks."""

from pygments import highlight as pygments_highlight
from pygments.lexers import get_lexer_by_name
from pygments.formatters import HtmlFormatter


class Highlighter:
    """Provides syntax highlighting for code blocks."""

    @staticmethod
    def highlight(code: str, language: str = 'java') -> str:
        """Highlight code with the specified language.

        Args:
            code: The code to highlight
            language: The programming language (default: 'java')

        Returns:
            The highlighted code as HTML
        """
        try:
            lexer = get_lexer_by_name(language)
        except Exception:
            # If the language is not found, use a generic lexer
            lexer = get_lexer_by_name('text')

        formatter = HtmlFormatter(noclasses=True, nowrap=True)
        return pygments_highlight(code, lexer, formatter)
