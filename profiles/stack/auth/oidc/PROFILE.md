# Authentication: OpenID Connect

## Conventions

- The application never stores or sees passwords. Sign-in is the
  authorization code flow with PKCE against the identity provider.
- The back end validates every token: signature against the provider's
  published keys, issuer, audience and expiry. A token that fails any check
  is rejected.
- Authentication says who the user is. Authorisation is the application's
  own job: roles and permissions are checked in the back end on every
  request, for the specific record being touched.
- Access is denied by default. An endpoint with no explicit rule is closed.
- Tokens are kept out of browser storage that scripts can read.
- Roles come from provider claims mapped in one place to the roles named in
  the domain's actors file.

## Checks

| Check                                  | Tool                    | Required from | Needs network |
|----------------------------------------|-------------------------|---------------|---------------|
| Every endpoint rejects a missing token | API test over all routes | standard     | no |
| Rejects expired, wrong-audience, badly signed tokens | API tests | standard     | no |
| Each role can do only what the spec allows | one test per role per protected action | standard | no |
| A user cannot reach another user's record | API tests            | standard      | no |
| Sign-in, sign-out and failures logged  | log test                | regulated     | no |
| Session lifetime and re-authentication | tests of the spec's rule | regulated    | no |

## At skeleton

Wire the flow against a local test identity provider. One protected
endpoint, the test that walks every route without a token, and one test per
token failure.

## At spec

For every action, name the roles allowed to perform it and on which
records.

## At review

Check for endpoints with no permission rule, checks done only in the front
end, and permission checks that test the role but not the record.
