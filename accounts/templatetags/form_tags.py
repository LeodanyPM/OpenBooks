from django import template

register = template.Library()


@register.filter
def field_class(field, css):
    classes = css
    if field.errors:
        classes += " is-invalid"
    return field.as_widget(attrs={"class": classes})
