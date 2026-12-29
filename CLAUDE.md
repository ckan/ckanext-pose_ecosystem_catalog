# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

This CKAN extension is the theme and content model of the CKAN Ecosystem Catalog, https://ecosystem.ckan.org. It adds listing types for extensions, sites and tools, plus the homepage, Insights, Site of the Month and the site design. See `README.md` for the product overview.

The Python package is `ckanext.pose_theme`; the distribution is `ckanext-pose_ecosystem_catalog`.

## Branches and versions

- `main` targets CKAN 2.11. `ckan-2.12` is `main` plus the CKAN 2.12 fixes (CSRF tokens in forms, organization delete template).
- Branch from `main`. Every `<form method="post">` needs `{{ h.csrf_input() if 'csrf_input' in h }}`; CKAN 2.12 rejects the form without it.
- Python 3 only in practice. Code for Python 2 and Pylons remains (`six`, `pylons_plugin.py`, `resource.config`, `*_resource.html`) but is not loaded on supported CKAN versions. Do not extend it.
- `setup.py` metadata is out of date (Python versions, AGPL). The license is MIT, as in `LICENSE`.

## Commands

```bash
# Install, in a CKAN virtual environment
pip install -e .
pip install -r requirements.txt

# Unit tests: no database, Solr or Redis needed
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest ckanext/pose_theme/tests/base ckanext/pose_theme/tests/dathere_custom_theme/test_topic_id_field.py

# One test
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest ckanext/pose_theme/tests/base/test_sotm.py -k month

# Permanently delete activity records of one dataset type (asks first)
ckan -c /path/to/ckan.ini pose-theme cleanup-activities <dataset_type>
```

There is no CI and no asset build step.

Known problems with the rest of the test setup:

- `pytest-ckan` from `dev-requirements.txt` imports `pylons` and stops pytest from starting. Do not install it; CKAN ships its own fixtures.
- `test_custom_theme.py` and `test.ini` load a plugin named `pose_custom_theme`, which does not exist. It is now `pose_theme`.
- Tests in `pose_custom_showcase/tests/` import `ckanext.showcase`, a different extension.
- `tox.ini` is set up for Python 3.6 and CKAN 2.9.

Put new logic in functions that can be tested without a CKAN database, as `sotm_blueprint.py` and `tests/base/` do.

## Plugins

Entry points are in `setup.py`. Paths are under `ckanext/pose_theme/`.

| Plugin | Location | Role |
| --- | --- | --- |
| `pose_theme` | `custom_themes/pose_theme/` | Schemas, blueprints, templates, main CSS, CLI |
| `pose_custom_homepage` | `pose_custom_homepage/` | Homepage layouts, most `pose_theme_get_*` helpers |
| `pose_custom_header` | `pose_custom_header/` | Header editor |
| `pose_custom_footer` | `pose_custom_footer/` | Footer editor, bundled CKEditor |
| `pose_custom_css` | `pose_custom_css/` | Custom CSS editor |
| `pose_custom_showcase` | `pose_custom_showcase/` | `showcase` type, dataset search filtering |

- Enable all six together: they use each other's helpers and templates.
- Also required: `activity`, `scheming_datasets` and `contact` (ckanext-contact, imported by `routes/_helpers.py`). List the pose plugins before `scheming_datasets`.
- Optional: ckanext-discourse (comments), ckanext-s3filestore (uploads), ckanext-dcat (`dataset` schema in production).
- `pose_custom_heroslider/` has no entry point, and `ckan_map_blueprint.py` is not registered, so `/map` returns 404. The live map is `pose_custom_homepage/templates/home/snippets/ecosystem_map.html`.

## Listing types

ckanext-scheming schemas:

| Type | Schema | Read template (in `templates/scheming/package/`) |
| --- | --- | --- |
| `extension` | `custom_themes/pose_theme/extension.yaml` | `read_extension.html` |
| `site` | `custom_themes/pose_theme/site.yaml` | `read_site.html` |
| `tool` | `custom_themes/pose_theme/tool.yaml` | `read_tool.html` |
| `showcase` | `pose_custom_showcase/showcase.yaml` | in `pose_custom_showcase/templates/` |

