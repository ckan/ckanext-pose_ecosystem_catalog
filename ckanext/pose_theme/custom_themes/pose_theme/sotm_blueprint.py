"""
Site of the Month Blueprint - a feature page for the monthly pick.

This module provides Flask blueprint routes for:
- /site-of-the-month            Every pick to date, searchable and filterable
                                like the other catalog listings
- /site-of-the-month/<YYYY-MM>  The feature page for one month's pick

A site is the pick for a month when its ``sotm_month`` field holds that
month as YYYY-MM (site.yaml). Months after the current one are never shown,
so a pick can be set ahead of time without appearing early.
"""
import json
import logging
import re
from collections import OrderedDict
from datetime import datetime
from urllib.parse import urlencode

import requests

from flask import Blueprint, request

import ckan.plugins as plugins
from ckan.lib.pagination import Page
import ckan.plugins.toolkit as toolkit

log = logging.getLogger(__name__)

sotm = Blueprint('site_of_the_month', __name__)

MONTH_RE = re.compile(r'^\d{4}-(0[1-9]|1[0-2])$')

# Far more than one pick a month will ever reach; package_search caps rows at
# 1000 by default.
MAX_PICKS = 1000


def current_month(now=None):
    """The current month as YYYY-MM, in UTC like the homepage helper."""
    return (now or datetime.utcnow()).strftime('%Y-%m')


def published_picks(sites, today):
    """Return one site per month, newest month first.

    Only months in YYYY-MM form that are not after ``today`` count. When two
    sites share a month, the first one in ``sites`` wins, so callers pass
    them most recently modified first.
    """
    picks = {}
    for site in sites:
        month = (site.get('sotm_month') or '').strip()
        if MONTH_RE.match(month) and month <= today and month not in picks:
            picks[month] = site
    return [picks[month] for month in sorted(picks, reverse=True)]


# The weekly ecosystem crawl, as the insights page reads it: how many portals
# run each extension.
CRAWL_URL = ('https://raw.githubusercontent.com/dathere/pose-ckanext-metadata/'
             'main/dashboard-data/dashboard.json')
CRAWL_CACHE_KEY = 'pose_theme:sotm:crawl'
# The crawl runs weekly; a few hours old is fresh enough.
CRAWL_CACHE_SECONDS = 6 * 60 * 60
# Remember a failed fetch briefly, so a slow GitHub doesn't slow every view.
CRAWL_RETRY_SECONDS = 10 * 60


def summarise_crawl(data):
    """Keep only what the page shows from the crawl's dashboard.json."""
    exts = {}
    for ext in data.get('exts') or []:
        name, count = ext.get('name'), ext.get('count')
        if name and isinstance(count, int) and count > 0:
            exts[name] = count
    return {'generated': data.get('generated'), 'exts': exts}


def _crawl():
    """The crawl summary, cached in Redis. None when it can't be fetched."""
    redis = None
    try:
        from ckan.lib.redis import connect_to_redis
        redis = connect_to_redis()
        cached = redis.get(CRAWL_CACHE_KEY)
        if cached is not None:
            return json.loads(cached) or None
    except Exception as e:
        log.warning('[pose_theme] Crawl cache read failed: %s', e)
    summary, ttl = None, CRAWL_RETRY_SECONDS
    try:
        resp = requests.get(CRAWL_URL, timeout=8)
        resp.raise_for_status()
        summary, ttl = summarise_crawl(resp.json()), CRAWL_CACHE_SECONDS
    except Exception as e:
        log.warning('[pose_theme] Could not fetch the ecosystem crawl: %s', e)
    if redis is not None:
        try:
            redis.set(CRAWL_CACHE_KEY, json.dumps(summary), ex=ttl)
        except Exception as e:
            log.warning('[pose_theme] Crawl cache write failed: %s', e)
    return summary


def _search_picks():
    """Public sites with any sotm_month, most recently modified first."""
    try:
        result = toolkit.get_action('package_search')({}, {
            'q': 'type:site',
            'fq': 'extras_sotm_month:[* TO *]',
            'sort': 'metadata_modified desc',
            'rows': MAX_PICKS,
        })
        return result.get('results') or []
    except Exception as e:
        log.error('[pose_theme] Error loading Site of the Month picks: %s', e, exc_info=True)
        return []


def show_first_post(site):
    """Whether to show the forum topic's first post. A missing or empty
    show_discourse_content keeps it shown, matching the discourse plugin."""
    value = (site or {}).get('show_discourse_content')
    if value is None or str(value).strip() == '':
        return True
    return toolkit.asbool(value)


def _discussion(site):
    """The site's forum thread, laid out by this page rather than by the
    discourse plugin's own box: ``url`` and ``topic_id`` for Discourse's
    embed script, ``topic_url`` and the first post as ``op_html``, from
    the discourse plugin's client, which caches it in Redis. None without a topic, or when that plugin isn't set up.

    The site's "Show Discourse Topic Content" field hides only the first
    post, as on the site's own page; the replies always show."""
    topic_id = str((site or {}).get('topic_id') or '').strip()
    if not topic_id.isdigit():
        return None
    try:
        settings = getattr(plugins.get_plugin('discourse'), 'settings', None)
        from ckanext.discourse.plugin import DiscourseApi
    except Exception:
        return None
    if not settings:
        return None
    api = DiscourseApi(settings)
    op_html = ''
    if show_first_post(site):
        try:
            op_html = api.get_first_post_html(topic_id) or ''
        except Exception as e:
            log.warning('[pose_theme] Could not fetch Discourse topic %s: %s', topic_id, e)
    return {
        'url': settings['url'],
        'topic_id': topic_id,
        'topic_url': '{}/t/{}'.format(settings['url'], topic_id),
        'op_html': op_html,
    }


