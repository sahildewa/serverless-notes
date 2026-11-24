"""
Serverless Notes API
====================

This single Lambda function is the whole backend for the notes app. It is
written for an API Gateway *HTTP API* using payload format version 2.0.

Routes handled:
    GET    /notes        -> return every saved note
    POST   /notes        -> save a new note
    DELETE /notes/{id}   -> delete one note by its id
    OPTIONS (any route)  -> CORS preflight response

Data lives in DynamoDB. The table name comes from the TABLE_NAME environment
variable, so nothing about your AWS account is hardcoded here.
"""

import json
import logging
import os
import uuid
from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError

# ---------------------------------------------------------------------------
# Setup
# ---------------------------------------------------------------------------

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Read the table name from the environment variable you set in the Lambda
# console. Failing loudly here makes a missing setting obvious in the logs.
TABLE_NAME = os.environ.get("TABLE_NAME")
if not TABLE_NAME:
    raise RuntimeError("The TABLE_NAME environment variable is not set.")

# boto3 talks to AWS for us. Creating the resource outside the handler means
# Lambda can reuse the connection while the function stays warm.
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(TABLE_NAME)

# CORS headers are added to every response, including errors, so the browser
# is allowed to read the result. "*" allows any origin; tighten this later.
CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "Content-Type",
    "Access-Control-Allow-Methods": "GET,POST,DELETE,OPTIONS",
    "Content-Type": "application/json",
}


def make_response(status_code, payload=None):
    """Build the JSON response shape API Gateway expects.

    A status code, the CORS headers, and a JSON string body. When payload is
    None (for example a 204 preflight response) the body is left empty.
    """
    return {
        "statusCode": status_code,
        "headers": CORS_HEADERS,
        "body": "" if payload is None else json.dumps(payload),
    }


# ---------------------------------------------------------------------------
# Route handlers
# ---------------------------------------------------------------------------


def list_notes():
    """GET /notes - read every note with a DynamoDB Scan.

    Scan returns at most 1 MB per call, so we keep asking for the next page
    until DynamoDB stops giving us a LastEvaluatedKey.
    """
    try:
        items = []
        scan_kwargs = {}

        while True:
            result = table.scan(**scan_kwargs)
            items.extend(result.get("Items", []))

            last_key = result.get("LastEvaluatedKey")
            if not last_key:
                break
            scan_kwargs["ExclusiveStartKey"] = last_key

        # Newest first, so the UI shows fresh notes at the top.
        items.sort(key=lambda item: item.get("created", ""), reverse=True)
        return make_response(200, items)

    except ClientError:
        logger.exception("Scan failed for table %s", TABLE_NAME)
        return make_response(500, {"error": "Could not read notes."})


def create_note(event):
    """POST /notes - validate the text and save a new item.

    The browser sends a JSON body like {"text": "buy milk"}. We add the id and
    timestamp on the server so the client cannot choose them.
    """
    try:
        body = json.loads(event.get("body") or "{}")
    except (TypeError, ValueError):
        return make_response(400, {"error": "Request body must be valid JSON."})

    text = (body.get("text") or "").strip()
    if not text:
        return make_response(400, {"error": "The note text cannot be empty."})

    note = {
        "id": str(uuid.uuid4()),
        "text": text,
        "created": datetime.now(timezone.utc).isoformat(),
    }

    try:
        table.put_item(Item=note)
    except ClientError:
        logger.exception("PutItem failed for table %s", TABLE_NAME)
        return make_response(500, {"error": "Could not save the note."})

    return make_response(201, note)


def delete_note(event, path):
    """DELETE /notes/{id} - remove one item by its partition key.

    API Gateway can give us the id in pathParameters. If that is missing we
    read it from the raw path instead, so the function works either way.
    """
    path_parameters = event.get("pathParameters") or {}
    note_id = path_parameters.get("id")

    if not note_id:
        note_id = path.split("/notes/", 1)[-1]

    note_id = (note_id or "").strip()
    if not note_id:
        return make_response(400, {"error": "Missing note id."})

    try:
        table.delete_item(Key={"id": note_id})
    except ClientError:
        logger.exception("DeleteItem failed for table %s", TABLE_NAME)
        return make_response(500, {"error": "Could not delete the note."})

    return make_response(200, {"deleted": note_id})


# ---------------------------------------------------------------------------
# Lambda entry point
# ---------------------------------------------------------------------------


def lambda_handler(event, context):
    """API Gateway calls this function for every request.

    For HTTP APIs (payload v2.0) the method lives in
    event["requestContext"]["http"]["method"] and the path in event["rawPath"].
    """
    http = event.get("requestContext", {}).get("http", {})
    method = (http.get("method") or event.get("httpMethod") or "").upper()
    raw_path = event.get("rawPath") or event.get("path") or "/"
    path = raw_path.rstrip("/") or "/"

    # The browser sends OPTIONS before a cross-origin POST/DELETE. Answer it
    # directly and do not touch DynamoDB.
    if method == "OPTIONS":
        return make_response(204)

    try:
        if method == "GET" and path == "/notes":
            return list_notes()

        if method == "POST" and path == "/notes":
            return create_note(event)

        if method == "DELETE" and path.startswith("/notes/"):
            return delete_note(event, path)

        return make_response(404, {"error": "Route not found."})

    except Exception:
        # Last-resort safety net: log the real error and still return CORS
        # headers so the browser shows the message instead of hiding it.
        logger.exception("Unhandled error for %s %s", method, path)
        return make_response(500, {"error": "Internal server error."})
