"""Small presentation filters; calculations remain in Python/services."""

from django import template

from wallet.utils import (
    format_date_npt,
    format_datetime_npt,
    format_npr,
    format_phone,
    initials as make_initials,
)


register = template.Library()


@register.filter
def npr(paisa):
    return format_npr(paisa)


@register.filter
def npt(value):
    return format_datetime_npt(value)


@register.filter
def npt_date(value):
    return format_date_npt(value)


@register.filter
def phone(value):
    return format_phone(value)


@register.filter
def initials(value):
    return make_initials(value)


@register.filter
def add_class(field, css_class):
    """Render a Django form field with an additional CSS class."""
    if not hasattr(field, "as_widget"):
        return field
    existing = field.field.widget.attrs.get("class", "")
    classes = f"{existing} {css_class}".strip()
    return field.as_widget(attrs={"class": classes})
