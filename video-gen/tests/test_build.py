#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml"]
# ///
"""Both one-command builds (this skill's and video-pipeline's) find the voices beside the skill, although they work in a temporary folder.
Speech, ffmpeg and the renderer are stand-ins; everything else is the real script.  uv run video-gen/tests/test_build.py"""
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

SKILLS = pathlib.Path(__file__).resolve().parents[2]
BUILDS = ("video-gen/scripts/build-from-script.sh", "video-pipeline/scripts/pipeline.sh")
SCRIPT = """title: Check
voices: {narrator: female}
script:
  - {speaker: narrator, text: hello}
"""


def tool(folder, name, body):
    path = folder / name
    path.write_text("#!/bin/bash\n" + body)
    path.chmod(0o755)
    return str(path)


class Build(unittest.TestCase):
    def build(self, script, voice):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = pathlib.Path(tmp)
            for skill in ("video-gen", "video-pipeline", "fish-tts"):
                shutil.copytree(SKILLS / skill, tmp / "skills" / skill,
                                ignore=shutil.ignore_patterns("node_modules", "fonts", "voices", "out"))
            (tmp / "skills/video-gen/node_modules").mkdir()
            folder = tmp / "skills/fish-tts/voices" / voice
            folder.mkdir(parents=True)
            (folder / "reference.mp3").write_text("x")
            (folder / "reference.txt").write_text("x")
            (tmp / "script.yaml").write_text(SCRIPT)
            bin_ = tmp / "bin"
            bin_.mkdir()
            env = os.environ | {
                "PATH": f"{bin_}:{os.environ['PATH']}",
                "HOME": str(tmp),
                "SKIP_DESIGN": "1",
                "SKIP_VERIFY": "1",
                # writes the file ffmpeg is asked for: the last argument that is a path
                "FFMPEG_BIN": tool(bin_, "ffmpeg", 'for a; do case "$a" in /*.mp3) echo x > "$a";; esac; done\n'),
                "FFPROBE_BIN": tool(bin_, "ffprobe", "echo 1.0\n"),
            }
            tool(bin_, "npx", 'for a; do case "$a" in /*.mp4) echo x > "$a";; esac; done\n')
            run = subprocess.run(["bash", str(tmp / "skills" / script),
                                  str(tmp / "script.yaml"), str(tmp / "out.mp4")],
                                 env=env, capture_output=True, text=True, timeout=120)
            return run, (tmp / "out.mp4").exists()

    def test_a_voice_beside_the_skill_is_found(self):
        for script in BUILDS:
            with self.subTest(script=script):
                run, made = self.build(script, "female")
                self.assertEqual(run.returncode, 0, run.stdout[-1500:] + run.stderr[-1500:])
                self.assertTrue(made)

    def test_a_missing_voice_is_named(self):
        for script in BUILDS:
            with self.subTest(script=script):
                run, made = self.build(script, "someone-else")
                self.assertNotEqual(run.returncode, 0)
                self.assertIn("Unknown voice 'female'", run.stdout + run.stderr)
                self.assertFalse(made)


if __name__ == "__main__":
    unittest.main()
