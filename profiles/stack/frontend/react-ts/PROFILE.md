# Front end: React and TypeScript

## Conventions

- TypeScript in strict mode. No `any` without a comment explaining why.
- Function components and hooks only.
- One component library, chosen at setup or by the skeleton stage and recorded as a
  decision. Shared components are built on it.
- Colours, spacing, radii and type sizes come from the theme folder only.
- Server data goes through one typed client generated from the back end's
  schema. Components never call `fetch` directly.
- Every data-driven screen implements its empty, loading and error states.
- Before creating a shared component, look for an existing one.

## Structure

```
frontend/
  src/
    app/            routes and pages
    components/     shared components built on the chosen library
    features/       one folder per feature
    api/            typed client generated from the back-end schema
    theme/          design tokens; the only place colours and spacing live
  e2e/
```

## Documentation

Every exported function, hook, component, class and type has a JSDoc
block: what it is for, each parameter or prop, what it returns, what it
throws, so that a caller need not open it. A prop type documents each
prop. Add an `@example` where the use is not self-evident.

## Running it

The development server takes its port and the back end's address from the
environment, so each git worktree runs its own instance. After exercising
a screen, read the browser console through the end-to-end tool: an error
there is a finding even when the screen looks right.

## Checks

| Check                         | Tool                              | Required from | Needs network |
|-------------------------------|-----------------------------------|---------------|---------------|
| Types                         | `tsc --noEmit`, strict            | standard      | no |
| Lint                          | ESLint with the React hooks rules | standard      | no |
| No raw colours or spacing     | ESLint rule on style values       | standard      | no |
| Features do not import each other | ESLint import boundaries      | standard      | no |
| Unit and component tests      | Vitest                            | standard      | no |
| End to end                    | Playwright                        | standard      | no |
| Accessibility                 | axe inside the Playwright tests   | standard      | no |
| Dependency audit              | `npm audit`, lock file committed  | standard      | yes |
| Documented exports | ESLint JSDoc rules, as errors, on every exported function, class, hook, component and type: `require-jsdoc` (public only), `require-description`, `require-param`, `require-param-description`, `require-returns`, `require-returns-description`, `require-throws` | standard | no |
| Full JSDoc | the same rules on functions and classes that are not exported | regulated | no |
| Bundle size budget            | size check in CI                  | regulated     | no |
| Mutation score, changed files | Stryker on the files the change touches, against the threshold set at skeleton | regulated | no |

## At screens

Draw only what the chosen library offers, in its look and spacing. Name the
component in a comment before each use (`<!-- DataGrid -->`), so that the builder
takes the real one. For a component the library lacks, say so to the user.

## At skeleton

Create the structure above, the theme folder with the first tokens, one page
with its three states, and one test at each level. Prove the raw-colour rule
and the import-boundary rule by breaking each once.

## At build

For a task with a screen: build from existing shared components, then open
the screen and check its states at phone, tablet and desktop widths.

## At review

Check for components recreated instead of reused, values that bypass the
theme, and data fetched outside the typed client. Run Stryker on the
changed files that hold logic (hooks, state, formatting, validation) and
report each surviving mutant with its line.
