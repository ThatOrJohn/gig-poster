# Contributing

Thanks for helping. Most changes fall into one of three kinds.

## Reference art

Reference sprites in `assets/` and `examples/` teach the agent how to build things, so each one should show a construction pattern the others don't.

- Draw it on `viewBox="0 0 96 96"` using only the five inks in SKILL.md, with a light shape behind any dark subject (or mark it `data-gp-kind="cutout"` if a scene supplies the light).
- Name each group for its part, and split moving parts at their hinges.
- Run `python3 scripts/check_svg.py your.svg` and fix every error.
- Run `python3 scripts/render_proof.py your.svg --references` and include the proof PNG in the pull request.
- Contribute only original work. Don't submit logos, brand marks, known characters, or traces of existing artwork.

## Instructions

When editing `SKILL.md` or `references/`:

- Explain *why* a rule exists. Agents generalize from reasons better than from commands.
- Keep `SKILL.md` short. Move long how-to material into `references/` and link it from the step where it's needed.
- Don't tailor rules to one subject. If a change fixes one drawing, check it still makes sense for a bird, a building and a flag.

## Evals

If a change should improve the agent's output, add or update a case in `evals/` that would have caught the problem, and run `claude plugin eval .` before and after. Put the proof images in the pull request.

## Scripts

`scripts/` uses only the Python 3 standard library. Keep it that way, so the skill works in any agent sandbox.

The lettering outlines in `assets/fonts/anton-glyphs.json` were extracted once from Anton with fontTools (a build step, not a runtime dependency). Keep `Anton-OFL.txt` beside them; the license requires it.

When you change `scripts/kit.py`, run `npm run kit` to regenerate the downtown maps, mirror any new roof or ground kind in `examples/downtown/scene.js`, and look at both on the proof page.
