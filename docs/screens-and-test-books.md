# Screens and test books

The two moments at which you judge the application by looking at it, not by
reading documents.

## Screens before the code

Once the spec is approved, run `/screens`. The agent draws the screens in the
design system you chose, with invented data, and writes them in
`docs/screens/`: one HTML file per screen, a style sheet and a list. Then:

```
python .lintel/tools/screens.py       writes screens.html; open it in a browser
```

- Click through each flow as a user would.
- Switch between the ready, empty, loading and error states, and between
  phone, tablet and desktop widths.
- Type what should change beside each screen. `Copy all my notes` gives you
  one text to paste to the agent.

`screens.html` is one file with no network access, so you can send it to a
colleague. When you approve the screens, the agent writes it on the `Status:`
line. From then on builders match them, and a difference is a finding in the
review. Later changes go through `/amend` or a change document.

**Your own design system.** Name it at setup. Give the agent something it can
read: a file in the [Design Tokens format](https://www.w3.org/community/design-tokens/), the
package, or pictures. The drawings imitate its look; the real components come
with the skeleton.

In a large application, draw the first slices and one screen of each kind, and
the rest when their slice comes.

## A test book for each plan

`/run` ends with a page for you, in `docs/trials/<plan>/`. Start the
application as the page says, and for each scenario follow the steps and
answer: works, does not work, or could not test. Add a comment or paste a
screenshot. Then:

1. Export your answers, and put the file in the `results/` folder beside the
   page.
2. Run `/try`. It reproduces each failure and sorts it with you: a defect
   becomes a task of the same plan, a wish becomes a draft change.
3. After the corrections, a second page holds only what to try again.
4. When every scenario works, approve the merge. You may also accept with
   something left open: say so, and your words go on the plan's line.

The page says which criteria it leaves out and why, for example a rule that
only shows in the database.

When you approve a plan, look at its `Test book:` line. It says where the page
will be, or why there is nothing for you to try. No agent answers for you.
