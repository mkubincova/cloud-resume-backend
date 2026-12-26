import json

import azure.functions as func
import pytest
from azure.core.exceptions import ResourceModifiedError

import function_app
from function_app import MAX_RETRIES, increment_count


class FakeEntity(dict):
    """Behaves like a table row: dict-like, with an etag in .metadata."""

    def __init__(self, data, etag):
        super().__init__(data)
        self.metadata = {"etag": etag}


class FakeTable:
    """In-memory stand-in for TableClient.

    `conflicts` = how many updates to reject, simulating another visitor
    changing the row between our read and our write.
    """

    def __init__(self, count=0, conflicts=0):
        self.count = count
        self.conflicts = conflicts
        self.update_calls = 0

    def get_entity(self, partition_key, row_key):
        return FakeEntity(
            {"PartitionKey": partition_key, "RowKey": row_key, "count": self.count},
            etag=f"etag-{self.update_calls}",
        )

    def update_entity(self, entity, mode=None, etag=None, match_condition=None):
        self.update_calls += 1
        if self.conflicts > 0:
            self.conflicts -= 1
            self.count += 1  # the "other visitor" got in first
            raise ResourceModifiedError("row changed")
        self.count = entity["count"]


# --- unit tests: the counting logic -------------------------------------

def test_increment_adds_one():
    table = FakeTable(count=5)
    assert increment_count(table) == 6
    assert table.count == 6


def test_increment_retries_after_conflict():
    table = FakeTable(count=5, conflicts=2)
    # two other visitors land first (5 -> 7), then ours succeeds (-> 8)
    assert increment_count(table) == 8
    assert table.update_calls == 3


def test_increment_gives_up_after_max_retries():
    table = FakeTable(count=0, conflicts=MAX_RETRIES + 10)
    with pytest.raises(RuntimeError):
        increment_count(table)
    assert table.update_calls == MAX_RETRIES


# --- route tests: the HTTP endpoint ---------------------------------------

def call_route():
    req = func.HttpRequest(method="GET", url="/api/visitor-count", body=b"")
    handler = function_app.visitor_count.build().get_user_function()
    return handler(req)


def test_route_returns_new_count(monkeypatch):
    monkeypatch.setattr(function_app, "get_table_client", lambda: FakeTable(count=41))
    resp = call_route()
    assert resp.status_code == 200
    assert resp.mimetype == "application/json"
    assert json.loads(resp.get_body()) == {"count": 42}


def test_route_returns_500_when_database_fails(monkeypatch):
    def broken():
        raise RuntimeError("database unreachable")

    monkeypatch.setattr(function_app, "get_table_client", broken)
    resp = call_route()
    assert resp.status_code == 500
    assert json.loads(resp.get_body()) == {"error": "internal error"}