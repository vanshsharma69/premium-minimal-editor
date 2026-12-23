# Contributing

Thank you for helping. Good first contributions: run the tests on your computer and report the result, or improve a page of the docs.

## Report a problem

Open an issue with your Windows version, graphics card, what you wrote to Claude and the full error text. Remove private paths and names first.

## Change something

1. Fork the repository and create a branch.
2. Point Claude Code at your copy: `claude --plugin-dir <path to the repository>`.
3. Make a studio and run the tests in it:
   ```
   python skills/premium-minimal-editor/scripts/setup_studio.py ..\premium-minimal-editor-studio --install --sounds
   cd ..\premium-minimal-editor-studio
   .venv\Scripts\python Pro-Shoot-Editor\validation\engine_test.py
   .venv\Scripts\python Pro-Shoot-Editor\validation\rules_test.py
   .venv\Scripts\python Pro-Shoot-Editor\validation\same_result.py
   ```
4. Show a before and an after picture for every change of the look.
5. Add a line to `CHANGELOG.md`.

## Rules for this repository

- Only the Premium Minimal style. Other styles belong in their own repository.
- Free material only, always with its licence. No real people in the pictures.
- Nothing that collects data. No keys, no private paths.
- `SKILL.md` stays short. Details go into `references/`, which Claude reads only when needed.
- Package versions are pinned. Change one only after `same_result.py` passes with it.

By contributing you agree that your work is published under the MIT licence.
