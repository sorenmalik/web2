# Soren Rezaee · web2

This portfolio generates 12 independent HTML pages with React at build time. The browser loads local assets, CSS and small JavaScript modules for navigation and motion. Only the home and gallery pages load the media viewer. There is no database or server runtime.

## Local development

Use Node.js 22 or newer and npm.

```sh
npm ci
npm run dev
```

Visit http://127.0.0.1:3000/ and refresh after changes. The development command rebuilds on changes in `src/` or `public/`. Set `PORT` to choose another port.

## Production build

```sh
npm run build
npm run preview
```

Serve only `dist/`. Both commands generate that directory from source. Pass the confirmed public URL, including its trailing slash, as `SITE_URL` when building for publication. For example, `SITE_URL=https://example.com/web2/ npm run build` generates canonical links and absolute Open Graph URLs under that path. Local builds use relative assets and omit canonical links. The old `second.html` address forwards to About Me.

## Content and design

- Edit the profile, page names and summaries in `src/profile.js`. Project and editing entries live in `src/work.js`. Keep these modules as the boundary for future data sources. Validate any dynamic URLs before rendering them and keep credentials out of public assets.
- Shared markup lives in `src/components.jsx` and `src/site.jsx`. The home composition and detailed layouts are in `src/home.jsx` and `src/pages.jsx`.
- Styles are grouped by purpose in `src/styles/`. The moon, portrait and sky use independent image layers. The moon button controls motion and stores only a local display preference. The OS reduced-motion preference is honored on load.
- Original images, video and fonts remain in `media/` and `fonts/` outside the build. Optimized work samples are in `public/work/`. The transparent portrait is an AI-assisted edit of the supplied photo. The sky, moon and radio dish are generated illustrations. The downloadable CV and social preview are static files in `public/` and should be reviewed when details change.
- Fontsource licenses ship with the local web fonts. Icons are rendered from Lucide React during the build.

## Verification

With the preview running, use another terminal.

```sh
npm test
npm audit
```

Tests use Chromium from `CHROMIUM_PATH`, system Chromium on Linux, or a Playwright browser installed via `npx playwright install chromium`. Set `BASE_URL` if the preview is on a different port. Set `SCREENSHOT_DIR` to override the default `../screenshots`.

Playwright exercises keyboard and touch navigation, motion controls, media playback, image dialogs, the CV download and the legacy URL. It checks local links, browser errors and overflow at seven widths. Desktop and mobile runs include axe checks and full-page screenshots. Automated results supplement manual review.
