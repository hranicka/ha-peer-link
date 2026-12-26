"""Unit tests for the symmetric Peer Link JSON protocol."""
from __future__ import annotations

import pytest

from tests.conftest import load_peer_link_submodule

protocol = load_peer_link_submodule("protocol")


def test_roundtrip_messages() -> None:
    hello = protocol.build_hello(
        "instance_a",
        [
            {
                "entity_id": "sensor.temp",
                "source_domain": "sensor",
                "target_platform": "sensor",
                "mode": "read_only",
                "name": "Temp",
                "allowed_services": {},
                "bounds": {},
                "capabilities": {},
            }
        ],
    )
    parsed_hello = protocol.parse_message(protocol.encode_message(hello))
    assert parsed_hello["type"] == "hello"
    assert parsed_hello["peer_id"] == "instance_a"
    assert len(parsed_hello["entities"]) == 1

    snap = protocol.build_snapshot(
        {"sensor.temp": {"state": "21.3", "attributes": {"unit": "C"}}}
    )
    parsed_snap = protocol.parse_message(protocol.encode_message(snap))
    assert parsed_snap["states"]["sensor.temp"]["state"] == "21.3"

    sc = protocol.build_state_changed("sensor.temp", "21.5", {"changed_by": "test"})
    parsed_sc = protocol.parse_message(protocol.encode_message(sc))
    assert parsed_sc["state"] == "21.5"

    call = protocol.build_call_service("req-1", "light.hallway", "turn_on", {"brightness": 120})
    parsed_call = protocol.parse_message(protocol.encode_message(call))
    assert parsed_call["req_id"] == "req-1"
    assert parsed_call["data"] == {"brightness": 120}

    res = protocol.build_call_result("req-1", True, None)
    parsed_res = protocol.parse_message(protocol.encode_message(res))
    assert parsed_res == {"type": "call_result", "req_id": "req-1", "ok": True, "error": None}

    assert protocol.parse_message(protocol.encode_message(protocol.build_ping())) == {
        "type": "ping"
    }
    assert protocol.parse_message(protocol.encode_message(protocol.build_pong())) == {
        "type": "pong"
    }


def test_invalid_messages_rejected() -> None:
    for bad in (
        "not-json",
        "[]",
        "{}",
        '{"type":"unknown"}',
        '{"type":"hello","protocol_version":99,"peer_id":"a","entities":[]}',
        '{"type":"hello","protocol_version":1,"peer_id":"a","entities":[{"entity_id":"bad","source_domain":"bad","target_platform":"sensor","mode":"read_only","name":"x"}]}',
        '{"type":"call_service","req_id":"","entity_id":"light.a","service":"turn_on","data":{}}',
        '{"type":"call_result","req_id":"1","ok":"yes"}',
    ):
        with pytest.raises(protocol.ProtocolError):
            protocol.parse_message(bad)
