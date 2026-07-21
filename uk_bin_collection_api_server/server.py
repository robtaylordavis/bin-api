# server.py

import connexion
from connexion.exceptions import OAuthProblem
from uk_bin_collection.uk_bin_collection.collect_data import UKBinCollectionApp
from werkzeug.exceptions import BadGateway
import hmac
import json
import logging
import os
import traceback


# --- Binzy local change: API-key auth for the x-api-key security scheme in
# swagger.yaml. This endpoint fetches a caller-supplied `url` server-side and
# dynamically imports a council module by name, so it must never be reachable
# unauthenticated. Fails closed: if BIN_API_SECRET_ACCESS_KEY is unset, every
# request is rejected rather than silently running open.
def apikey_auth(token, required_scopes=None):
    expected = os.environ.get("BIN_API_SECRET_ACCESS_KEY")
    if not expected:
        logging.error("BIN_API_SECRET_ACCESS_KEY is not set; rejecting request")
        raise OAuthProblem("Server API key not configured")
    if not token or not hmac.compare_digest(str(token), expected):
        raise OAuthProblem("Invalid API key")
    return {"sub": "edge-function"}


def council_data(
    council,
    url,
    postcode=None,
    uprn=None,
    house_number=None,
    usrn=None,
    skip_get_url=False,
    web_driver=None,
):
    args = [council, url]

    if uprn:
        args.append(f"-u={uprn}")
    if postcode:
        args.append(f"-p={postcode}")
    if house_number:
        args.append(f"-n={house_number}")
    if usrn:
        args.append(f"-us={usrn}")

    if web_driver:
        args.append(f"-w={web_driver}")
    if skip_get_url is True:
        args.append(f"-s")

    try:
        CollectData = UKBinCollectionApp()
        CollectData.set_args(args)
        result = CollectData.run()
    except Exception as err:
        logging.error(traceback.format_exc())
        logging.info(f"Schema: {err}")
        raise err

    # Binzy-local: a scraper crash raises above and Connexion returns 5xx. But
    # some council modules report failure as a *successful* HTTP 200 whose body
    # is an {"error": ...} payload instead of raising. Surface that as a 502 so
    # the edge function and client record an honest failure — the server-side
    # mirror of the guard in the fetch-bin-data edge function.
    try:
        parsed = json.loads(result) if isinstance(result, str) else result
    except (ValueError, TypeError):
        parsed = None
    if isinstance(parsed, dict) and parsed.get("error"):
        message = str(parsed.get("error"))
        logging.error(f"Council scrape returned a 200 error payload: {message}")
        raise BadGateway(description=message[:200])

    return result


def create_app():
    app = connexion.App(__name__, specification_dir="./")
    app.add_api("swagger.yaml")
    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=9999)
