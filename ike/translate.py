"""Preferences for sites the local engine should always translate."""

SITES_MAX = 200


def language_code(code):
    """Match preferences across regional variants of the same language."""
    return (code or "").replace("_", "-").split("-", 1)[0].lower()


def same_language(source, target):
    return bool(source and target and language_code(source) == language_code(target))


def preferences(cfg, key):
    values = cfg.get(key)
    return [value for value in values if isinstance(value, str) and value] if isinstance(values, list) else []


def preference(cfg, key, value):
    return bool(value) and value in preferences(cfg, key)


def set_preference(cfg, key, value, on):
    values = [entry for entry in preferences(cfg, key) if entry != value]
    if on and value:
        values.append(value)
    cfg[key] = values[-SITES_MAX:]


def excluded(cfg, host, language):
    return (preference(cfg, "translate_never_sites", host.lower())
            or preference(cfg, "translate_never_languages", language_code(language)))


def always(cfg, host):
    """Is host one of the sites always translated?"""
    return preference(cfg, "translate_sites", (host or "").lower())


def set_always(cfg, host, on):
    """Add host to the sites always translated, or take it away."""
    set_preference(cfg, "translate_sites", (host or "").lower(), on)
