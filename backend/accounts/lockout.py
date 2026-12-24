def axes_username(request, credentials):
    """The API sends "email" and Django admin sends "username"."""
    credentials = credentials or {}
    value = (
        credentials.get("email")
        or credentials.get("username")
        or request.POST.get("username")
        or ""
    )
    return value.strip().lower()
