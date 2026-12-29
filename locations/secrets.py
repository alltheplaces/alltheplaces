import json
import os
from functools import cache


@cache
def _load_json_secrets() -> dict:
    if path := os.environ.get("ATP_SECRETS_FILE"):
        with open(path) as f:
            return json.load(f)
    if secret_id := os.environ.get("ATP_AWS_SECRET_ID"):
        import boto3

        return json.loads(boto3.client("secretsmanager").get_secret_value(SecretId=secret_id)["SecretString"])
    return {}


def get_secret(name: str) -> str:
    """
    Return the secret called `name`, for sources that need a private API key.

    Looked up in order: the environment variable `name` (how the PR checks get
    them, see ci/buildspec.yml), the JSON file named by `ATP_SECRETS_FILE`, then
    the JSON secret in AWS Secrets Manager named by `ATP_AWS_SECRET_ID` (how the
    weekly run gets them). Never commit a key to the repo.

    Raises KeyError if the secret isn't available so the spider fails loudly.
    """
    if name in os.environ:
        return os.environ[name]
    try:
        return _load_json_secrets()[name]
    except KeyError:
        raise KeyError(
            f"Secret {name!r} is not set in the environment, ATP_SECRETS_FILE or ATP_AWS_SECRET_ID"
        ) from None
