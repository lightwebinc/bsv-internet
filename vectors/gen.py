"""Writes the vector files of this directory. Run: python3 gen.py

Every key is made up: SHA-256 of a fixed label. Addresses are from the
documentation ranges. Nothing here comes from a real chain.
"""
import json
import os
import struct

import beefip as B

HERE = os.path.dirname(os.path.abspath(__file__))
H = bytes.hex


def key(label):
    return int.from_bytes(B.sha256(("bsv-internet vectors: " + label).encode()), "big") % B.N


def fixed(label, n):
    return B.sha256(("bsv-internet vectors: " + label).encode())[:n]


def write(name, doc):
    with open(os.path.join(HERE, name), "w") as f:
        json.dump(doc, f, indent=2)
        f.write("\n")


OWNER, GW_A, GW_B = key("owner"), key("gateway a"), key("gateway b")
NETWORK_NAME = "tm_example_network"
NETWORK = B.sha256(NETWORK_NAME.encode())
KEYS = {n: {"private": "%064x" % k, "public": H(B.pub_of(k))}
        for n, k in (("owner", OWNER), ("gateway_a", GW_A), ("gateway_b", GW_B))}


def offer_file():
    a, b = B.pub_of(GW_A), B.pub_of(GW_B)
    r_priv, e_priv = key("b one-time"), key("a one-time for b's offer")
    r_pub = B.pub_of(r_priv)
    not_after = 1767232800
    sheet_key = fixed("sheet key b", 16)
    body = B.offer_body(r_pub, a, bytes(16), not_after)
    rec = B.batch_record(b, NETWORK, 1, sheet_key, 2, 0, b"", body, 1767225600000000)
    rec_probe = B.batch_record(b, NETWORK, 2, sheet_key, 2, 0, b"", body, 1767225600000000, {10: 30000})
    # a's own offer, answering b's
    a_ot = key("a one-time")
    body_a = B.offer_body(B.pub_of(a_ot), b, B.key_reference(r_pub), not_after + 60)

    # suite 1: a seals a batch of two packets to b under b's offer
    k1, ref = B.suite1_key(e_priv, r_pub, a, b, NETWORK)
    assert B.suite1_key_receiver(r_priv, ref, a, b, NETWORK) == k1
    packets = [bytes.fromhex("6000000000083a40" + "20010db8010000000000000000000001" +
                             "20010db8020000000000000000000002" + "8000000000010001"),
               bytes.fromhex("60") + bytes(39)]
    plain = B.packets_body(packets, pad=7)
    seq = 7
    aad = B.seal_aad(a, NETWORK, 1, 1, ref)
    sealed = B.gcm_seal(k1, B.seal_nonce(seq), aad, plain)
    sheet_a = fixed("sheet key a", 16)
    rec_sealed = B.batch_record(a, NETWORK, seq, sheet_a, 1, 1, ref, sealed, 1767225601000000)

    # suite 2: a's period key, and its handover to b on the link
    secret, run_id, period = fixed("period secret", 32), fixed("run id", 16), 3
    k2, ref2 = B.suite2_key(secret, a, NETWORK, run_id, period)
    aad2 = B.seal_aad(a, NETWORK, 1, 2, ref2)
    sealed2 = B.gcm_seal(k2, B.seal_nonce(8), aad2, plain)
    handover = b"\x01" + run_id + struct.pack(">I", period) + secret + struct.pack(">I", not_after)
    aad3 = B.seal_aad(a, NETWORK, 3, 1, ref)
    sealed3 = B.gcm_seal(k1, B.seal_nonce(9), aad3, handover)

    def refuse(name, b_):
        return {"name": name, "body": H(b_)}

    bad_key = b"\x02" + b"\xff" * 32
    write("e-offer.json", {
        "document": "IP over BEEF, sections 3.2 to 3.6 and 3.9",
        "keys": dict(KEYS, b_one_time={"private": "%064x" % r_priv, "public": H(r_pub)},
                     a_one_time_for_b={"private": "%064x" % e_priv, "public": H(B.pub_of(e_priv))}),
        "network_name": NETWORK_NAME, "network": H(NETWORK),
        "offer": {"one_time": H(r_pub), "receiver": H(a), "answers": H(bytes(16)), "not_after": not_after,
                  "body": H(body), "reference": H(B.key_reference(r_pub)),
                  "record": {"publisher": H(b), "seq": 1, "sheet_key": H(sheet_key),
                             "created": 1767225600000000, "bytes": H(rec)},
                  "record_with_probe_interval": {"key_10_ms": 30000, "seq": 2, "bytes": H(rec_probe)}},
        "offer_answering": {"one_time": H(B.pub_of(a_ot)), "receiver": H(b),
                            "answers": H(B.key_reference(r_pub)), "not_after": not_after + 60, "body": H(body_a)},
        "offer_refused": [
            refuse("version 1", b"\x01" + body[1:]),
            refuse("86 bytes", body[:-1]),
            refuse("88 bytes", body + b"\x00"),
            refuse("a one-time key that is not on the curve", b"\x02" + bad_key + body[34:]),
            refuse("a receiver with prefix 04", body[:34] + b"\x04" + body[35:]),
        ],
        "record_refused": [
            {"name": "an offer under suite 1", "bytes": H(B.batch_record(b, NETWORK, 1, sheet_key, 2, 1, ref, body, 1))},
            {"name": "payload type 0", "bytes": H(B.batch_record(b, NETWORK, 1, sheet_key, 0, 0, b"", body, 1))},
            {"name": "seq 0", "bytes": H(B.batch_record(b, NETWORK, 0, sheet_key, 2, 0, b"", body, 1))},
            {"name": "key 9 missing", "bytes": H(B.cbor({0: B.GWR, 1: b, 2: NETWORK, 3: 1, 4: sheet_key, 5: 2, 6: 0, 7: b"", 8: body}))},
            {"name": "unknown key 64", "bytes": H(B.batch_record(b, NETWORK, 1, sheet_key, 2, 0, b"", body, 1, {64: 1}))},
            {"name": "version 1 magic", "bytes": H(B.cbor({0: b"gwr\x01", 1: b, 2: NETWORK, 3: 1, 4: sheet_key, 5: 2, 6: 0, 7: b"", 8: body, 9: 1}))},
            {"name": "seq not in its shortest form", "bytes": H(rec.replace(b"\x03\x01\x04\x50", b"\x03\x18\x01\x04\x50", 1))},
            {"name": "a trailing byte", "bytes": H(rec + b"\x00")},
        ],
        "suite_1": {"sender": "gateway_a", "receiver": "gateway_b", "key": H(k1), "key_reference": H(ref),
                    "seq": seq, "nonce": H(B.seal_nonce(seq)), "associated_data": H(aad),
                    "packets": [H(p) for p in packets], "padding": 7, "body": H(plain), "sealed": H(sealed),
                    "record": H(rec_sealed)},
        "suite_2": {"publisher": "gateway_a", "secret": H(secret), "run_id": H(run_id), "period": period,
                    "key": H(k2), "key_reference": H(ref2), "seq": 8, "associated_data": H(aad2),
                    "body": H(plain), "sealed": H(sealed2)},
        "handover": {"body": H(handover), "not_after": not_after, "seq": 9, "associated_data": H(aad3),
                     "sealed_under_suite_1": H(sealed3)},
    })


def static_file():
    a, b = B.pub_of(GW_A), B.pub_of(GW_B)
    issued, expiry = 1767225600, 1767312000
    g_a = B.grant(NETWORK, a, [B.prefix("2001:db8:100::/48", 64)], expiry, 1, as_number=64500, site=b"site-a")
    g_b = B.grant(NETWORK, b, [B.prefix("2001:db8:200::/48", 56), B.prefix("192.0.2.0/24", 32)], expiry, 1)
    auth = [{1: 1, 2: b""}]
    r_a = B.route(NETWORK, a, [B.prefix("2001:db8:100:1::/64")], [B.locator("2001:db8:ffff::a", 4040)],
                  expiry, 1, auth, site=b"site-a", tags=[b"blue"])
    r_b = B.route(NETWORK, b, [B.prefix("2001:db8:200::/56")],
                  [B.locator("2001:db8:ffff::b", 4040, priority=1), B.locator("198.51.100.7", 4040, weight=5)],
                  expiry, 1, auth, origin_as=64501)
    body = B.table(NETWORK, 4, issued, expiry, [g_a, g_b], [r_a, r_b])
    good = B.envelope(1, body, OWNER)
    owner = B.pub_of(OWNER)
    now = issued + 60
    got = B.read_static_file(good, owner, NETWORK, now, 4)

    cases = []

    def refuse(name, file_, **kw):
        args = dict(owner=owner, network=NETWORK, now=now, min_sequence=4)
        args.update(kw)
        try:
            B.read_static_file(file_, **args)
        except B.Refused as e:
            cases.append({"name": name, "file": H(file_), "owner": H(args["owner"]), "network": H(args["network"]),
                          "now": args["now"], "min_sequence": args["min_sequence"], "refused_as": e.args[0]})
            return
        raise SystemExit("not refused: " + name)

    def tbl(grants=(g_a, g_b), routes=(r_a, r_b), seq=4, iss=issued, exp=expiry, net=NETWORK, signer=OWNER, kind=1):
        return B.envelope(kind, B.table(net, seq, iss, exp, list(grants), list(routes)), signer)

    refuse("signed by a gateway, not the owner", tbl(signer=GW_A))
    refuse("the signature of another body", good[:-1] + bytes([good[-1] ^ 1]))
    refuse("signed with the identity key itself, not the grants key",
           B.cbor({0: B.GWF, 1: 1, 2: body, 3: owner, 4: B.sign(OWNER, B.envelope_message(1, body))}))
    refuse("envelope kind 2 around a table", tbl(kind=2))
    refuse("a sixth envelope key", B.cbor({**B.uncbor(good), 5: 0}))
    refuse("another network's table", good, network=B.sha256(b"tm_other_network"))
    refuse("expired", good, now=expiry)
    refuse("issued six minutes ahead of the clock", good, now=issued - 360)
    refuse("a sequence below the highest taken", good, min_sequence=5)
    refuse("an expiry that is not after the issue", tbl(exp=issued))
    refuse("a route outside its gateway's grant",
           tbl(routes=(r_a, B.route(NETWORK, b, [B.prefix("2001:db8:300::/56")], [B.locator("2001:db8:ffff::b", 4040)], expiry, 1, auth))))
    refuse("a route longer than the grant's maximum length",
           tbl(routes=(r_a, B.route(NETWORK, b, [B.prefix("2001:db8:200:1::/64")], [B.locator("2001:db8:ffff::b", 4040)], expiry, 1, auth))))
    refuse("a route under another site than its grant's",
           tbl(routes=(B.route(NETWORK, a, [B.prefix("2001:db8:100:1::/64")], [B.locator("2001:db8:ffff::a", 4040)], expiry, 1, auth, site=b"site-z"), r_b)))
    refuse("a grant of evidence kind 1 with evidence bytes",
           tbl(grants=(B.grant(NETWORK, a, [B.prefix("2001:db8:100::/48", 64)], expiry, 1, evidence=b"\x01", site=b"site-a"), g_b)))
    refuse("a grant of another network inside the table",
           tbl(grants=(g_a, B.grant(B.sha256(b"x"), b, [B.prefix("2001:db8:200::/48", 56)], expiry, 1))))
    refuse("a grant prefix with a bit past its length",
           tbl(grants=(g_a, {**g_b, 3: [{1: 2, 2: bytes.fromhex("20010db80201"), 3: 47, 4: 56}]})))
    refuse("a prefix of family 3",
           tbl(grants=(g_a, {**g_b, 3: [{1: 3, 2: b"\x0a", 3: 8, 4: 8}]})))
    unordered = B.cbor({0: B.MAGIC[1], 1: NETWORK, 2: 4, 3: issued, 4: expiry,
                        5: list(reversed(B.sorted_list([g_a, g_b]))), 6: B.sorted_list([r_a, r_b])})
    refuse("grants out of order", B.envelope(1, unordered, OWNER))
    refuse("unknown key 64 in the table",
           B.envelope(1, B.cbor({0: B.MAGIC[1], 1: NETWORK, 2: 4, 3: issued, 4: expiry, 5: [], 6: [], 64: 0}), OWNER))

    kept = B.envelope(1, B.cbor({0: B.MAGIC[1], 1: NETWORK, 2: 5, 3: issued, 4: expiry,
                                 5: B.sorted_list([g_a, g_b]), 6: B.sorted_list([r_a, r_b]), 7: b"later"}), OWNER)
    B.read_static_file(kept, owner, NETWORK, now, 4)

    def nested(arrays):
        v = 0
        for _ in range(arrays):
            v = [v]
        return B.envelope(1, B.cbor({0: B.MAGIC[1], 1: NETWORK, 2: 6, 3: issued, 4: expiry,
                                     5: B.sorted_list([g_a, g_b]), 6: B.sorted_list([r_a, r_b]), 7: v}), OWNER)
    deep = nested(15)       # the innermost value is 16 levels below the table's map
    B.read_static_file(deep, owner, NETWORK, now, 4)
    refuse("unknown key 7 nested 17 levels below the table's map", nested(16))

    write("e-static-file.json", {
        "document": "IP over BEEF, sections 3.8 and 7.4; Virtual Networks, sections 3.1 to 3.3 and 3.6",
        "keys": KEYS, "network_name": NETWORK_NAME, "network": H(NETWORK),
        "signing_key": {"invoice": B.GRANTS_INVOICE.decode(), "counterparty": "anyone (the private key 1)",
                        "public": H(B.child_pub(owner, B.ANYONE, B.GRANTS_INVOICE))},
        "accepted": [
            {"name": "two grants and two route records", "file": H(good), "body": H(body), "owner": H(owner),
             "network": H(NETWORK), "now": now, "min_sequence": 4, "sequence": 4, "grants": len(got["grants"]),
             "routes": len(got["routes"]), "table_hash": H(got["hash"])},
            {"name": "a table with unknown key 7, kept and ignored", "file": H(kept), "owner": H(owner),
             "network": H(NETWORK), "now": now, "min_sequence": 4, "sequence": 5, "grants": 2, "routes": 2},
            {"name": "unknown key 7 nested 16 levels below the table's map (deeper than a batch record may be)",
             "file": H(deep), "owner": H(owner), "network": H(NETWORK), "now": now, "min_sequence": 4,
             "sequence": 6, "grants": 2, "routes": 2},
        ],
        "refused": cases,
    })


