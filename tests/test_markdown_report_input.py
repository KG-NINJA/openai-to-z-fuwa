import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


GENERATOR = Path(__file__).resolve().parents[1] / "generate_markdown_report.py"


class TestMarkdownReportInput(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "output").mkdir()
        template = (
            "# {{ site_name }}\n{{ abstract }}\n"
            "{% for site in sites %}{{ site.name }}\n{% endfor %}"
            "{% for site in additional_candidates %}{{ site.name }}\n{% endfor %}"
        )
        (self.root / "template.md").write_text(template, encoding="utf-8")
        self.write_json("results.json", {"site_name": "Curated site", "abstract": "Field notes"})
        self.result = self.root / "generated_report.md"

    def write_json(self, name, value):
        (self.root / name).write_text(json.dumps(value), encoding="utf-8")

    def run_report(self, *args, check=True):
        return subprocess.run([sys.executable, str(GENERATOR), *args], cwd=self.root,
                              check=check, capture_output=True, text=True)

    def test_metrics_fall_back_to_the_curated_report(self):
        self.write_json("output/results.json", {"max_ndvi": 0.95, "candidate_count": 2})
        self.run_report()
        self.assertEqual(self.result.read_text(encoding="utf-8"), "# Curated site\nField notes\n")

    def test_complete_local_report_and_explicit_published_source(self):
        self.write_json("output/results.json", {"site_name": "Local site", "abstract": "Local notes"})
        self.run_report()
        self.assertEqual(self.result.read_text(encoding="utf-8"), "# Local site\nLocal notes\n")
        self.run_report("--input", "results.json")
        self.assertEqual(self.result.read_text(encoding="utf-8"), "# Curated site\nField notes\n")

    def test_explicit_metrics_input_preserves_the_existing_report(self):
        self.write_json("output/results.json", {"candidate_count": 2})
        self.result.write_text("Existing report", encoding="utf-8")
        run = self.run_report("--input", "output/results.json", check=False)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("site_name", run.stderr)
        self.assertEqual(self.result.read_text(encoding="utf-8"), "Existing report")

    def test_incomplete_published_source_preserves_the_existing_report(self):
        self.write_json("results.json", {"site_name": "Curated site"})
        self.result.write_text("Existing report", encoding="utf-8")
        run = self.run_report("--input", "results.json", check=False)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("abstract", run.stderr)
        self.assertEqual(self.result.read_text(encoding="utf-8"), "Existing report")
