from datetime import datetime

from ckanext.pose_theme.custom_themes.pose_theme.sotm_blueprint import (
    MONTH_RE,
    current_month,
    order_picks,
    published_picks,
    show_first_post,
    summarise_crawl,
)


def _site(name, month):
    return {'name': name, 'sotm_month': month}


def test_current_month_is_year_and_month():
    assert current_month(datetime(2026, 1, 31, 23, 59)) == '2026-01'


def test_month_pattern_accepts_only_real_months():
    assert MONTH_RE.match('2026-11')
    for bad in ('2026-13', '2026-00', '2026-1', '26-11', '2026-11-01', 'abc', ''):
        assert not MONTH_RE.match(bad)


def test_published_picks_newest_first():
    sites = [_site('a', '2026-04'), _site('b', '2026-10'), _site('c', '2026-06')]
    assert [s['name'] for s in published_picks(sites, '2026-11')] == ['b', 'c', 'a']


def test_published_picks_hides_months_still_to_come():
    sites = [_site('now', '2026-11'), _site('next', '2026-12')]
    assert [s['name'] for s in published_picks(sites, '2026-11')] == ['now']


def test_published_picks_skips_missing_and_malformed_months():
    sites = [_site('a', None), _site('b', ''), _site('c', 'Nov 2026'),
             _site('d', '2026-13'), {'name': 'e'}, _site('f', ' 2026-05 ')]
    assert [s['name'] for s in published_picks(sites, '2026-11')] == ['f']


def test_published_picks_keeps_the_first_site_for_a_shared_month():
    sites = [_site('latest-edit', '2026-09'), _site('older-edit', '2026-09')]
    assert [s['name'] for s in published_picks(sites, '2026-11')] == ['latest-edit']


def test_discussion_needs_a_numeric_topic_id():
    from ckanext.pose_theme.custom_themes.pose_theme.sotm_blueprint import _discussion
    for site in (None, {}, {'topic_id': ''}, {'topic_id': None}, {'topic_id': 'abc'},
                 {'topic_id': '13115/extra'}):
        assert _discussion(site) is None


def test_summarise_crawl_keeps_extension_counts():
    data = {'generated': '2026-11-22', 'latest_total': 1319, 'instances': [{}],
            'exts': [{'name': 'dcat', 'count': 495}, {'name': 'gone', 'count': 0},
                     {'name': None, 'count': 3}]}
    assert summarise_crawl(data) == {'generated': '2026-11-22', 'exts': {'dcat': 495}}
    assert summarise_crawl({})['exts'] == {}


def test_show_first_post_follows_the_field():
    for shown in ({}, {'show_discourse_content': None}, {'show_discourse_content': ''},
                  {'show_discourse_content': 'true'}, {'show_discourse_content': True}):
        assert show_first_post(shown)
    for hidden in ({'show_discourse_content': 'false'}, {'show_discourse_content': False}):
        assert not show_first_post(hidden)


def test_order_picks_drops_unpublished_and_sorts_by_month():
    results = [{'id': 'a', 'title': 'A'}, {'id': 'b', 'title': 'B'},
               {'id': 'x', 'title': 'Not a pick'}, {'id': 'c', 'title': 'C'}]
    month_of = {'a': '2026-09', 'b': '2026-11', 'c': '2026-10'}
    assert [p['id'] for p in order_picks(results, month_of, 'month desc')] == ['b', 'c', 'a']
    assert [p['id'] for p in order_picks(results, month_of, 'month asc')] == ['a', 'c', 'b']
    # Name orders come from Solr, so they are kept as given.
    assert [p['id'] for p in order_picks(results, month_of, 'title_string asc')] == ['a', 'b', 'c']
    # The month shown is the published one, not whatever the record holds.
    stale = order_picks([{'id': 'a', 'sotm_month': '2030-01'}], {'a': '2026-09'}, 'month desc')
    assert stale[0]['sotm_month'] == '2026-09'