def channel_files():
    a_priv, b_priv = key("station a"), key("station b")
    a, b = B.pub_of(a_priv), B.pub_of(b_priv)
    if a > b:
        a_priv, b_priv, a, b = b_priv, a_priv, b, a
    cid_ab, cid_ba = H(fixed("channel a pays b", 32)), H(fixed("channel b pays a", 32))
    schedule = B.canon({"example": "not a price"})

    def contract(cid, payer, payee, **over):
        c = {
            "version": 4, "channel_id": cid,
            "arrangement": {"mode": "sovereign", "discipline": "net-settle", "metered_directions": ["egress"],
                            "billed_directions": ["egress"], "leaf_schema": "gateway-v1", "subjects": [H(payer)]},
            "parties": {"payer": {"identity_key": H(payer), "role": "peer"},
                        "payee": {"identity_key": H(payee), "role": "peer"}},
            "pricing": {"rate_schedule_ref": H(B.sha256(schedule)), "minimum_settlement_sat": 100, "rounding": "ceil"},
            "settlement": {"interval_sec": 600, "interval_jitter_pct": 0, "lookahead_periods": 1,
                           "max_unsettled_periods": 3, "confirmation_depth": 1, "reconciliation_tolerance_bp": 100,
                           "amount_threshold_sat": 0, "units_threshold": 0, "prepay_cap_sat": 1000},
            "enforcement": {"lapse_action": "throttle", "delinquency_action": "suspend", "dispute_window_sec": 3600,
                            "stale_windows": 2, "settle_blocks": 6},
            "segments": [], "effective_from": "2027-01-01T00:00:00Z", "expires_at": "2027-02-01T00:00:00Z",
        }
        for path, v in over.items():
            d = c
            *head, last = path.split(".")
            for h in head:
                d = d[h]
            if v is None:
                d.pop(last)
            else:
                d[last] = v
        return c

    c_ab = B.canon(contract(cid_ab, a, b))   # a pays b for what a receives
    c_ba = B.canon(contract(cid_ba, b, a))
    B.read_contract(c_ab), B.read_contract(c_ba)
    refused = []

    def refuse(name, doc):
        try:
            B.read_contract(doc)
        except B.Refused as e:
            refused.append({"name": name, "contract": doc.decode(), "refused_as": e.args[0]})
            return
        raise SystemExit("not refused: " + name)

    refuse("version 3 with stale_windows", B.canon(contract(cid_ab, a, b, **{"version": 3, "arrangement.discipline": "prepay", "enforcement.settle_blocks": None})))
    refuse("version 3 with settle_blocks", B.canon(contract(cid_ab, a, b, **{"version": 3, "arrangement.discipline": "prepay", "enforcement.stale_windows": None})))
    refuse("version 3 with net-settle", B.canon(contract(cid_ab, a, b, **{"version": 3, "enforcement.stale_windows": None, "enforcement.settle_blocks": None})))
    refuse("net-settle with mode bound", B.canon(contract(cid_ab, a, b, **{"arrangement.mode": "bound"})))
    refuse("version 4 without stale_windows", B.canon(contract(cid_ab, a, b, **{"enforcement.stale_windows": None})))
    refuse("stale_windows 5", B.canon(contract(cid_ab, a, b, **{"enforcement.stale_windows": 5})))
    refuse("settle_blocks 145", B.canon(contract(cid_ab, a, b, **{"enforcement.settle_blocks": 145})))
    refuse("the two parties are one key", B.canon(contract(cid_ab, a, a)))
    refuse("keys not sorted", c_ab.replace(b'{"arrangement"', b'{"version":4,"arrangement"').replace(b',"version":4}', b"}"))
    refuse("a space after a colon", c_ab.replace(b'"version":4', b'"version": 4'))
    refuse("an unknown key", c_ab[:-1] + b',"zz":0}')

    write("d-contract-v4.json", {
        "document": "Payment Channel for Metered Service, sections 2 and 3.2",
        "keys": {"a": {"private": "%064x" % a_priv, "public": H(a)}, "b": {"private": "%064x" % b_priv, "public": H(b)}},
        "note": "side a is the station whose identity key sorts first",
        "accepted": [
            {"name": "a pays b (version 4, net-settle, sovereign)", "contract": c_ab.decode(), "contract_hash": H(B.sha256(c_ab))},
            {"name": "b pays a (version 4, net-settle, sovereign)", "contract": c_ba.decode(), "contract_hash": H(B.sha256(c_ba))},
            {"name": "version 4, settle_blocks absent (6 applies)",
             "contract": B.canon(contract(cid_ab, a, b, **{"enforcement.settle_blocks": None})).decode(),
             "contract_hash": H(B.sha256(B.canon(contract(cid_ab, a, b, **{"enforcement.settle_blocks": None}))))},
        ],
        "refused": refused,
    })

    # ---- version 5: agreement documents and party limits (section 3.2)
    agreement = ("Example master agreement between station a and station b.\n"
                 "Not a real agreement; a test document.\n"
                 "nonce " + H(fixed("terms nonce", 16)) + "\n").encode()
    levels = b"Example service levels: none; a test document.\n"
    terms = sorted([{"kind": "agreement", "ref": H(B.sha256(agreement))},
                    {"kind": "service-levels", "ref": H(B.sha256(levels))}], key=lambda x: (x["kind"], x["ref"]))
    v5 = {"version": 5, "terms": terms,
          "settlement.safety_blocks": 1, "settlement.min_refund_blocks": 6, "settlement.reanchor_cap_bp": 1000,
          "enforcement.refusal_budget": 3, "enforcement.freshness_sec": 300,
          "enforcement.dispute_after_flags": 3, "enforcement.header_stale_sec": 10800}

    def c5(cid, payer, payee, **over):
        drop = {k for k, v in over.items() if v is None and k in v5}   # a version 5 key left out
        merged = {**{k: v for k, v in v5.items() if k not in drop}, **{k: v for k, v in over.items() if k not in drop}}
        return B.canon(contract(cid, payer, payee, **merged))

    v5_ab, v5_ba = c5(cid_ab, a, b), c5(cid_ba, b, a)
    v5_prepay = c5(cid_ab, a, b, **{"arrangement.mode": "bound", "arrangement.discipline": "prepay",
                                    "enforcement.stale_windows": 1, "enforcement.settle_blocks": None, "terms": []})
    # every limit at an edge of its range: min_refund_blocks at its lower bound
    # (depth 1 + safety 144 + 2), no re-anchor, the longest header age
    v5_edges = c5(cid_ab, a, b, **{"settlement.safety_blocks": 144, "settlement.min_refund_blocks": 147,
                                  "settlement.reanchor_cap_bp": 0, "enforcement.refusal_budget": 1000,
                                  "enforcement.freshness_sec": 1, "enforcement.dispute_after_flags": 1,
                                  "enforcement.header_stale_sec": 604800, "enforcement.dispute_window_sec": 0})
    for doc in (v5_ab, v5_ba, v5_prepay, v5_edges):
        B.read_contract(doc)
    refused = []
    other = {"kind": "other", "ref": H(B.sha256(b"x"))}
    refuse("version 4 with terms", B.canon(contract(cid_ab, a, b, terms=[])))
    refuse("version 4 with safety_blocks", B.canon(contract(cid_ab, a, b, **{"settlement.safety_blocks": 1})))
    refuse("version 4 with header_stale_sec", B.canon(contract(cid_ab, a, b, **{"enforcement.header_stale_sec": 10800})))
    refuse("version 5 without terms", c5(cid_ab, a, b, terms=None))
    refuse("version 5 without header_stale_sec", c5(cid_ab, a, b, **{"enforcement.header_stale_sec": None}))
    refuse("version 5 without min_refund_blocks", c5(cid_ab, a, b, **{"settlement.min_refund_blocks": None}))
    refuse("version 6", c5(cid_ab, a, b, version=6))
    refuse("terms out of order", c5(cid_ab, a, b, terms=list(reversed(terms))))
    refuse("a terms entry twice", c5(cid_ab, a, b, terms=[other, other]))
    refuse("terms kind with a capital", c5(cid_ab, a, b, terms=[{"kind": "Agreement", "ref": other["ref"]}]))
    refuse("terms kind starting with a digit", c5(cid_ab, a, b, terms=[{"kind": "1st", "ref": other["ref"]}]))
    refuse("terms ref in capitals", c5(cid_ab, a, b, terms=[{"kind": "other", "ref": other["ref"].upper()}]))
    refuse("terms ref of 31 bytes", c5(cid_ab, a, b, terms=[{"kind": "other", "ref": other["ref"][:62]}]))
    refuse("a terms entry with another member", c5(cid_ab, a, b, terms=[{**other, "url": "x"}]))
    refuse("17 terms entries", c5(cid_ab, a, b, terms=sorted(({"kind": "other", "ref": H(B.sha256(bytes([i])))} for i in range(17)), key=lambda x: x["ref"])))
    refuse("min_refund_blocks below depth + safety + 2", c5(cid_ab, a, b, **{"settlement.min_refund_blocks": 3}))
    refuse("safety_blocks 0", c5(cid_ab, a, b, **{"settlement.safety_blocks": 0}))
    refuse("reanchor_cap_bp 10001", c5(cid_ab, a, b, **{"settlement.reanchor_cap_bp": 10001}))
    refuse("refusal_budget 0", c5(cid_ab, a, b, **{"enforcement.refusal_budget": 0}))
    refuse("freshness_sec 3601", c5(cid_ab, a, b, **{"enforcement.freshness_sec": 3601}))
    refuse("dispute_after_flags 0", c5(cid_ab, a, b, **{"enforcement.dispute_after_flags": 0}))
    refuse("header_stale_sec 7199", c5(cid_ab, a, b, **{"enforcement.header_stale_sec": 7199}))
    refuse("version 3 with terms", B.canon(contract(cid_ab, a, b, **{"version": 3, "arrangement.discipline": "prepay", "enforcement.stale_windows": None, "enforcement.settle_blocks": None, "terms": []})))
    refuse("version 4 with an unknown settlement key", B.canon(contract(cid_ab, a, b, **{"settlement.spend_window": 1})))
    refuse("dispute_window_sec as a string", c5(cid_ab, a, b, **{"enforcement.dispute_window_sec": "3600"}))
    refuse("an unknown settlement key", c5(cid_ab, a, b, **{"settlement.spend_window": 1}))

    write("d-contract-v5.json", {
        "document": "Payment Channel for Metered Service, section 3.2 (version 5: terms and party limits)",
        "keys": {"a": {"private": "%064x" % a_priv, "public": H(a)}, "b": {"private": "%064x" % b_priv, "public": H(b)}},
        "agreement_documents": [{"kind": "agreement", "bytes": H(agreement), "ref": H(B.sha256(agreement))},
                            {"kind": "service-levels", "bytes": H(levels), "ref": H(B.sha256(levels))}],
        "accepted": [
            {"name": "a pays b (version 5, net-settle, two agreement documents)", "contract": v5_ab.decode(), "contract_hash": H(B.sha256(v5_ab))},
            {"name": "b pays a (version 5, net-settle, two agreement documents)", "contract": v5_ba.decode(), "contract_hash": H(B.sha256(v5_ba))},
            {"name": "version 5, prepay, bound, no agreement documents", "contract": v5_prepay.decode(), "contract_hash": H(B.sha256(v5_prepay))},
            {"name": "version 5, every limit at an edge of its range", "contract": v5_edges.decode(), "contract_hash": H(B.sha256(v5_edges))},
        ],
        "refused": refused,
    })

    # ---- net settlement of period 5: a owes b 9,000 in all, b owes a 2,500;
    # the position a over b was 4,000 at period 4, so a pays 2,500.
    period, prev_pos = 5, 4000
    owed_ab, owed_ba = 9000, 2500
    net = (owed_ab - owed_ba) - prev_pos
    half_ab = {"channel_id": cid_ab, "owed_sat": owed_ab, "summary_hash": H(fixed("summary a to b", 32)),
               "usage_root": H(fixed("usage root a to b", 32))}
    half_ba = {"channel_id": cid_ba, "owed_sat": owed_ba, "summary_hash": H(fixed("summary b to a", 32)),
               "usage_root": H(fixed("usage root b to a", 32))}
    doc = B.canon({"schema": "channel-net-v1", "period": period, "a": H(a), "b": H(b), "a_to_b": half_ab,
                   "b_to_a": half_ba, "payer": "a", "net_sat": net})
    B.uncanon(doc)
    net_hash = B.sha256(doc)
    # the net payer is a; the transaction is labeled with a's own half-channel
    key_id = "%s net %d" % (cid_ab, period)
    inv = B.channel_invoice(key_id)
    net_key = B.child_pub(b, a_priv, inv)                 # as the net payer computes it
    assert net_key == B.pub_of(B.child_priv(b_priv, a, inv))   # the net payee's own
    payload = B.mch_payload(B.sha256(c_ab), period, bytes.fromhex(half_ab["usage_root"]), net_hash)
    lock = B.token_lock(net_key, payload)
    assert len(lock) == 142 and B.read_token_lock(lock)["seq"] == period

    # a re-pay: the same period on its second coin pays the key "net 5 2"
    key_id2 = "%s net %d 2" % (cid_ab, period)
    inv2 = B.channel_invoice(key_id2)
    net_key2 = B.child_pub(b, a_priv, inv2)
    assert net_key2 == B.pub_of(B.child_priv(b_priv, a, inv2)) and net_key2 != net_key
    tries = []
    for c in (2, 3, 4):
        kid = "%s net %d %d" % (cid_ab, period, c)
        assert B.net_try(kid, cid_ab, period) == c
        tries.append({"try": c, "key_id": kid, "public": H(B.child_pub(b, a_priv, B.channel_invoice(kid)))})
    try_refused = []
    for kid, ver in (("%s net %d 1" % (cid_ab, period), 5), ("%s net %d 5" % (cid_ab, period), 5),
                     ("%s net %d 02" % (cid_ab, period), 5), ("%s net %d 2" % (cid_ab, period), 4),
                     ("%s net %d 2" % (cid_ab, period + 1), 5)):
        try:
            B.net_try(kid, cid_ab, period, ver)
            raise SystemExit("not refused: " + kid)
        except B.Refused as e:
            try_refused.append({"key_id": kid, "version": ver, "refused_as": e.args[0]})

    # credit: what output 0 pays, the credit reserved and used, step 6
    credit_cases = []
    for nsat, credit in ((2500, 0), (100, 30), (100, 150), (100, 100), (1, 50)):
        pay, reserved = B.net_output0(nsat, credit)
        used = B.net_step6(pay, nsat, reserved)
        credit_cases.append({"net_sat": nsat, "credit_told": credit, "output0_sat": pay, "reserved_sat": reserved,
                             "used_sat": used, "credit_left": credit - used})
    step6_refused = []
    for nsat, reserved, paid in ((100, 30, 69), (100, 0, 99), (100, 99, 0)):
        try:
            B.net_step6(paid, nsat, reserved)
            raise SystemExit("not refused: step 6")
        except B.Refused as e:
            step6_refused.append({"net_sat": nsat, "reserved_sat": reserved, "output0_sat": paid, "refused_as": e.args[0]})

    # the return of open credit: a (the net payer that over-paid) is owed
    ret_id = "%s net-return 1" % cid_ab
    ret_inv = B.channel_invoice(ret_id)
    ret_key = B.child_pub(a, b_priv, ret_inv)                 # as b, the owing station, computes it
    assert ret_key == B.pub_of(B.child_priv(a_priv, b, ret_inv))   # a's own

    # the final period written off: a change of 40 below the minimum of 100
    wo_half_ab = dict(half_ab, owed_sat=owed_ab + 40)
    wo_doc = B.canon({"schema": "channel-net-v1", "period": period + 1, "a": H(a), "b": H(b), "a_to_b": wo_half_ab,
                      "b_to_a": half_ba, "payer": "none", "net_sat": 0})

    coin_priv = key("a's coin for period 5")
    coin_pub = B.pub_of(coin_priv)
    prev_txid, prev_vout, prev_sat, fee = fixed("funding transaction of the coin", 32), 0, 10000, 30
    prev_lock = B.p2pkh(coin_pub)
    change_lock = B.p2pkh(B.pub_of(key("a's change")))
    outs = [(net, lock), (prev_sat - net - fee, change_lock)]
    ins = [(prev_txid, prev_vout, b"", 0xFFFFFFFF)]
    digest = B.sighash_all_forkid(1, ins, outs, 0, 0, prev_lock, prev_sat)
    unlock = B.push(B.sign_digest(coin_priv, digest) + b"\x41") + B.push(coin_pub)
    tx = B.tx_bytes(1, [(prev_txid, prev_vout, unlock, 0xFFFFFFFF)], outs, 0)

    # a signed envelope: the net payee's NET_ACK
    txid_display = H(B.hash256(tx)[::-1])
    env = {"body": {"period": period, "txid": txid_display}, "channel_id": cid_ab, "lane_seq": 12,
           "nonce": H(fixed("nonce", 16)), "sender": H(b), "ts": "2027-01-01T00:50:10Z", "type": "NET_ACK", "v": 1}
    lane_inv = B.channel_invoice(cid_ab + " lane")
    lane_priv = B.child_priv(b_priv, B.pub_of(B.ANYONE), lane_inv)
    unsigned = B.canon(env)
    sig = B.sign_digest(lane_priv, B.domain_hash("channel-lane-v1", unsigned))
    signed = B.canon(dict(env, sig=H(sig)))

    def signed_env(body, kind, seq):
        e = {"body": body, "channel_id": cid_ab, "lane_seq": seq, "nonce": H(fixed("nonce %d" % seq, 16)),
             "sender": H(b), "ts": "2027-01-01T01:00:00Z", "type": kind, "v": 1}
        u = B.canon(e)
        return B.canon(dict(e, sig=H(B.sign_digest(lane_priv, B.domain_hash("channel-lane-v1", u)))))
    credit_txid = H(fixed("a later try 2 of period 5", 32))
    ack_credit = signed_env({"credit_sat": net, "period": period, "txid": credit_txid}, "NET_ACK", 20)
    owed_stmt = signed_env({"credit_sat": net, "final_period": period + 1, "returned_sat": 0, "used_sat": 0},
                           "NET_CREDIT_OWED", 21)

    write("d-net-settlement.json", {
        "document": "Payment Channel for Metered Service, sections 3.3, 3.4, 3.10, 3.11 and 5",
        "keys": {"a": {"private": "%064x" % a_priv, "public": H(a)}, "b": {"private": "%064x" % b_priv, "public": H(b)},
                 "a_coin": {"private": "%064x" % coin_priv, "public": H(coin_pub)}},
        "contracts": {"a_to_b": {"channel_id": cid_ab, "contract_hash": H(B.sha256(c_ab))},
                      "b_to_a": {"channel_id": cid_ba, "contract_hash": H(B.sha256(c_ba))}},
        "position": {"previous_a_over_b": prev_pos, "owed_a_to_b": owed_ab, "owed_b_to_a": owed_ba,
                     "payer": "a", "net_sat": net},
        "net_period": {"document": doc.decode(), "hash": H(net_hash)},
        "net_key": {"key_id": key_id, "invoice": inv.decode(), "owner": "b (net payee)", "counterparty": "a (net payer)",
                    "public": H(net_key), "private": "%064x" % B.child_priv(b_priv, a, inv)},
        "net_key_repay": {"key_id": key_id2, "invoice": inv2.decode(), "try": 2, "public": H(net_key2),
                          "token_lock": H(B.token_lock(net_key2, payload))},
        "net_key_tries": tries,
        "net_key_refused": try_refused,
        "credit_cases": credit_cases,
        "step6_refused": step6_refused,
        "net_ack_credit": {"note": "b acknowledges a's try 2 of period 5, mined after try 1 paid it, as credit",
                           "signed": ack_credit.decode()},
        "net_credit_owed": {"note": "after the final period 6, b states what it owes a", "signed": owed_stmt.decode()},
        "net_return_key": {"key_id": ret_id, "invoice": ret_inv.decode(), "owner": "a (owed station)",
                           "counterparty": "b (owing station)", "public": H(ret_key),
                           "lock": H(B.p2pkh(ret_key))},
        "write_off": {"note": "period 6 is the final period; the position rose 40 since period 5, below the minimum "
                              "of 100, so both write it off: payer none, net_sat 0, nothing paid",
                      "minimum_settlement_sat": 100, "change_sat": 40, "document": wo_doc.decode(),
                      "hash": H(B.sha256(wo_doc))},
        "payload": H(payload),
        "token_lock": H(lock),
        "transaction": {"spends": {"txid": H(prev_txid[::-1]), "vout": prev_vout, "satoshis": prev_sat, "lock": H(prev_lock)},
                        "fee_sat": fee, "sighash_digest": H(digest), "bytes": H(tx), "txid": txid_display},
        "lane_key": {"key_id": cid_ab + " lane", "invoice": lane_inv.decode(), "owner": "b", "counterparty": "anyone (the private key 1)",
                     "public": H(B.child_pub(b, B.ANYONE, lane_inv))},
        "envelope": {"unsigned": unsigned.decode(), "domain": "channel-lane-v1",
                     "digest": H(B.domain_hash("channel-lane-v1", unsigned)), "signature": H(sig), "signed": signed.decode()},
        "token_refused": [
            {"name": "141 bytes", "lock": H(lock[:-1])},
            {"name": "payload version 2", "lock": H(lock[:40] + b"\x02" + lock[41:])},
            {"name": "tag MCX", "lock": H(lock[:39] + b"X" + lock[40:])},
            {"name": "a direct push in place of OP_PUSHDATA1", "lock": H(lock[:35] + b"\x68" + lock[37:])},
        ],
    })



