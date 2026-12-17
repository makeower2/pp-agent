"""Minimal JSON-Schema-subset validator (type, enum, properties, items, minimum, additionalProperties) - stdlib only."""
def validate(data, schema, path="$"):
    errs = []
    t = schema.get("type")
    tm = {"object": dict, "array": list, "string": str, "boolean": bool, "integer": int, "number": (int, float)}
    if t:
        ok = isinstance(data, tm[t]) and not (t in ("integer", "number") and isinstance(data, bool))
        if not ok:
            return [f"{path}: expected {t}"]
    if "enum" in schema and data not in schema["enum"]:
        errs.append(f"{path}: must be one of {schema['enum']}")
    if "minimum" in schema and isinstance(data, (int, float)) and data < schema["minimum"]:
        errs.append(f"{path}: must be >= {schema['minimum']}")
    if isinstance(data, dict):
        props = schema.get("properties", {})
        for k, v in data.items():
            if k in props:
                errs += validate(v, props[k], f"{path}.{k}")
            elif isinstance(schema.get("additionalProperties"), dict):
                errs += validate(v, schema["additionalProperties"], f"{path}.{k}")
    if isinstance(data, list) and "items" in schema:
        for i, v in enumerate(data):
            errs += validate(v, schema["items"], f"{path}[{i}]")
    return errs
