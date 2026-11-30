# Campus Hub — staged feature checklist

This checklist describes the current Django implementation, not a production/security certification. The latest user-provided PostgreSQL run passed 38 `hub` tests in 223.459 seconds, with no Django system-check issues, and destroyed the temporary `test_campus_hub_django` database. That run predates per-category notification preferences/private-message alerts, department-scoped event editing, and admin/vice-admin activity metrics. Those additions and three new regression tests are unverified; the current suite is expected to contain 41 tests and must be rerun. This is a fictional local demo: never enter real student, staff, visitor, password, or enrollment data.

## A. Public site and visual experience
- [x] Public access, empty states, signed-in themes, responsive navigation, and the non-blocking loading treatment exist.
- [ ] Add only accurate campus-specific public information supplied/approved by the user.

## B. Accounts, roles, profile, and settings
- [x] Student-only signup, seeded synthetic accounts, sign-in/out, role provisioning, eligibility review, account access gate, self-deactivation/reactivation, admin account management, profile privacy, presence/activity controls, and dashboard panel show/hide preferences exist.
- [x] Admin recovery-ticket completion can set a replacement password without logging it; video-avatar requests require staff approval.
- [ ] Permanent account deletion, real ID verification, media uploads, and activity-duration-based avatar unlock remain outside the current demo scope.
- [ ] Movable/resizable dashboard layout remains practical future work.

## C. Departments, groups, announcements, and calendar
- [x] Admin department lifecycle and staff assignment; groups/membership; official channels; scoped communities/sections; authorized publishing; audience filtering; announcement details and copy-link controls are implemented.
- [x] Event details, RSVP choices, month/feed-date browsing, and personal task CRUD exist.
- [x] Audience-checked forward-to-chat and permission-checked announcement editing with audit logging are implemented and covered by the 38-test pass.
- [x] Department-scoped event editing with audit logging, attendee update notices, and explicit required/optional RSVP guidance is implemented but unverified.
- [ ] Required-event attendance is still informational; enforcement rules have not been defined. Broader content moderation and reminders remain.

## D. Messaging, friendships, notifications, and moderation
- [x] Private message requests require acceptance; friendship requests and block/mute/restrict management exist; read receipts respect user preference.
- [x] Feed/comment/public chat filtering and role-aware profile privacy are present.
- [x] Notifications support read-all, preferences, quiet hours, and individual mark-read; the current notification and social-moderation tests passed in the 38-test run.
- [x] Admin/vice-admin can reveal an anonymous public-chat author only after entering an audit reason; the reveal is recorded and session-scoped to the moderator. Peers continue to see “Anonymous member.”
- [x] Per-category preferences and private-message request/message alerts are implemented; the new preference/message tests are unverified. External delivery is not implemented.

## E. Support, recovery, credits, and staff operations
- [x] Department/general/recovery tickets, scoped staff queues/replies, admin password reset, credit ledger/policies/appeals, and report review exist.
- [x] A read-only, filtered, paginated audit-log browser is available to admin/vice-admin; role/redaction and audited-action regressions passed.
- [x] Admin/vice-admin receive a seven-day aggregate audit/report activity chart; its new test is unverified.
- [ ] A local simulated email outbox and broader lower-authority permission review remain.

## F. Visitors and campus map
- [x] Synthetic visitor passes, time-in/time-out, self-service renewal/revocation, navigation request/history/replies, building editing, and floor-plan metadata exist.
- [ ] Floor-plan image upload/storage and actual verified room routing require approved assets and location information.
- [ ] Keep 3D campus, open-world, and voice features under construction as requested.

## G. Quality and deployment boundaries
- [x] PostgreSQL remains the default database; additive migration `hub.0002` is applied; the user-provided `manage.py check` and 38-test run passed before the latest edits.
- [ ] Rerun `manage.py test hub --verbosity 2` for the current 41-test suite and address any regressions; the newest additions have not yet been verified.
- [x] Django created and destroyed the separate `test_campus_hub_django` test database; no application database configuration/data changes were part of the recent implementation.
- [ ] Broader manual browser/device, accessibility, concurrency, and security reviews remain. Do not deploy or enter real personal data without a separate security/privacy review and operational plan.