# ------------------------------------------ document D: leaves, trees, summaries

def usage_files():
    def refusals(fn, cases):
        out = []
        for name, doc, *a in cases:
            try:
                fn(doc, *a)
            except B.Refused as e:
                out.append({"name": name, "document": doc.decode(), "refused_as": e.args[0]})
                continue
            raise SystemExit("not refused: " + name)
        return out

    def described(raw, schema):
        l = B.read_leaf(raw, schema)
        d, c = B.leaf_primary(l)
        return {"leaf": raw.decode(), "key": B.leaf_key(l).decode(), "key_hash": H(B.sha256(B.leaf_key(l))),
                "leaf_hash": H(B.sha256(raw)), "subject": B.leaf_subject(l), "primary_delta": d,
                "primary_cumulative": c, "dims": B.leaf_dims(l)}

    # flow5-v1
    def flow(i, **over):
        l = {"schema": "flow5-v1", "link": "link-a", "src": "2001:db8:a::%x" % (i + 1), "dst": "2001:db8:b::1",
             "sport": 40000 + i, "dport": 443, "proto": 6, "first_seen": 1798761600 + i, "last_seen": 1798761660 + i,
             "bytes_ab": 1000 * (i + 1), "bytes_ab_cumulative": 5000 * (i + 1), "bytes_ba": 200 * (i + 1),
             "bytes_ba_cumulative": 900 * (i + 1), "packets_ab": 10 + i, "packets_ab_cumulative": 50 + i,
             "packets_ba": 2 + i, "packets_ba_cumulative": 9 + i}
        l.update(over)
        return {k: v for k, v in l.items() if v is not None}
    flows = [B.canon(flow(i)) for i in range(4)] + [B.canon(flow(4, src="::ffff:192.0.2.1", proto=17))]
    f_order, f_root = B.usage_tree(flows, "flow5-v1")
    f_hashes = [B.sha256(b) for b in f_order]
    f_usage = B.usage_root({"egress": f_root})
    proof = B.canon({"count": 5, "direction": "egress", "index": 2, "leaf": B.uncanon(f_order[2]), "others": {},
                     "path": [H(x) for x in B.audit_path(f_hashes, 2)]})
    B.read_usage_proof(proof, f_usage, "flow5-v1")
    p = B.uncanon(proof)
    both = B.usage_root({"egress": f_root, "ingress": B.EMPTY_ROOT})
    proof_two = B.canon(dict(p, others={"ingress": H(B.EMPTY_ROOT)}))
    B.read_usage_proof(proof_two, both, "flow5-v1")
    f0 = flow(0)
    write("d-usage-flow5.json", {
        "document": "Payment Channel for Metered Service, sections 3.7 and 3.8, leaf schema flow5-v1",
        "leaves": [described(b, "flow5-v1") for b in flows],
        "tree": {"direction": "egress", "order": [b.decode() for b in f_order], "leaf_hashes": [H(x) for x in f_hashes],
                 "root": H(f_root)},
        "empty_tree_root": H(B.EMPTY_ROOT),
        "usage_root": {"egress_only": H(f_usage), "egress_and_empty_ingress": H(both)},
        "proof": {"document": proof.decode(), "usage_root": H(f_usage)},
        "proof_two_directions": {"document": proof_two.decode(), "usage_root": H(both)},
        "leaf_refused": refusals(B.read_leaf, [
            ("an IPv4 source not written as mapped", B.canon(flow(0, src="192.0.2.1")), "flow5-v1"),
            ("a source not in RFC 5952 form", B.canon(flow(0, src="2001:db8:a:0::1")), "flow5-v1"),
            ("a mapped address in hexadecimal", B.canon(flow(0, src="::ffff:c000:201")), "flow5-v1"),
            ("a delta above its cumulative", B.canon(flow(0, bytes_ab=5001)), "flow5-v1"),
            ("first_seen after last_seen", B.canon(flow(0, first_seen=f0["last_seen"] + 1)), "flow5-v1"),
            ("a port of 65536", B.canon(flow(0, dport=65536)), "flow5-v1"),
            ("a link with a space", B.canon(flow(0, link="link a")), "flow5-v1"),
            ("the two ways together overflow", B.canon(flow(0, bytes_ab_cumulative=2**64 - 1)), "flow5-v1"),
            ("an unknown member", B.canon(flow(0, note="x")), "flow5-v1"),
            ("a member missing", B.canon(flow(0, packets_ba=None)), "flow5-v1"),
            ("another schema than the contract's", flows[0], "gateway-v1"),
            ("members not sorted", b'{"schema":"flow5-v1",' + flows[0][1:].replace(b',"schema":"flow5-v1"', b""), "flow5-v1"),
        ]),
        "tree_refused": [{"name": "two leaves with one key",
                          "leaves": [flows[0].decode(), B.canon(flow(0, bytes_ab=1)).decode()], "refused_as": "tree"}],
        "proof_refused": refusals(B.read_usage_proof, [
            ("an index at the count", B.canon(dict(p, index=5)), f_usage, "flow5-v1"),
            ("a path one short", B.canon(dict(p, path=p["path"][:-1])), f_usage, "flow5-v1"),
            ("another index", B.canon(dict(p, index=3)), f_usage, "flow5-v1"),
            ("a direction the leaf is not in", B.canon(dict(p, direction="ingress")), f_usage, "flow5-v1"),
            ("the other direction left out", proof, both, "flow5-v1"),
        ]),
    })
    try:
        B.usage_tree([flows[0], B.canon(flow(0, bytes_ab=1))], "flow5-v1")
        raise SystemExit("not refused: duplicate key")
    except B.Refused:
        pass

    # gateway-v1, with a contract, a METER_SUMMARY and a committed summary
    pay_priv, payee_priv = key("usage payer"), key("usage payee")
    payer, payee = B.pub_of(pay_priv), B.pub_of(payee_priv)
    cid = H(fixed("usage channel", 32))
    ref = H(B.sha256(B.canon({"example": "not a price"})))
    contract = {
        "version": 4, "channel_id": cid,
        "arrangement": {"mode": "sovereign", "discipline": "prepay", "metered_directions": ["egress"],
                        "billed_directions": ["egress"], "leaf_schema": "gateway-v1", "subjects": [H(payer)]},
        "parties": {"payer": {"identity_key": H(payer), "role": "peer"},
                    "payee": {"identity_key": H(payee), "role": "peer"}},
        "pricing": {"rate_schedule_ref": ref, "minimum_settlement_sat": 100, "rounding": "ceil"},
        "settlement": {"interval_sec": 600, "interval_jitter_pct": 0, "lookahead_periods": 1,
                       "max_unsettled_periods": 3, "confirmation_depth": 1, "reconciliation_tolerance_bp": 100,
                       "amount_threshold_sat": 0, "units_threshold": 0, "prepay_cap_sat": 1000},
        "enforcement": {"lapse_action": "throttle", "delinquency_action": "suspend", "dispute_window_sec": 3600,
                        "stale_windows": 2},
        "segments": [], "effective_from": "2027-01-01T00:00:00Z", "expires_at": "2027-02-01T00:00:00Z",
    }
    c_raw = B.canon(contract)
    B.read_contract(c_raw)
    start, end = "2027-01-01T00:10:00Z", "2027-01-01T00:20:00Z"   # period 2
    policy = H(fixed("usage policy", 32))

    def gw(dst_class, n, **over):
        l = {"schema": "gateway-v1", "publisher": H(payer), "topic": NETWORK_NAME, "dst_class": dst_class,
             "policy": policy, "period_start": start, "period_end": end, "batches": n, "batches_cumulative": 3 * n,
             "bytes": 1200 * n, "bytes_cumulative": 4000 * n, "packets": 2 * n, "packets_cumulative": 7 * n}
        l.update(over)
        return {k: v for k, v in l.items() if v is not None}
    gws = [B.canon(gw("ipv6_unicast", 5)), B.canon(gw("ipv6_multicast", 2)), B.canon(gw("2001:db8:b::/48", 1))]
    g_order, g_root = B.usage_tree(gws, "gateway-v1")
    g_leaves = [B.uncanon(b) for b in g_order]
    delta = sum(B.leaf_primary(l)[0] for l in g_leaves)
    cum = sum(B.leaf_primary(l)[1] for l in g_leaves)

    def meter(**over):
        m = {"channel_id": cid, "leaf_schema": "gateway-v1", "seq": 2, "period_start": start, "period_end": end,
             "leaves": g_leaves,
             "directions": {"egress": {"leaf_count": 3, "leaf_root": H(g_root), "units_delta": delta, "units_cumulative": cum}}}
        m.update(over)
        return B.canon(m)
    m_raw = meter()
    B.read_meter_summary(m_raw, contract)
    m_off = meter(off_channel=[{"period": 1, "subject": H(payer)}, {"period": 2, "subject": H(payer)}])
    B.read_meter_summary(m_off, contract)
    # the payee counted a little less on one key: the lower settles
    low = B.uncanon(gws[1])
    low.update(bytes=2390, bytes_cumulative=7990)
    q_order, q_root = B.usage_tree([gws[0], B.canon(low), gws[2]], "gateway-v1")
    q_leaves = [B.uncanon(b) for b in q_order]
    q_raw = meter(leaves=q_leaves, directions={"egress": {
        "leaf_count": 3, "leaf_root": H(q_root), "units_delta": delta - 10, "units_cumulative": cum - 10}})
    B.read_meter_summary(q_raw, contract)
    by_key = {B.leaf_key(l): l for l in q_leaves}
    rec = [B.canon(B.settle_leaf(l, by_key[B.leaf_key(l)], {}, (start, end))) for l in g_leaves]
    r_order, r_root = B.usage_tree(rec, "gateway-v1")
    r_leaves = [B.uncanon(b) for b in r_order]
    r_delta = sum(B.leaf_primary(l)[0] for l in r_leaves)
    r_cum = sum(B.leaf_primary(l)[1] for l in r_leaves)
    dims = {}
    for l in r_leaves:
        for k, v in B.leaf_dims(l).items():
            dims[k] = dims.get(k, 0) + v

    def summ(**over):
        s = {"channel_id": cid, "leaf_schema": "gateway-v1", "seq": 2, "period_start": start, "period_end": end,
             "rate_schedule_ref": ref, "segment_base": {"sat": 0, "units": {}},
             "directions": {"egress": {"dims": dims, "leaf_count": 3, "leaf_root": H(r_root), "units_delta": r_delta,
                                       "units_cumulative": r_cum}}}
        s.update(over)
        return B.canon(s)
    s_raw = summ()
    s = B.read_summary(s_raw)
    eg = B.uncanon(s_raw)["directions"]["egress"]
    empty = summ(directions={"egress": {"dims": {}, "leaf_count": 0, "leaf_root": H(B.EMPTY_ROOT), "units_delta": 0,
                                        "units_cumulative": 0}}, seq=1, period_start="2027-01-01T00:00:00Z",
                 period_end="2027-01-01T00:10:00Z")
    e = B.read_summary(empty)
    write("d-usage-gateway.json", {
        "document": "Payment Channel for Metered Service, sections 3.7 to 3.10, leaf schema gateway-v1",
        "keys": {"payer": {"private": "%064x" % pay_priv, "public": H(payer)},
                 "payee": {"private": "%064x" % payee_priv, "public": H(payee)}},
        "contract": {"document": c_raw.decode(), "hash": H(B.sha256(c_raw))},
        "period": {"n": 2, "start": start, "end": end},
        "leaves": [described(b, "gateway-v1") for b in gws],
        "tree": {"direction": "egress", "order": [b.decode() for b in g_order],
                 "leaf_hashes": [H(B.sha256(b)) for b in g_order], "root": H(g_root)},
        "meter_summary": {"payer": m_raw.decode(), "payee": q_raw.decode(), "payee_with_off_channel": m_off.decode(),
                          "payer_usage_root": H(B.usage_root({"egress": g_root}))},
        "reconciled": {"note": "period 2, nothing settled before: each unit settles at the lower cumulative, "
                               "and its delta is the rise from the settled cumulative (here 0)",
                       "order": [b.decode() for b in r_order], "leaf_hashes": [H(B.sha256(b)) for b in r_order],
                       "root": H(r_root)},
        "summary": {"document": s_raw.decode(), "hash": H(s["hash"]), "usage_root": H(s["usage_root"]),
                    "note": "the summary both sides compute for period 2 from the two METER_SUMMARY documents "
                            "above, period 1 having settled nothing",
                    "payload": H(B.mch_payload(B.sha256(c_raw), 2, s["usage_root"], s["hash"]))},
        "summary_empty": {"document": empty.decode(), "hash": H(e["hash"]), "usage_root": H(e["usage_root"])},
        "leaf_refused": refusals(B.read_leaf, [
            ("period_end not after period_start", B.canon(gw("ipv6_unicast", 5, period_end=start)), "gateway-v1"),
            ("a time with a zone offset", B.canon(gw("ipv6_unicast", 5, period_end="2027-01-01T00:20:00+00:00")), "gateway-v1"),
            ("a prefix with host bits", B.canon(gw("2001:db8:b::1/48", 1)), "gateway-v1"),
            ("an unknown class", B.canon(gw("ipv6_anycast", 1)), "gateway-v1"),
            ("a publisher that is not a key", B.canon(gw("ipv6_unicast", 5, publisher="02" + "ff" * 32)), "gateway-v1"),
            ("a policy in upper case", B.canon(gw("ipv6_unicast", 5, policy=policy.upper())), "gateway-v1"),
            ("a topic with a control character", B.canon(gw("ipv6_unicast", 5, topic="tm_a\tb")), "gateway-v1"),
            ("a delta above its cumulative", B.canon(gw("ipv6_unicast", 5, packets=36)), "gateway-v1"),
        ]),
        "summary_refused": refusals(B.read_summary, [
            ("seq 0", summ(seq=0)),
            ("units_delta above units_cumulative", summ(directions={"egress": dict(eg, units_delta=r_cum + 1)})),
            ("leaves counted with the empty root", summ(directions={"egress": dict(eg, leaf_root=H(B.EMPTY_ROOT))})),
            ("no leaves with a root that is not the empty one", summ(directions={"egress": dict(eg, leaf_count=0)})),
            ("a dimension of another direction", summ(directions={"egress": dict(eg, dims={"ingress.bytes": 1})})),
            ("a dimension with class all", summ(directions={"egress": dict(eg, dims={"egress.bytes.all": 1})})),
            ("a third direction", summ(directions={"egress": eg, "ingress": eg, "transit": eg})),
            ("period_end before period_start", summ(period_end="2027-01-01T00:00:00Z")),
            ("an unknown member", summ(note="x")),
        ]),
        "meter_summary_refused": refusals(B.read_meter_summary, [
            ("one page of a paged summary read alone", meter(page=2, pages=2), contract),
            ("seq 0", meter(seq=0), contract),
            ("bounds of another period", meter(seq=3), contract),
            ("a root that is not the leaves'", meter(leaves=g_leaves[:2]), contract),
            ("a units_delta that is not the leaves'", meter(directions={"egress": {
                "leaf_count": 3, "leaf_root": H(g_root), "units_delta": delta - 1, "units_cumulative": cum}}), contract),
            ("a units_cumulative that is not the leaves'", meter(directions={"egress": {
                "leaf_count": 3, "leaf_root": H(g_root), "units_delta": delta, "units_cumulative": cum + 1}}), contract),
            ("leaves out of tree order", meter(leaves=g_leaves[1:] + g_leaves[:1]), contract),
            ("a leaf of another subject", meter(leaves=[B.uncanon(B.canon(gw("ipv6_unicast", 5, publisher=H(payee))))],
                                                 directions={"egress": {"leaf_count": 1, "leaf_root": H(B.EMPTY_ROOT),
                                                             "units_delta": 0, "units_cumulative": 0}}), contract),
            ("off_channel out of order", meter(off_channel=[{"period": 2, "subject": H(payer)}, {"period": 1, "subject": H(payer)}]), contract),
            ("off_channel for a later period", meter(off_channel=[{"period": 3, "subject": H(payer)}]), contract),
            ("off_channel empty", meter(off_channel=[]), contract),
        ]),
    })

    pages_file(contract, c_raw, payer, payee, cid, policy, start, end)


