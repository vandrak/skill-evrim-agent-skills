import contextlib
import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).parents[1]
SCRIPTS = ROOT / "skills/skill-evrim/scripts"
sys.path.insert(0, str(SCRIPTS))
import lint_skill  # noqa: E402
import paketle  # noqa: E402

GOOD = '"Extracts text from fixture reports and files a summary. Triggers: summarize the report, rapor özeti çıkar, özetle bunu."'


class Base(unittest.TestCase):
    def tmp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        return Path(d.name)

    def skill(self, front=None, body="", name="demo", root=None):
        folder = (root or self.tmp()) / name
        folder.mkdir(parents=True)
        front = front if front is not None else f"name: {name}\ndescription: {GOOD}\n"
        (folder / "SKILL.md").write_text(f"---\n{front}---\n{body}\n", encoding="utf-8")
        return folder

    def run_lint(self, *args):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = lint_skill.main([str(a) for a in args])
        return code, buf.getvalue()


class SpecTest(Base):
    def rules(self, folder):
        findings, _ = lint_skill.lint_findings(folder)
        return {f[1] for f in findings}

    def test_name_hyphen_rules(self):
        for bad in ("a--b", "-ab", "ab-", "Ab"):
            folder = self.skill(front=f"name: {bad}\ndescription: {GOOD}\n", name="demo")
            self.assertIn("name-format", self.rules(folder), bad)
        self.assertNotIn("name-format", self.rules(self.skill()))

    def test_unicode_lowercase_name_is_accepted(self):
        folder = self.skill(front=f"name: özet-aracı\ndescription: {GOOD}\n", name="özet-aracı")
        self.assertEqual(self.rules(folder) & {"name-format", "name-dir-mismatch"}, set())

    def test_folded_description_and_metadata_map(self):
        front = ("name: demo\ndescription: >\n  Extracts text from fixture reports and files a summary.\n"
                 "  Triggers: summarize the report, rapor özeti çıkar, özetle bunu.\nlicense: MIT\n"
                 "metadata:\n  author: example-org\n  version: \"1.2.0\"\n")
        folder = self.skill(front=front)
        findings, scores = lint_skill.lint_findings(folder)
        self.assertEqual(findings, [])
        self.assertGreaterEqual(list(scores.values())[0]["score"], 80)

    def test_metadata_must_be_map_and_version_semver(self):
        self.assertIn("metadata-type", self.rules(self.skill(front=f"name: demo\ndescription: {GOOD}\nmetadata: nope\n")))
        front = f"name: demo\ndescription: {GOOD}\nmetadata:\n  version: v1\n"
        self.assertIn("version-format", self.rules(self.skill(front=front)))

    def test_allowed_tools_list_is_flagged(self):
        front = f"name: demo\ndescription: {GOOD}\nallowed-tools: [a, b]\n"
        self.assertIn("allowed-tools-format", self.rules(self.skill(front=front)))

    def test_body_token_warning(self):
        self.assertIn("body-tokens", self.rules(self.skill(body="word " * 5000)))

    def test_references_missing_outside_and_depth(self):
        folder = self.skill(body="See [guide](references/guide.md), [gone](references/gone.md), [out](../x.md).\n"
                                 "Web [site](https://example.com/a) and [top](#top) are ignored.")
        (folder / "references").mkdir()
        (folder / "references" / "guide.md").write_text("More in [other](other.md).\n", encoding="utf-8")
        (folder / "references" / "other.md").write_text("end\n", encoding="utf-8")
        findings, _ = lint_skill.lint_findings(folder)
        text = " ".join(f"{f[1]}:{f[4]}" for f in findings)
        self.assertIn("ref-missing:reference: 'references/gone.md'", text)
        self.assertIn("ref-outside-root", text)
        self.assertIn("ref-depth", text)
        self.assertNotIn("example.com", text)
        self.assertNotIn("guide.md' does not exist", text)

    def test_reference_in_code_fence_of_reference_file_is_not_depth(self):
        folder = self.skill(body="See [guide](references/guide.md).")
        (folder / "references").mkdir()
        (folder / "references" / "guide.md").write_text("```\n[x](other.md)\n```\n", encoding="utf-8")
        (folder / "references" / "other.md").write_text("end\n", encoding="utf-8")
        self.assertNotIn("ref-depth", self.rules(folder))


class ScoreTest(Base):
    def test_vague_description_scores_low_and_good_scores_high(self):
        low, missing = lint_skill.score_description("Helps with PDFs.")
        high, _ = lint_skill.score_description(GOOD.strip('"'))
        self.assertLess(low, 40)
        self.assertGreaterEqual(high, 85)
        self.assertTrue(any("Triggers" in m for m in missing))

    def test_min_score_fails_the_run(self):
        folder = self.skill(front='name: demo\ndescription: "Helps with PDFs."\n')
        code, out = self.run_lint(folder, "--min-score", "60")
        self.assertEqual(code, 1)
        self.assertIn("trigger score", out)
        code, out = self.run_lint(self.skill(), "--score")
        self.assertEqual(code, 0)
        self.assertIn("/100", out)


