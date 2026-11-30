# Campus Hub — Project Completion Checklist

This checklist tracks the local Django/PostgreSQL demo. It is not a production-security certification. Use fictional demo data only.

## Verified already

- [x] Django system check passed: `manage.py check`
- [x] Isolated SQLite test suite passed: **45 tests**, including appearance customization
- [x] Test database was created and destroyed successfully
- [x] Django 5.2 project and custom user model are present
- [x] PostgreSQL configuration is present and points to the dedicated `campus_hub_django` database
- [x] Demo seed command and fictional demo accounts are documented
- [x] Core role checks and staff-scope tests passed
- [x] Recent UI cleanup completed: grouped navigation, skip link, responsive menu, dashboard summary
- [x] Admin/vice-admin console reorganized into operational sections and summary metrics
- [x] Vice-admin department lifecycle and staff-assignment access added with admin-only account boundary preserved
- [x] Favicon added to the shared layout
- [x] Glassmorphism desktop shell with aurora, midnight, pearl, and plain background presets
- [x] Persisted interface-density preference added without a database migration
- [x] Settings page reorganized into appearance, privacy, and notification groups

## Phase 1 — Confirm PostgreSQL in pgAdmin

- [x] Open pgAdmin and connect to the local PostgreSQL 18 server
- [x] Confirm the `campus_hub_django` database exists
- [x] Confirm the `campus_hub` login/role exists
- [x] Run a read-only connection query against `campus_hub_django`
- [x] Confirm `campus_hub_django` is owned by `campus_hub` and allows connections
- [x] Confirm the `.env` database URL uses `campus_hub`, localhost, port 5432, and `campus_hub_django`
- [ ] Run a safe connection check from Django
- [x] Run a safe connection check from Django with `migrate --plan`
- [x] Run migrations against PostgreSQL
- [x] Seed fictional demo accounts

## Phase 2 — Verify the PostgreSQL-backed application

- [x] Run `manage.py check` using the normal PostgreSQL settings
- [ ] Run the PostgreSQL-backed `hub` test suite
- [ ] Confirm the temporary PostgreSQL test database is removed afterward
- [x] Start the local server against PostgreSQL
- [x] Confirm the public homepage loads
- [x] Confirm login works with a seeded demo account
- [x] Smoke-test public, student, messaging, calendar, map, chat, friends, privacy, support, and staff-console routes; all tested application routes returned HTTP 200
- [x] Confirm no application JavaScript errors were observed in the browser console

Note: `/favicon.ico` and `/.well-known/appspecific/com.chrome.devtools.json` returned 404 during the smoke test. These are browser asset/DevTools requests and do not indicate a Campus Hub route failure.

## Phase 3 — Manual role walkthrough

### Public and student

- [ ] Homepage and empty states
- [ ] Department directory
- [ ] Sign in and sign out
- [ ] Student dashboard
- [x] Theme, profile, and appearance settings
- [x] Notification preferences
- [ ] Feed and comments
- [ ] Calendar and RSVP
- [ ] Personal tasks
- [ ] Friends and privacy controls
- [ ] Private message request and conversation
- [ ] Support ticket creation

### Department staff

- [ ] Staff console opens
- [ ] Only assigned department data is visible
- [ ] Department event creation/editing
- [ ] Announcement publishing/editing
- [ ] Department ticket queue
- [ ] Community permissions

### Guard and visitor workflows

- [ ] Guard workspace
- [ ] Visitor pass creation or review
- [ ] Time-in and time-out validation
- [ ] Navigation request handling
- [ ] Guard cannot access admin-only tools

### Vice-admin and admin workflows

- [x] Operations dashboard structure and activity metrics
- [x] Activity metrics
- [x] Eligibility review
- [x] Account management
- [x] Department lifecycle management
- [x] Staff assignment
- [x] Group and channel management
- [x] Credit policy and appeals
- [x] Reports and audit logs
- [x] Building/floor-plan metadata editing

## Phase 4 — UI and accessibility review

- [ ] Test mobile layout at phone width after appearance pass
- [ ] Test keyboard-only navigation
- [ ] Check focus indicators and skip link
- [ ] Check validation errors on forms
- [ ] Check blue, pink, and yellow themes for contrast
- [ ] Check empty states and long text wrapping
- [ ] Check navigation dropdown behavior
- [ ] Check loading treatment does not block interaction
- [x] Add a favicon to the shared document shell

## Phase 5 — Final documentation and cleanup

- [x] Update implementation and finalization documentation after PostgreSQL verification
- [ ] Keep `.env` private and never commit passwords
- [ ] Confirm no real personal data is present
- [ ] Document the exact local startup commands
- [ ] Document known deferred features
- [ ] Create a backup of the project source and database only if desired

## Intentionally deferred

These are not required to finish the local fictional demo unless the project scope changes:

- Permanent account deletion
- Real student-ID verification
- Real email delivery and email recovery
- Media/video-avatar uploads
- Activity-duration avatar unlocking
- Movable/resizable dashboard panels
- Required-event enforcement and reminders
- Floor-plan image upload and real routing
- Real campus facts and production map data
- 3D campus, open-world movement, and voice features
- Production deployment and real student/staff data

## Current definition of done

The local demo is considered complete when Phase 1 through Phase 3 pass, the UI/accessibility review has no blocking issue, the documentation is current, and all deferred features are explicitly accepted as out of scope.
