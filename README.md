<div align="center">

<img src="docs/images/ckan-ecosystem-catalog.png" alt="CKAN Ecosystem Catalog logo" width="440">

# CKAN Ecosystem Catalog

**One place to find the extensions, sites and tools built around [CKAN](https://ckan.org/).**

[Browse the catalog](https://ecosystem.ckan.org/) · [Add a listing](https://github.com/ckan/ckanext-pose_ecosystem_catalog/issues/new/choose) · [Wiki](https://github.com/ckan/ckanext-pose_ecosystem_catalog/wiki) · [CKAN forum](https://discuss.okfn.org/c/ckan/35)

</div>

![World map of CKAN sites, with the number of sites in each area](docs/images/map.png)

## What is it?

CKAN is open source software for publishing data. Governments, universities and companies run their own CKAN sites, and developers extend them with plugins called extensions. That work is spread over many repositories and websites, so it is hard to see what already exists.

The Ecosystem Catalog brings it together at [ecosystem.ckan.org](https://ecosystem.ckan.org/):

| Section | What it lists |
| --- | --- |
| [Extensions](https://ecosystem.ckan.org/extension) | CKAN plugins, with supported versions, GitHub activity and how many sites run them |
| [Sites](https://ecosystem.ckan.org/site) | CKAN sites around the world, with location, version and status |
| [Tools](https://ecosystem.ckan.org/tool) | Software that works with CKAN but is not an extension, such as command line tools and libraries |
| [Datasets](https://ecosystem.ckan.org/dataset) | Data about the ecosystem, including the history of the weekly crawl |
| [Insights](https://ecosystem.ckan.org/insights) | Charts of CKAN versions, support status and extension use |
| [Site of the Month](https://ecosystem.ckan.org/site-of-the-month) | One featured site each month |

The catalog is itself a CKAN site. **This repository is the CKAN extension that gives it its listing types, pages and design.**

### Insights

A weekly crawl checks every listed site. The Insights pages show what it found.

![Insights page with weekly crawl results by support status](docs/images/insights.png)

### Extension pages

Each extension has a page with its description, repository stats and compatibility details.

![Extension page for ckanext-taxonomy](docs/images/extension-page.png)

## Add or update a listing

You do not need to write code. [Open an issue](https://github.com/ckan/ckanext-pose_ecosystem_catalog/issues/new/choose) and pick a form:

- **Submit CKAN Site**: for any CKAN site, even one you do not run.
- **Submit Your CKAN Extension**: for an extension with a public GitHub repository.
- **Claim Verification**: to take ownership of a listing that already exists.

## How it fits together

```mermaid
flowchart LR
    GH[GitHub repositories] --> P[pose-ckanext-metadata<br>weekly pipelines]
    CS[CKAN sites] --> P
    P -->|updates listings| C[ecosystem.ckan.org]
    P -->|map and Insights data| C
    T[This repository<br>listing types, pages, design] --> C
```

| Repository | Role |
| --- | --- |
| [ckan/ckanext-pose_ecosystem_catalog](https://github.com/ckan/ckanext-pose_ecosystem_catalog) | This extension, and the issue forms for listings |
| [dathere/pose-ckanext-metadata](https://github.com/dathere/pose-ckanext-metadata) | Pipelines that collect the metadata, and the data behind the map and Insights |

Wrong text or layout on a page is usually fixed here. Wrong numbers usually come from the pipelines.

## Development

### Requirements

- A working [CKAN development install](https://docs.ckan.org/en/latest/maintaining/installing/install-from-source.html)
- [ckanext-scheming](https://github.com/ckan/ckanext-scheming), for the listing types
- [ckanext-contact](https://github.com/NaturalHistoryMuseum/ckanext-contact), for the contact form

| CKAN version | Branch |
| --- | --- |
| 2.11 | `main` |
| 2.12 | [`ckan-2.12`](https://github.com/ckan/ckanext-pose_ecosystem_catalog/tree/ckan-2.12) |

### Install

In your CKAN virtual environment, with the two extensions above installed:

```bash
git clone https://github.com/ckan/ckanext-pose_ecosystem_catalog.git
cd ckanext-pose_ecosystem_catalog
pip install -e .
pip install -r requirements.txt
```

Add this to your CKAN configuration file, keeping any other plugins you use:

```ini
ckan.plugins = activity pose_theme pose_custom_css pose_custom_homepage pose_custom_header pose_custom_footer pose_custom_showcase scheming_datasets contact

scheming.dataset_schemas =
    ckanext.pose_theme.custom_themes.pose_theme:extension.yaml
    ckanext.pose_theme.custom_themes.pose_theme:site.yaml
    ckanext.pose_theme.custom_themes.pose_theme:tool.yaml
    ckanext.pose_theme.pose_custom_showcase:showcase.yaml
scheming.presets = ckanext.scheming:presets.json
```

Restart CKAN and open `/extension`, `/site` and `/tool`. They are empty until you add listings. The map and Insights already have data, because they load it from the metadata repository.

To get the catalog's homepage, sign in as a sysadmin, go to `/ckan-admin/custom_homepage` and choose **Layout 3**.

### Plugins

| Plugin | What it does |
| --- | --- |
| `pose_theme` | Listing types, Insights, Site of the Month, contact form and the main design |
| `pose_custom_homepage` | Homepage layouts and their content |
| `pose_custom_header` | Header links and colors |
| `pose_custom_footer` | Footer content |
| `pose_custom_css` | Custom CSS from the admin pages |
| `pose_custom_showcase` | Showcase listings, for things built with data |

### Tests

These tests need neither a database nor Solr. Run them in your CKAN virtual environment:

```bash
pip install pytest
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest ckanext/pose_theme/tests/base ckanext/pose_theme/tests/dathere_custom_theme/test_topic_id_field.py
```

### Contribute code

1. Create a branch from `main`.
2. Make the change, and add a test if it changes behavior.
3. Check the affected pages in a browser.
4. Open a pull request. Include screenshots if the design changed.

[CLAUDE.md](CLAUDE.md) has a detailed map of the code, useful to people as well as coding agents.

## License

[MIT](LICENSE)

---

<div align="center">

Project managed by

<img src="docs/images/managed-by.png" alt="datHere, University of Pittsburgh and Western Pennsylvania Regional Data Center" width="800">

Funding provided through the National Science Foundation's Pathways to Enable Open Source Ecosystems (POSE) program.

<img src="docs/images/nsf.png" alt="National Science Foundation logo" width="99">

</div>
