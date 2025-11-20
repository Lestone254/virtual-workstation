from django import template
register = template.Library()

@register.filter
def exclude_user(queryset, user):
    return queryset.exclude(id=user.id)

@register.filter
def first_user(queryset):
    """Return the first user in a queryset, or None."""
    try:
        return queryset.first()
    except IndexError:
        return None