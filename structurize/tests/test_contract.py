"""What the structurize skill promises must stay in its text.  python3 structurize/tests/test_contract.py"""
import pathlib
import re
import unittest

SKILL = pathlib.Path(__file__).resolve().parents[1]
TEXT = (SKILL / "SKILL.md").read_text(encoding="utf-8")
RENDERERS = (SKILL / "references" / "renderers.md").read_text(encoding="utf-8")


class Contract(unittest.TestCase):
    def test_description_promises_lossless_structure(self):
        description = re.search(r"^description:.*$", TEXT, re.M).group(0)
        self.assertRegex(description, "구조화")
        self.assertRegex(description, "무손실")

    def test_structure_comes_before_the_renderer(self):
        self.assertRegex(TEXT, r"역방향[^\n]*금지")
        self.assertIn("references/renderers.md", TEXT)

    def test_engine_has_all_seven_stages_and_the_checklist(self):
        for heading in ("### 0. 진단", "### 1. 분해", "### 2. 핵-위성 판정", "### 3. 관계 부여", "### 4. 계층 조립",
                        "### 5. 암묵 구조 승격", "### 6. 무손실 검증", "## 실패 모드 체크리스트"):
            with self.subTest(heading=heading):
                self.assertIn(heading, TEXT)

    def test_every_renderer_has_its_template(self):
        for part in ("<details", "flowchart TD", "graph LR", "갈리는 조건", "계층 제목 문서"):
            with self.subTest(part=part):
                self.assertIn(part, RENDERERS)


if __name__ == "__main__":
    unittest.main()
