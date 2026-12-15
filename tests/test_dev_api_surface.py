from dev_api_surface import diff_surfaces, extract_surface
from dev_api_surface.cli import main

OLD = (
    '__all__ = ["greet", "Client"]\n'
    "\n"
    "def greet(name, loud=False):\n"
    "    return name\n"
    "\n"
    "class Client:\n"
    "    def fetch(self, url):\n"
    "        return url\n"
    "\n"
    "def _private():\n"
    "    pass\n"
)

NEW = (
    "def greet(name):\n"
    "    return name\n"
    "\n"
    "class Client:\n"
    "    def fetch(self, url, timeout=10):\n"
    "        return url\n"
)


def test_extract_respects_all():
    surface = extract_surface(OLD)
    assert set(surface["symbols"]) == {"greet", "Client"}


def test_diff_breaking():
    report = diff_surfaces(extract_surface(OLD), extract_surface(NEW))
    kinds = {c["change"] for c in report["changes"]}
    assert report["ok"] is False
    assert "signature-changed" in kinds
    assert "method-signature-changed" in kinds


def test_cli(tmp_path, capsys):
    old_p = tmp_path / "old.py"
    new_p = tmp_path / "new.py"
    old_p.write_text(OLD)
    new_p.write_text(NEW)
    old_snap = tmp_path / "old.json"
    new_snap = tmp_path / "new.json"
    assert main(["extract", str(old_p), "-o", str(old_snap)]) == 0
    assert main(["extract", str(new_p), "-o", str(new_snap)]) == 0
    assert main(["diff", str(old_snap), str(new_snap), "--json", "--fail-on-breaking"]) == 1
    assert '"breaking": 2' in capsys.readouterr().out