def pages_file(contract4, c4_raw, payer, payee, cid, policy, start, end):
    """D 3.9: summaries in pages under a version 5 contract."""
    contract = json.loads(json.dumps(contract4))
    contract["version"] = 5
    contract["terms"] = []
    contract["settlement"].update(safety_blocks=1, min_refund_blocks=4, reanchor_cap_bp=1000)
    contract["enforcement"].update(refusal_budget=3, freshness_sec=300, dispute_after_flags=3, header_stale_sec=10800)
    c_raw = B.canon(contract)
    B.read_contract(c_raw)
    head = {"channel_id": cid, "leaf_schema": "gateway-v1", "seq": 2, "period_start": start, "period_end": end}

    def leaves(n, less_first=0):
        return [B.page_vector_leaf(i, H(payer), NETWORK_NAME, policy, start, end, less_first if i == 0 else 0)
                for i in range(n)]

    n = B.PAGE_LEAVES + 1
    (p1, p2), root, ls = B.meter_pages(leaves(n), head)
    assert max(len(p1), len(p2)) <= (1 << 20) - (16 << 10)
    joined = B.read_meter_pages([p1, p2], contract)
    assert joined["leaves"] == ls
    usage = B.usage_root({"egress": root})
    hashes = [B.sha256(B.canon(l)) for l in ls]
    proof = B.canon({"count": n, "direction": "egress", "index": n - 1, "leaf": ls[-1], "others": {},
                     "path": [H(x) for x in B.audit_path(hashes, n - 1)]})
    B.read_usage_proof(proof, usage, "gateway-v1")

    # the payee counted 10 bytes less on the first leaf; both reconcile the paged period
    (q1, q2), q_root, q_ls = B.meter_pages(leaves(n, 10), head)
    B.read_meter_pages([q1, q2], contract)
    by_key = {B.leaf_key(l): l for l in q_ls}
    rec = [B.canon(B.settle_leaf(l, by_key[B.leaf_key(l)], {}, (start, end))) for l in ls]
    r_order, r_root = B.usage_tree(rec, "gateway-v1")
    r_ls = [B.uncanon(b) for b in r_order]
    dims = {}
    for l in r_ls:
        for k, v in B.leaf_dims(l).items():
            dims[k] = dims.get(k, 0) + v
    ref = contract["pricing"]["rate_schedule_ref"]
    s_raw = B.canon(dict(head, rate_schedule_ref=ref, segment_base={"sat": 0, "units": {}},
                         directions={"egress": {"dims": dims, "leaf_count": n, "leaf_root": H(r_root),
                                                "units_delta": sum(B.leaf_primary(l)[0] for l in r_ls),
                                                "units_cumulative": sum(B.leaf_primary(l)[1] for l in r_ls)}}))
    s = B.read_summary(s_raw)

    # the edges: 1,024 leaves unpaged; 65,536 in 64 pages; 65,537 refused
    one, one_root, _ = B.meter_pages(leaves(B.PAGE_LEAVES), head)
    assert len(one) == 1 and b'"page"' not in one[0]
    B.read_meter_summary(one[0], contract)
    big, big_root, _ = B.meter_pages(leaves(B.PERIOD_LEAVES), head)
    assert len(big) == 64
    B.read_meter_pages(big, contract)
    # 65,537 leaves take 65 pages: the 64 above relabeled, and one more
    extra = B.page_vector_leaf(B.PERIOD_LEAVES, H(payer), NETWORK_NAME, policy, start, end)
    over = [B.canon(dict(B.uncanon(x), pages=65)) for x in big] + \
        [B.canon(dict(B.uncanon(big[0]), page=65, pages=65, leaves=[extra]))]
    try:
        B.read_meter_pages(over, contract)
        raise SystemExit("not refused: 65,537 leaves")
    except B.Refused as e:
        over_refused = e.args[0]

    def page(k, ls_, **o):
        m = dict(head, page=k, pages=2, leaves=ls_, directions=B.uncanon(p1)["directions"])
        m.update(o)
        return B.canon({x: v for x, v in m.items() if v is not None})
    last = [ls[-1]]
    eg = B.uncanon(p1)["directions"]["egress"]
    two = leaves(2 * B.PAGE_LEAVES)
    t3, _, _ = B.meter_pages(two, head, pages=3)
    p1_other = page(1, ls[:B.PAGE_LEAVES][:-1] + [dict(ls[B.PAGE_LEAVES - 1], packets=2, packets_cumulative=4)])
    accepted = [
        ("pages out of order", [2, 1]),
        ("an identical repeat of page 1", [1, 1, 2]),
        ("an identical repeat after the set", [1, 2, 2]),
    ]
    for name, parts in accepted:
        got = B.read_meter_pages([p1 if x == 1 else p2 for x in parts], contract)
        assert got["leaves"] == ls, name
    cases = [
        ("the last page missing", [1], contract),
        ("page 1 twice, page 2 missing", [1, 1], contract),
        ("a copy of page 1 that differs from the copy held", [1, p1_other, 2], contract),
        ("page 2 with other totals", [1, page(2, last, directions={"egress": dict(eg, units_delta=eg["units_delta"] - 1)})], contract),
        ("page 2 of another period", [1, page(2, last, seq=3)], contract),
        ("page 2 with off_channel", [1, page(2, last, off_channel=[{"period": 2, "subject": H(payer)}])], contract),
        ("page 1 of 2 that is not full", [page(1, last), 2], contract),
        ("pages 1", [page(1, last, pages=1)], contract),
        ("page 3 of 2", [1, 2, page(3, last)], contract),
        ("pages 65", [page(1, last, pages=65)], contract),
        ("page without pages", [page(1, last, pages=None)], contract),
        ("page 2 with no leaves: the period fits one", [1, page(2, [])], contract),
        ("2,048 leaves in 3 pages, the last empty: pages is not the least", list(t3), contract),
        ("an unpaged summary and pages for one period", [one[0], 1, 2], contract),
        ("leaf_count 65,537", [page(1, ls[:B.PAGE_LEAVES], directions={"egress": dict(eg, leaf_count=65537)})], contract),
        ("pages under a version 4 contract", [1, 2], contract4),
    ]
    refused = []
    for name, parts, c in cases:
        docs = [p1 if x == 1 else p2 if x == 2 else x for x in parts]
        try:
            B.read_meter_pages(docs, c)
        except B.Refused as e:
            refused.append({"name": name, "pages": [x if isinstance(x, int) else x.decode() for x in parts],
                            "version": c["version"], "refused_as": e.args[0]})
            continue
        raise SystemExit("not refused: " + name)
    write("d-usage-pages.json", {
        "document": "Payment Channel for Metered Service, section 3.9: summaries in pages (version 5)",
        "contract": {"document": c_raw.decode(), "hash": H(B.sha256(c_raw))},
        "contract_v4": {"document": c4_raw.decode(), "hash": H(B.sha256(c4_raw))},
        "period": {"n": 2, "start": start, "end": end},
        "note": "the payer's own summary of period 2, 1,025 gateway-v1 leaves: page 1 holds the first 1,024 in tree "
                "order, page 2 the last; both carry the totals, count and root of all 1,025",
        "pages": [p1.decode(), p2.decode()],
        "tree": {"direction": "egress", "leaf_count": n, "root": H(root), "usage_root": H(usage)},
        "proof_of_the_last_leaf": proof.decode(),
        "payee_pages": [q1.decode(), q2.decode()],
        "reconciled": {"note": "the payee counted 10 bytes less on one key; each unit settles at the lower cumulative",
                       "root": H(r_root), "summary": s_raw.decode(), "hash": H(s["hash"]),
                       "usage_root": H(s["usage_root"]),
                       "payload": H(B.mch_payload(B.sha256(c_raw), 2, s["usage_root"], s["hash"]))},
        "edges": {"note": "leaf i is page_vector_leaf(i) of the reference reader: dst_class 2001:db8:(b + i / 65536):(i mod 65536)::/64, "
                          "bytes 100 + i mod 1000, bytes_cumulative 300 + i mod 1000, batches 1 of 2, packets 1 of 3",
                  "unpaged_1024": {"leaf_count": B.PAGE_LEAVES, "root": H(one_root), "document_sha256": H(B.sha256(one[0]))},
                  "pages_64": {"leaf_count": B.PERIOD_LEAVES, "pages": 64, "root": H(big_root),
                               "largest_page_bytes": max(len(x) for x in big)},
                  "refused_65537": {"leaf_count": B.PERIOD_LEAVES + 1, "pages": len(over), "refused_as": over_refused}},
        "accepted": [{"name": nm, "pages": parts} for nm, parts in accepted],
        "refused": refused,
        "refused_note": "a number in pages stands for that page of pages above; version names the contract read under",
    })


