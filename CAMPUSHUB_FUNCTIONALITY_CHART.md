# CampusHub Functionality Chart

This chart translates the functional specification into a visual implementation guide. It separates what exists now, what the target system should do, and what must change to reach that target.

## 1. System architecture at a glance

```mermaid
flowchart TD
    Public[Public website] --> Info[Public departments, programs, news, services]
    Public --> Map[Campus map and floor previews]
    Public --> Visitor[Visitor information]

    Admin[Protected Admin workspace] --> Departments[Create and control departments]
    Admin --> Groups[Create official groups and membership rules]
    Admin --> Staff[Assign department and organization operators]
    Admin --> Recovery[Review recovery and serious violations]

    Departments --> DeptPage[Department service page]
    Staff --> DeptPage
    DeptPage --> Official[Official channels]
    DeptPage --> DeptEvents[Department events and announcements]
    DeptPage --> Communities[Department communities]

    Org[Authorized organization operators] --> OrgServices[Organization events, announcements, channels, communities]
    Groups --> Org

    Stakeholder[Student or campus stakeholder account] --> Profile[Personal profile and privacy]
    Stakeholder --> Social[Friends and private messages]
    Stakeholder --> Feed[Feed, reactions, comments, forwarding]
    Stakeholder --> Calendar[Audience-based calendar and tasks]
    Stakeholder --> Requests[Requests and support tickets]

    Visitor --> Guard[Guard-issued temporary pass]
    Guard --> Navigation[Navigation requests and guard messaging]

    Vice[Protected Vice-admin workspace] --> Monitoring[Grouped activity, charts, reports, audit review]
    Vice --> Moderation[Co-moderation and operational queues]
```

## 2. Main functionality comparison

| Area | What exists now | Proposed target behavior | What needs to change | Priority |
|---|---|---|---|---|
| Public website | Public home, departments, feed/calendar content, map, sign-in/signup | Public site works without an account and exposes only public campus information | Finish visual consistency and public empty states; keep public/private boundaries explicit | High |
| Departments | Admin-created `Department` records, lifecycle, public pages, staff assignments | Department is a service page, never a personal account; assigned staff operate it | Department service-page UI is started; add service status, channel links, organization areas, and staff-scoped controls | High |
| Organizations | Community/group primitives exist; organization entity is not yet formalized | Organizations belong inside a department/program context and can create their own events, announcements, channels, and communities when authorized | Decide whether organization is a dedicated model or a department-owned community with operator assignments; then add permissions | High |
| Official groups | Admin can create groups and membership records | Admin-only official groups for programs, courses, faculty, stakeholders, and roles; membership can be automatic | Add explicit membership-rule configuration and audience explanations | High |
| Official channels | Official channel model and staff management exist; browser UI is started | Department or authorized organization staff publish formal announcements, memos, and events; users read/react/comment where allowed | Add channel-specific views, channel conversations, audience checks, unread state, and notification settings | High |
| Communities | Community and community-channel models exist | Department/organization-operated Discord-like discussion spaces with organized sections and public channels | Add user-facing community browser, membership rules, moderation, and channel-specific conversations | High |
| Personal profiles | Profile, privacy, activity, presence, avatar/cover URLs exist | Personal profiles are separate from departments; users control activity, presence, discoverability, and media review | Add editing previews, safe uploads later, reviewed media workflow, and stronger social discovery | Medium |
| Social graph | Friends, requests, block/mute/restrict, profile links, suggestions UI exist | Facebook-like social interactions without allowing personal users to publish official campus posts | Add live search, mutual suggestions, online indicators, and more notification detail | Medium |
| Public chat | Public conversation and anonymous posting exist | Everyone eligible can message publicly; anonymous identity reveal is audited and moderator-only | Add channel separation, moderation UI, reports, and message limits | High |
| Private messaging | Message requests, conversations, receipts, read states, controls exist | Users can message other users after request acceptance; sent/delivered/read and read-receipt settings work | Improve channel/person/department recipient choices and inbox unread indicators | High |
| Department/office requests | Support tickets and staff replies exist | Students submit a request to admin, vice-admin, department, office, or organization and track status | Add recipient selection, request status timeline, routing/escalation, and requester notifications | High |
| Feed | Department announcements, reactions, comments, copy links, forwarding exist | Feed shows allowed department/group/organization/community content; personal profiles do not publish official posts | Add channel filtering, organization content, date filtering polish, and audience explanations | High |
| Calendar | Events, audience targeting, RSVP, tasks, dashboard panels exist | Relevant events/memos appear automatically based on role, program, group, department, or organization; required/optional are distinct | Add event source labels, required status, memo tracking, and organization events | High |
| Notifications | Notification model and preferences exist | Facebook-like notifications for requests, messages, reactions, events, tickets, and moderation outcomes | Add per-channel preferences, unread counts, grouping, and notification archive behavior | Medium |
| Credit system | Credit policies, ledger, appeals, and admin adjustments exist | Default is zero; good activity can reward credits, rule violations can reduce credits, recovery never removes credits | Validate policy edges and document rules in the UI; do not redesign the fixed credit behavior | Medium |
| Account recovery | Staff-reviewed local recovery workflow exists | User submits recovery ticket; admin reviews; approved user receives reset link; password is never shown/logged | Add explicit recovery statuses and approval-to-link workflow if not already present | High |
| Public outsider | Public browsing exists | No account required for normal public information; no stakeholder dashboard or credit progression | Add fixed public navigation and clearly separate outsider from visitor mode | High |
| Visitor pass | Guard pass, expiration, navigation request, history, time in/out foundations exist | Temporary ID, active/inactive/ongoing/renewed/expired/completed states; guard messaging and navigation | Finish visitor workspace, guard conversation, renewal requests, and status timeline | High |
| Campus map | Buildings, map pins, floor-plan metadata/editor, empty state exist | Large clickable map opens building panel with floor previews; beta notice remains visible | Finish building detail drawer/card, floor preview gallery, keyboard access, and beta status | Medium |
| Stakeholder dashboard | Dashboard panel preferences and glass shell exist | Role-based desktop workspace with movable/dockable panels, widgets, channel/community shortcuts, calendar, tasks, and messenger | Add placement model, widget registry, drag/drop or safe alternative, and role-specific widget permissions | Medium |
| Admin workspace | Operations console, account tools, department/group/channel/community/map tools, audit and reports exist | Protected moderator workspace, not publicly advertised; admin controls structure and high-impact actions | Visual polish, grouped task-manager layout, recovery queue, confirmations, and final direct-URL review | High |
| Vice-admin workspace | Operations metrics, queues, audit filters, reports, and role boundary exist | Protected technical/co-moderation workspace with grouped charts, traffic/request summaries, and no admin-only account controls | Add clearer grouped metrics and monitoring summaries; preserve server-side boundary | High |
| Desktop UI | Glassmorphism shell, light-first mode, dark toggle, background presets, responsive base exist | Desktop gets richer glass panels, sliders, dock/sidebar, loading screen, and higher information density | Complete page-by-page visual pass and reduced-motion behavior | High |
| Mobile UI | Responsive rules exist | Mobile uses stacked cards, compact nav, touch-friendly controls, and simplified workspace | Run device-width review and fix overflow/focus issues | High |
| Open world/voice | Clearly marked under construction | Later bounded test world with shapes, names, text bubbles, capability check, and optional voice | Deferred; design network/moderation architecture first | Later |

