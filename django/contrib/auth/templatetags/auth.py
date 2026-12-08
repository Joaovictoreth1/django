from django.contrib.auth.hashers import UNUSABLE_PASSWORD_PREFIX, identify_hasher
from django.template import Library, Node, TemplateSyntaxError
from django.utils.html import format_html, format_html_join
from django.utils.translation import gettext

register = Library()


class ObjectPermissionNode(Node):
    def __init__(self, user, permission, obj, target):
        self.user = user
        self.permission = permission
        self.obj = obj
        self.target = target

    def render(self, context):
        user = self.user.resolve(context, ignore_failures=True)
        permission = self.permission.resolve(context, ignore_failures=True)
        obj = self.obj.resolve(context, ignore_failures=True)
        context[self.target] = (
            user is not None
            and permission is not None
            and obj is not None
            and user.has_perm(permission, obj)
        )
        return ""


@register.tag
def has_object_perm(parser, token):
    bits = token.split_contents()
    if len(bits) != 6 or bits[4] != "as":
        raise TemplateSyntaxError(
            "'has_object_perm' requires 'user permission object as variable'."
        )
    return ObjectPermissionNode(
        *(parser.compile_filter(bit) for bit in bits[1:4]), bits[5]
    )


@register.simple_tag
def render_password_as_hash(value):
    if not value or value.startswith(UNUSABLE_PASSWORD_PREFIX):
        return format_html("<p><strong>{}</strong></p>", gettext("No password set."))
    try:
        hasher = identify_hasher(value)
        hashed_summary = hasher.safe_summary(value)
    except ValueError:
        return format_html(
            "<p><strong>{}</strong></p>",
            gettext("Invalid password format or unknown hashing algorithm."),
        )
    items = [(gettext(key), val) for key, val in hashed_summary.items()]
    return format_html(
        "<p>{}</p>",
        format_html_join(" ", "<strong>{}</strong>: <bdi>{}</bdi>", items),
    )