# ----------------------------------------------------------- document A

HEIGHT, TIP = 100, 110


def _sheet(label, stamps):
    """A sheet: one made-up input, the stamps (value, lock), no change."""
    return B.tx_bytes(1, [(fixed("coin for " + label, 32), 0, b"\x00", 0xFFFFFFFF)], stamps, 0)


def _refusal(name, code, **kw):
    return dict({"name": name, "code": code}, **{k: (H(v) if isinstance(v, bytes) else v) for k, v in kw.items()})


def postage_files():
    minter, door, other_door = key("minter"), key("door"), key("another door")
    mpub, dpub = B.pub_of(minter), B.pub_of(door)
    topic = B.sha256(b"tm_example_topic")
    kid_i, kid_h = fixed("interest sheet key id", 16), fixed("host sheet key id", 16)
    I, Hp, O = B.INTEREST, B.HOST, B.OWNER_PROFILE

    # the interest sheet: stamps 0 and 1 made out to the door, 2 to another door
    sp_i = B.stamp_priv(I, minter, kid_i.hex(), dpub)
    sp_x = B.stamp_priv(I, minter, kid_i.hex(), B.pub_of(other_door))
    lock_i, lock_x = B.stamp_lock(B.pub_of(sp_i), B.TI_TAG), B.stamp_lock(B.pub_of(sp_x), B.TI_TAG)
    sheet_i = _sheet("interest", [(1000, lock_i), (1000, lock_i), (1000, lock_x)])
    # the host sheet: open stamps
    sp_h = B.stamp_priv(Hp, minter, kid_h.hex())
    lock_h = B.stamp_lock(B.pub_of(sp_h), B.TI_TAG)
    sheet_h = _sheet("host", [(1000, lock_h), (1000, lock_h)])
    # the gateway's sheet (document E section 3.1): open stamps under the record's sheet key
    gw_b = B.pub_of(GW_B)
    sheet_key = fixed("sheet key b", 16)
    sp_g = B.stamp_priv(B.GATEWAY, GW_B, sheet_key.hex())
    lock_g = B.stamp_lock(B.pub_of(sp_g), B.GATEWAY.tag)
    sheet_g = _sheet("gateway b", [(500, lock_g), (500, lock_g)])

    ids = [B.hash256(x) for x in (sheet_i, sheet_h, sheet_g)]
    root, paths = B.block_paths([fixed("another transaction in the block", 32)] + ids)
    bump = {t: B.bump_bytes(HEIGHT, paths[n + 1]) for n, t in enumerate(ids)}
    id_i, id_h, id_g = ids

    def proof(carrier, sheet, with_path=True):
        sid = B.hash256(sheet)
        return B.atomic_beef(B.hash256(carrier), [bump[sid]] if with_path else [],
                             [(sheet, 0 if with_path else None), (carrier, None)])

    def sheet_object(sheet):
        return B.atomic_beef(B.hash256(sheet), [bump[B.hash256(sheet)]], [(sheet, 0)])

    not_after = 1767232800
    pay_i = B.interest_payload(topic, mpub, dpub, kid_i, not_after)
    pay_h = B.host_payload(topic, mpub, kid_h, not_after)
    car_i = B.build_carrier(I, minter, pay_i, id_i, 0, lock_i, 1000, sp_i)
    car_h = B.build_carrier(Hp, minter, pay_h, id_h, 0, lock_h, 1000, sp_h)
    n = 7
    name = B.provable_name(id_i, n)
    pay_o = B.owner_payload(id_i, n, mpub)
    car_o = B.build_carrier(O, minter, pay_o, id_i, 1, lock_i, 1000, sp_i)

    def shown(profile, carrier, sheet_id, vout, payload, made_out):
        return {"minter": H(mpub), "sheet_txid": H(sheet_id[::-1]), "vout": vout, "value": 1000,
                "height": HEIGHT, "payload": H(payload), "made_out": made_out,
                "carrier_txid": H(B.hash256(carrier)[::-1])}

    used = lambda sid, vout, c: {"seen": {"floor": 0, "entries": [
        {"sheetTxid": H(sid[::-1]), "vout": vout, "carrier": H(B.hash256(c)[::-1])}]}}
    second_i = B.build_carrier(I, minter, B.interest_payload(topic, mpub, dpub, kid_i, not_after + 1),
                               id_i, 0, lock_i, 1000, sp_i)
    refused = [
        _refusal("lock time one second later", "REFUSED-MINEABLE", profile="interest", policy={"to": True},
                 proof=proof(B.build_carrier(I, minter, pay_i, id_i, 0, lock_i, 1000, sp_i,
                                             locktime=B.CARRIER_LOCKTIME + 1), sheet_i)),
        _refusal("sequence 1", "REFUSED-MINEABLE", profile="interest", policy={"to": True},
                 proof=proof(B.build_carrier(I, minter, pay_i, id_i, 0, lock_i, 1000, sp_i, sequence=1), sheet_i)),
        _refusal("high S in the unlocking script", "REFUSED-UNLOCKING", profile="interest", policy={"to": True},
                 proof=proof(B.build_carrier(I, minter, pay_i, id_i, 0, lock_i, 1000, sp_i, high_s=True), sheet_i)),
        _refusal("payload version 2", "REFUSED-DECODE", profile="interest", policy={"to": True},
                 proof=proof(B.build_carrier(I, minter, b"tir\x02" + pay_i[4:], id_i, 0, lock_i, 1000, sp_i), sheet_i)),
        _refusal("the door in the payload is not a key", "REFUSED-DECODE", profile="interest", policy={"to": True},
                 proof=proof(B.build_carrier(I, minter, pay_i[:69] + b"\x02" + b"\xff" * 32 + pay_i[102:], id_i, 0,
                                             lock_i, 1000, sp_i), sheet_i)),
        _refusal("record under the host key id", "REFUSED-KEY-DERIVE", profile="interest", policy={"to": True},
                 proof=proof(B.build_carrier(I, minter, pay_i, id_i, 0, lock_i, 1000, sp_i, record_key_id="host"),
                             sheet_i)),
        _refusal("record signature over other bytes", "REFUSED-SIG", profile="interest", policy={"to": True},
                 proof=proof(B.build_carrier(I, minter, pay_i, id_i, 0, lock_i, 1000, sp_i,
                                             signed_bytes=pay_i + b"\x00"), sheet_i)),
        _refusal("stamp made out to another door", "REFUSED-UNBOUND", profile="interest", policy={"to": True},
                 proof=proof(B.build_carrier(I, minter, pay_i, id_i, 2, lock_x, 1000, sp_x), sheet_i)),
        _refusal("under the door's floor", "REFUSED-VALUE", profile="interest",
                 policy={"to": True, "minValue": 1001}, proof=proof(car_i, sheet_i)),
        _refusal("sheet below the floor of the record of stamps used", "REFUSED-STALE", profile="interest",
                 policy={"to": True, "seen": {"floor": HEIGHT + 1, "entries": []}}, proof=proof(car_i, sheet_i)),
        _refusal("the same carrier again", "REFUSED-REPLAY", profile="interest",
                 policy=dict(used(id_i, 0, car_i), to=True), proof=proof(car_i, sheet_i)),
        _refusal("a second carrier on a stamp used here", "REFUSED-FORK", profile="interest",
                 policy=dict(used(id_i, 0, car_i), to=True), proof=proof(second_i, sheet_i)),
        _refusal("input signed by another key", "REFUSED-SIG", profile="interest", policy={"to": True},
                 proof=proof(B.build_carrier(I, minter, pay_i, id_i, 0, lock_i, 1000, sp_x), sheet_i)),
        _refusal("sheet with no Merkle path", "REFUSED-BUMP", profile="interest", policy={"to": True},
                 proof=proof(car_i, sheet_i, with_path=False)),
        _refusal("path at a height no header is held for", "REFUSED-BUMP", profile="interest", policy={"to": True},
                 proof=B.atomic_beef(B.hash256(car_i), [B.bump_bytes(HEIGHT + 1, paths[1])],
                                     [(sheet_i, 0), (car_i, None)])),
        _refusal("older than the door allows", "REFUSED-STALE", profile="interest",
                 policy={"to": True, "maxAge": TIP - HEIGHT - 1}, proof=proof(car_i, sheet_i)),
        _refusal("not deep enough", "REFUSED-STALE", profile="interest",
                 policy={"to": True, "minConf": TIP - HEIGHT + 2}, proof=proof(car_i, sheet_i)),
        _refusal("spent by another transaction", "REFUSED-RETRACTED", profile="interest",
                 policy={"to": True, "spends": {"spender": H(B.hash256(second_i)[::-1])}}, proof=proof(car_i, sheet_i)),
        _refusal("a host record on a stamp made out to a door", "REFUSED-KEY-DERIVE", profile="host", policy={},
                 proof=proof(B.build_carrier(Hp, minter, B.host_payload(topic, mpub, kid_i, not_after), id_i, 1,
                                             lock_i, 1000, sp_i), sheet_i)),
        _refusal("an interest record is not host evidence", "REFUSED-DECODE", profile="host", policy={},
                 proof=proof(car_i, sheet_i)),
    ]
    other_owner = B.build_carrier(O, minter, B.owner_payload(id_h, n, mpub), id_i, 1, lock_i, 1000, sp_i)
    write("a-postage.json", {
        "document": "Internet Postage, sections 2 to 5 and 7",
        "keys": {"minter": {"private": "%064x" % minter, "public": H(mpub)},
                 "door": {"private": "%064x" % door, "public": H(dpub)},
                 "another_door": {"private": "%064x" % other_door, "public": H(B.pub_of(other_door))}},
        "chain": {"note": "a made-up block of four transactions; nothing here is on a real chain",
                  "blocks": [{"height": HEIGHT, "root": H(root)}], "tip": TIP},
        "topic": H(topic),
        "interest": {"sheet_key_id": H(kid_i), "stamp_key_made_out_to_door": H(B.pub_of(sp_i)),
                     "stamp_lock": H(lock_i), "sheet": H(sheet_i), "sheet_txid": H(id_i[::-1]),
                     "sheet_object": H(sheet_object(sheet_i)), "stamps": [0, 1, 2],
                     "payload": H(pay_i), "carrier": H(car_i), "proof": H(proof(car_i, sheet_i)),
                     "policy": {"to": True}, "stamp": shown(I, car_i, id_i, 0, pay_i, True)},
        "host": {"sheet_key_id": H(kid_h), "stamp_key_open": H(B.pub_of(sp_h)), "stamp_lock": H(lock_h),
                 "sheet": H(sheet_h), "sheet_txid": H(id_h[::-1]), "sheet_object": H(sheet_object(sheet_h)),
                 "stamps": [0, 1], "payload": H(pay_h), "carrier": H(car_h), "proof": H(proof(car_h, sheet_h)),
                 "policy": {}, "stamp": shown(Hp, car_h, id_h, 0, pay_h, False)},
        "ownership": {"name": name, "topic": H(B.sha256(name.encode())), "n": n, "payload": H(pay_o),
                      "carrier": H(car_o), "proof": H(proof(car_o, sheet_i)), "owner": H(mpub),
                      "refused": [
                          _refusal("payload names another sheet", "REFUSED-TOPIC", proof=proof(other_owner, sheet_i)),
                          _refusal("proof for another topic than the one asked about", "REFUSED-TOPIC",
                                   proof=proof(car_o, sheet_i), want=B.sha256(b"tm_example_topic")),
                          _refusal("n with a leading zero", "name", topic_name=name[:-1] + "07"),
                          _refusal("txid in upper case", "name", topic_name="tm_pt_" + H(id_i[::-1]).upper() + "_7"),
                      ]},
        "refused": refused,
    })

    # document E sections 3.1 and 3.5: the key offer of e-offer.json in its carrier
    a = B.pub_of(GW_A)
    body = B.offer_body(B.pub_of(key("b one-time")), a, bytes(16), 1767232800)
    rec = B.batch_record(gw_b, NETWORK, 1, sheet_key, 2, 0, b"", body, 1767225600000000)
    car_g = B.build_carrier(B.GATEWAY, GW_B, rec, id_g, 0, lock_g, 500, sp_g)
    rec_v1 = B.cbor({0: b"gwr\x01", 1: gw_b, 2: NETWORK, 3: 1, 4: sheet_key, 5: 2, 6: 0, 7: b"", 8: body, 9: 1})
    wrong_key = B.batch_record(gw_b, NETWORK, 1, fixed("sheet key a", 16), 2, 0, b"", body, 1767225600000000)
    write("e-offer-carrier.json", {
        "document": "IP over BEEF, sections 3.1 and 3.5; Internet Postage, sections 2 to 5",
        "keys": {"gateway_b": KEYS["gateway_b"]},
        "chain": {"blocks": [{"height": HEIGHT, "root": H(root)}], "tip": TIP},
        "profile": {"protocol": [1, "ip gateway"], "record_key_id": "batch", "stamp_tag": H(B.GATEWAY.tag),
                    "stamp_key_id": H(sheet_key).lower()},
        "sheet_key": H(sheet_key), "stamp_key": H(B.pub_of(sp_g)), "stamp_lock": H(lock_g),
        "sheet": H(sheet_g), "sheet_txid": H(id_g[::-1]), "sheet_object": H(sheet_object(sheet_g)),
        "record": H(rec), "carrier": H(car_g), "carrier_txid": H(B.hash256(car_g)[::-1]),
        "proof": H(proof(car_g, sheet_g)),
        "refused": [
            _refusal("a version 1 record", "REFUSED-DECODE",
                     proof=proof(B.build_carrier(B.GATEWAY, GW_B, rec_v1, id_g, 1, lock_g, 500, sp_g), sheet_g)),
            _refusal("the record names another sheet key", "REFUSED-KEY-DERIVE",
                     proof=proof(B.build_carrier(B.GATEWAY, GW_B, wrong_key, id_g, 1, lock_g, 500, sp_g), sheet_g)),
            _refusal("a stamp of the topic interest profile", "REFUSED-DECODE",
                     proof=proof(B.build_carrier(B.GATEWAY, GW_B, rec, id_i, 1, lock_i, 1000, sp_i), sheet_i)),
            _refusal("lock time later than 4102444800", "REFUSED-MINEABLE",
                     proof=proof(B.build_carrier(B.GATEWAY, GW_B, rec, id_g, 1, lock_g, 500, sp_g,
                                                 locktime=B.CARRIER_LOCKTIME + 1), sheet_g)),
        ],
    })

    # document E section 3.10: that carrier crossing a transit station
    st_priv, st_ot, e_priv = key("station"), key("station one-time"), key("b one-time for the station")
    st = B.pub_of(st_priv)
    transit_name = "tm_example_transit"
    transit = B.sha256(transit_name.encode())
    bodies = {
        "sheet": B.hop_body(4, gw_b, a, gw_b, 1, 1, sheet_object(sheet_g)),
        "carrier": B.hop_body(4, gw_b, a, gw_b, 1, 2, car_g),
        "send_me_this_sheet": B.hop_body(4, a, gw_b, a, 1, 3, id_g),
    }
    for x in bodies.values():
        B.read_hop(x)
    hb = bodies["carrier"]
    k_hop, ref_hop = B.suite1_key(e_priv, B.pub_of(st_ot), gw_b, st, transit)
    aad_hop = B.seal_aad(gw_b, transit, 5, 1, ref_hop)
    sealed_hop = B.gcm_seal(k_hop, B.seal_nonce(3), aad_hop, hb)
    rec_hop = B.batch_record(gw_b, transit, 3, sheet_key, 5, 1, ref_hop, sealed_hop, 1767225602000000)
    car_hop = B.build_carrier(B.GATEWAY, GW_B, rec_hop, id_g, 1, lock_g, 500, sp_g)
    st2 = B.pub_of(key("station two"))

    def bad(name, x):
        try:
            B.read_hop(x)
        except B.Refused as e:
            return {"name": name, "body": H(x), "refused_as": e.args[0]}
        raise SystemExit("not refused: " + name)
    write("e-hop-carrier.json", {
        "document": "IP over BEEF, section 3.10; the object carried is the carrier of e-offer-carrier.json",
        "keys": {"gateway_b": KEYS["gateway_b"], "gateway_a": KEYS["gateway_a"],
                 "station": {"private": "%064x" % st_priv, "public": H(st)},
                 "station_one_time": {"private": "%064x" % st_ot, "public": H(B.pub_of(st_ot))},
                 "b_one_time": {"private": "%064x" % e_priv, "public": H(B.pub_of(e_priv))},
                 "station_two": {"public": H(st2)}},
        "chain": {"blocks": [{"height": HEIGHT, "root": H(root)}], "tip": TIP},
        "transit_topic": {"name": transit_name, "network": H(transit)},
        "bodies": {k: {"bytes": H(v), "hop_limit": v[1], "origin": H(v[2:35]), "destination": H(v[35:68]),
                       "previous": H(v[68:101]), "stream": 1, "frame_kind": v[109], "object": H(v[110:])}
                   for k, v in bodies.items()},
        "sent_on": {"note": "the carrier body as the station sends it to a second station, and as that one sends it",
                    "by_station": H(B.hop_body(3, gw_b, a, gw_b, 1, 2, car_g)),
                    "by_station_two": H(B.hop_body(2, gw_b, a, st, 1, 2, car_g))},
        "hop_link": {"from": "gateway_b", "to": "station", "suite": 1, "seq": 3, "key": H(k_hop),
                     "key_reference": H(ref_hop), "associated_data": H(aad_hop), "body": H(hb), "sealed": H(sealed_hop),
                     "record": H(rec_hop), "sheet_txid": H(id_g[::-1]), "vout": 1, "sheet_object": H(sheet_object(sheet_g)),
                     "carrier": H(car_hop), "carrier_txid": H(B.hash256(car_hop)[::-1]), "proof": H(proof(car_hop, sheet_g))},
        "body_refused": [
            bad("version 2", b"\x02" + hb[1:]),
            bad("hop limit 0", hb[:1] + b"\x00" + hb[2:]),
            bad("stream 0", hb[:101] + bytes(8) + hb[109:]),
            bad("the origin is the destination", B.hop_body(4, gw_b, gw_b, gw_b, 1, 2, car_g)),
            bad("frame kind 4", hb[:109] + b"\x04" + hb[110:]),
            bad("a sheet asked for by 31 bytes", bodies["send_me_this_sheet"][:-1]),
            bad("no object", hb[:110]),
            bad("a previous key that is no point", hb[:68] + b"\x02" + b"\xff" * 32 + hb[101:]),
        ],
    })


