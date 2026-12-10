from django.conf import settings


def asset_version(request):
    """Changes whenever a CSS or JS file does, so browsers never use a stale copy."""
    files = (settings.BASE_DIR / "static").rglob("*.*")
    return {"asset_version": int(max((f.stat().st_mtime for f in files), default=0))}
