"""Template filters to apply styles to accounts forms.

`field_class` adds the given CSS classes and `is-invalid` if the field has
errors. Loaded with `{% load form_tags %}` in templates.
"""
from django import template

register = template.Library()


@register.filter
def field_class(field, css):
    classes = css
    if field.errors:
        classes += " is-invalid"
    return field.as_widget(attrs={"class": classes})
