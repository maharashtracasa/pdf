
path = 'c:/Coding/BOM/Assignment/latex2pdf.tex'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

# Exact string replacement for Line 56
old_str = r'\multicolumn{3}{l|}{\VAR{ account_details.account_holder_names }}'
new_str = r'\multicolumn{3}{l|}{{\VAR{ account_details.account_holder_names }}}'

if old_str in content:
    content = content.replace(old_str, new_str)
    print("Replaced Line 56.")
else:
    print("Line 56 pattern not found exactly.")
    # Debug what is found
    import re
    m = re.search(r'\\multicolumn\{3\}\{l\|\}.*?account_holder_names', content)
    if m:
        print(f"Found something similar: {m.group(0)}")

# Verify Line 74
old_74 = r'\multicolumn{3}{|>{\raggedright\arraybackslash}p{0.72\textwidth}|}{\VAR{ customer_details.address }}'
# We want to make sure it's correct. It seemed correct in Step 79.

with open(path, 'w', encoding='utf-8') as f:
    f.write(content)
