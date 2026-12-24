#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml"]
# ///
"""Keeps the collection true: the plugin offers every active skill, retired ones stay out, documents name only what is here.
uv run tests/test_repo.py"""
import json
import pathlib
import re
import subprocess
import unittest

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
LISTING = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
FILES = [f for f in LISTING.split("\0") if f and (ROOT / f).is_file()]
# folder -> name, for the skills in the plugin and for the retired ones
ACTIVE = {f.rsplit("/", 1)[0]: f.split("/")[-2] for f in FILES if re.fullmatch(r"plugins/[^/]+/skills/[^/]+/SKILL\.md", f)}
RETIRED = {f.rsplit("/", 1)[0]: f.split("/")[-2] for f in FILES if re.fullmatch(r"obsoleted/[^/]+/SKILL\.md", f)}
SKILLS = ACTIVE | RETIRED
TEXT = [f for f in FILES if re.search(r"\.(md|py|sh|mjs|tsx?|ya?ml|json|service|example)$", f)
        and "py312-include" not in f and not f.endswith("package-lock.json")]
# Skills some retired ones build on that live outside this repository.
OUTSIDE = {"image-gen", "shorts"}


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


class Skills(unittest.TestCase):
    def test_header_is_yaml_with_the_folder_name_and_a_description(self):
        for folder, name in SKILLS.items():
            with self.subTest(skill=folder):
                match = re.match(r"---\n(.*?)\n---\n", read(f"{folder}/SKILL.md"), re.S)
                self.assertIsNotNone(match, "no header, or something before it")
                fields = yaml.safe_load(match.group(1))
                self.assertEqual(fields.get("name"), name)
                self.assertGreater(len(fields.get("description") or ""), 20)

    def test_no_skill_lies_outside_the_plugin_and_the_retired_folder(self):
        found = {f.rsplit("/", 1)[0] for f in FILES if f.endswith("/SKILL.md") or f == "SKILL.md"}
        self.assertEqual(found - set(SKILLS), set())

    def test_a_name_is_active_or_retired_not_both(self):
        self.assertEqual(set(ACTIVE.values()) & set(RETIRED.values()), set())

    def test_the_marketplace_offers_every_plugin_folder(self):
        plugins = json.loads(read(".claude-plugin/marketplace.json"))["plugins"]
        listed = {p["source"]: p["name"] for p in plugins}
        self.assertEqual(len(listed), len(plugins), "a plugin folder is listed twice")
        folders = {f"./{f.rsplit('/', 2)[0]}": json.loads(read(f))["name"] for f in FILES
                   if re.fullmatch(r"plugins/[^/]+/\.claude-plugin/plugin\.json", f)}
        self.assertEqual(listed, folders)
        self.assertTrue(all(folder.split("/skills/")[0] in {k[2:] for k in listed} for folder in ACTIVE))

    def test_both_readmes_list_their_skills_and_no_other(self):
        listed = re.findall(r"^\| \[`[a-z0-9-]+`\]\((plugins/[^)]+)/SKILL\.md\)", read("README.md"), re.M)
        self.assertEqual(sorted(listed), sorted(ACTIVE))
        listed = re.findall(r"^\| \[`([a-z0-9-]+)`\]\(\1/SKILL\.md\)", read("obsoleted/README.md"), re.M)
        self.assertEqual(sorted(listed), sorted(RETIRED.values()))


class Documents(unittest.TestCase):
    def test_named_skill_folders_exist(self):
        for f in TEXT:
            for name in re.findall(r"2lab\.ai/skills/((?:obsoleted/|plugins/[a-z0-9-]+/skills/)?[a-z0-9][a-z0-9_-]*)", read(f)):
                with self.subTest(file=f, name=name):
                    self.assertTrue((ROOT / name).is_dir() or name in OUTSIDE)

    def test_named_scripts_exist(self):
        for f in (f for f in FILES if f.endswith(".md")):
            for path in re.findall(r"2lab\.ai/skills/([\w./-]+\.(?:py|sh|mjs|service))", read(f)):
                with self.subTest(file=f, path=path):
                    self.assertTrue((ROOT / path).is_file() or path.split("/")[0] in OUTSIDE)

    def test_scripts_named_from_the_skill_folder_exist(self):
        for folder in SKILLS:
            for path in re.findall(r"(?<![\w./~$}-])(?:\./)?(scripts/[\w./-]+\.(?:py|sh|mjs|ts))", read(f"{folder}/SKILL.md")):
                with self.subTest(skill=folder, path=path):
                    self.assertTrue((ROOT / folder / path).is_file())

    def test_relative_links_resolve(self):
        for f in (f for f in FILES if f.endswith(".md")):
            text = re.sub(r"```.*?```", "", read(f), flags=re.S)
            for link in re.findall(r"\]\((?!https?:|#|mailto:)([^)\s#]+)", text):
                if re.search(r"[<>{}$*…]|\.\.\.|^src$", link):
                    continue  # a pattern to fill in, not a link
                with self.subTest(file=f, link=link):
                    self.assertTrue((ROOT / f).parent.joinpath(link).exists())


class Publishing(unittest.TestCase):
    def test_the_only_sounds_are_the_cats(self):
        sounds = [f for f in FILES if re.search(r"\.(mp3|wav|m4a|ogg|opus|flac|aac)$", f, re.I)]
        self.assertEqual([f for f in sounds if not f.startswith("obsoleted/docent-audiobook-cat/assets/cat-sounds/")], [])

    def test_no_home_path_of_a_person(self):
        for f in FILES:
            data = (ROOT / f).read_bytes()
            if b"\0" in data[:8000] or f == "tests/test_repo.py":
                continue
            with self.subTest(file=f):
                self.assertNotRegex(data.decode("utf-8"), r"(?i)/(home|Users)/(?!(user|you|runner)\b)[a-z0-9]")


if __name__ == "__main__":
    unittest.main()
