# Secrets

Prefer sources that need no credentials. When a source offers openly licensed data but insists on a
registered API key, never put the key in a spider. Read it with `get_secret`:

```python
from locations.secrets import get_secret

async def start(self):
    yield Request(self.url, headers={"X-Api-Key": get_secret("EXAMPLE_API_KEY")})
```

Call it at request time (in `start`), not at import time, so loading other spiders never depends on it.

`get_secret(name)` returns the first match of: the environment variable `name`; the entry in the JSON file named by
`ATP_SECRETS_FILE` (`{"EXAMPLE_API_KEY": "..."}`); the entry in the AWS Secrets Manager JSON secret named by
`ATP_AWS_SECRET_ID`. Otherwise it raises `KeyError`.

## Running locally

```
EXAMPLE_API_KEY=... uv run scrapy crawl example_spider
```

or put keys in a JSON file outside the repo and set `ATP_SECRETS_FILE=/path/to/secrets.json`.

## Running in CI and the weekly run

Maintainers add the key to the `alltheplaces` secret in AWS Secrets Manager.

- PR checks (CodeBuild): also list it under `env.secrets-manager` in `ci/buildspec.yml`, which exposes it as an
  environment variable.
- Weekly run (the Docker image): the `Dockerfile` sets `ATP_AWS_SECRET_ID=alltheplaces`, so `get_secret` reads the
  key straight from Secrets Manager. No per-key change is needed, but the weekly task's IAM role must be allowed
  `secretsmanager:GetSecretValue` on that secret.

In your PR, say which key is needed and how a maintainer can register for one. Keys must never be committed,
logged or put in item output.
