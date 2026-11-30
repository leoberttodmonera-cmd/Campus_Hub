# CampusHub — Next-Phase Implementation Checklist

This guide tracks the remaining work for the fictional local Django/PostgreSQL demo. It is an implementation guide, not a production-readiness certification. Use synthetic demo accounts and invented content only.

## Why two test configurations exist

The isolated test configuration uses SQLite, normally in memory. It is useful for fast, repeatable regression tests that do not touch the normal PostgreSQL database. It catches Django view, form, permission, template-context, and model behavior quickly.

The normal test command uses the project’s PostgreSQL settings. Django creates a temporary PostgreSQL test database, applies migrations, runs the tests against PostgreSQL, and destroys that temporary database afterward. It verifies PostgreSQL-specific behavior such as database types, constraints, indexes, JSON fields, transactions, and connection configuration.

Both matter because SQLite is convenient for fast regression coverage, while PostgreSQL is the database the application actually uses.

## Completed foundation

- [x] PostgreSQL 18.7 connection and dedicated `campus_hub` role
- [x] Migrations and fictional demo seed process
- [x] Django system check and previously verified test suites
- [x] Role-scoped admin, vice-admin, department staff, guard, visitor, and student workflows
- [x] Department lifecycle and staff assignments
- [x] Admin-only account-management boundary
- [x] Reports, audit-log filters/redaction, credits, visitor, and map administration
- [x] Light-first glass shell and upper-navigation light/dark mode toggle
- [x] Background presets and interface-density preferences
- [x] Glass profile, avatar/cover presentation, friend suggestions, and profile cards
- [x] Glass messaging, public-chat, map, and future-world presentation layers

## Current implementation pass

- [ ] Verify all edited templates render under Django
- [ ] Verify shared navigation and mode toggle on public and authenticated pages
- [ ] Verify light mode, dark mode, blue/pink/yellow accents, and background presets
- [ ] Verify profile cover/avatar fallback and privacy behavior
- [ ] Verify friend search, suggestions, add, accept, reject, remove, and profile links
- [ ] Verify private-message request, acceptance, sending, receipts, and controls
- [ ] Verify public chat, anonymous posting, moderation reveal, and audit reason
- [ ] Verify responsive layout at desktop, tablet, and phone widths
- [ ] Verify keyboard navigation, visible focus, labels, and empty states

## Channel and communication phase

### Department-service boundary

An administrator creates the `Department` record and controls its lifecycle. The department is a public/service page, not a login account and not a personal profile. Assigned department-staff users operate the page through server-side assignments and permissions. Those staff users can publish department announcements and, where permitted, manage the department’s official channels and communities. Visitors and students discover the department through the directory and service page; they do not treat the department as a person.

- [x] Department directory describes service pages rather than personal accounts
- [x] Department page presents staff-managed announcements, official channels, and public communities
- [x] Department staff controls remain separate from personal profile controls
- [ ] Add channel-specific conversations and unread state without turning departments into user accounts

- [ ] Add a user-facing official-channel browser
- [ ] Add a public-community and community-channel browser
- [ ] Add channel descriptions, department labels, audience labels, and active/inactive states
- [ ] Add channel-specific announcement/feed filtering
- [ ] Add channel unread counts and notification preferences
- [ ] Add channel membership rules for public, role, program, and group audiences
- [ ] Add channel conversation creation using the existing `Conversation` relations
- [ ] Add channel-level moderation and reporting states
- [ ] Add regression tests for channel visibility and audience boundaries

## Profile and social phase

- [ ] Improve profile editing layout and previews
- [ ] Add safe local media upload support only if storage requirements are approved
- [ ] Add image type/size validation and safe fallback behavior
- [ ] Add live friend search endpoint with bounded pagination
- [ ] Add mutual-friend and program/department suggestion rules
- [ ] Add online indicator behavior that respects `show_presence`
- [ ] Add social notification and privacy regression tests

## Map and navigation phase

- [ ] Improve map editor empty states and building/floor metadata presentation
- [ ] Add verified demo route metadata only; do not invent real campus routing
- [ ] Add navigation-request status timeline
- [ ] Add route preview UI connected to approved map data
- [ ] Add map accessibility labels and keyboard-visible pins
- [ ] Add regression tests for visitor navigation permissions and status changes

## Future network phase

- [ ] Define real-time architecture before adding WebSockets
- [ ] Define presence, room membership, and reconnect behavior
- [ ] Define moderation and abuse-reporting behavior for live rooms
- [ ] Define voice consent, mute, block, and room controls
- [ ] Define test-network boundaries and local-only environment variables
- [ ] Build shape-based world prototype from approved map metadata
- [ ] Add multiplayer only after the data and moderation model is stable
- [ ] Keep voice and multiplayer clearly marked unavailable until implemented

## Final verification phase

- [ ] Run `manage.py check`
- [ ] Run isolated SQLite suite
- [ ] Run PostgreSQL-backed suite
- [ ] Confirm temporary test database cleanup
- [ ] Complete public, student, staff, guard, visitor, vice-admin, and admin walkthroughs
- [ ] Review mobile and desktop layouts
- [ ] Review keyboard and focus behavior
- [ ] Review browser console for application errors
- [ ] Confirm `.env` remains private
- [ ] Confirm no real personal, campus, or security data is present
- [ ] Update the completion checklist and roadmap with final results

## Definition of completion for the current demo

The current demo phase is complete when the glass UI, social surfaces, communication surfaces, admin/vice-admin workflows, and map/future-world presentation pass validation and manual review. Real-time multiplayer, voice, verified route computation, and production deployment remain separate future phases.
