"""Replaces people's and groups' names before a report is written."""

# Your own words and the sites you share could give people away too.
LEFT_OUT = ("worn", "sites")


def hide_names(stats, past):
    """Copies of both with names swapped for 'Friend 1', 'Group 1' and so on.

    Everyone keeps one label throughout. The real names never reach the report.
    """
    labels, counts = {}, {}

    def label(identifier):
        if identifier not in labels:
            kind = "Group" if identifier.startswith("group:") else "Friend"
            counts[kind] = counts.get(kind, 0) + 1
            labels[identifier] = "%s %d" % (kind, counts[kind])
        return labels[identifier]

    def walk(value):
        if isinstance(value, dict):
            copy = {key: walk(item) for key, item in value.items() if key not in LEFT_OUT}
            if value.get("id") and "name" in value:
                copy["name"] = label(value["id"])
            return copy
        if isinstance(value, (list, tuple)):
            return [walk(item) for item in value]
        return value

    # Number people by rank, so that Friend 1 is the top person.
    for source in stats.values():
        for person in source.get("people", []) + source.get("groups", []):
            label(person["id"])
    return walk(stats), walk(past)
