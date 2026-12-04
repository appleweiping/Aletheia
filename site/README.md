# VeriWiki Quartz Publishing Adapter

`site/` contains the [Quartz v4](https://quartz.jzhao.xyz/) static publishing configuration for **VeriWiki**.

- `wiki/` remains the single canonical Markdown source of truth.
- `site/sync-content.mjs` maps `wiki/home.md` to the site root (`/`), generates `/zh/` and `/ja/` entrypoints, and exposes `wiki/index.md` at `/catalog` while excluding `_templates` and non-Markdown artifacts.
- Build locally with `bash scripts/build_site.sh` or via `.github/workflows/deploy.yml` on GitHub Actions.
