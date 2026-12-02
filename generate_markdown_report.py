import argparse
import json
import os
import jinja2

class NAUndefined(jinja2.Undefined):
    def __str__(self):
        return "N/A"

    def __getattr__(self, name):
        return "N/A"

    def __iter__(self):
        return iter([])

    def __call__(self, *args, **kwargs):
        return "N/A"

TEMPLATE_PATH = "template.md"
JSON_PATH = os.path.join("output", "results.json")
OUTPUT_PATH = "generated_report.md"

def load_report_data(input_path):
    # Older local runs can supply a complete report in output/results.json.
    paths = (input_path,) if input_path is not None else (JSON_PATH, "results.json")
    for path in paths:
        if input_path is None and not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8") as source:
            data = json.load(source)
        title = data.get("site_name") if isinstance(data, dict) else None
        if isinstance(title, str) and title.strip() not in ("", "N/A"):
            return data
    raise ValueError("Expected report data with a site_name in " + ", ".join(map(os.fspath, paths)))


def main(input_path=None):
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader("."),
        undefined=jinja2.StrictUndefined if input_path is not None else NAUndefined,
        autoescape=False,
        keep_trailing_newline=True,
    )
    template = env.get_template(TEMPLATE_PATH)

    data = load_report_data(input_path)
    # Older narrative files omit these two optional lists of candidate sites.
    data.setdefault("sites", [])
    data.setdefault("additional_candidates", [])
    rendered = template.render(**data)

    with open(OUTPUT_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write(rendered)

    print(rendered)

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", help="JSON file containing the narrative report fields")
    main(parser.parse_args().input)
