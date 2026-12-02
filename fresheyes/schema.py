"""Checks an answer against its step's JSON schema (spec.md, Formats).

claude's --json-schema already shapes the answer; code checks it again, so an
answer outside its schema is a failed process (retried, then incomplete),
never a half-read verdict. Only the parts of JSON Schema the shipped schemas
use: type, required, properties, additionalProperties false, items, enum.
"""

_TYPES = {
    'object': dict,
    'array': list,
    'string': str,
    'integer': int,
    'number': (int, float),
    'boolean': bool,
    'null': type(None),
}


def _type_ok(value, name):
    """Returns whether value has the JSON type name."""
    if name in ('integer', 'number') and isinstance(value, bool):
        return False
    return isinstance(value, _TYPES[name])


def errors(value, schema, where='answer'):
    """Returns what is wrong with value against schema, as plain lines.

    Args:
        value: The parsed answer.
        schema: The schema, a dict.
        where: The path shown in each line.

    Returns:
        A list of strings; empty when the value fits.
    """
    found = []
    kinds = schema.get('type')
    if kinds is not None:
        names = kinds if isinstance(kinds, list) else [kinds]
        if not any(_type_ok(value, name) for name in names):
            return [f'{where} is not {"/".join(names)}']
    if 'enum' in schema and value not in schema['enum']:
        found.append(f'{where} is not one of {schema["enum"]}')
    if isinstance(value, dict):
        properties = schema.get('properties', {})
        for key in schema.get('required', []):
            if key not in value:
                found.append(f'{where}.{key} is missing')
        for key, item in value.items():
            if key in properties:
                found.extend(errors(item, properties[key], f'{where}.{key}'))
            elif schema.get('additionalProperties') is False:
                found.append(f'{where}.{key} is not allowed')
    if isinstance(value, list) and 'items' in schema:
        for index, item in enumerate(value):
            found.extend(errors(item, schema['items'], f'{where}[{index}]'))
    return found
