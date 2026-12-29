---
name: frame
description: Turn a raw idea into a one-page brief (problem, users, success measure, scope, risks) before any spec or code. Use at the start of a new product or a major extension.
---

# Frame

Goal: a one-page `docs/brief.md` that a stranger could read and understand
what is being built, for whom, and how we will know it worked.

Write no code and choose no technology in this workflow.

## Steps

1. Read `docs/brief.md` if it exists and continue from it. Otherwise start
   from the user's description of the idea.
2. Interview the user. Ask one question at a time and stop when the brief can
   be written, at most ten questions. Cover:
   - Who has the problem, and what do they do today instead?
   - What will be observably different when this works? Push for something
     that can be counted or seen, with its value today, a target, where
     it will be read in production and how long after a release.
   - What is explicitly out of scope?
   - Constraints: data sensitivity, where it must run, number of users,
     deadline, systems it must talk to.
   - Which assumption, if wrong, makes the whole thing pointless?
3. Challenge the idea once. State the strongest reason not to build it, and
   propose the smallest version that would test the riskiest assumption.
4. Propose a track (Quick, Feature or Product, see
   `.lintel/lifecycle.md`) and
   say why.
5. Write `docs/brief.md` using its existing headings. Keep it to one page.
   If the product has clearly separate functional areas, name them under
   scope: the spec may later be split along them.
6. Show the brief and ask for approval or corrections.

## Exit check

- No heading in the brief is empty, apart from Amendments.
- The success measure can be observed without asking anyone's opinion, and
  each row has a target, a source and a time to read it.
- At least one non-goal is listed.
- The user has approved the brief.

## Then

Stop. Tell the user to start a fresh session and run the `domain` workflow.
