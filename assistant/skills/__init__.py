from importlib import import_module

MODULES = ["system", "media", "web", "info"]


def load_rules():
    """[(compiled_regex, handler), ...] in module order (first match wins)."""
    import re
    rules = []
    for name in MODULES:
        mod = import_module(f"assistant.skills.{name}")
        for pat, fn in getattr(mod, "RULES", []):
            rules.append((re.compile(pat), fn))
    return rules
