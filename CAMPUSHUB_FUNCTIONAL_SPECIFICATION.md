# CampusHub Functional Specification

## Review purpose

This document consolidates the verified CampusHub foundation and the new behavior agreed for the next implementation phase. It is the source of truth for reviewing what already exists, what remains, what changes, and what is intentionally deferred. The project is a fictional local Django/PostgreSQL sandbox intended for grading and real-world engineering practice. It must use synthetic accounts and invented campus content only.

The system should be designed as a serious, extensible application, but it is not yet a production deployment and must not claim production security, real campus routing, real enrollment processing, or real-time multiplayer capability.

## Product boundary

CampusHub is a campus information, communication, service-page, moderation, navigation, and personal-organization platform. It is not a replacement for an official student information system, identity provider, access-control system, emergency system, or production campus-security database.

The public website is useful even when no account, department, group, organization, or chat content has been created. The administrator creates the initial campus structure. Authorized department staff then operate the pages and services assigned to their department. Regular users do not create official departments, official groups, or formal announcement channels.

## Core hierarchy

```text
CampusHub
├── Public website
│   ├── Public announcements and news
│   ├── Departments and offices
│   ├── Programs and campus services
│   ├── Campus map and floor previews
│   └── Visitor information
├── Admin-created campus structure
│   ├── Departments / campus service pages
│   ├── Admin-created official groups
│   ├── Role/program/stakeholder membership rules
│   └── Department staff assignments
├── Department-operated services
│   ├── Department profile/service page
│   ├── Department announcements and events
│   ├── Official announcement channels
│   ├── Department-created communities
│   └── Community discussion sections/channels
├── Personal stakeholder accounts
│   ├── Profile, privacy, and activity
│   ├── Friends, requests, blocking, mute, restrict
│   ├── Private messages and public chat
│   ├── Feed, notifications, calendar, and tasks
│   └── Credit and reviewed media progression
├── Visitor experience
│   ├── Anonymous public browsing
│   ├── Optional visitor identity
│   ├── Guard-issued temporary pass
│   ├── Navigation and destination requests
│   └── Guard messaging and visit log
└── Protected operations workspace
    ├── Admin moderator workspace
    └── Vice-admin technical/co-moderation workspace
```

## What is already implemented and retained

The verified foundation includes Django 5.2, PostgreSQL configuration, migrations, fictional demo seeding, custom campus users, role checks, department records, staff assignments, official channels, communities, community channels, announcements, events, tasks, notifications, conversations, message requests, receipts, public chat, friends, privacy controls, support tickets, visitor passes, navigation requests, buildings, floor metadata, credits, reports, audit logs, admin/vice-admin operations, and a favicon.

The project has already passed the prior system check and test runs reported by the user. After the latest UI and channel changes, a fresh validation run remains required. The project should continue to preserve the PostgreSQL database and never reset user data as part of ordinary testing.

The existing glassmorphism work is retained: light-first appearance, upper navigation light/dark switch, customizable background and density preferences, translucent desktop panels, responsive layouts, loading treatment, profile cover/avatar presentation, social friend discovery, communication workspace, map planning canvas, and future-world concept screen.

## Account and role model

### Public outsider

A public outsider does not need an account. They can browse the normal website, public departments, public announcements, public programs, public services, enrollment information, and public map information. They do not receive a customizable stakeholder dashboard or credit progression.

### Student or campus stakeholder

A student or eligible stakeholder may create an account according to campus account rules. The account receives a personal dashboard based on the user’s role, program, and permissions. Personal users can maintain profiles, friends, private messages, notifications, calendars, tasks, privacy settings, and support requests.

A personal user cannot create an official department, official group, formal announcement channel, or official campus event unless the user has a separate authorized department or organization staff assignment.

### Visitor

A visitor does not automatically become a stakeholder account. A visitor may browse publicly without registration. A walk-in visitor can receive a temporary guard-issued visitor pass with a temporary ID, destination, expiration, active/inactive status, renewal status, time-in, and time-out.

