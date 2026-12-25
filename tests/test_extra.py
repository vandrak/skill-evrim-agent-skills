import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
SCRIPTS = ROOT / "skills/skill-evrim/scripts"
sys.path.insert(0, str(SCRIPTS))
from lint_skill import lint_all, main as lint_main  # noqa: E402
import drift  # noqa: E402

GOOD_DESC = '"Does one thing. Triggers: do the thing, şu işi yap."'


class Base(unittest.TestCase):
    def tmp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        return Path(d.name)

    def skill(self, description=GOOD_DESC, body="", extra="", name="demo", root=None):
        folder = (root or self.tmp()) / name
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {description}\n{extra}---\n{body}\n", encoding="utf-8")
        return folder


class LintWarningsTest(Base):
    def test_clean_skill_has_no_warnings(self):
        problems, warnings = lint_all(self.skill())
        self.assertEqual((problems, warnings), ([], []))

    def test_triggers_missing_and_one_language(self):
        _, w = lint_all(self.skill(description='"Does one thing."'))
        self.assertIn("no trigger phrases", " ".join(w))
        _, w = lint_all(self.skill(description='"Does one thing. Triggers: do the thing, make it so."'))
        self.assertIn("one language only", " ".join(w))

    def test_tool_specific_names_paths_and_fields(self):
        folder = self.skill(body="Use the Bash tool.\nOpen `Read` first.\nCopy to ~/.claude/skills/x.\nSee scripts/yok.py", extra="argument-hint: x\nlicense: MIT\n")
        _, w = lint_all(folder)
        text = " ".join(w)
        self.assertIn("tool-specific tool name", text)
        self.assertIn("tool-specific fixed path", text)
        self.assertIn("argument-hint", text)
        self.assertNotIn("license", text)
        self.assertIn("scripts/yok.py", text)

    def test_angle_brackets_and_compat_are_problems(self):
        p, _ = lint_all(self.skill(description='"Use <this> thing. Triggers: a, b ve c için."'))
        self.assertIn("angle brackets", " ".join(p))
        p, _ = lint_all(self.skill(extra="compatibility: " + "x" * 501 + "\n"))
        self.assertIn("compatibility", " ".join(p))

    def test_notes_folder_is_scanned_and_obsidian_dir_skipped(self):
        notes = self.tmp()
        (notes / ".obsidian").mkdir()
        token = "gh" + "p_" + "a" * 36
        (notes / ".obsidian" / "workspace.json").write_text(token, encoding="utf-8")
        (notes / "C001.md").write_text("---\nid: C001\n---\nconnect with " + token + "\n", encoding="utf-8")
        p, _ = lint_all(self.skill(), notes=[notes])
        joined = " ".join(p)
        self.assertIn("C001.md", joined)
        self.assertIn("GitHub token", joined)
        self.assertNotIn("workspace.json", joined)
        self.assertNotIn(token, joined)

    def test_cli_strict_exit_codes(self):
        folder = self.skill(description='"Does one thing."')
        self.assertEqual(lint_main([str(folder)]), 0)
        self.assertEqual(lint_main([str(folder), "--strict"]), 1)
        self.assertEqual(lint_main([str(folder), "--notes", str(folder / "nope")]), 2)

    def test_own_skill_is_clean(self):
        self.assertEqual(lint_all(ROOT / "skills/skill-evrim"), ([], []))


class DriftTest(Base):
    def setUp(self):
        root = self.tmp()
        self.source = self.skill(root=root / "src", body="v2 line", extra="")
        (self.source / "scripts").mkdir()
        (self.source / "scripts" / "a.py").write_text("print(1)\n", encoding="utf-8")
        self.installed = root / "inst" / "demo"
        shutil.copytree(self.source, self.installed)
        self.root = root

    def test_same_ignores_crlf_trailing_space_and_name(self):
        text = (self.installed / "SKILL.md").read_text(encoding="utf-8").replace("name: demo", "name: other").replace("\n", "  \r\n")
        (self.installed / "SKILL.md").write_bytes(text.encode("utf-8"))
        self.assertEqual(drift.classify(self.installed, self.source)[0], "ayni")

    def test_guvenli_with_base_folder_and_yerel_degisik_without(self):
        base = self.root / "base" / "demo"
        shutil.copytree(self.installed, base)
        (self.source / "SKILL.md").write_text((self.source / "SKILL.md").read_text(encoding="utf-8") + "\nnew rule\n", encoding="utf-8")
        self.assertEqual(drift.classify(self.installed, self.source, base)[0], "guvenli")
        self.assertEqual(drift.classify(self.installed, self.source)[0], "yerel-degisik")
        (self.installed / "SKILL.md").write_text("local edit\n", encoding="utf-8")
        self.assertEqual(drift.classify(self.installed, self.source, base)[0], "yerel-degisik")

    def test_yardimci_when_only_helper_differs(self):
        (self.installed / "scripts" / "a.py").write_text("print(2)\n", encoding="utf-8")
        cls, c = drift.classify(self.installed, self.source)
        self.assertEqual((cls, c["changed"]), ("yardimci", ["scripts/a.py"]))

    def test_kaynaksiz_and_cli_exit_codes(self):
        empty = self.root / "empty"
        empty.mkdir()
        self.assertEqual(drift.main([str(self.installed), str(empty)]), 2)
        self.assertEqual(drift.main([str(self.installed), str(self.source)]), 0)
        (self.installed / "scripts" / "a.py").write_text("x\n", encoding="utf-8")
        self.assertEqual(drift.main([str(self.installed), str(self.source), "--fark"]), 1)

    def test_taban_ref_from_git(self):
        repo = self.root / "repo"
        shutil.copytree(self.source.parent, repo / "skills")
        git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *a], cwd=repo, check=True, capture_output=True)
        git("init", "-q")
        git("add", "-A")
        git("commit", "-q", "-m", "v1")
        src = repo / "skills" / "demo"
        installed = self.root / "inst2" / "demo"
        shutil.copytree(src, installed)
        (src / "SKILL.md").write_text((src / "SKILL.md").read_text(encoding="utf-8") + "\nnewer\n", encoding="utf-8")
        git("add", "-A")
        git("commit", "-q", "-m", "v2")
        self.assertEqual(drift.main([str(installed), str(src), "--taban-ref", "HEAD~1"]), 1)
        with tempfile.TemporaryDirectory() as out:
            base = drift.base_from_ref(src, "HEAD~1", out)
            self.assertEqual(drift.classify(installed, src, base)[0], "guvenli")


