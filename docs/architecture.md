# Architecture overview

Campus Hub is a single Django application. Django serves public pages and signed-in workspaces with server-rendered templates. PostgreSQL is the default relational database; Django migrations define the schema. Static CSS contains separate public and signed-in theme tokens, while a small JavaScript file handles navigation and loading polish.

## Request boundaries

`hub/views.py` owns page workflows and server-side access checks. `hub/forms.py` limits selectable records and validates user input. `hub/models.py` contains campus accounts, departments, announcements, events, conversations, tickets, visitor passes, logs, credits, and audit data. `hub/tests.py` covers representative permissions and lifecycle rules.

Public visitors may browse public content without creating an account. Stakeholder pages require a signed-in user. Staff routes check the server-side role on every request; administrative changes are not secured by hiding links alone. Audience rules are enforced in the feed/event query helpers.

## Theme behavior

Unauthenticated requests render with `data-surface="public"`, which forces a white visitor site. Authenticated requests render with `data-surface="campus"` and the user's saved theme value (`blue`, `pink`, or `yellow`). Mobile uses a compact collapsible navigation and stacked cards.

## Staged scope

The first build is a runnable foundation, not the full social/campus feature set. See `IMPLEMENTATION_CHECKLIST.md` for verified current scope and `TODO.md` for later workflows. Production services, email, media review, actual identity verification, high availability, and operational security are not included.
