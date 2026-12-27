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

if __name__ == "__main__":
    offer_file()
    static_file()
    channel_files()
    postage_files()
    print("written: e-offer.json e-static-file.json d-contract-v4.json d-net-settlement.json "
          "a-postage.json e-offer-carrier.json")
