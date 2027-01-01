"""Module 3 and 4: link check endpoint."""
from flask import Blueprint, jsonify, request
from pydantic import BaseModel, Field, HttpUrl, ValidationError

from checks.link import scan_url
from checks.ssrf import BlockedURL

links = Blueprint("links", __name__)


class LinkRequest(BaseModel):
    url: HttpUrl = Field(max_length=2048)  # http and https only


@links.post("/api/scan/link")
def scan_link():
    try:
        data = LinkRequest.model_validate(request.get_json(silent=True))
    except ValidationError:
        return jsonify(error="Please send a valid http/https URL"), 400
    try:
        return jsonify(scan_url(str(data.url)))
    except BlockedURL as error:
        return jsonify(error=f"Link blocked: {error}"), 400
