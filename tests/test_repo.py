#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml"]
# ///
"""Keeps the collection true: every skill loads, and documents name only what is here.  uv run tests/test_repo.py"""
import pathlib
import re
import subprocess
import unittest

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
LISTING = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
FILES = [f for f in LISTING.split("\0") if f and (ROOT / f).is_file()]
SKILLS = sorted(f.split("/")[0] for f in FILES if re.fullmatch(r"[^/]+/SKILL\.md", f))
TEXT = [f for f in FILES if re.search(r"\.(md|py|sh|mjs|tsx?|ya?ml|json|service|example)$", f)
        and "py312-include" not in f and not f.endswith("package-lock.json")]
# Skills some documents build on that live outside this repository. The README calls them "separate".
OUTSIDE = {"image-gen", "shorts"}


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


class Skills(unittest.TestCase):
    def test_header_is_yaml_with_the_folder_name_and_a_description(self):
        for skill in SKILLS:
            with self.subTest(skill=skill):
                match = re.match(r"---\n(.*?)\n---\n", read(f"{skill}/SKILL.md"), re.S)
                self.assertIsNotNone(match, "no header, or something before it")
                fields = yaml.safe_load(match.group(1))
                self.assertEqual(fields.get("name"), skill)
                self.assertGreater(len(fields.get("description") or ""), 20)

    def test_every_folder_with_a_script_is_a_skill(self):
        folders = {f.split("/")[0] for f in FILES if re.match(r"[^/.]+/scripts/", f)}
        self.assertEqual(folders - set(SKILLS), set())

    def test_readme_lists_every_skill_and_no_other(self):
        listed = re.findall(r"^\| \[`([a-z0-9-]+)`\]\(\1/SKILL\.md\)", read("README.md"), re.M)
        self.assertEqual(sorted(listed), SKILLS)


class Documents(unittest.TestCase):
    def test_named_skill_folders_exist(self):
        for f in TEXT:
            for name in re.findall(r"2lab\.ai/skills/([a-z0-9][a-z0-9_-]*)", read(f)):
                with self.subTest(file=f, name=name):
                    self.assertTrue((ROOT / name).is_dir() or name in OUTSIDE)

    def test_named_scripts_exist(self):
        for f in (f for f in FILES if f.endswith(".md")):
            for path in re.findall(r"2lab\.ai/skills/([\w./-]+\.(?:py|sh|mjs|service))", read(f)):
                with self.subTest(file=f, path=path):
                    self.assertTrue((ROOT / path).is_file() or path.split("/")[0] in OUTSIDE)

    def test_relative_links_resolve(self):
        for f in (f for f in FILES if f.endswith(".md")):
            text = re.sub(r"```.*?```", "", read(f), flags=re.S)
            for link in re.findall(r"\]\((?!https?:|#|mailto:)([^)\s#]+)", text):
                if re.search(r"[<>{}$*…]|\.\.\.|^src$", link):
                    continue  # a pattern to fill in, not a link
                with self.subTest(file=f, link=link):
                    self.assertTrue((ROOT / f).parent.joinpath(link).exists())


class Publishing(unittest.TestCase):
    def test_no_voice_recordings(self):
        self.assertEqual([f for f in FILES if f.startswith(("fish-tts/voices/", "cohere-stt/output/"))], [])

    def test_no_home_path_of_a_person(self):
        for f in TEXT:
            with self.subTest(file=f):
                self.assertNotRegex(read(f), r"/(home|Users)/(?!user\b|you\b|runner\b|<)[a-z]")


if __name__ == "__main__":
    unittest.main()
