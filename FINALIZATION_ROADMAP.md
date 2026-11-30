# Campus Hub — Finalization Roadmap

## Purpose

This document is the review plan for completing the local Campus Hub Django/PostgreSQL demo. It describes the remaining implementation work, verification sequence, deferred scope, and completion criteria. The project remains a fictional local demo and must not receive real student, staff, visitor, enrollment, password, or identification data.

## Current status (2026-11-30)

The passing-test, PostgreSQL, and browser claims in the historical snapshot below are not current validation. The latest user-provided output before the channel repair showed a Django URL import error for two missing channel handlers; no tests ran. The Safe fallback now contains the handlers, access checks, corrected channel links, and regression tests, but these changes still need `manage.py check` and test runs from VS Code. No migration or application-database operation was performed, and no local preview is currently running.

## Historical validation snapshot (previous session)

The project is running against PostgreSQL 18.7 using the dedicated `campus_hub_django` database and the `campus_hub` application role. The database is owned by `campus_hub`, accepts connections, migrations have completed, and fictional demo accounts have been seeded.

`manage.py check` passed with no Django system-check issues. The completed isolated SQLite suite passed all 45 tests, including appearance customization, and the PostgreSQL-backed test suite also passed. The PostgreSQL-backed development server started successfully, and the browser smoke test reached the homepage, authentication, dashboard, settings, notifications, messages, calendar, feed, public chat, friends, privacy controls, support, map, 3D placeholder, departments, and staff-console routes. No application JavaScript errors were observed in the browser console.

The browser log contained harmless requests for `/favicon.ico` and Chrome DevTools metadata. These can be cleaned up during UI polish but are not base-system failures.

## Completed in the current implementation pass

The operations workspace was consolidated into clearer summary, review-queue, campus-structure, and map/access sections. Admin and vice-admin users now receive richer operational counts and explicit empty states for support and moderation queues. Vice-admins can manage department lifecycle and department staff assignments, while admin-only account management remains restricted by direct server-side URL checks. The read-only audit log now supports filtering by action, record type, and staff actor while continuing to redact target identities, reasons, and structured details. A lightweight SVG favicon was also added to the shared layout.

Regression tests were added for vice-admin department access, admin-only account restrictions, empty operations-queue states, and appearance preference persistence. The user completed the prior system check and configured test runs successfully. The current glass UI pass changed shared templates, stylesheet, JavaScript, and friendship context, so those checks must be rerun after this pass.

The final visual pass is now implemented. Authenticated users can save a background preset (`aurora`, `midnight`, `pearl`, or `plain`) and interface density (`comfortable` or `compact`) in the existing `dashboard_preferences` JSON field, so no migration is required. The shared shell exposes those choices as data attributes, and the stylesheet uses them for layered glass surfaces, blurred panels, gradient orbs, borders, shadows, and responsive settings layout. Existing notification-category and unrelated dashboard preferences are preserved.

The subsequent glass desktop pass is also implemented: light mode is the default, an upper-navigation mode switch is available without opening settings, profiles expose glass cover/avatar presentation, Friends includes demo-account suggestions and profile cards, Messages and conversations use a desktop communication workspace, the map uses a planning canvas, and the 3D placeholder now presents the future shape-based world, test-network, navigation, and optional voice roadmap. These are UI layers; real-time multiplayer, WebSockets, voice transport, and route computation remain future engineering phases.

## Remaining validation and future-phase work

### 1. Administrative console review

The admin and vice-admin console implementation is complete. Review it visually as the primary operations workspace after the latest glass stylesheet pass. The available functions are grouped to distinguish admin-only actions from shared operations actions.

The console should present clear groups for operations metrics, eligibility review, account management, departments, staff assignment, groups, official channels, communities, reports, audit logs, credits, video-avatar review, building/map management, and visitor operations. Each group should have an intentional empty state when no records exist.

This work includes correcting broken or ambiguous links, adding summary counts where useful, improving labels, and ensuring that destructive or high-impact actions have clear confirmation text.

### 2. Department administration review

Department creation, editing, lifecycle state, visibility, staff assignment, and department-scoped content permissions are implemented. Confirm them during the final browser walkthrough using fictional demo departments only.

Confirm that department staff can only manage departments to which they are assigned, and only when the assignment grants the relevant permission. Confirm that inactive departments do not incorrectly appear in public content or active staff workflows.

### 3. Vice-admin permission verification

The vice-admin permission boundary is implemented and covered by regression tests. Perform the final direct-URL walkthrough to confirm approved operational, moderation, reporting, eligibility, content, map, and credit tasks remain available while admin-only account management remains forbidden.

