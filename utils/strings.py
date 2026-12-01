def name_key(name: str) -> str:
    """Canonical form used for uniqueness and lookups: ``" ServerA "`` -> ``"servera"``."""
    return name.strip().casefold()
