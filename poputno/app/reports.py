import json
import os
from urllib.request import Request, urlopen

from app.db import ROOT


def query(name):
    sql = (ROOT / "analytics" / f"{name}.sql").read_text(encoding="utf-8")
    if name != "schema":
        sql += " FORMAT JSON"
    request = Request(os.environ["CLICKHOUSE_URL"] + "/?output_format_json_quote_64bit_integers=0",
                      data=sql.encode(), headers={
                          "X-ClickHouse-User": os.environ["CLICKHOUSE_USER"],
                          "X-ClickHouse-Key": os.environ["CLICKHOUSE_PASSWORD"]})
    with urlopen(request, timeout=8) as response:
        if name != "schema":
            return json.load(response)["data"]
