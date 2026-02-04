
import re
import os

file_path = "c:/Coding/BOM/Assignment/latex2pdf.tex"

with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Replace variables {{ ... }} -> \VAR{ ... }
# Use a loop to handle nested braces logic if needed, but regex with non-greedy match roughly works 
# provided {{ and }} are balanced and no }} appears inside strings.
# The content is simple enough.

def var_replacer(match):
    inner = match.group(1)
    return f"\\VAR{{{inner}}}"

def block_replacer(match):
    inner = match.group(1)
    return f"\\BLOCK{{{inner}}}"

# We use a pattern that matches {{ ... }} 
# Note: This simple regex fails if }} is inside strings.
# But looking at the file: 
# {{ '\\color{red}{' + transaction.debit + '}' }}
# No }} inside.
content = re.sub(r'\{\{(.*?)\}\}', var_replacer, content, flags=re.DOTALL)

# Replace blocks {% ... %} -> \BLOCK{ ... }
content = re.sub(r'\{%(.*?)%\}', block_replacer, content, flags=re.DOTALL)

print("Updating file...")
with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print("Done.")
