# Front end: Angular

Angular changes with every major version. Use the current stable release and
its own guidance: where the Angular command-line tool's assistant server
(`ng mcp`) is available, consult its best-practices tool before generating
code, and prefer it to remembered conventions.

## Conventions

- TypeScript strict mode and Angular strict templates.
- Standalone components only. No NgModules in new code.
- State in signals: `signal`, `computed`, `input`, `output`, `model`. Use
  RxJS for streams and events, converted to signals at the component edge.
- Built-in control flow (`@if`, `@for`, `@switch`); no structural directive
  equivalents in new templates.
- Zoneless change detection and `OnPush` semantics.
- Dependencies through `inject()`.
- Lazy-load every feature route.
- Server data goes through one typed client generated from the back end's
  schema, wrapped in services. Components never call `HttpClient` directly.
- Every data-driven screen implements its empty, loading and error states.

## Forms

- One forms approach for the whole application, recorded as a decision at
  the skeleton stage: signal forms if the project's Angular version ships
  them as stable, otherwise typed reactive forms.
- No template-driven forms for business data.
- Validation rules live beside the form model, not in templates. Each rule
  that mirrors a business rule cites it by identifier.
- Each field shows its error next to the field, and the form announces
  errors to assistive technology.
- A form never loses what the user typed on a failed submit.

## Design system

- One component library, chosen at setup or by the skeleton stage and recorded as a
  decision (for example Angular Material with the CDK, or the
  organisation's own library).
- Theme through the library's tokens and CSS custom properties, defined in
  one theme folder. No colour, spacing or type size literal in a component
  style.
- Shared components live in `shared/ui`; look there before creating one.

## Structure

```
frontend/
  src/app/
    core/           app-wide singletons: auth, http interceptors, config
    shared/
      ui/           shared presentational components
      util/         pure helpers
    features/
      <feature>/
        pages/      routed components
        components/ feature-local components
        data/       services and state for this feature
        <feature>.routes.ts
    api/            typed client generated from the back-end schema
    theme/          tokens; the only place colours and spacing live
  e2e/
```

Dependency direction: `features` may import `shared`, `core` and `api`;
`shared` imports nothing from `features` or `core`; a feature never imports
another feature.

## Documentation

Every exported function, service, component, directive, pipe and type has
a JSDoc block: what it is for, each parameter, input or output, what it
returns, what it throws, so that a caller need not open it. Add an
`@example` where the use is not self-evident.

## Running it

The development server takes its port and the back end's address from the
environment, so each git worktree runs its own instance. After exercising
a screen, read the browser console through the end-to-end tool: an error
there is a finding even when the screen looks right.

## Checks

| Check                          | Tool                                   | Required from | Needs network |
|--------------------------------|----------------------------------------|---------------|---------------|
| Types and templates            | `ng build` with strict options         | standard      | no |
| Lint                           | angular-eslint                         | standard      | no |
| Dependency direction           | ESLint import boundaries               | standard      | no |
| No raw colours or spacing      | Stylelint rule on style values         | standard      | no |
| Unit and component tests       | the CLI's default test runner          | standard      | no |
| End to end                     | Playwright                             | standard      | no |
| Accessibility                  | axe inside the Playwright tests        | standard      | no |
| Dependency audit               | `npm audit`, lock file committed       | standard      | yes |
| Documented public members | ESLint JSDoc rules, as errors, on every exported function, class, hook, component and type: `require-jsdoc` (public only), `require-description`, `require-param`, `require-param-description`, `require-returns`, `require-returns-description`, `require-throws` | standard | no |
| Full JSDoc | the same rules on functions and classes that are not exported | regulated | no |
| Bundle budgets                 | `budgets` in `angular.json`, as errors | regulated     | no |
| Mutation score, changed files | Stryker on the files the change touches, against the threshold set at skeleton | regulated | no |

## At screens

Draw only what the chosen library offers, in its look and spacing. Name the
component in a comment before each use (`<!-- mat-table -->`), so that the builder
takes the real one. For a component the library lacks, say so to the user.

## At skeleton

Generate the workspace with the CLI's strict defaults. Create the structure
above, the theme folder, one lazy-loaded feature with one page and its three
states, one form with one validated field, and one test at each level.
Record the forms approach and the component library as decisions. Prove the
dependency-direction rule and the raw-colour rule by breaking each once.

## At build

For a task with a screen: build from `shared/ui` first, then open the screen
and check its states at phone, tablet and desktop widths. For a form: check
keyboard order, error announcement and that a failed submit keeps the input.

## At review

Check for NgModules or structural directives in new code, state held
outside signals without reason, cross-feature imports, `HttpClient` used in
components, and form rules written in templates. Run Stryker on the
changed files that hold logic (services, signals, validators, pipes) and
report each surviving mutant with its line.
