---
name: screens
description: Draw the screens of an approved spec as clickable pages with sample data in the chosen design system, and have a person approve them before any code. Use after spec and before skeleton or plan, for a project or a change with screens.
---

# Screens

Goal: `docs/screens/`, approved by the person who will use or answer for the
application, so that nobody discovers after the build what it looks like.

Write no application code. A drawing is HTML and CSS, with no script, no
package and nothing from the network.

## Steps

1. Read the spec, the glossary and the actors. If the spec is not approved,
   stop. If it has no screen, say so and stop.
2. Read `docs/setup.md` for the design system, and the front-end profile. If
   neither names one, propose those of the profile and let the user choose.
   For the user's own, ask for what you can read: a Design Tokens file, its
   package or a picture. Never invent values and present them as theirs.
3. Agree with the user which screens to draw: all of a small application; in
   a large one, those of the first slices and one of each kind (a list, a
   form, a detail). Name those left for later.
4. Copy `.lintel/templates/docs/screens/README.md` to `docs/screens/`, fill
   in the table, and write one file per screen as the head of
   `.lintel/tools/screens.py` describes. Each file holds only what goes in
   the body of the page:
   - the content, actions and roles the spec gives, in the glossary's words;
   - sample data that looks real and is invented, long names and large
     numbers included;
   - the empty, loading and error states;
   - links between screens, so that each flow of the spec can be walked;
   - headings, labels and buttons as real elements, usable by keyboard.
5. Write `docs/screens/style.css`: first the design system's colours, type
   and spacing as custom properties on `:root`, then its components, using
   only those properties. The skeleton's theme starts from the same values.
6. Add `screens.html` to `.gitignore`. Run
   `python .lintel/tools/screens.py`, correct what it reports, then look at
   the page yourself if you can, at the three widths.
7. Ask the user to open `screens.html`, walk each flow, and paste their
   notes. Correct and repeat. Something the spec does not say is added to it
   first, with a criterion, and approved there.
8. Apply the `At screens` section of every profile in `.lintel/profiles/`.

## Exit check

- `python .lintel/tools/screens.py --check` passes.
- Every flow of the drawn screens can be walked by clicking.
- Screens left for later are named in `docs/screens/README.md`.
- The user has seen the page and approved it; then the status says so.

## Then

Stop. For a new project the next step is `integrate` for each external
system, then `skeleton`; for a change, `plan`. In a fresh session.