List and card templates are in `templates/<type>/snippets/`. A visual change to one type usually applies to the others too.

Field behavior to know:

- `is_featured`: the stored value is `True` or `False`. Featured items appear on the homepage.
- `sotm_month`: must be `YYYY-MM`, for example `2026-12`. Other formats are ignored without an error. Future months stay hidden until they start. Use one site per month.
- `topic_id`: the Discourse topic. It has no form input, so `pose_keep_topic_id` keeps the stored value when a form is saved. `plugin.py` also adds the field to the plain `dataset` schema at startup.
- `is_screenshot` (site resources): picks the listing image. Without it, the first image resource is used (`_pick_screenshot` in `base/helpers.py`).
- Many fields are written by the pipelines in `dathere/pose-ckanext-metadata`, such as GitHub stats, `instances_count` and site `status`. Before renaming a field or changing its choices, check that repository too.

## Routes

| URL | Code |
| --- | --- |
| `/insights`, `/insights/trends`, `/insights/instances`, `/insights/discussion` | `insights_blueprint.py` |
| `/site-of-the-month`, `/site-of-the-month/<YYYY-MM>` | `sotm_blueprint.py` |
| `/contact` | `routes/contact.py` |
| `/assets/thumbnails/<resource_id>` | `blueprint.py` |
| `/datastore/dictionary_download/<resource_id>` | `blueprint.py` |
| `/ckan-admin/custom_css`, `custom_homepage`, `custom_header`, `custom_footer` | `flask_plugin.py` in each plugin |

`blueprint.py` also changes requests across the whole site:

- Adding a site, extension or tool without a resource is allowed. Only `<type>_resource.new` is matched, because matching more swallowed delete and edit requests.
- `/dataset/<id>` redirects to the typed URL for other types.
- POSTs from Discourse to a listing page redirect to GET.
- Typed downloads go through s3filestore when it is loaded.

Listing images must use `h.pose_theme_thumbnail_url(pkg)`. In production, Cloudflare challenges `/dataset/*`, so images linked there do not load for new visitors.

## External data

- The map, Insights and part of Site of the Month read JSON from `dathere/pose-ckanext-metadata` on GitHub (`map-data/sites.geojson`, `dashboard-data/dashboard.json`). New numbers need no deploy here, but a change in the format of those files can break these pages.
- Discourse topics and GitHub discussions are fetched on the server and cached in Redis, with a fallback when the fetch fails. Keep that pattern: an outside service must never break or slow down a page.

## Frontend

- `assets/css/style.css` and `assets/css/theme.css` are the files that load (see `assets/webassets.yml`). `assets/scss/` is not built into them, so edit the CSS directly.
- `pose_custom_homepage/public/css/layout3.css` styles homepage layout 3, the one the catalog uses. The layout is chosen in `/ckan-admin/custom_homepage`; the default is layout 1.
- The header, footer, custom CSS and layout choice are stored in the database, so they differ between instances. If a page does not match the templates, check the admin pages first.
- Escape values from listings and outside services before inserting them with JavaScript. They are untrusted.

## Configuration

All optional, prefixed `ckanext.pose_theme.`:

| Key | Default |
| --- | --- |
| `discourse_url` | `discourse.url`, then `https://discuss.okfn.org` |
| `discourse_topics_path` | `/c/ckan/35/l/latest.json` |
| `discourse_category_url` | `<discourse_url>/c/ckan/35` |
| `discourse_topics_cache_age` | `300` seconds |
| `github_discussions_repo` | `ckan/ckan` |
| `github_discussions_cache_age` | `900` seconds |
| `maptiler_api_key` | empty; not used by the live map |

`ckan.plugins` and the `scheming.*` settings are in `README.md`.

## Checking a change

Run the unit tests, then load the affected pages. For template or CSS changes, check `/`, `/extension`, `/site`, `/tool` and one page of each type. When a config key, route, plugin or schema field changes, update this file.