def _render(site):
    month = site['sotm_month']
    return toolkit.render('site_of_the_month/index.html', extra_vars={
        'site': site,
        'month': month,
        'is_current': month == current_month(),
        'crawl': _crawl(),
        'schema': toolkit.h.scheming_get_dataset_schema('site'),
        'discussion': _discussion(site),
    })


# The listing, laid out like the catalog's other search pages.
PER_PAGE = 20
# Orders the listing offers; 'month' ones sort on the featured month here,
# the others are passed to Solr.
SORTS = ('month desc', 'month asc', 'title_string asc', 'title_string desc')
DEFAULT_SORT = 'month desc'


def _facet_titles():
    return OrderedDict([
        ('organization', toolkit._('Organizations')),
        ('groups', toolkit._('Groups')),
        ('tags', toolkit._('Tags')),
    ])


def search_filters(args):
    """The facet filters in the query string, as the core search page reads
    them: ``(fields, fields_grouped, fq)``."""
    fields, grouped, fq = [], OrderedDict(), ''
    for param, value in args.items(multi=True):
        if param in ('q', 'page', 'sort') or not value or param.startswith('_'):
            continue
        if param.startswith('ext_') or param not in _facet_titles():
            continue
        fields.append((param, value))
        grouped.setdefault(param, []).append(value)
        fq += ' %s:"%s"' % (param, value.replace('"', '\\"'))
    return fields, grouped, fq


def order_picks(results, month_of, sort):
    """Keep only published picks, each with the month it was featured, in the
    chosen order. Name orders keep Solr's order."""
    picks = [dict(p, sotm_month=month_of[p['id']]) for p in results if p.get('id') in month_of]
    if sort in ('month desc', 'month asc'):
        picks.sort(key=lambda p: p['sotm_month'], reverse=sort == 'month desc')
    return picks


def _pager_url(q=None, page=None):
    params = [(k, v) for k, v in request.args.items(multi=True) if k != 'page']
    params.append(('page', page))
    return toolkit.url_for('site_of_the_month.index') + '?' + urlencode(params)


def _remove_field(key, value=None, replace=None):
    return toolkit.h.remove_url_param(
        key, value=value, replace=replace,
        alternative_url=toolkit.url_for('site_of_the_month.index'))


@sotm.route('/site-of-the-month', strict_slashes=False)
def index():
    """Every published pick, newest month first, with search and filters."""
    q = request.args.get('q', '')
    sort = request.args.get('sort') or DEFAULT_SORT
    if sort not in SORTS:
        sort = DEFAULT_SORT
    fields, fields_grouped, fq = search_filters(request.args)
    facet_titles = _facet_titles()

    month_of = {p['id']: p['sotm_month']
                for p in published_picks(_search_picks(), current_month())}
    results, search_facets, query_error = [], {}, False
    if month_of:
        data = {
            'q': q,
            'fq': '+dataset_type:site +id:(%s)%s' % (
                ' OR '.join('"%s"' % i for i in month_of), fq),
            'facet.field': list(facet_titles),
            'rows': MAX_PICKS,
        }
        if not sort.startswith('month'):
            data['sort'] = sort
        try:
            result = toolkit.get_action('package_search')({}, data)
            results = result.get('results') or []
            search_facets = result.get('search_facets') or {}
        except (toolkit.ValidationError, toolkit.ObjectNotFound) as e:
            log.warning('[pose_theme] Site of the Month search failed: %s', e)
            query_error = True
        except Exception as e:
            log.error('[pose_theme] Site of the Month search failed: %s', e, exc_info=True)
            query_error = True

    picks = order_picks(results, month_of, sort)
    page = Page(
        collection=picks,
        page=toolkit.h.get_page_number(request.args),
        url=_pager_url,
        item_count=len(picks),
        items_per_page=PER_PAGE,
    )
    return toolkit.render('site_of_the_month/search.html', extra_vars={
        'dataset_type': 'site',
        'q': q,
        'fields': fields,
        'fields_grouped': fields_grouped,
        'search_facets': search_facets,
        'facet_titles': facet_titles,
        'translated_fields': {},
        'remove_field': _remove_field,
        'sort_by_selected': sort,
        'page': page,
        'query_error': query_error,
        'total_picks': len(month_of),
    })


@sotm.route('/site-of-the-month/<month>', strict_slashes=False)
def read(month):
    """The pick for one month; 404 for a month with no pick or still to come."""
    if not MONTH_RE.match(month):
        return toolkit.abort(404, toolkit._('Site of the Month not found'))
    picks = published_picks(_search_picks(), current_month())
    site = next((p for p in picks if p['sotm_month'] == month), None)
    if site is None:
        return toolkit.abort(404, toolkit._('Site of the Month not found'))
    return _render(site)


def get_blueprints():
    """Return the list of blueprints for this module."""
    return [sotm]