The review must cover direct URL access, not only navigation visibility. A hidden link is not a permission boundary; the server-side response must enforce the restriction.

### 4. Admin account and recovery review

Account listing, account activation/deactivation, credit adjustments, password-reset completion, eligibility review, and audit records are implemented. Perform the final walkthrough; passwords must never be displayed or logged, and admin self-protection must remain intact.

Real email recovery remains outside the local demo scope. The current recovery process is a staff-reviewed local workflow.

### 5. Operations, reports, and audit review

The operations metrics presentation, report queue, report review, anonymous identity reveal workflow, and audit-log browser are implemented. Final review must keep identity reveals reasoned, audited, and scoped to the authorized moderator session.

Sensitive audit fields should remain redacted from ordinary list views. Filters and pagination should remain read-only.

### 6. Credits and policy management

Review credit policy creation and editing, daily limits, ledger entries, appeals, and reversal behavior. Confirm that every staff adjustment has an actor, reason, audit record, and ledger entry. Review edge cases such as zero values, negative balances, duplicate appeals, and disabled policies.

### 7. Buildings, floor plans, and visitor operations

Review building and floor-plan metadata editing, public map empty states, visitor passes, time-in/time-out validation, navigation requests, and staff replies. Keep the map honest when no approved campus data exists.

Floor-plan images, actual route guidance, real campus coordinates, and real visitor credentialing remain out of scope until approved data and a separate privacy/security plan exist.

### 8. UI and accessibility polish

After administrative workflows are stable, perform a final visual pass across public, student, staff, vice-admin, and admin pages. The pass should cover responsive layout, form spacing, validation errors, empty states, action feedback, keyboard navigation, visible focus states, contrast across blue/pink/yellow themes, loading behavior, and the grouped navigation.

Add a favicon or equivalent browser icon to remove the harmless `/favicon.ico` request. This is cosmetic and should not delay functional work.

## Verification sequence

The implementation should be completed in small slices. After each slice, run the focused tests and then the full suite. Do not reset the application database.

1. Inspect the relevant view, form, template, URL, model, and existing tests. **Complete for the current slice.**
2. Implement the smallest complete workflow improvement. **Complete for the current slice.**
3. Add or update regression tests for permissions and important state changes. **Complete for the current slice.**
4. Run `manage.py check`.
5. Run the isolated suite plus the appearance regression test; **older notes report 45 passes, but rerun after the channel repair before treating this as complete.**
6. Run the PostgreSQL-backed suite when the local database is available. **Older notes report a pass, but rerun and inspect temporary test-database cleanup before treating this as complete.**
7. Manually walk through the changed workflow with the appropriate demo account.
8. Update `PROJECT_COMPLETION_CHECKLIST.md` and this roadmap when a phase is verified.

## Work that can be completed independently

The project-side implementation can be completed without additional PostgreSQL knowledge from the user. This includes template and CSS work, Django view and form work, permission checks, test coverage, error handling, empty states, documentation, and local PostgreSQL test commands.

The user only needs to participate when a local credential, pgAdmin action, approved campus dataset, or production decision is required. PostgreSQL passwords should not be sent in chat.

## Intentionally deferred features

These features are not required for completion of the local fictional demo:

- Permanent account deletion
- Real student-ID or government-ID validation
- Real email delivery and email recovery
- Media or video-avatar file uploads
- Activity-duration-based avatar unlocking
- Movable and resizable dashboard panels
- Required-event enforcement and scheduled reminders
- Floor-plan image storage and verified route computation
- Real campus facts, buildings, coordinates, or access-control data
- Production deployment, monitoring, backups, and operational recovery
- 3D campus, open-world movement, voice, or game-like campus simulation

## Definition of done for the local demo

The project is complete as a local demo when:

- PostgreSQL setup remains reproducible from the README.
- The database connection, migrations, and demo seed process work.
- Django system checks pass.
- The full current test suite passes.
- Public, student, department staff, guard, vice-admin, and admin workflows have been manually walked through.
- Direct URL permission checks pass for each role boundary.
- Administrative empty states and action feedback are understandable.
- The final UI works at desktop and mobile widths and is keyboard navigable.
- The checklist and documentation match the actual implementation.
- Deferred features are clearly labeled rather than presented as complete.
- No real personal or campus-security data is required or stored.

## Recommended implementation order

The recommended order is: administrative console structure, department administration, vice-admin permissions, account and recovery review, operations/report/audit review, credits, map and visitor operations, then final UI/accessibility polish. This order fixes the highest-value management workflows first and avoids spending time polishing screens whose permissions or data behavior may still change.