A visitor workspace may include destination information, navigation requests, guard messaging, renewal requests, and visit status. The visitor dashboard is fixed and simpler than a stakeholder dashboard. Visitor-pass expiration and physical visit-log checkout are separate concepts.

### Admin

The admin is a protected moderator/operator account. Admin login is not exposed as a public signup option or discoverable public feature. Admin access is configured and controlled locally in the protected environment.

The admin can create and maintain departments and campus service pages, create official groups, define membership rules, assign department staff, suspend or archive departments, manage serious account violations, review recovery requests, manage account status, and control high-impact structures. The admin can assign random credit amounts when appropriate; the default credit balance is zero.

### Vice-admin

The vice-admin is a protected technical operations and co-moderation role. Vice-admin access is not exposed as a public user feature. Vice-admins monitor grouped activity, reports, requests, audit summaries, system operations, and moderation workloads. They have less structural authority than admins and must remain unable to use admin-only account-management operations.

The vice-admin workspace should resemble a task-manager or operations console: charts, queues, grouped activity, process summaries, reports, and actionable work rather than an unfiltered dump of raw IP addresses or sensitive user details. Raw sensitive data must be minimized and permission-protected.

## Departments and organizations

### Department service pages

A department is an admin-created entity, not a personal login account and not a personal profile. Examples include Guidance Office, Engineering, Business, Technology, and other campus offices or units.

A department service page can contain its description, contact information, announcements, events, official channels, communities, services, and public status. Users can search or browse departments as service pages. Department activity is attributed to the department context and authorized staff operator, not represented as a department user account.

### Department staff operation

The admin assigns staff accounts to departments. The assigned staff account operates the department page according to its permissions. A department staff member may publish announcements, create department events, manage permitted channels, manage permitted communities, respond to department tickets, and maintain department content.

Department staff actions must remain scoped to assigned departments. A department staff account cannot use its assignment to operate another department or change global admin structures.

### Organizations inside departments

Organizations are campus entities inside a department or program context. They are not ordinary personal accounts. Depending on the final data model, an organization may be represented as a department-owned community or a dedicated organization entity with assigned organization operators.

Organizations may create and manage their own events, announcements, communities, discussion sections, and organization channels after the department or admin grants the appropriate authority. Students can participate in organization spaces but cannot create official organization structures unless explicitly assigned an operator role.

## Groups, official channels, and communities

### Admin-created official groups

Official groups are created by admins. Examples include a College of Engineering group, program groups, faculty groups, professor groups, stakeholder groups, and role-based groups. Membership can be assigned automatically from account role, program, stakeholder category, or another approved rule.

Regular users cannot create official groups or change official membership rules.

### Official announcement channels

Official channels are formal dissemination spaces. They are associated with a department, group, or authorized organization and are used for announcements, memos, events, news, and other official information.

The department or authorized organization operates its own channels. The admin creates or authorizes the underlying department/group structure and controls high-impact permissions, but does not need to manually author every channel post. Only authorized department, organization, or group operators can publish formal content. Regular students can read, react, comment where enabled, and submit requests, but cannot publish official announcements.

An official channel may support messages addressed to everyone, a single person, a department service, or another authorized recipient. A channel message must preserve recipient and privacy rules.

### Communities and discussion channels

Communities are different from official announcement channels. A community is an organized discussion space similar to a Discord server. It can contain sections and public discussion channels. Community channels are for organized conversation, questions, collaboration, and social interaction rather than formal campus dissemination.

Community visibility, membership, moderation, and posting must follow the community’s audience rules. Department or organization operators manage their own communities where authorized. Admins retain structural oversight, suspension, and high-impact moderation authority.

## Communication behavior

### Public chat

The public channel allows eligible users to send messages to the public campus chat. Anonymous posting may be available. Anonymous identity reveal is restricted to authorized moderators, requires a reason, creates an audit record, and is scoped to the moderator session.

### Private messaging

Users can send a private message request to another user. The recipient can accept or reject the request. Messages support sent, delivered, and read states where applicable. Read receipts can be enabled or disabled by the user. Existing block, mute, and restrict controls must apply to private messages, public messages, comments, announcements, and relevant channel interactions.

