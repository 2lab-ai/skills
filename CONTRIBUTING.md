# Contributing

Issues and pull requests are welcome.

- One folder per skill. `SKILL.md` starts with a header whose `name` is the folder name and whose `description` says when to use it.
- Add the skill to the table in `README.md`.
- Only original work, or work under a licence compatible with MIT: name the source in `THIRD_PARTY_NOTICES.md`.
- No recordings or photographs of people.

Before a pull request:

```bash
uv run tests/test_repo.py
for test in */tests/test_*.py; do uv run "$test"; done
for test in */tests/test_*.py; do uv run "$test"; done
```

By contributing you agree that your contribution is licensed under the MIT license of this repository.
