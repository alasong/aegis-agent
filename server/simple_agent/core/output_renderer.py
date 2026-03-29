"""
OutputRenderer - 输出渲染器

Markdown渲染、代码高亮、表格美化
"""

from typing import Optional, List
import re


class OutputRenderer:
    """输出渲染器"""

    def __init__(self, theme: str = "dark"):
        """
        Args:
            theme: 主题 (dark/light)
        """
        self.theme = theme

    def render(self, content: str, format: str = "markdown") -> str:
        """
        渲染输出

        Args:
            content: 原始内容
            format: 格式 (markdown/html/plain)

        Returns:
            str: 渲染后的内容
        """
        if format == "markdown":
            return self._render_markdown(content)
        elif format == "html":
            return self._render_html(content)
        else:
            return content

    def _render_markdown(self, content: str) -> str:
        """渲染 Markdown"""
        # 确保代码块格式正确
        content = self._fix_code_blocks(content)

        # 确保表格格式正确
        content = self._fix_tables(content)

        # 确保列表格式正确
        content = self._fix_lists(content)

        return content

    def _render_html(self, content: str) -> str:
        """渲染为 HTML"""
        # 简单的 Markdown 到 HTML 转换
        html = content

        # 代码块
        html = re.sub(
            r'```(\w*)\n(.*?)```',
            r'<pre><code class="\1">\2</code></pre>',
            html,
            flags=re.DOTALL
        )

        # 行内代码
        html = re.sub(r'`([^`]+)`', r'<code>\1</code>', html)

        # 标题
        for i in range(6, 0, -1):
            html = re.sub(
                r'^' + '#' * i + r'\s+(.+)$',
                r'<h' + str(i) + r'>\1</h' + str(i) + '>',
                html,
                flags=re.MULTILINE
            )

        # 粗体
        html = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', html)

        # 斜体
        html = re.sub(r'\*(.+?)\*', r'<em>\1</em>', html)

        # 链接
        html = re.sub(r'\[(.+?)\]\((.+?)\)', r'<a href="\2">\1</a>', html)

        # 段落
        html = re.sub(r'\n\n', '</p><p>', html)

        return f'<div class="rendered-output"><p>{html}</p></div>'

    def _fix_code_blocks(self, content: str) -> str:
        """修复代码块格式"""
        # 确保代码块前后有空行
        content = re.sub(r'([^\n])\n```', r'\1\n\n```', content)
        content = re.sub(r'```\n([^\n])', r'```\n\n\1', content)
        return content

    def _fix_tables(self, content: str) -> str:
        """修复表格格式"""
        # 确保表格前后有空行
        content = re.sub(r'([^\n])\n\|', r'\1\n\n|', content)
        content = re.sub(r'\|\n([^\n|])', r'|\n\n\1', content)
        return content

    def _fix_lists(self, content: str) -> str:
        """修复列表格式"""
        # 确保列表前后有空行
        content = re.sub(r'([^\n])\n- ', r'\1\n\n- ', content)
        content = re.sub(r'([^\n])\n\* ', r'\1\n\n* ', content)
        content = re.sub(r'([^\n])\n\d+\. ', r'\1\n\n1. ', content)
        return content

    def highlight_code(self, code: str, language: str = "") -> str:
        """
        代码高亮（返回 ANSI 格式）

        Args:
            code: 代码内容
            language: 语言

        Returns:
            str: 高亮后的代码
        """
        # 简单的关键词高亮
        keywords = {
            "python": ["def", "class", "import", "from", "return", "if", "else", "for", "while", "try", "except"],
            "javascript": ["function", "const", "let", "var", "return", "if", "else", "for", "while", "class"],
            "go": ["func", "package", "import", "return", "if", "else", "for", "struct", "interface"],
        }

        lang_keywords = keywords.get(language, [])

        # ANSI 颜色码
        KEYWORD_COLOR = "\033[36m"  # 青色
        STRING_COLOR = "\033[32m"   # 绿色
        COMMENT_COLOR = "\033[90m"  # 灰色
        RESET = "\033[0m"

        result = code

        # 高亮关键词
        for kw in lang_keywords:
            result = re.sub(
                r'\b(' + kw + r')\b',
                KEYWORD_COLOR + r'\1' + RESET,
                result
            )

        # 高亮字符串
        result = re.sub(
            r'"([^"]*)"',
            STRING_COLOR + r'"\1"' + RESET,
            result
        )
        result = re.sub(
            r"'([^']*)'",
            STRING_COLOR + r"'\1'" + RESET,
            result
        )

        # 高亮注释
        result = re.sub(
            r'(#.*)$',
            COMMENT_COLOR + r'\1' + RESET,
            result,
            flags=re.MULTILINE
        )
        result = re.sub(
            r'(//.*)$',
            COMMENT_COLOR + r'\1' + RESET,
            result,
            flags=re.MULTILINE
        )

        return result

    def format_table(self, data: List[List[str]], headers: List[str] = None) -> str:
        """
        格式化表格

        Args:
            data: 数据行
            headers: 表头

        Returns:
            str: Markdown 表格
        """
        if not data:
            return ""

        # 计算每列宽度
        all_rows = ([headers] if headers else []) + data
        col_widths = []

        for col in range(len(all_rows[0])):
            max_width = max(len(str(row[col])) for row in all_rows if col < len(row))
            col_widths.append(max_width)

        # 构建表格
        lines = []

        # 表头
        if headers:
            header_line = "| " + " | ".join(
                str(h).ljust(col_widths[i]) for i, h in enumerate(headers)
            ) + " |"
            lines.append(header_line)

            # 分隔线
            separator = "|" + "|".join(
                "-" * (w + 2) for w in col_widths
            ) + "|"
            lines.append(separator)

        # 数据行
        for row in data:
            row_line = "| " + " | ".join(
                str(row[i] if i < len(row) else "").ljust(col_widths[i])
                for i in range(len(col_widths))
            ) + " |"
            lines.append(row_line)

        return "\n".join(lines)


def render_output(content: str, format: str = "markdown") -> str:
    """便捷函数：渲染输出"""
    renderer = OutputRenderer()
    return renderer.render(content, format)