### Department and office requests

A student or stakeholder who needs help can submit a request or ticket to the admin, vice-admin, department, office, or organization as appropriate. The request contains a subject, purpose, and message content. The requester can track statuses such as submitted, waiting for review, assigned, in progress, responded, resolved, rejected, or closed.

This request flow is the platform equivalent of sending an email to an office, but it remains inside the application and is auditable. A department can respond to its own requests. Admin and vice-admin can review escalated or unresolved requests.

## Feed, announcements, calendar, and tasks

The feed contains official department, group, organization, and community content that the current user is allowed to see. Users can react and comment on permitted announcements. They can copy announcement links or forward eligible announcements into private chats. Personal profiles are not publishing feeds for official campus announcements.

Calendar visibility is audience-based. Events and memos may target a department, program, role, group, organization, or broader audience. Required and optional participation must be distinct. A student may see a relevant engineering event because of program membership while another program does not receive it. A broader public event may be visible to everyone.

The personal calendar and dashboard can surface relevant events, required attendance notes, deadlines, and tasks. Dashboard tasks are personal organization items and do not turn students into official publishers.

## Profiles, privacy, and progression

Users have personal profiles with display name, program, avatar, cover, activity, presence, privacy, and connection controls. Users can make profiles private, hide activity, disable presence, restrict interaction, block users, mute content, and control read receipts.

Profile cover and avatar customization may eventually support reviewed images and videos. Video profile or cover features are progression unlocks subject to activity history, eligibility, rules, and staff review. Uploads must have file type, size, safety, and moderation checks before being displayed.

The credit system is retained as a progression/reward mechanism with a default balance of zero. Legitimate password recovery must not remove credits. Rule violations may reduce credits according to explicit policy. Positive activity may increase credits according to configured policy. Credit changes must have an actor, reason, audit record, and ledger entry.

## Account creation and recovery

Campus student and stakeholder signup may require the appropriate fictional campus ID or eligibility information. Admin-side access to sensitive account controls is not exposed on the public frontend.

Forgot-password recovery is handled through a support ticket to the admin rather than an immediate unauthenticated email reset. The admin reviews and verifies the request. If approved, the configured system sends a password-reset link. The user sets a new password and signs in again. Recovery must not reduce credits and must not expose passwords in logs or screens.

Account deactivation, reactivation, suspension, violation handling, and permanent deletion must remain separate actions with explicit permissions and audit records. Admin self-protection must prevent accidental self-deactivation through normal account management.

## Visitor and navigation behavior

The public site provides general campus information without requiring an account. Visitors can view public departments, programs, services, announcements, and map data.

A walk-in visitor may be logged by a guard and receive a temporary pass. The guard can set a destination and expiration. The pass may be renewed. The visitor can communicate with the issuing guard, request directions, request another destination, or ask the guard to forward a navigation request to an office.

Time-in and time-out belong to the physical visit log and are separate from pass expiration. Guard tools must show active, inactive, ongoing, renewed, expired, and completed states clearly.

## Map behavior

The map has two levels. The main campus map is a large clickable planning map. Selecting a building opens a building detail view with the building name, services or description, floors, notes, and available floor-plan preview images.

The map is currently beta. It should clearly state that complete routing, verified coordinates, and 3D navigation are not active. Only approved fictional demo locations should be used until real data is authorized.

## Dashboard behavior

Stakeholder dashboards vary by role. The default campus-user dashboard is a desktop-like workspace with a sliding or docked panel. Users may eventually choose whether the panel appears on the left, right, top, or bottom, and may arrange widgets such as calendar, tasks, events, messages, feed, notifications, joined channels, and communities.

The dashboard can be customized without bypassing permissions. A student cannot add admin tools. Department staff can see assigned department tools. Visitors receive a fixed visitor workspace instead of the customizable stakeholder dashboard. Public outsiders receive the normal website view.

The current implementation already supports dashboard panel preferences, appearance preferences, and a glass desktop direction. Movable/resizable panel behavior is a later interaction enhancement, not a reason to expose unauthorized features.

## Open-world and 3D scope

