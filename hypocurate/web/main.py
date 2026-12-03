"""The ASGI entry point: `uvicorn hypocurate.web.main:app`. Settings are read at start-up; the cap values the service
holds are recorded once here, at the service's start (Stage B merge 2), never when a page is read."""
from hypocurate.web.app import create_app, record_caps

app = create_app()
record_caps(app)
