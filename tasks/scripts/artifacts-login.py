#!/usr/bin/env python3
"""Sign a pipeline step in to the Exarep artifact repository.

Gets a token with the artifacts-pipeline client credentials and writes Maven,
npm and pip configuration into $HOME. Pipeline tokens are read-only and short
lived, so run this in the same task as the build, right before it.

Environment:
    EXAREP_ARTIFACTS_CLIENT_SECRET  required
    EXAREP_ARTIFACTS_CLIENT_ID      default artifacts-pipeline
    EXAREP_ISSUER                   default https://auth.exarep.com/realms/exarep
    EXAREP_ARTIFACTS_URL            default https://artifacts.exarep.com
"""

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ISSUER = os.environ.get("EXAREP_ISSUER", "https://auth.exarep.com/realms/exarep").rstrip("/")
BASE_URL = os.environ.get("EXAREP_ARTIFACTS_URL", "https://artifacts.exarep.com").rstrip("/")
HOST = urllib.parse.urlparse(BASE_URL).hostname

MAVEN_SETTINGS = """<?xml version="1.0" encoding="UTF-8"?>
<settings xmlns="http://maven.apache.org/SETTINGS/1.2.0">
  <servers>
    <server>
      <id>exarep</id>
      <configuration>
        <httpHeaders>
          <property>
            <name>Authorization</name>
            <value>Bearer {token}</value>
          </property>
        </httpHeaders>
      </configuration>
    </server>
  </servers>
  <mirrors>
    <mirror>
      <id>exarep</id>
      <mirrorOf>*</mirrorOf>
      <url>{base}/maven/</url>
    </mirror>
  </mirrors>
</settings>
"""


def get_token():
    secret = os.environ.get("EXAREP_ARTIFACTS_CLIENT_SECRET")
    if not secret:
        sys.exit("EXAREP_ARTIFACTS_CLIENT_SECRET is not set.")
    data = urllib.parse.urlencode({
        "grant_type": "client_credentials",
        "client_id": os.environ.get("EXAREP_ARTIFACTS_CLIENT_ID", "artifacts-pipeline"),
        "client_secret": secret,
    }).encode()
    try:
        with urllib.request.urlopen(f"{ISSUER}/protocol/openid-connect/token", data, timeout=30) as response:
            body = json.load(response)
    except urllib.error.HTTPError as error:
        sys.exit(f"Token request to {ISSUER} failed: HTTP {error.code}.")
    if "access_token" not in body:
        sys.exit("Token request did not return an access token.")
    return body["access_token"]


def write_private(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as handle:
        handle.write(content)


def main():
    token = get_token()
    home = Path(os.environ["HOME"])
    write_private(home / ".m2" / "settings.xml", MAVEN_SETTINGS.format(token=token, base=BASE_URL))
    write_private(home / ".npmrc", f"registry={BASE_URL}/npm/\n//{HOST}/:_authToken={token}\n")
    write_private(home / ".config" / "pip" / "pip.conf", f"[global]\nindex-url = {BASE_URL}/pypi/simple/\n")
    write_private(home / ".netrc", f"machine {HOST} login token password {token}\n")
    print(f"Signed in to {BASE_URL}; wrote Maven, npm and pip configuration to {home}.")


if __name__ == "__main__":
    main()