The school map and 3D/open-world experience remain under construction. The current product should show a clear beta or under-construction screen and return users to the appropriate dashboard or map.

A future public test world may check device/network capability before entry. It may use a flat bounded plane, random polygon characters, display names above characters, movement, simple navigation, and short text bubbles with a character limit. Voice chat is optional and must not be implied to be active until transport, consent, moderation, mute, block, report, and safety controls exist.

## Responsive visual system

Desktop users receive the full glassmorphism treatment: translucent layered panels, smooth sliders, dock/sidebar workspace behavior, larger information density, animated loading treatment, and broader navigation.

Mobile users receive a simplified responsive layout: stacked cards, compact navigation, touch-friendly controls, reduced motion, readable text, and no requirement to manipulate a desktop-style freeform workspace. The same permissions and functional behavior apply on both device classes.

The loading screen must be short, accessible, and non-blocking. It must not prevent navigation or trap keyboard users. Reduced-motion preferences should disable unnecessary transitions.

## Performance and load expectations

The initial sandbox should remain server-rendered and simple, but the design should avoid obvious scaling problems. Use pagination for feeds, messages, reports, audit logs, and directories where collections can grow. Use `select_related` and `prefetch_related` for page collections. Avoid loading every conversation, message, channel, or audit record on one request.

Keep media URLs and uploads bounded. Do not load large background videos for every mobile user. Use lazy loading for images and previews. Keep background effects CSS-based where possible. Separate future real-time services from the normal request/response application so WebSockets, voice, and multiplayer do not block ordinary public pages.

PostgreSQL remains the runtime database. SQLite testing is a fast isolated regression safety net; PostgreSQL testing validates the real database behavior. Both test configurations should be run sequentially before a release checkpoint.

## Protected operations workspace

The admin and vice-admin consoles remain backend/moderator workspaces and are not advertised as public login options. Admin sees high-authority structure and account controls. Vice-admin sees grouped operations, charts, queues, reports, and monitoring tasks with less structural authority. The UI should be task-manager-like and should summarize activity rather than expose unnecessary raw personal or network details.

Every high-impact action must have a server-side role check. Hiding a link is not authorization. Sensitive actions require clear confirmation text, actor attribution, reason capture where appropriate, and audit records.

## What changes from the earlier plan

The earlier generic idea that an admin might manually create every department channel is refined. The admin creates the department, group, organization authorization, and staff assignments. The department or authorized organization staff creates and operates its own channels, communities, announcements, and events within that scope.

The earlier idea of treating departments like account pages is also refined. Departments are service entities and public pages, not personal users. Personal profiles belong to human campus accounts. Department posts are official content and personal user accounts do not publish them.

The earlier visitor model is retained but clarified. Public outsiders do not need accounts. Walk-in visitors may use temporary guard-issued identity and navigation tools, with pass expiration separate from physical check-out.

The credit system remains active, but legitimate password recovery does not reduce credit. Credit behavior is policy-driven and auditable.

## Implementation order

1. Finish and validate the current glass desktop, responsive, profile, friends, messages, map, and department-service UI.
2. Complete department-owned channel and community behavior, including channel-specific views, audience rules, request tracking, and notifications.
3. Complete organization entities or formalize organization-as-community behavior, then add organization event and announcement permissions.
4. Refine visitor dashboard, guard messaging, pass renewal, and map/floor preview behavior.
5. Improve stakeholder dashboard docking, placement, widgets, and role-specific layouts.
6. Add reviewed profile/cover media only after storage and moderation rules are approved.
7. Run the full system check, isolated suite, PostgreSQL suite, and manual role walkthrough.
8. Treat real-time networking, open-world movement, and voice as a separate future phase.

## Definition of done for this project phase

The project phase is complete when the public website, personal stakeholder workflows, department service pages, department-operated channels and communities, admin/vice-admin protected workspaces, visitor workflows, map/floor previews, glass desktop/mobile UI, and permission boundaries are implemented and tested using fictional data.

Real production deployment, real enrollment data, real security identity verification, real route computation, multiplayer networking, and voice transport remain future engineering work and must be labeled as such.
