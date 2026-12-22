import json
import logging
import os

# TODO: fix resolution warning
import azure.functions as func
from azure.core import MatchConditions
from azure.core.exceptions import ResourceModifiedError
from azure.data.tables import TableClient, UpdateMode

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)

TABLE_NAME = "visitors"
PARTITION_KEY = "resume"
ROW_KEY = "counter"
MAX_RETRIES = 5


def get_table_client() -> TableClient:
    return TableClient.from_connection_string(
        os.environ["COSMOS_TABLE_CONNECTION_STRING"], table_name=TABLE_NAME
    )


def increment_count(table) -> int:
    """Add 1 to the stored count and return the new total."""
    for _ in range(MAX_RETRIES):
        entity = table.get_entity(PARTITION_KEY, ROW_KEY)
        entity["count"] = int(entity["count"]) + 1
        try:
            table.update_entity(
                entity,
                mode=UpdateMode.REPLACE,
                etag=entity.metadata["etag"],
                match_condition=MatchConditions.IfNotModified,
            )
            return entity["count"]
        except ResourceModifiedError:
            continue
    raise RuntimeError("Could not update the counter after several retries")


@app.route(route="visitor-count", methods=["GET"])
def visitor_count(req: func.HttpRequest) -> func.HttpResponse:
    try:
        count = increment_count(get_table_client())
        return func.HttpResponse(
            json.dumps({"count": count}),
            mimetype="application/json",
            status_code=200,
        )
    except Exception:
        logging.exception("Visitor counter failed")
        return func.HttpResponse(
            json.dumps({"error": "internal error"}),
            mimetype="application/json",
            status_code=500,
        )