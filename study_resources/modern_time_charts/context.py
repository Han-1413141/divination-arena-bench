"""Retain the native question and calendar while removing the original method's second chart."""
import re

MARKER = "【六爻排盘】"
CALENDAR_PREFIXES = ("自明日起", "自次月起", "自次年起", "原盘当地时间为")
DATE_SERIES = re.compile(r"^20\d{2}-\d{2}-\d{2}\s*[^:：]*[、，,]")
CLOCK_IN_DATE = re.compile(r"(?<=日)\s*(?:[01]?\d|2[0-3])[:：][0-5]\d(?:[:：][0-5]\d)?")


def shared_context(context):
    if MARKER not in context:
        return context, False
    facts, table = context.split(MARKER, 1)
    calendar = []
    for line in table.splitlines():
        stripped = line.strip()
        if stripped.startswith(CALENDAR_PREFIXES) or DATE_SERIES.match(stripped):
            calendar.append(CLOCK_IN_DATE.sub("", stripped))
    if not facts.strip() or not calendar:
        raise ValueError("Native fact text or calendar tail could not be separated")
    return "\n".join([facts.strip(), "", *calendar]), True
