"""Reconcile an ordered JSON match log into a final round and clip ledger."""

import json
import re
import sys
from pathlib import Path


IDENTIFIER = re.compile(r"[a-z][a-z0-9_-]{0,31}")
FIELDS = {
    "play": {"kind", "attempt", "sides", "kills", "winner"},
    "rewind": {"kind", "to"},
    "seal": {"kind"},
}


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _reject_constant(_):
    raise ValueError("invalid JSON number")


def loads(text: str):
    """Decode JSON before reconciliation, rejecting duplicate keys at any depth."""
    return json.loads(text, object_pairs_hook=_unique_object, parse_constant=_reject_constant)


def _identifier(value) -> str:
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise ValueError("invalid identifier")
    return value


def _side(value):
    if type(value) is not int or value not in (0, 1):
        raise ValueError("invalid side index")


def _validate_play(event):
    sides = event["sides"]
    if not isinstance(sides, list) or len(sides) != 2:
        raise ValueError("expected two sides")
    teams = {_identifier(name) for name in sides}
    if len(teams) != 2:
        raise ValueError("teams must be distinct")
    _side(event["winner"])
    if not isinstance(event["kills"], list):
        raise ValueError("expected a kill list")
    seen = set()
    for kill in event["kills"]:
        if not isinstance(kill, list) or len(kill) != 2:
            raise ValueError("invalid kill record")
        key = _identifier(kill[0])
        _side(kill[1])
        if key in seen:
            raise ValueError("duplicate kill in an attempt")
        seen.add(key)
    return teams


def _report(teams, attempts, active):
    score = dict.fromkeys(sorted(teams), 0)
    rounds, clips = [], []
    for number, (attempt, event) in enumerate(active.items(), 1):
        sides = event["sides"]
        winner = sides[event["winner"]]
        score[winner] += 1
        rounds.append({"round": number, "attempt": attempt, "winner": winner})
        for kill, side in event["kills"]:
            clips.append({"round": number, "attempt": attempt, "kill": kill, "team": sides[side]})
    voided = [attempt for attempt in attempts if attempt not in active]
    return {"score": score, "rounds": rounds, "clips": clips, "voided": voided}


def reconcile(events: list) -> dict:
    """Return a complete report or raise ValueError. The input is never modified."""
    if not isinstance(events, list):
        raise ValueError("expected an event list")
    teams = None
    # Both dictionaries preserve play order. Only the active stack ever shrinks.
    attempts = {}
    active = {}
    for index, event in enumerate(events):
        if not isinstance(event, dict):
            raise ValueError("expected an event object")
        kind = event.get("kind")
        if not isinstance(kind, str) or kind not in FIELDS or event.keys() != FIELDS[kind]:
            raise ValueError("invalid event fields")
        if kind == "play":
            attempt = _identifier(event["attempt"])
            if attempt in attempts:
                raise ValueError("duplicate attempt")
            roster = _validate_play(event)
            if teams is None:
                teams = roster
            elif teams != roster:
                raise ValueError("team roster changed")
            attempts[attempt] = None
            active[attempt] = event
        elif kind == "rewind":
            target = _identifier(event["to"])
            if target not in active:
                raise ValueError("inactive rewind target")
            # popitem() is LIFO. The target itself is part of the invalidated suffix.
            while target in active:
                active.popitem()
        else:
            if index != len(events) - 1 or not active:
                raise ValueError("seal requires a nonempty final ledger")
            return _report(teams, attempts, active)
    raise ValueError("missing final seal")


def main(argv: list[str]) -> int:
    usage = "Usage: python tools/ledger.py FILE\nRead a UTF-8 JSON event list. Use - for standard input."
    if argv in (["-h"], ["--help"]):
        print(usage)
        return 0
    if len(argv) != 1:
        print(usage, file=sys.stderr)
        return 2
    try:
        data = sys.stdin.buffer.read() if argv[0] == "-" else Path(argv[0]).read_bytes()
        report = reconcile(loads(data.decode("utf-8")))
    except (OSError, ValueError, RecursionError):
        print("Invalid or unreadable match log.", file=sys.stderr)
        return 2
    print(json.dumps(report, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
