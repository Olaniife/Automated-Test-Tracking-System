"""Small helpers that the page templates use."""

STATUS_STYLES = {
    "Passed": "success",
    "Failed": "danger",
    "Blocked": "warning",
    "Skipped": "secondary",
    "Open": "danger",
    "Assigned": "warning",
    "In Progress": "info",
    "Resolved": "success",
    "Closed": "secondary",
    "Reopened": "danger",
    "Active": "success",
    "Planned": "info",
    "On Hold": "warning",
    "Completed": "secondary",
    "Draft": "info",
    "Inactive": "secondary",
}

SEVERITY_STYLES = {
    "Critical": "danger",
    "Major": "warning",
    "Minor": "info",
    "Trivial": "secondary",
}


def format_datetime(value):
    return value.strftime("%Y-%m-%d %H:%M") if value else ""


def format_date(value):
    return value.strftime("%Y-%m-%d") if value else ""


def register_template_helpers(app):
    app.add_template_filter(format_datetime, "datetime")
    app.add_template_filter(format_date, "date")
    # Added as globals (not a context processor) so imported macros can use them too.
    app.jinja_env.globals.update(status_styles=STATUS_STYLES, severity_styles=SEVERITY_STYLES)