## 3. Permission chart

| Actor | Can browse public site | Can create personal profile | Can create department | Can create official group | Can create official channel | Can create community | Can publish official content | Can manage accounts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Public outsider | Yes | No required account | No | No | No | No | No | No |
| Student | Yes | Yes | No | No | No | No | No | No |
| Campus stakeholder | Yes | Yes | No | No | No | No | No | No |
| Department staff | Yes | Yes | No global creation | No global creation | Yes, within assigned scope | Yes, within assigned scope | Yes, within assigned scope | No |
| Organization operator | Yes | Yes | No | No global creation | Yes, within organization scope | Yes, within organization scope | Yes, within organization scope | No |
| Guard | Yes | Yes if authorized stakeholder account | No | No | No | No | Visitor-scoped responses only | No |
| Vice-admin | Yes | Yes | According to assigned authority | According to assigned authority | Operationally authorized scope | Operationally authorized scope | Moderation/operations scope | No admin-only account management |
| Admin | Yes | Yes | Yes | Yes | High-level authorization and oversight | High-level authorization and oversight | Global/high-impact scope | Yes |

## 4. Content ownership chart

| Content | Owner | Operators | Personal user publishing? | Audience behavior |
|---|---|---|---:|---|
| Department page | Department entity | Admin and assigned department staff | No | Public or restricted by department visibility |
| Department announcement | Department context | Assigned department staff | No | Filtered by audience, role, program, group, or public status |
| Official group | Admin-created group | Admin and authorized operators | No | Membership follows admin rules |
| Official announcement channel | Department/group/organization | Authorized department or organization staff | No | Formal dissemination; read/react/comment permissions apply |
| Community | Department/organization context | Authorized operators and moderators | No structural creation without permission | Public or membership-controlled discussion |
| Community message | Community/channel | Members according to rules | Yes, if member | Moderation, block, mute, restrict, and report rules apply |
| Personal profile | User | User, with reviewed media where required | Personal activity only | Privacy and presence settings apply |
| Feed post | Department/group/organization/community context | Authorized operators | No for official posts | Audience and visibility filtering applies |
| Support/request ticket | Requester and receiving office | Admin, vice-admin, department, or organization staff | User submits request | Status timeline and notifications |
| Calendar event | Department/group/organization/community context | Authorized operators | No official event creation | Automatic audience-based visibility |

## 5. Request and recovery flow

```mermaid
flowchart LR
    User[Student or stakeholder] --> Request[Submit request or recovery ticket]
    Request --> Route{Recipient}
    Route --> Admin[Admin queue]
    Route --> Vice[Vice-admin queue]
    Route --> Department[Department or office queue]
    Route --> Org[Organization queue]
    Admin --> Review[Review and assign]
    Vice --> Review
    Department --> Review
    Org --> Review
    Review --> Status[Submitted / waiting / assigned / in progress / responded / resolved]
    Status --> Notify[Requester notification and tracking]
    Review --> Recovery{Password recovery?}
    Recovery -->|Approved| Link[Send reset link]
    Recovery -->|Rejected| Close[Close with reason]
    Link --> Login[User sets new password and logs in]
```

