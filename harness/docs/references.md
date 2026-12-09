# Reference sources

This file records source material included in the harness. It does not answer
the student's A3 questions about why a reference was chosen or what was left
out; those answers belong to the student.

| Reference | Included material |
|---|---|
| [ICM Software Workspace Template](https://github.com/bipin-a/icm-software-workspace-template) | A short entry file, Project brief, ordered stages, and the original [`human-call` skill](https://github.com/bipin-a/icm-software-workspace-template/blob/1d4eddaf9a9e6a529923adcd051bed72c7378b25/.agents/skills/human-call/SKILL.md). Generic template tooling and routes are not part of this small harness. |
| [icm-architect](https://github.com/RinDig/icm-architect) | No skill file copied. The A3–A5 stage layout follows the assignment's description of ordered stages. |
| [firstmate](https://github.com/kunchenguid/firstmate) | No skill file or runtime copied. The student's explanation of what was left out remains open in A3. |
| [mattpocock/skills](https://github.com/mattpocock/skills) | Verbatim [`domain-modeling`](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/engineering/domain-modeling/SKILL.md), [`grilling`](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/productivity/grilling/SKILL.md), and [`handoff`](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/productivity/handoff/SKILL.md) skills. The domain-modeling skill's linked glossary and ADR formats are included beside it. |
| [pstack](https://github.com/cursor/plugins/tree/main/pstack) | Verbatim [`bro`](https://github.com/cursor/plugins/blob/faa9c56d0f8034ef75948c7f0dc411ff2d950251/pstack/skills/bro/SKILL.md) and [`in-your-own-words`](https://github.com/cursor/plugins/blob/faa9c56d0f8034ef75948c7f0dc411ff2d950251/pstack/skills/in-your-own-words/SKILL.md) skills. |

## Source revisions and licenses

- Matt Pocock skills: commit `9169c92c5e536f285f006f878095963b4afc675e`;
  MIT notice is in `../skills/LICENSE-mattpocock-skills`.
- Cursor pstack: commit `faa9c56d0f8034ef75948c7f0dc411ff2d950251`;
  MIT notice is in `../skills/LICENSE-pstack`.
- ICM template: commit `1d4eddaf9a9e6a529923adcd051bed72c7378b25`;
  its MIT notice is retained at the repository root.

The upstream `grilling` skill asks a round of independent questions and
provides recommendations. The student's instruction to ask one question at a
time and not choose for them takes precedence; the imported skill text itself
is unchanged.

The handout also links to `decision-ladder` and `ketchup`; neither is in the
requested skill list. Any A3 explanation of that choice remains the student's.
