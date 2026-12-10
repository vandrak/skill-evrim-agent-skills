import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "skills/skill-evrim/scripts"))
from lint_skill import lint  # noqa: E402


class LintTest(unittest.TestCase):
    def skill(self, description='"Does one thing."', body="", name="demo"):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name) / "demo"
        folder.mkdir()
        text = f"---\nname: {name}\ndescription: {description}\n---\n{body}\n"
        (folder / "SKILL.md").write_text(text, encoding="utf-8")
        return folder

    def test_clean_skill(self):
        self.assertEqual(lint(self.skill(body="Use ~/notes and C:/" + "Users/<you>/x.")), [])

    def test_unquoted_colon(self):
        self.assertIn("breaks YAML", " ".join(lint(self.skill(description="Flow: does things"))))

    def test_name_mismatch(self):
        self.assertTrue(lint(self.skill(name="other")))

    def test_leaks_are_reported_without_values(self):
        home = "C:/" + "Users/" + "somebody/notes"
        address = "192.168." + "1.20"
        report = " ".join(lint(self.skill(body=f"{home}\n{address}")))
        self.assertIn("personal path", report)
        self.assertIn("private IP", report)
        self.assertNotIn(address, report)

    def test_assigned_secret_and_jwt(self):
        secret = "pass" + "word = " + "hunter2hunter2"
        jwt = ".".join(["ey" + "J" + "a" * 12, "b" * 12, "c" * 12])
        report = " ".join(lint(self.skill(body=f"{secret}\n{jwt}")))
        self.assertIn("assigned secret", report)
        self.assertIn("JWT", report)
        placeholders = "pass" + "word: ***REDACTED***\n" + "to" + "ken = $MY_TOKEN"
        self.assertEqual(lint(self.skill(body=placeholders)), [])

    def test_prefixed_secret_and_bare_home(self):
        body = "client_" + "secret: " + "hunter2" * 2 + "\ncd /home/" + "alice"
        report = " ".join(lint(self.skill(body=body)))
        self.assertIn("assigned secret", report)
        self.assertIn("personal path", report)
        self.assertEqual(lint(self.skill(body="cd /home/user")), [])

    def test_non_utf8_file_does_not_crash(self):
        folder = self.skill()
        (folder / "SKILL.md").write_bytes('---\nname: demo\ndescription: "ç"\n---\n'.encode("cp1254"))
        self.assertEqual(lint(folder), [])

    def test_jsonl_records_are_scanned(self):
        folder = self.skill()
        email = "someone@" + "corp-mail.com"
        token = "gh" + "p_" + "a" * 36
        record = '{"id": "C001", "cozum": "contact %s", "not": "%s"}' % (email, token) + "\n"
        (folder / "errors.jsonl").write_text(record, encoding="utf-8")
        report = " ".join(lint(folder))
        self.assertIn("e-mail address", report)
        self.assertIn("GitHub token", report)
        self.assertIn("errors.jsonl", report)
        self.assertNotIn(email, report)

    def test_clean_jsonl_passes(self):
        folder = self.skill()
        record = '{"id": "C002", "alan": "ffmpeg", "imza": "a|b", "cozum": "install a build with libass", "isabet": 3}' + "\n"
        (folder / "errors.jsonl").write_text(record, encoding="utf-8")
        self.assertEqual(lint(folder), [])

    def test_deny_terms(self):
        self.assertTrue(lint(self.skill(body="ships to AcmeInternal"), deny=["acmeinternal"]))


if __name__ == "__main__":
    unittest.main()
