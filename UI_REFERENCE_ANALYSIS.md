# UI reference analysis: Cirrel

Inspected the linked Cirrel Discounts view on 2026-11-30. It is a dark, mobile-first shop dashboard with a compact top bar, section tabs, a prominent primary action, horizontally arranged summary cards, stacked translucent discount cards, status/progress cues, and a fixed bottom navigation bar. Search and notifications sit in the header. The reference also has a more data-dense sales dashboard with chart and queue-style widgets. These are useful interaction/layout patterns; the shop branding, product names, customer records, and sales figures are demo content and should not be reused as Campus Hub facts. [1]

## Apply the patterns to Campus Hub

Keep Campus Hub's own visual identity and adapt the structure rather than copying the Cirrel brand. On desktop, use a clear primary navigation and a responsive dashboard grid for announcements, upcoming events, messages, tasks, and support. On phones, simplify the navigation and stack cards; a fixed bottom bar can expose only the most-used destinations. Give each card a strong heading, a small amount of status metadata, and one obvious action. Use charts only for real, privacy-safe aggregate campus metrics.

## Custom appearance and media

The inspected project already has per-account appearance preferences: a background preset (`aurora`, `midnight`, `pearl`, or `plain`) and interface density (`comfortable` or `compact`) are stored in the user's `dashboard_preferences`. `CampusUser` also has `cover_url`, `avatar_url`, and an approval-gated `video_avatar_url`. These are URL-based fields. The current settings form does not provide image/video file uploads, and the video avatar is a profile element rather than an app-wide background.

Treat the page background and profile cover as separate settings. Keep preset backgrounds as the safe default and add an explicit preview/reset flow before allowing a personal background image or video. For a video background, require mute, loop, a static poster fallback, and respect for reduced-motion settings; keep an overlay or adjustable opacity so text remains legible. Profile cover media should be independently visible only according to profile privacy controls.

A real upload feature needs managed media storage, database/storage configuration, validation, per-user ownership, replacement/deletion, sensible file-size and duration limits, and tests. Do not trust a file extension alone or allow arbitrary remote URLs as a substitute for upload validation. Adding database-backed media fields or a media-asset model will require a migration; it should be done as a separate planned change, not hidden inside a visual refresh.

## References

[1]: https://demo.codeandchill.store/cirrel/#/discounts "Cirrel demo — Discounts view"
