# Soren Rezaee · web2

This portfolio generates 12 independent HTML pages with React at build time. The browser loads local assets, CSS and small JavaScript modules for navigation and motion. Only the home and gallery pages load the media viewer. A Django backend provides the staff dashboard, contact inbox and editable content, persisted in Supabase PostgreSQL. Static-only builds remain available.

## Local development

Use Node.js 22 or newer and npm.

```sh
npm ci
npm run dev
```

Visit http://127.0.0.1:3000/ and refresh after changes. The development command rebuilds on changes in `src/` or the static assets. Set `PORT` to choose another port.

## Production build

```sh
npm run build
npm run preview
```

For other hosting providers, serve the generated `dist/` directory. Local builds use relative assets and omit canonical links.

The GitHub Pages site at https://sorenmalik.github.io/web2/ publishes the root of `main`. Run `npm run pages` after editing the source and include the generated HTML, CSS, JS and font files in the commit. The command uses the Pages URL for canonical links and social metadata. Override it with `SITE_URL` including its trailing slash if the public address changes. The old `second.html` address forwards to About Me.

## Content and design

- Edit the profile, page names and summaries in `src/profile.js`. Project and editing entries live in `src/work.js`. Keep these modules as the boundary for future data sources. Validate any dynamic URLs before rendering them and keep credentials out of public assets.
- Shared markup lives in `src/components.jsx` and `src/site.jsx`. The home composition and detailed layouts are in `src/home.jsx` and `src/pages.jsx`.
- Styles are grouped by purpose in `src/styles/`. The moon, portrait and sky use independent image layers. The sun and moon switch changes the palette across pages. The separate pause button controls motion. Both preferences are stored locally. The OS reduced-motion preference is honored on load.
- Original images, video and fonts remain in `media/` and `fonts/` outside the build. Optimized work samples are in `work/`. The transparent portrait is an AI-assisted edit of the supplied photo. The sky, moon and radio dish are generated illustrations. The downloadable CV and social preview are static files (`Soren-Rezaee-CV.pdf` and `art/share.jpg`) and should be reviewed when details change.
- Fontsource licenses ship with the local web fonts. Icons are rendered from Lucide React during the build.

## Verification

With the preview running, use another terminal.

```sh
npm test
THEME=light SCREENSHOT_DIR=../screenshots-light node tests/site.mjs
npm audit
```

Tests use Chromium from `CHROMIUM_PATH`, system Chromium on Linux, or a Playwright browser installed via `npx playwright install chromium`. Set `BASE_URL` if the preview is on a different port. Set `SCREENSHOT_DIR` to override the default `../screenshots`.

Playwright exercises keyboard and touch navigation, motion controls, media playback, image dialogs, the CV download and the legacy URL. It checks local links, browser errors and overflow at seven widths. Desktop and mobile runs include axe checks and full-page screenshots. Automated results supplement manual review.

## Backend

Vercel Hobby serves the frontend from its CDN and Django as a Python Function. Supabase stores the data and small uploads. A Dockerfile for Hugging Face Spaces supports larger video uploads. Django and PostgreSQL also run locally with Docker Compose. The default GitHub Pages build also runs independently. See [local setup and deployment](docs/backend.md).
