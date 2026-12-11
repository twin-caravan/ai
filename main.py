"""Internal HTTP API for the local demo."""

import json
import os
import secrets
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException
from jsonschema import Draft202012Validator

import merchant
from model_client import model_enabled, model_name

app = FastAPI()


def authorize(key):
    if not secrets.compare_digest(
        key or "", os.getenv("AI_INTERNAL_KEY", "local-demo")
    ):
        raise HTTPException(401)


SPEC = json.loads((Path(__file__).parent / "shared/openapi.json").read_text())


def validate_input(path, data):
    schema = SPEC["paths"]["/internal/v1/" + path]["post"]["requestBody"]["content"][
        "application/json"
    ]["schema"]
    validator = Draft202012Validator({**schema, "components": SPEC["components"]})
    if not validator.is_valid(data):
        raise HTTPException(422, "Invalid AI request")


@app.get("/health")
def health():
    return {
        "ok": True,
        "model": model_name(),
        "mode": "live" if model_enabled() else "template",
    }


@app.post("/internal/v1/outfit-tags")
def outfit(data: dict, x_internal_key: str = Header(default="")):
    authorize(x_internal_key)
    validate_input("outfit-tags", data)
    try:
        return merchant.outfit(data)
    except merchant.UnknownOutfit:
        raise HTTPException(404) from None


@app.post("/internal/v1/story")
def story(data: dict, x_internal_key: str = Header(default="")):
    authorize(x_internal_key)
    validate_input("story", data)
    return merchant.story(data)


@app.post("/internal/v1/connection")
def connection(data: dict, x_internal_key: str = Header(default="")):
    authorize(x_internal_key)
    validate_input("connection", data)
    return merchant.connection(data)
