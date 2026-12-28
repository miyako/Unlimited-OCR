# Unlimited-OCR feature site

The product site for Unlimited-OCR, published to GitHub Pages at
<https://miyako.github.io/Unlimited-OCR/> by the **Site** workflow
(`.github/workflows/pages.yml`, manual only).

## Stack

Astro + Starlight, static output, modeled on the `4d-plugin-4D-Chart` site.
Markdown-first: the repository's own docs are synced into the site on every
build by `scripts/sync-content.mjs`, so the site never drifts from the source.

## Layout

| Path | What |
|---|---|
| `src/content/docs/` | Hand-written pages: `index.mdx` (landing), `features/*`, `download`, `docs/index` |
| `src/components/` | Hero, downloads, icons, footer |
| `src/styles/theme.css` | Colours (both modes), layout of the landing and feature components |
| `src/assets/art/` | Decorative AI-generated art, with `MANIFEST.json` (model and prompt of each image) |
| `scripts/sync-content.mjs` | Copies the repository's docs into the site before each build |
| `scripts/check-links.mjs` | Fails the build on a broken internal link or a missing image |

## Content pulled from the repository

`npm run build` and `npm run dev` first run `scripts/sync-content.mjs`, which copies:

- `component/Unlimited-OCR/Documentation/Classes/*.md` → `docs/classes/*`
- `MODELS.md` → `docs/models.md`
- `DESIGN.md` → `docs/design.md`

Set `UOCR_REPO=/path/to/checkout` to sync from another working copy. Sources that
do not exist yet get placeholder pages; `src/generated/site.json` records what
is available so the sidebar only shows real content. Relative links inside synced
documents are rewritten to site pages when possible, GitHub otherwise.

Synced output is git-ignored — edit the repository Markdown, never the copies.

## Building locally

```sh
cd site
npm ci
npm run build      # sync + astro build + link check
npm run dev        # sync + dev server
npm run preview    # serve dist/
```

`SITE_BASE=/Unlimited-OCR` is the default base path; the Pages workflow passes
the values reported by `actions/configure-pages`.

## Publishing

One-time: **Settings → Pages → Source: GitHub Actions**. Then run the **Site**
workflow manually from the Actions tab.
