"""Battery alert logic for Novus Battery."""


def alerts(pct, state, low, sent):
    """Return notifications that should be displayed now."""

    if state:
        sent -= {"low", "critical"}

        if pct == 100 and "full" not in sent:
            sent.add("full")
            return ["Mouse fully charged"]

        return []

    sent.discard("full")

    if pct > low:
        sent -= {"low", "critical"}

    elif pct <= 10 and "critical" not in sent:
        sent |= {"low", "critical"}
        return [f"Battery critical: {pct}%"]

    elif "low" not in sent:
        sent.add("low")
        return [f"Battery low: {pct}%"]

    return []