class FormatTest(Base):
    def bad(self):
        token = "gh" + "p_" + "a" * 36
        return self.skill(body=f"intro\nconnect with {token}\n"), token

    def test_json_output_has_rule_line_and_no_secret(self):
        folder, token = self.bad()
        code, out = self.run_lint(folder, "--format", "json")
        data = json.loads(out)
        self.assertEqual(code, 1)
        self.assertEqual(data["errors"], 1)
        item = data["findings"][0]
        self.assertEqual((item["rule"], item["level"]), ("leak-github-token", "error"))
        self.assertGreater(item["line"], 0)
        self.assertNotIn(token, out)

    def test_sarif_output_shape(self):
        folder, token = self.bad()
        code, out = self.run_lint(folder, "--format", "sarif")
        data = json.loads(out)
        self.assertEqual(data["version"], "2.1.0")
        run = data["runs"][0]
        self.assertEqual(run["tool"]["driver"]["name"], "skill-evrim-lint")
        result = run["results"][0]
        self.assertEqual(result["ruleId"], "leak-github-token")
        self.assertEqual(result["level"], "error")
        self.assertIn("startLine", result["locations"][0]["physicalLocation"]["region"])
        self.assertEqual(run["tool"]["driver"]["rules"][0]["id"], "leak-github-token")
        self.assertNotIn(token, out)

    def test_clean_skill_sarif_has_no_results(self):
        code, out = self.run_lint(self.skill(), "--format", "sarif")
        self.assertEqual((code, json.loads(out)["runs"][0]["results"]), (0, []))

    def test_many_skills_in_one_folder(self):
        root = self.tmp()
        self.skill(root=root, name="alpha", front='name: alpha\ndescription: "Reads CSV files and prints columns. Triggers: read csv, csv oku, bunu goster."\n')
        self.skill(root=root, name="beta", front=f"name: wrong\ndescription: {GOOD}\n")
        code, out = self.run_lint(root, "--format", "json")
        data = json.loads(out)
        self.assertEqual(code, 1)
        self.assertEqual(len(data["scores"]), 2)
        self.assertEqual([f["rule"] for f in data["findings"]], ["name-dir-mismatch"])


class PackTest(Base):
    VERSIONED = f"name: demo\ndescription: {GOOD}\nmetadata:\n  version: \"1.0.0\"\n"

    def test_refuses_without_version(self):
        target, message = paketle.pack(self.skill(), self.tmp())
        self.assertIsNone(target)
        self.assertIn("version", message)

    def test_refuses_dirty_lint(self):
        token = "gh" + "p_" + "a" * 36
        target, message = paketle.pack(self.skill(front=self.VERSIONED, body=token), self.tmp())
        self.assertIsNone(target)
        self.assertIn("lint is not clean", message)
        self.assertNotIn(token, message)

    def test_pack_is_reproducible_and_clean(self):
        folder = self.skill(front=self.VERSIONED)
        (folder / "scripts").mkdir()
        (folder / "scripts" / "run.py").write_text("print(1)\n", encoding="utf-8")
        (folder / "scripts" / "__pycache__").mkdir()
        (folder / "scripts" / "__pycache__" / "run.cpython-39.pyc").write_bytes(b"x")
        out1, out2 = self.tmp(), self.tmp()
        t1, m1 = paketle.pack(folder, out1)
        t2, m2 = paketle.pack(folder, out2)
        self.assertEqual(t1.name, "demo-1.0.0.zip")
        self.assertEqual(m1.split("sha256 ")[1], m2.split("sha256 ")[1])
        with zipfile.ZipFile(t1) as z:
            self.assertEqual(z.namelist(), ["demo/SKILL.md", "demo/scripts/run.py"])
        self.assertEqual(paketle.verify(t1), [])

    def test_verify_catches_bad_archives(self):
        root = self.tmp()
        slip = root / "slip.zip"
        with zipfile.ZipFile(slip, "w") as z:
            z.writestr("demo/SKILL.md", "---\nname: demo\n---\n")
            z.writestr("demo/../../evil.txt", "x")
        self.assertTrue(any("unsafe" in p for p in paketle.verify(slip)))
        two = root / "two.zip"
        with zipfile.ZipFile(two, "w") as z:
            z.writestr("a/SKILL.md", "x")
            z.writestr("b/x", "x")
        self.assertTrue(any("one top-level" in p for p in paketle.verify(two)))
        renamed = root / "renamed.zip"
        with zipfile.ZipFile(renamed, "w") as z:
            z.writestr("other/SKILL.md", "---\nname: demo\n---\n")
        self.assertTrue(any("differs" in p for p in paketle.verify(renamed)))
        self.assertTrue(paketle.verify(root / "missing.zip"))

    def test_cli_exit_codes(self):
        folder = self.skill(front=self.VERSIONED)
        out = self.tmp()
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(paketle.main([str(folder), "--cikti", str(out)]), 0)
            self.assertEqual(paketle.main(["--dogrula", str(out / "demo-1.0.0.zip")]), 0)
        self.assertIn("packed demo-1.0.0.zip", buf.getvalue())

    def test_own_skill_packs(self):
        target, message = paketle.pack(ROOT / "skills/skill-evrim", self.tmp(), strict=True)
        self.assertIsNotNone(target, message)
        self.assertEqual(paketle.verify(target), [])


if __name__ == "__main__":
    unittest.main()
