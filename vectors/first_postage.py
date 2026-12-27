"""Reads the first implementation's postage vectors (document A)."""
import json
import os

import beefip as B

X = bytes.fromhex


def _sample(d, at_least=False):
    p = d["profile"]

    def layout(b):
        if b[0] != 1 or not 35 <= len(b) <= 80:
            raise B.Refused("REFUSED-DECODE", "payload layout")
    return B.Profile(p["securityLevel"], p["protocol"], p["recordKeyId"], X(p["stampTagHex"]),
                     lambda b: len(b) >= 34, layout, lambda b: b[1:34], lambda b: p["stampKeyId"],
                     at_least=at_least)


def _code(fn, *a, **kw):
    try:
        return "VERIFIED", fn(*a, **kw)
    except B.Refused as e:
        return e.args[0], None


def _stamp_ok(r, want):
    return (r["identity"].hex() == want["minterHex"] and r["sheet"][::-1].hex() == want["sheetTxid"]
            and r["vout"] == want["vout"] and r["value"] == want["value"] and r["height"] == want["height"]
            and r["payload"].hex() == want["payloadHex"] and r["made_out"] == want["madeOut"]
            and r["carrier"][::-1].hex() == want["carrier"])


def read(root, note):
    vec = os.path.join(root, "bcommon/testdata/vectors")
    d = json.load(open(os.path.join(vec, "postage-v1.json")))
    heads = {b["height"]: X(b["rootHex"])[::-1] for b in d["blocks"]}
    door = int(d["doorKeyHex"], 16)

    def prof(c):
        if c.get("profile") == "interest" or c.get("kind") == "standing":
            return B.INTEREST
        return _sample(d, c.get("atLeast", False))
    for c in d["cases"]:
        code, r = _code(B.check_stamp_proof, X(c["proofHex"]), prof(c), c["policy"], heads.get, d["tip"], door)
        ok = code == c["code"] and (r is None or _stamp_ok(r, c["stamp"]))
        note("A check (first implementation's)", ok, "%s: want %s, got %s" % (c["name"], c["code"], code))
    held = {}
    for c in d["sheets"]:
        code, r = _code(B.check_sheet_object, X(c["proofHex"]), prof(c), c["policy"], heads.get, d["tip"])
        ok = code == c["code"] and (r is None or r["stamps"] == c["stamps"])
        if r and not c["policy"]:
            held[c["name"]] = r
        note("A sheet object (first implementation's)", ok, "%s: want %s, got %s" % (c["name"], c["code"], code))
    for c in d["onSheets"]:
        code, r = _code(B.check_carrier_on_sheet, X(c["carrierHex"]), held[c["sheet"]], prof(c), c["policy"],
                        d["tip"], door)
        ok = code == c["code"] and (r is None or _stamp_ok(r, c["stamp"]))
        note("A carrier on a held sheet (first implementation's)", ok, "%s: want %s, got %s" % (c["name"], c["code"], code))

    d = json.load(open(os.path.join(vec, "host-v1.json")))
    heads = {b["height"]: X(b["rootHex"])[::-1] for b in d["blocks"]}
    for c in d["cases"]:
        code, r = _code(B.check_stamp_proof, X(c["proofHex"]), B.HOST, c["policy"], heads.get, d["tip"])
        ok = code == c["code"] and (r is None or _stamp_ok(r, c["stamp"]))
        note("A host (first implementation's)", ok, "%s: want %s, got %s" % (c["name"], c["code"], code))

    d = json.load(open(os.path.join(vec, "topic-v1.json")))
    heads = {b["height"]: X(b["rootHex"])[::-1] for b in d["blocks"]}
    for c in d["names"]:
        code, r = _code(B.provable_topic, c["name"])
        ok = (r is not None) == c["valid"] and (r is None or (r[0] == c["sheetTxid"] and r[1] == c.get("n", 0)
                                                               and r[2].hex() == c["topicHex"]))
        note("A provable topic names (first implementation's)", ok, c["name"])
    for c in d["cases"]:
        want = X(c["wantHex"]) if c.get("wantHex") else None
        code, r = _code(B.check_ownership, X(c["proofHex"]), heads.get, want)
        t = c.get("topic")
        ok = code == c["code"] and (r is None or (
            r["name"] == t["name"] and r["topic"].hex() == t["topicHex"] and r["sheet"][::-1].hex() == t["sheetTxid"]
            and r["n"] == t["n"] and r["height"] == t["height"] and r["owner"].hex() == t["ownerHex"]
            and r["carrier"][::-1].hex() == t["carrier"]))
        note("A ownership (first implementation's)", ok, "%s: want %s, got %s" % (c["name"], c["code"], code))
