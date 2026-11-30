from types import SimpleNamespace

from ckan.lib.navl.dictization_functions import missing

from ckanext.pose_theme.custom_themes.pose_theme.validators import pose_keep_topic_id

KEY = ('topic_id',)


def _run(data, stored=None, package=True):
    context = {'package': SimpleNamespace(extras={'topic_id': stored} if stored else {})} if package else {}
    pose_keep_topic_id(KEY, data, {}, context)
    return data.get(KEY, missing)


def test_form_save_without_topic_id_keeps_the_stored_one():
    assert _run({}, stored='13115') == '13115'
    assert _run({KEY: missing}, stored='13115') == '13115'


def test_a_sent_topic_id_wins():
    assert _run({KEY: '99999'}, stored='13115') == '99999'
    assert _run({KEY: ''}, stored='13115') == ''


def test_nothing_to_keep():
    assert _run({}) is missing
    assert _run({}, package=False) is missing
