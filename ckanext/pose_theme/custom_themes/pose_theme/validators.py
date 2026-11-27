"""Validators for the pose_theme scheming schemas."""
from ckan.lib.navl.dictization_functions import missing


def pose_keep_topic_id(key, data, errors, context):
    """Keep a package's Discourse topic_id when an update leaves it out.

    topic_id has no form snippet, so saving the edit form submits without it
    and the update would drop it, unlinking the forum topic: the page then
    shows "Start a discussion" instead of the replies. package_update puts
    the stored package in context['package'] before validating, so carry its
    value over. An update that does send topic_id (ckanext-discourse linking
    a new topic, or an API call) is left as sent.
    """
    if data.get(key, missing) is not missing:
        return
    package = context.get('package')
    stored = (getattr(package, 'extras', None) or {}).get('topic_id')
    if stored:
        data[key] = stored
