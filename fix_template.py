
import re

path = 'c:/Coding/BOM/Assignment/latex2pdf.tex'

with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

# Fix \VAR{{ ... }} which resulted from converting {{{ ... }}}
# We want to turn \VAR{ { content } } into { \VAR{ content } }
# or more simply, ensure the extra brace is outside the Jinja tag.

def fixer(match):
    # content is inside the inner braces
    inner_content = match.group(1)
    return f"{{\\VAR{{{inner_content}}}}}"

# Pattern: \VAR followed by { then {
# We match \VAR \s* { \s* { (content) } \s* }
# Note: the closing brace for inner { must be matched.
# And closing brace for \VAR must be matched.
# non-greedy match of content
content = re.sub(r'\\VAR\s*\{\s*\{(.*?)\}\s*\}', fixer, content, flags=re.DOTALL)

with open(path, 'w', encoding='utf-8') as f:
    f.write(content)

print("Fixed braces.")