def wire_files():
    """Document A sections 3 and 8, and document T section 2, from the
    files postage_files wrote."""
    a = json.load(open(os.path.join(HERE, "a-postage.json")))
    X = bytes.fromhex
    minter, door = key("minter"), key("door")
    mpub, dpub = B.pub_of(minter), B.pub_of(door)
    topic = X(a["topic"])
    i, h, o = a["interest"], a["host"], a["ownership"]
    id_i, id_h = X(i["sheet_txid"])[::-1], X(h["sheet_txid"])[::-1]
    sp_i = B.stamp_priv(B.INTEREST, minter, i["sheet_key_id"], dpub)
    sp_h = B.stamp_priv(B.HOST, minter, h["sheet_key_id"])

    # section 3: carrier sizes, over enough NotAfter values to meet each end of the range
    def sizes(make):
        seen = {}
        for t in range(1767232800, 1767232800 + 200):
            c = make(t)
            seen.setdefault(len(c), (t, c))
        return [{"not_after": t, "size": n, "carrier": H(c)} for n, (t, c) in sorted(seen.items())]
    kid_i, kid_h = X(i["sheet_key_id"]), X(h["sheet_key_id"])
    size = {
        "interest": sizes(lambda t: B.build_carrier(B.INTEREST, minter, B.interest_payload(topic, mpub, dpub, kid_i, t),
                                                    id_i, 0, X(i["stamp_lock"]), 1000, sp_i)),
        "host": sizes(lambda t: B.build_carrier(B.HOST, minter, B.host_payload(topic, mpub, kid_h, t),
                                                id_h, 0, X(h["stamp_lock"]), 1000, sp_h)),
        "ownership": sizes(lambda t: B.build_carrier(B.OWNER_PROFILE, minter, B.owner_payload(id_i, t % 4096, mpub),
                                                     id_i, 1, X(i["stamp_lock"]), 1000, sp_i)),
    }
    plen = {"interest": 122, "host": 89, "ownership": 73}

    # section 8.2: terms
    t1 = B.terms(dpub, 0b0101, 0b0100, 0b01, 1000, 3600, 144, 1 << 16, 0)
    t2 = B.terms(dpub, 0b1111, 0b0100, 0b11 | 0x80, 546, 86400, 0, 1 << 20, 9100, version=2) + b"\x01\x02\x03"

    # section 8.1: a sheet object in three pieces, sent out of order; an ownership proof whole
    obj = X(i["sheet_object"])
    hsh = B.sha256(obj)
    cut = [0, 120, 240, len(obj)]
    pieces = [B.proof_piece(1, len(obj), cut[n], hsh, obj[cut[n]:cut[n + 1]]) for n in range(3)]
    own = X(o["proof"])
    whole = lambda k, b, total=None, hh=None: [H(B.proof_piece(k, len(b) if total is None else total, 0,
                                                               hh or B.sha256(b), b))]
    write("a-wire.json", {
        "document": "Internet Postage, section 3 (sizes) and section 8 (terms, PROOF, proof and evidence extensions)",
        "carrier_sizes": {n: {"payload": plen[n], "table": list(B.carrier_size_range(plen[n])), "carriers": size[n]}
                          for n in size},
        "terms": {
            "accepted": [
                {"name": "version 1, stamps made out to the door", "bytes": H(t1),
                 "fields": {"version": 1, "door": H(dpub), "accepts": 5, "requires": 4, "made_out": True,
                            "owned": False, "floor": 1000, "period": 3600, "max_age": 144, "max_object": 65536,
                            "lane_port": 0}},
                {"name": "version 2 with 3 more bytes and an unknown flag bit", "bytes": H(t2),
                 "fields": {"version": 2, "door": H(dpub), "accepts": 15, "requires": 4, "made_out": True,
                            "owned": True, "floor": 546, "period": 86400, "max_age": 0, "max_object": 1048576,
                            "lane_port": 9100}}],
            "refused": [{"name": "58 bytes", "bytes": H(t1[:58])}, {"name": "version 0", "bytes": H(b"\x00" + t1[1:])}],
        },
        "proof": {
            "note": "each piece is the PROOF message from offset 40 (after the BRC-223 header), with no extensions",
            "max_object": 1 << 16,
            "objects": [
                {"name": "the interest sheet object in three pieces, out of order", "kind": 1,
                 "pieces": [H(pieces[n]) for n in (2, 0, 1)], "object": H(obj), "status": 0},
                {"name": "an ownership proof in one piece", "kind": 5, "pieces": whole(5, own), "object": H(own), "status": 0},
                {"name": "total 0", "pieces": [H(B.proof_piece(1, 0, 0, hsh, b""))], "status": 9},
                {"name": "total above MaxObject", "pieces": whole(1, obj, total=(1 << 16) + 1), "status": 9},
                {"name": "the object is not its hash", "pieces": whole(1, obj, hh=B.sha256(obj + b"\x00")), "status": 9},
                {"name": "kind 3, not taken", "pieces": whole(3, obj), "status": 5},
                {"name": "two of three pieces", "pieces": [H(pieces[0]), H(pieces[2])], "status": None},
                {"name": "a kind not taken whose bytes are not its hash (Hash before kind)",
                 "pieces": whole(3, obj, hh=B.sha256(obj + b"\x00")), "status": 9},
                {"name": "a kind not taken above MaxObject (Total first)", "pieces": whole(3, obj, total=(1 << 16) + 1),
                 "status": 9},
                {"name": "a piece of another object starts it; the unfinished one is dropped", "kind": 5,
                 "pieces": [H(pieces[0]), H(pieces[1])] + whole(5, own), "object": H(own), "status": 0},
                {"name": "the dropped object's last piece does not finish it", "pieces": [H(pieces[0]), H(pieces[1])]
                 + whole(5, own) + [H(pieces[2])], "status": None},
                {"name": "Reserved bytes not zero are ignored", "kind": 5,
                 "pieces": [H(bytes([5, 1, 2, 3]) + bytes.fromhex(whole(5, own)[0])[4:])], "object": H(own), "status": 0},
            ],
        },
        "proof_extension": [
            {"name": "kind 1, an interest carrier", "value": H(b"\x01" + X(i["carrier"])), "channel_source": False, "status": None},
            {"name": "no value", "value": "", "channel_source": False, "status": 5},
            {"name": "kind 3", "value": H(b"\x03" + hsh), "channel_source": True, "status": 5},
            {"name": "kind 2 at a door with no channel source", "value": H(b"\x02" + hsh), "channel_source": False, "status": 5},
            {"name": "kind 2, 32 bytes", "value": H(b"\x02" + hsh), "channel_source": True, "status": None},
            {"name": "kind 2, 31 bytes", "value": H(b"\x02" + hsh[:31]), "channel_source": True, "status": 9},
            {"name": "kind 2, 31 bytes, at a door with no channel source (shape before kind)",
             "value": H(b"\x02" + hsh[:31]), "channel_source": False, "status": 9},
        ],
        "evidence": {
            "accepted": [{"name": "two host carriers", "value": H(B.evidence([(1, X(h["carrier"])), (1, X(size["host"][0]["carrier"]))])),
                          "entries": [[1, h["carrier"]], [1, size["host"][0]["carrier"]]]},
                         {"name": "an unknown kind beside a host carrier", "value": H(B.evidence([(9, b"\x00"), (1, X(h["carrier"]))])),
                          "entries": [[9, "00"], [1, h["carrier"]]]}],
            "skipped": [{"name": "empty", "value": ""},
                        {"name": "an entry whose Len is 0", "value": H(b"\x01\x00\x00")},
                        {"name": "an entry that runs past the end", "value": H(B.evidence([(1, X(h["carrier"]))])[:-1])},
                        {"name": "two bytes", "value": "0100"}],
        },
    })

    # document T section 2: link frames
    e = json.load(open(os.path.join(HERE, "e-offer-carrier.json")))
    sheet_obj, car, txid = X(e["sheet_object"]), X(e["carrier"]), X(e["sheet_txid"])[::-1]
    frames = [(1, sheet_obj), (2, car), (3, txid), (4, b"\x00" * 8), (9, b"unknown"), (5, b"")]
    stream = b"".join(B.frame(k, v) for k, v in frames)
    write("t-link.json", {
        "document": "BEEF over IP, section 2: link frames",
        "max_frame": B.MAX_FRAME,
        "stream": {"bytes": H(stream), "note": "the gateway sheet object, its carrier, a request for that sheet by txid "
                   "(internal byte order), a kind 4 frame, a kind 9 frame, a kind 5 frame",
                   "frames": [{"kind": k, "object": H(v)} for k, v in frames],
                   "kinds_1_to_3": {"frames": [{"kind": k, "object": H(v)} for k, v in frames if k in (1, 2, 3)], "skipped": 3},
                   "kinds_1_to_5": {"frames": [{"kind": k, "object": H(v)} for k, v in frames if k != 9], "skipped": 1}},
        "partial": {"bytes": H(B.frame(1, sheet_obj) + B.frame(2, car)[:10]),
                    "frames": 1, "rest": 10},
        "lengths": [
            {"name": "length 1, kind only", "prefix": H(B.frame(2, b"")), "ends": False},
            {"name": "length 0", "prefix": "00000000", "ends": True},
            {"name": "length 1 MiB plus 64 KiB plus 1", "prefix": "%08x" % B.MAX_FRAME, "ends": False},
            {"name": "one more", "prefix": "%08x" % (B.MAX_FRAME + 1), "ends": True},
            {"name": "all ones", "prefix": "ffffffff", "ends": True},
        ],
    })


if __name__ == "__main__":
    offer_file()
    static_file()
    channel_files()
    postage_files()
    usage_files()
    wire_files()
    print("written: e-offer.json e-static-file.json d-contract-v4.json d-contract-v5.json d-net-settlement.json "
          "a-postage.json e-offer-carrier.json e-hop-carrier.json d-usage-flow5.json d-usage-gateway.json d-usage-pages.json "
          "a-wire.json t-link.json")
