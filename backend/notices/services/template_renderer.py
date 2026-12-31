import re


PLACEHOLDER_PATTERN = re.compile(r"{{\s*([^{}]+?)\s*}}")


class TemplateValidationError(ValueError):
    pass


def normalize_variable_name(value):
    return " ".join(str(value).strip().lower().split())


def extract_variables(*templates):
    variables = set()
    for template in templates:
        text = template or ""
        variables.update(normalize_variable_name(match) for match in PLACEHOLDER_PATTERN.findall(text))
        remainder = PLACEHOLDER_PATTERN.sub("", text)
        if "{{" in remainder or "}}" in remainder:
            raise TemplateValidationError(
                "A template variable has unmatched curly braces. Use the format {{ column name }}."
            )
    return variables


def validate_templates(available_columns, *templates):
    requested = extract_variables(*templates)
    unknown = sorted(requested - set(available_columns))
    if unknown:
        formatted = ", ".join(f"{{{{ {name} }}}}" for name in unknown)
        raise TemplateValidationError(
            f"These variables do not match any file column: {formatted}."
        )
    return sorted(requested)


def render_template(template, values):
    def replace(match):
        key = normalize_variable_name(match.group(1))
        return str(values.get(key, ""))

    return PLACEHOLDER_PATTERN.sub(replace, template or "")


def render_subject(template, values):
    return render_template(template, values).replace("\r", " ").replace("\n", " ")
