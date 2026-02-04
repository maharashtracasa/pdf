
import re

path = 'c:/Coding/BOM/Assignment/latex2pdf.tex'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

# Fix line 56: \multicolumn{3}{l|}\VAR{...} -> \multicolumn{3}{l|}{ \VAR{...} }
# match literal string mostly.
# Regex: \multicolumn{3}{l|}\VAR{ (.*?) }
# We want to capture the content and wrap it.

# Pattern 1: Account Holder Names
# \multicolumn{3}{l|}\VAR{ account_details.account_holder_names }
# Replace with: \multicolumn{3}{l|}{ \VAR{ account_details.account_holder_names } }

content = re.sub(
    r'(\\multicolumn\{3\}\{l\|\})(\\VAR\{.*?\})',
    r'\1{\2}',
    content
)

# Fix line 74: Address & \multicolumn{3}{|>{\raggedright\arraybackslash}p{0.72\textwidth}|}\VAR{{ customer_details.address }}
# Wait, if fix_template.py ran, it might be { \VAR{...} } now?
# If so, we don't need to fix.
# But let's check regex for Address line too.
# Pattern: \multicolumn{3}{...}\VAR{...}

content = re.sub(
    r'(\\multicolumn\{3\}\{\|.*?p\{0.72\\textwidth\}\|\})(\\VAR\{.*?\})',
    r'\1{\2}',
    content
)

# General check for \multicolumn followed immediately by \VAR (without brace)
# \multicolumn{...}{...}\VAR
# This is risky if I don't match arguments correctly, but specific fixes above cover the known cases.

with open(path, 'w', encoding='utf-8') as f:
    f.write(content)

print("Fixed multicolumn braces.")