def run(script, *args, env=None):
    r = subprocess.run([sys.executable, "-X", "utf8", str(script), *map(str, args)], capture_output=True, text=True,
                       encoding="utf-8", env=env or os.environ, timeout=60)
    return r.returncode, r.stdout + r.stderr


class VaultTest(Base):
    def vault(self):
        v = self.tmp()
        for i, (alan, isabet) in enumerate([("ffmpeg", 1), ("ffmpeg", 4), ("ffmpeg", 0), ("git", 0)], 1):
            (v / f"C00{i}.md").write_text(
                f'---\nid: "C00{i}"\ntags: ["hata-hafizasi", "alan/{alan}"]\nalan: "{alan}"\nisabet: {isabet}\ndurum: "aktif"\n---\n# Hata {i} ghp_{"a" * 36}\n',
                encoding="utf-8")
        (v / ".obsidian").mkdir()
        return v

    def test_kanit_selects_by_property_and_flags_candidates_and_masks(self):
        rc, out = run(SCRIPTS / "vault_kanit.py", "kanit", "--kasa", self.vault(), "--tag", "alan/ffmpeg")
        self.assertEqual(rc, 0, out)
        self.assertIn("3 notes", out)
        self.assertIn("[[C002]]", out)
        self.assertNotIn("[[C004]]", out)
        self.assertIn("ffmpeg: 3 notes, 1 reused 3+ times -> skill candidate", out)
        self.assertNotIn("ghp_" + "a" * 36, out)
        rc, out = run(SCRIPTS / "vault_kanit.py", "kanit", "--kasa", self.vault(), "--alan", "git")
        self.assertIn("none", out)

    def test_kart_idempotent_keeps_user_notes_and_stays_in_vault(self):
        v = self.vault()
        skill = self.skill(description='"Does x. Triggers: do x, şunu yap."', name="demo-skill")
        rc, out = run(SCRIPTS / "vault_kanit.py", "kart", "--skill", skill, "--kasa", v, "--kaynak", "C001,C002")
        self.assertEqual(rc, 0, out)
        card = v / "Skill-Kartlari" / "Skill Kartı - demo-skill.md"
        text = card.read_text(encoding="utf-8")
        self.assertIn('tetikler: ["do x", "şunu yap"]', text)
        self.assertIn('"[[C001]]"', text)
        card.write_text(text + "benim notum\n", encoding="utf-8")
        rc, out = run(SCRIPTS / "vault_kanit.py", "kart", "--skill", skill, "--kasa", v, "--kaynak", "C001,C002")
        self.assertIn("unchanged", out)
        self.assertIn("benim notum", card.read_text(encoding="utf-8"))
        rc, out = run(SCRIPTS / "vault_kanit.py", "kart", "--skill", skill, "--kasa", v, "--alt", "../out")
        self.assertEqual(rc, 2)


