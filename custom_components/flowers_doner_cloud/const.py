"""Names and values used across the integration."""

from datetime import timedelta

DOMAIN = "flowers_doner_cloud"
VERSION = "0.1.0"

SITE = "https://flowers.doner.cloud"
URL = f"{SITE}/ha/v1"
PRIVACY = {"pl": "https://doner.cloud/prywatnosc/", "en": "https://doner.cloud/en/privacy/"}

INTERVAL = timedelta(minutes=15)
# How long the last list is shown when the service does not respond.
KEEP = timedelta(hours=3)
