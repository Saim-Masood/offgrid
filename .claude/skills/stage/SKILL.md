---
name: stage
description: Plan and teach one stage of Offgrid
argument-hint: [stage number]
disable-model-invocation: true
---

Prepare stage $0 with me.

1. Read `docs/PROGRESS.md`, the one file in `docs/stages/` that starts with this number, and the source and test files it names. Read `docs/ARCHITECTURE.md` only if you have not yet read it in this session. Do not read other stages.
2. If an earlier stage is not merged, or we are not in plan mode, say so and stop.
3. Teach the idea in under 150 words, with one everyday comparison. Ask me to predict what breaks without it. **Wait for my answer.**
4. Then write the plan, in this shape and on one page:

   - **Goal:** one sentence.
   - **Steps:** a table with: step, file, who writes it (me, or you), and the exact test that proves it. Small steps, each under 30 minutes. I write every function that is blank in `src/` and `evals/`.
   - **Decision:** one real choice, the alternative, and when the alternative would be better.
   - **Risks:** what is most likely to go wrong on my laptop.
   - **Not doing:** what you left out on purpose.

5. Check your own plan against "Say no if" in the stage file before you show it.

**After I approve the plan, do not write my code.** Create the branch, then give me step 1: what to write, one hint, and the test to run. Wait for me. After each step, review what I wrote, then give me the next one.
