# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Friends, fellow developers, and people from the owner's online circles (Telegram, GitHub, Instagram, Spotify) who land on zaebal.dev from a profile link. They are not evaluating a vendor; they come to see who ForeverInLaw is, what they have been building lately, and what they are listening to. Clients and recruiters may pass through, but the page is not tuned for them.

## Product Purpose

A personal home page for ForeverInLaw (Sergei), a developer and co-founder of redstone.md who builds networking tools, encrypted chat, web apps and bots. It exists as self-expression: a place that reads as *theirs*, collects their work and live activity, and points to every channel they are on. Success is a visitor leaving with a clear sense of the person: their taste, night-owl rhythm, music, and the things they ship.

## Positioning

Not a freelancer portfolio. The page is a living personal space: the work list sits next to what is playing on Spotify right now, their curated playlists, and their GitHub activity, so the visitor sees the work and the life around it together.

## Operating Context

- Visitors arrive mostly from social bios and messenger links, often on a phone, often at night.
- Live data: what is playing on Spotify, served by a Cloudflare worker (`worker/`, proxied at `/api/now-playing`), playlists and GitHub stats refreshed by a GitHub Action into `assets/` (`scripts/playlists.mjs`, `scripts/github-stats.mjs`).
- Static site built with Vite (vanilla JS modules in `js/modules/`, CSS in `css/`), deployed to `zaebal.dev` via CNAME.

## Capabilities and Constraints

Must keep:
- What is playing on Spotify and the playlists collection.
- GitHub statistics (overview + contribution map, dark/light SVGs in `assets/`).
- Selected Works list with real entries (name, year, role Client/Solo/Team, status Active/WIP/OSS/Archived, stack tags, link, and for the main ones a picture in `assets/works/`).
- Contact links: Telegram, GitHub, email (obfuscated), YouTube, Instagram, Spotify.

Form: the page opens on their desk, seen from right above in the last sun of the evening: the record that is on, the playlists as cassettes, the year on GitHub on a printout, the ways to reach them on a phone. In the same sun the heading of the works stands on a shelf in thick letters, thirteen of them for the thirteen projects: each letter leads to one, has its name on a tag, and some are its thing instead. The seven main works then open one after another as full-screen photographs of objects. The page lists the six others by name on one quiet screen, shows the year on GitHub, and ends on the same desk in the morning.

## Brand Commitments

- Name: ForeverInLaw; domain zaebal.dev.
- Voice: short, dry, a little self-ironic, in English ("…mostly closed source and mostly after dark.").
- The night-time rhythm and music are real parts of the identity; the colours are not binding (low evening sun on dark oak, a warm near-black after it and an amber accent now).

## Evidence on Hand

- Project entries and pictures: `index.html`, `assets/works/`; the main works, their shelf and the desk are modelled and rendered in Blender by `scripts/scenes/`.
- GitHub activity of the last year: `assets/github.json`.
- OG image `og.png`, favicon set.
- No testimonials, client logos, or metrics; do not invent them.

## Product Principles

- The person first: every section should say something about who they are, not just list output.
- Live over static: real now-playing, real activity, real dates beat decorative filler.
- Work is shown, not described: projects lead with name, status and what they are, then details.
- Fast and light on a phone at night.
