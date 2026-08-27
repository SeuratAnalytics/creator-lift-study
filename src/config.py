"""Configuration, read from the environment.

Credentials are never hardcoded and never committed. The study publishes
this repository (pre-analysis plan section 10), so a credential written
into source would ship with the study and remain in git history.
"""

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = REPO_ROOT / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

DFS_BASE = "https://api.dataforseo.com"

# Endpoint is pinned here deliberately. The proprietary DataForSEO Trends
# product lives at a different path and is NOT interchangeable: it is built
# on a private clickstream index that no reader can verify against public
# Google Trends, which would break the reproducibility claim the study rests
# on. See handoff brief section 4.2.
TRENDS_POST = "/v3/keywords_data/google_trends/explore/task_post"
TRENDS_READY = "/v3/keywords_data/google_trends/explore/tasks_ready"
TRENDS_GET = "/v3/keywords_data/google_trends/explore/task_get"
USER_DATA = "/v3/appendix/user_data"

# Fixed retrieval parameters. These are pre-registered and must not vary
# across events or across repeated pulls of the same series.
LOCATION_NAME = "United States"
LANGUAGE_CODE = "en"
TRENDS_TYPE = "web"          # branded search demand, not YouTube-internal search
CATEGORY_CODE = 0            # all categories
ITEM_TYPES = ["google_trends_graph"]

# Outcome series are retrieved ONE KEYWORD PER REQUEST.
#
# Google Trends normalizes the 0-100 scale across the keywords within a
# single request: whichever keyword-date has the highest volume becomes 100
# and everything else is expressed relative to it. Batching a small brand
# with a large one therefore crushes the small brand toward zero, and the
# section 3.3.5 zero-fraction exclusion would then be deciding sample
# membership on the basis of who it was batched with. That is an analyst
# artifact, not a property of the brand.
#
# Nothing is lost by pulling singly. Plan section 4.2 standardizes within
# brand before modeling, and Pearson correlation for donor selection is
# scale-invariant, so cross-brand comparability was never required.
MAX_KEYWORDS_PER_OUTCOME_REQUEST = 1

# Plan section 4.2: at least five pulls per series, separated by at least
# one hour, analyzed as the pointwise mean.
PULLS_PER_SERIES = 5
MIN_SECONDS_BETWEEN_PULLS = 3600

# Plan section 3.3.5 exclusion bounds.
MAX_MEAN_CV = 0.15           # cross-pull coefficient of variation ceiling
MAX_ZERO_FRACTION = 0.10     # pre-period zero-value ceiling


class MissingCredential(RuntimeError):
    pass


def dfs_auth() -> tuple[str, str]:
    """Return (login, password) for HTTP Basic auth.

    Accepts either DATAFORSEO_LOGIN + DATAFORSEO_PASSWORD, or a single
    pre-encoded DATAFORSEO_AUTH holding base64 of "login:password" as shown
    in the DataForSEO dashboard.
    """
    login = os.environ.get("DATAFORSEO_LOGIN")
    password = os.environ.get("DATAFORSEO_PASSWORD")
    if login and password:
        return login, password

    packed = os.environ.get("DATAFORSEO_AUTH")
    if packed:
        import base64
        try:
            decoded = base64.b64decode(packed).decode("utf-8")
            login, _, password = decoded.partition(":")
        except Exception as exc:
            raise MissingCredential(
                "DATAFORSEO_AUTH is set but is not valid base64 of login:password"
            ) from exc
        if login and password:
            return login, password

    raise MissingCredential(
        "Set DATAFORSEO_LOGIN and DATAFORSEO_PASSWORD, or DATAFORSEO_AUTH, "
        "in your environment or .env file. See .env.example."
    )


def youtube_key() -> str:
    key = os.environ.get("YOUTUBE_API_KEY")
    if not key:
        raise MissingCredential(
            "Set YOUTUBE_API_KEY in your environment or .env file. See .env.example."
        )
    return key
