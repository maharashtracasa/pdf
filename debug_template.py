
import json
from pathlib import Path
from jinja2 import Environment, BaseLoader

def debug_render():
    project_root = Path('.')
    mock_data_path = project_root / "mock_data.json"
    template_path = project_root / "latex2pdf.tex"

    with open(mock_data_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Mimic app.py preprocessing
    customer = data.get("customer_details", {})
    if "statement_date" in customer:
        # app.py _format_statement_date returns original string if present
        pass 
    
    # Text wrapping
    def _wrap_text(text: str) -> str:
        if not text: return ""
        return text.replace("/", "/\\hspace{0pt}").replace("-", "-\\hspace{0pt}")

    if "transactions" in data:
        for tx in data["transactions"]:
            tx["particulars"] = _wrap_text(tx.get("particulars", ""))
            tx["reference_no"] = _wrap_text(tx.get("reference_no", ""))

    with open(template_path, "r", encoding="utf-8") as f:
        template_str = f.read()

    env = Environment(
        block_start_string='\\BLOCK{',
        block_end_string='}',
        variable_start_string='\\VAR{',
        variable_end_string='}',
        comment_start_string='\\#{',
        comment_end_string='}',
        line_statement_prefix='%%',
        line_comment_prefix='%#',
        trim_blocks=True,
        autoescape=False,
        loader=BaseLoader()
    )

    try:
        template = env.from_string(template_str)
        rendered = template.render(**data)
        print("Render successful.")
        # print(rendered[:500])
    except Exception as e:
        print("Render failed:")
        print(e)
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_render()