## 6. Dashboard and device chart

| Device/context | Dashboard | Navigation | Glass treatment | Permissions |
|---|---|---|---|---|
| Public outsider | Fixed public website | Standard website navigation | Light, readable public surfaces | Public only |
| Stakeholder desktop | Customizable desktop-like workspace | Dock/sidebar, expanded groups, panels | Full glassmorphism, sliders, richer density | Role and assignment scoped |
| Stakeholder mobile | Stacked responsive workspace | Compact touch navigation | Reduced effects, readable cards | Same server-side permissions |
| Visitor inside campus | Fixed visitor workspace | Pass, guard chat, destination, navigation | Focused glass status panels | Active temporary pass only |
| Admin | Protected moderator console | Operations sections and queues | Dense task-manager glass layout | Global high-impact authority |
| Vice-admin | Protected monitoring console | Grouped charts, reports, requests, audit | Dense monitoring glass layout | Co-moderation, no admin-only account tools |

## 7. Project organization and cleanup plan

The project should be cleaned safely in stages. Do not delete empty directories or move Django files by guesswork.

### Current source areas to preserve

| Area | Keep | Purpose |
|---|---|---|
| `hub/` | Yes | Models, views, forms, URLs, tests, management commands, migrations |
| `config/` | Yes | Django settings, URL root, WSGI/ASGI, test settings |
| `templates/hub/` | Yes | Server-rendered page templates and partials |
| `static/hub/` | Yes | CSS, JavaScript, favicon, frontend assets |
| `hub/migrations/` | Yes | Database migration history; never delete applied migrations |
| `hub/management/commands/` | Yes | Demo seed and project commands |
| `README.md` and documentation `.md` files | Yes | Setup, completion, architecture, and review material |
| `.venv/` | Local only | Python environment; do not commit or reorganize casually |
| `__pycache__/` | Generated | Safe to remove only as generated cache; never required source |

### Proposed safe structure

```text
CampusHub-Django-PostgreSQL/
├── config/
├── hub/
│   ├── migrations/
│   ├── management/commands/
│   ├── templates/        # Only if the project standardizes app-local templates later
│   ├── models.py
│   ├── forms.py
│   ├── views.py
│   ├── urls.py
│   └── tests.py
├── templates/hub/
│   ├── layouts/          # Future optional shared layouts/partials
│   ├── public/
│   ├── stakeholder/
│   ├── staff/
│   └── visitor/
├── static/hub/
│   ├── css/
│   ├── js/
│   └── images/
├── docs/
│   ├── architecture/
│   ├── operations/
│   └── verification/
├── manage.py
├── README.md
└── .env                  # Local only, never commit
```

### Cleanup rules

1. Inventory folders first and record their current use.
2. Do not move templates until all `{% extends %}`, `{% include %}`, static paths, and settings paths are updated together.
3. Do not move migrations, settings modules, or management commands without updating Django discovery paths.
4. Remove only confirmed generated caches, temporary extraction folders, and genuinely unused empty directories.
5. Keep a flat migration history and never rename applied migration files.
6. Move documentation into `docs/` only after links in the README and roadmap are updated.
7. Run `manage.py check` after each structural move, then run both test configurations.
8. Keep the current working tree functional before starting the next cleanup step.

The folder inventory command should be run from the project root after the next terminal is available. Cleanup should be performed in small, reversible slices rather than one large reorganization.

## 8. Implementation sequence

| Stage | Deliverable | Status |
|---:|---|---|
| 1 | Baseline Django/PostgreSQL foundation | Complete |
| 2 | Admin/vice-admin, department, permission, audit, credit, visitor foundations | Implemented; final manual review remains |
| 3 | Glass desktop/mobile shell and appearance preferences | Implemented; latest validation required |
| 4 | Department service-page separation from personal profiles | Implemented in current UI pass |
| 5 | Department-owned official channels and communities | Partially implemented; channel-specific behavior remains |
| 6 | Organization entity/operator permissions | Planned next |
| 7 | Request/ticket routing and status timelines | Partially implemented; routing enhancement remains |
| 8 | Stakeholder dashboard docking and role-specific widgets | Foundation exists; richer layout behavior remains |
| 9 | Visitor pass/guard messaging and map/floor preview refinement | Foundation exists; UI completion remains |
| 10 | Safe folder and file cleanup | Inventory first, then staged cleanup |
| 11 | Final checks and manual role walkthrough | Pending after implementation batch |
| 12 | Real-time/open-world/voice phase | Deferred future phase |

## Review decision points

Before coding the organization layer, decide whether organizations should become a dedicated model with operator assignments or remain department-owned communities. Before moving folders, approve the proposed structure and inventory report. Before adding uploads, approve storage and moderation boundaries. Before adding real-time features, approve the network and moderation architecture.