class KurTest(Base):
    def env(self, home):
        return dict(os.environ, USERPROFILE=str(home), HOME=str(home), PYTHONUTF8="1")

    def test_dry_run_copy_idempotent_and_refuse_different(self):
        home, proje = self.tmp(), self.tmp()
        rc, out = run(ROOT / "kur.py", "--hedef", "agents", env=self.env(home))
        self.assertIn("kuru çalışma", out)
        self.assertFalse((home / ".agents").exists())
        run(ROOT / "kur.py", "--hedef", "agents", "--yaz", env=self.env(home))
        self.assertTrue((home / ".agents/skills/skill-evrim/SKILL.md").is_file())
        rc, out = run(ROOT / "kur.py", "--hedef", "agents", "--yaz", env=self.env(home))
        self.assertIn("zaten kurulu", out)
        (home / ".agents/skills/skill-evrim/SKILL.md").write_text("local\n", encoding="utf-8")
        rc, out = run(ROOT / "kur.py", "--hedef", "agents", "--yaz", env=self.env(home))
        self.assertIn("farklı", out)
        self.assertEqual((home / ".agents/skills/skill-evrim/SKILL.md").read_text(encoding="utf-8"), "local\n")
        run(ROOT / "kur.py", "--hedef", "agents", "--yaz", "--uzerine", env=self.env(home))
        self.assertTrue(any(p.name.startswith("skill-evrim.bak-") for p in (home / ".agents/skills").iterdir()))
        run(ROOT / "kur.py", "--hedef", "copilot", "--kapsam", "proje", "--proje-dizin", proje, "--yaz", env=self.env(home))
        self.assertTrue((proje / ".github/skills/skill-evrim/SKILL.md").is_file())
        rc, out = run(ROOT / "kur.py", "--hedef", "opencode", "--yaz", env=self.env(home))
        self.assertEqual(rc, 0, out)
        self.assertTrue((home / ".config/opencode/skills/skill-evrim/SKILL.md").is_file())



class TriggerCollisionAndEvalTest(Base):
    def test_trigger_collision_warning(self):
        root = self.tmp()
        self.skill(
            root=root, name="alpha",
            description='"Summarize reports into a short brief. Triggers: summarize the report, rapor ozeti cikar, write a summary."'
        )
        self.skill(
            root=root, name="beta",
            description='"Summarize reports into a short brief. Triggers: summarize the report, rapor ozeti cikar, make a summary."'
        )
        problems, warnings = lint_all(root)
        joined = " ".join(warnings)
        self.assertIn("trigger-collision", joined)
        self.assertIn("alpha", joined)
        self.assertIn("beta", joined)
        # no collision when triggers are clearly different
        root2 = self.tmp()
        self.skill(
            root=root2, name="pdf-reader",
            description='"Reads PDF files and extracts tables. Triggers: extract pdf table, pdf tablo cikar, read pdf."'
        )
        self.skill(
            root=root2, name="git-helper",
            description='"Helps with git branch workflows. Triggers: create git branch, dal olustur, git workflow."'
        )
        _, w2 = lint_all(root2)
        self.assertNotIn("trigger-collision", " ".join(w2))

    def test_eval_offline_six_cases(self):
        root = self.tmp()
        self.skill(
            root=root, name="pdf-table",
            description='"Extracts tables from PDF files. Triggers: extract pdf table, pdf tablo cikar, read pdf tables."'
        )
        self.skill(
            root=root, name="git-branch",
            description='"Manages git branches safely. Triggers: create git branch, dal olustur, git branch workflow."'
        )
        self.skill(
            root=root, name="video-cut",
            description='"Cuts silence from videos with ffmpeg. Triggers: cut silence video, sessizlik kes, ffmpeg trim."'
        )
        cases = [
            {"prompt": "extract table from this pdf", "expect": "pdf-table"},
            {"prompt": "pdf tablo cikar lutfen", "expect": "pdf-table"},
            {"prompt": "create a git branch for this fix", "expect": "git-branch"},
            {"prompt": "yeni dal olustur", "expect": "git-branch"},
            {"prompt": "cut silence from my video", "expect": "video-cut"},
            {"prompt": "ffmpeg ile sessizlik kes", "expect": "video-cut"},
        ]
        cases_path = root / "cases.json"
        cases_path.write_text(json.dumps(cases, ensure_ascii=False), encoding="utf-8")

        # text report
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = lint_main([str(root), "--eval", str(cases_path), "--min-eval", "80"])
        out = buf.getvalue()
        self.assertEqual(code, 0, out)
        self.assertIn("eval:", out)
        self.assertIn("6/6", out)
        self.assertIn("100.0%", out)
        self.assertIn("[PASS]", out)

        # json output includes eval
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = lint_main([str(root), "--eval", str(cases_path), "--min-eval", "80", "--format", "json"])
        data = json.loads(buf.getvalue())
        self.assertEqual(code, 0)
        self.assertIn("eval", data)
        self.assertEqual(data["eval"]["total"], 6)
        self.assertEqual(data["eval"]["correct"], 6)
        self.assertTrue(data["eval"]["passed"])

        # threshold failure
        bad_cases = [{"prompt": "cut silence from video", "expect": "pdf-table"}] * 6
        bad_path = root / "bad.json"
        bad_path.write_text(json.dumps(bad_cases), encoding="utf-8")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = lint_main([str(root), "--eval", str(bad_path), "--min-eval", "80"])
        out = buf.getvalue()
        self.assertEqual(code, 1)
        self.assertIn("eval:", out)
        self.assertIn("0/6", out)


if __name__ == "__main__":
    unittest.main()

