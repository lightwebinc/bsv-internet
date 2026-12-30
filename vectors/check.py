"""Reads vectors. Run: python3 check.py [--first DIR]

With no argument it reads this directory's own files: every accepted
vector must be accepted and every refused one refused. With --first DIR it
also reads the first implementations' vector files, where DIR holds
checkouts named bcommon, bgateway and bvpc.
"""
import glob
import json
import os
import sys

import beefip as B

HERE = os.path.dirname(os.path.abspath(__file__))
X = bytes.fromhex
tally = {}


def note(group, ok, what=""):
    p, f = tally.get(group, (0, 0))
    tally[group] = (p + ok, f + (not ok))
    if not ok:
        print("FAIL %s: %s" % (group, what))


def refuses(fn, *a, **kw):
    try:
        fn(*a, **kw)
    except B.Refused as e:
        return e.args[0]
    return None


def own():
    d = json.load(open(os.path.join(HERE, "e-offer.json")))
    o = d["offer"]
    r = B.read_batch_record(X(o["record"]["bytes"]))
    got = B.read_offer(r[8])
    note("E offer", r[5] == 2 and got["one_time"].hex() == o["one_time"] and got["not_after"] == o["not_after"]
         and B.key_reference(got["one_time"]).hex() == o["reference"])
    note("E offer", B.read_batch_record(X(o["record_with_probe_interval"]["bytes"]))[10] == 30000)
    for c in d["offer_refused"]:
        note("E offer refused", refuses(B.read_offer, X(c["body"])) is not None, c["name"])
    for c in d["record_refused"]:
        note("E record refused", refuses(B.read_batch_record, X(c["bytes"])) is not None, c["name"])
    s = d["suite_1"]
    rec = B.read_batch_record(X(s["record"]))
    a, b = X(d["keys"]["gateway_a"]["public"]), X(d["keys"]["gateway_b"]["public"])
    k = B.suite1_key_receiver(int(d["keys"]["b_one_time"]["private"], 16), rec[7], a, b, X(d["network"]))
    plain = B.gcm_open(k, B.seal_nonce(rec[3]), B.seal_aad(rec[1], rec[2], rec[5], rec[6], rec[7]), rec[8])
    note("E suite 1", k.hex() == s["key"] and [p.hex() for p in B.read_packets(plain)] == s["packets"])
    note("E suite 1", refuses(B.gcm_open, k, B.seal_nonce(rec[3] + 1), B.seal_aad(rec[1], rec[2], 1, 1, rec[7]), rec[8]) == "seal", "another seq opens")
    h = d["handover"]
    hb = B.gcm_open(k, B.seal_nonce(h["seq"]), X(h["associated_data"]), X(h["sealed_under_suite_1"]))
    t = d["suite_2"]
    k2, ref2 = B.suite2_key(hb[21:53], a, X(d["network"]), hb[1:17], int.from_bytes(hb[17:21], "big"))
    note("E suite 2", len(hb) == 57 and k2.hex() == t["key"] and ref2.hex() == t["key_reference"] and
         B.gcm_open(k2, B.seal_nonce(t["seq"]), X(t["associated_data"]), X(t["sealed"])).hex() == t["body"])

    d = json.load(open(os.path.join(HERE, "e-static-file.json")))
    for c in d["accepted"]:
        got = B.read_static_file(X(c["file"]), X(c["owner"]), X(c["network"]), c["now"], c["min_sequence"])
        note("E static file", got["sequence"] == c["sequence"] and len(got["grants"]) == c["grants"], c["name"])
    for c in d["refused"]:
        why = refuses(B.read_static_file, X(c["file"]), X(c["owner"]), X(c["network"]), c["now"], c["min_sequence"])
        note("E static file refused", why == c["refused_as"], c["name"])

    d = json.load(open(os.path.join(HERE, "d-contract-v4.json")))
    for c in d["accepted"]:
        B.read_contract(c["contract"].encode())
        note("D contract", B.sha256(c["contract"].encode()).hex() == c["contract_hash"], c["name"])
    for c in d["refused"]:
        note("D contract refused", refuses(B.read_contract, c["contract"].encode()) == c["refused_as"], c["name"])

    d = json.load(open(os.path.join(HERE, "d-contract-v5.json")))
    refs = {}
    for t in d["agreement_documents"]:
        note("D agreement document", B.sha256(X(t["bytes"])).hex() == t["ref"], t["kind"])
        refs[t["kind"]] = t["ref"]
    for c in d["accepted"]:
        got = B.read_contract(c["contract"].encode())
        ok = B.sha256(c["contract"].encode()).hex() == c["contract_hash"] and got["version"] == 5
        ok = ok and all(refs.get(t["kind"]) == t["ref"] for t in got["terms"])
        note("D contract v5", ok, c["name"])
    for c in d["refused"]:
        note("D contract v5 refused", refuses(B.read_contract, c["contract"].encode()) == c["refused_as"], c["name"])

    d = json.load(open(os.path.join(HERE, "d-net-settlement.json")))
    doc = d["net_period"]["document"].encode()
    n = B.uncanon(doc)
    note("D net period", B.sha256(doc).hex() == d["net_period"]["hash"] and n["a"] < n["b"] and
         n["net_sat"] == abs(n["a_to_b"]["owed_sat"] - n["b_to_a"]["owed_sat"] - d["position"]["previous_a_over_b"]))
    a_priv, b_priv = int(d["keys"]["a"]["private"], 16), int(d["keys"]["b"]["private"], 16)
    inv = d["net_key"]["invoice"].encode()
    note("D net key", B.child_pub(X(n["b"]), a_priv, inv).hex() == d["net_key"]["public"] ==
         B.pub_of(B.child_priv(b_priv, X(n["a"]), inv)).hex())
    rp = d["net_key_repay"]
    inv2 = rp["invoice"].encode()
    note("D net key", rp["key_id"] == d["net_key"]["key_id"] + " 2" and inv2 != inv and
         B.child_pub(X(n["b"]), a_priv, inv2).hex() == rp["public"] == B.pub_of(B.child_priv(b_priv, X(n["a"]), inv2)).hex() and
         B.read_token_lock(X(rp["token_lock"]))["key"].hex() == rp["public"], "re-pay key")
    cid = d["contracts"]["a_to_b"]["channel_id"]
    for t in d["net_key_tries"]:
        inv_t = B.channel_invoice(t["key_id"])
        note("D net key", B.net_try(t["key_id"], cid, n["period"]) == t["try"] and
             B.child_pub(X(n["b"]), a_priv, inv_t).hex() == t["public"] == B.pub_of(B.child_priv(b_priv, X(n["a"]), inv_t)).hex(),
             "try %d" % t["try"])
    for t in d["net_key_refused"]:
        note("D net key refused", refuses(B.net_try, t["key_id"], cid, n["period"], t["version"]) == t["refused_as"], t["key_id"][65:])
    for c in d["credit_cases"]:
        pay, reserved = B.net_output0(c["net_sat"], c["credit_told"])
        used = B.net_step6(c["output0_sat"], c["net_sat"], c["reserved_sat"])
        note("D net credit", (pay, reserved, used, c["credit_told"] - used) ==
             (c["output0_sat"], c["reserved_sat"], c["used_sat"], c["credit_left"]) and pay >= 1,
             "net %d credit %d" % (c["net_sat"], c["credit_told"]))
    for c in d["step6_refused"]:
        note("D net credit refused", refuses(B.net_step6, c["output0_sat"], c["net_sat"], c["reserved_sat"]) == c["refused_as"])
    lane_b = B.child_pub(X(n["b"]), B.ANYONE, B.channel_invoice(cid + " lane"))
    for k, kind in (("net_ack_credit", "NET_ACK"), ("net_credit_owed", "NET_CREDIT_OWED")):
        e = B.uncanon(d[k]["signed"].encode())
        sg = X(e.pop("sig"))
        note("D net credit", e["type"] == kind and
             refuses(B.verify_digest, lane_b, B.domain_hash("channel-lane-v1", B.canon(e)), sg) is None, kind)
    rk = d["net_return_key"]
    inv_r = B.channel_invoice(rk["key_id"])
    note("D net return key", rk["key_id"] == cid + " net-return 1" and
         B.child_pub(X(n["a"]), b_priv, inv_r).hex() == rk["public"] == B.pub_of(B.child_priv(a_priv, X(n["b"]), inv_r)).hex() and
         B.p2pkh(X(rk["public"])).hex() == rk["lock"])
    wo = d["write_off"]
    w = B.uncanon(wo["document"].encode())
    note("D net write-off", B.sha256(wo["document"].encode()).hex() == wo["hash"] and w["payer"] == "none" and
         w["net_sat"] == 0 and 0 < wo["change_sat"] < wo["minimum_settlement_sat"] and
         w["a_to_b"]["owed_sat"] - w["b_to_a"]["owed_sat"] - (n["a_to_b"]["owed_sat"] - n["b_to_a"]["owed_sat"]) == wo["change_sat"])
    tx = B.read_tx(X(d["transaction"]["bytes"]))
    tok = B.read_token_lock(tx["outs"][0][1])
    note("D net transaction", tok["key"].hex() == d["net_key"]["public"] and tok["seq"] == n["period"] and
         tok["summary_hash"].hex() == d["net_period"]["hash"] and tok["usage_root"].hex() == n["a_to_b"]["usage_root"] and
         tok["contract_hash"].hex() == d["contracts"]["a_to_b"]["contract_hash"] and tx["outs"][0][0] >= n["net_sat"] and
         all(i[3] == 0xFFFFFFFF for i in tx["ins"]) and len(tx["outs"]) <= 2)
    sp = d["transaction"]["spends"]
    sig, pub = B.read_pushes(tx["ins"][0][2])
    ins = [(i[0], i[1], b"", i[3]) for i in tx["ins"]]
    dg = B.sighash_all_forkid(tx["version"], ins, tx["outs"], tx["locktime"], 0, X(sp["lock"]), sp["satoshis"])
    note("D net transaction", sig[-1] == 0x41 and B.p2pkh(pub) == X(sp["lock"]) and refuses(B.verify_digest, pub, dg, sig[:-1]) is None, "input signature")
    for c in d["token_refused"]:
        note("D token refused", refuses(B.read_token_lock, X(c["lock"])) is not None, c["name"])
    e = B.uncanon(d["envelope"]["signed"].encode())
    sig = X(e.pop("sig"))
    lane = B.child_pub(X(e["sender"]), B.ANYONE, B.channel_invoice(e["channel_id"] + " lane"))
    note("D envelope", refuses(B.verify_digest, lane, B.domain_hash("channel-lane-v1", B.canon(e)), sig) is None)


def own_postage():
    d = json.load(open(os.path.join(HERE, "a-postage.json")))
    heads = {b["height"]: X(b["root"]) for b in d["chain"]["blocks"]}
    tip, door = d["chain"]["tip"], int(d["keys"]["door"]["private"], 16)
    prof = {"interest": B.INTEREST, "host": B.HOST}

    def code(fn, *a):
        return refuses(fn, *a) or "VERIFIED"
    for n in ("interest", "host"):
        v = d[n]
        r = B.check_stamp_proof(X(v["proof"]), prof[n], v["policy"], heads.get, tip, door)
        w = v["stamp"]
        note("A stamp proof", r["identity"].hex() == w["minter"] and r["sheet"][::-1].hex() == w["sheet_txid"]
             and r["vout"] == w["vout"] and r["value"] == w["value"] and r["height"] == w["height"]
             and r["payload"].hex() == w["payload"] and r["made_out"] == w["made_out"]
             and r["carrier"][::-1].hex() == w["carrier_txid"], n)
        held = B.check_sheet_object(X(v["sheet_object"]), prof[n], {}, heads.get, tip)
        note("A sheet object", held["stamps"] == v["stamps"], n)
        note("A carrier on a held sheet",
             B.check_carrier_on_sheet(X(v["carrier"]), held, prof[n], v["policy"], tip, door)["carrier"] == r["carrier"], n)
        key, tag = B.read_stamp_lock(X(v["stamp_lock"]))
        note("A stamp", tag == B.TI_TAG and key.hex() in (v.get("stamp_key_made_out_to_door"), v.get("stamp_key_open")), n)
    for c in d["refused"]:
        got = code(B.check_stamp_proof, X(c["proof"]), prof[c["profile"]], c["policy"], heads.get, tip, door)
        note("A stamp proof refused", got == c["code"], "%s: want %s, got %s" % (c["name"], c["code"], got))
    o = d["ownership"]
    t = B.check_ownership(X(o["proof"]), heads.get, X(o["topic"]))
    note("A ownership", t["name"] == o["name"] and t["n"] == o["n"] and t["owner"].hex() == o["owner"]
         and B.provable_topic(o["name"])[2].hex() == o["topic"])
    for c in o["refused"]:
        if "topic_name" in c:
            got = code(B.provable_topic, c["topic_name"])
        else:
            got = code(B.check_ownership, X(c["proof"]), heads.get, X(c["want"]) if "want" in c else None)
        note("A ownership refused", got == c["code"], "%s: got %s" % (c["name"], got))

    d = json.load(open(os.path.join(HERE, "e-offer-carrier.json")))
    heads = {b["height"]: X(b["root"]) for b in d["chain"]["blocks"]}
    r = B.check_stamp_proof(X(d["proof"]), B.GATEWAY, {}, heads.get, d["chain"]["tip"])
    offer = json.load(open(os.path.join(HERE, "e-offer.json")))["offer"]
    note("E offer in its carrier", r["payload"].hex() == d["record"] == offer["record"]["bytes"]
         and r["carrier"][::-1].hex() == d["carrier_txid"] and not r["made_out"]
         and B.read_offer(B.read_batch_record(r["payload"])[8])["one_time"].hex() == offer["one_time"])
    held = B.check_sheet_object(X(d["sheet_object"]), B.GATEWAY, {}, heads.get, d["chain"]["tip"])
    note("E offer in its carrier", B.check_carrier_on_sheet(X(d["carrier"]), held, B.GATEWAY, {}, d["chain"]["tip"])["vout"] == 0)
    for c in d["refused"]:
        got = code(B.check_stamp_proof, X(c["proof"]), B.GATEWAY, {}, heads.get, d["chain"]["tip"])
        note("E offer carrier refused", got == c["code"], "%s: want %s, got %s" % (c["name"], c["code"], got))

    d = json.load(open(os.path.join(HERE, "e-hop-carrier.json")))
    heads = {b["height"]: X(b["root"]) for b in d["chain"]["blocks"]}
    for name, c in d["bodies"].items():
        h = B.read_hop(X(c["bytes"]))
        note("E hop body", (h["hop_limit"], h["origin"].hex(), h["destination"].hex(), h["previous"].hex(), h["stream"],
                            h["kind"], h["object"].hex()) == (c["hop_limit"], c["origin"], c["destination"], c["previous"],
                                                              c["stream"], c["frame_kind"], c["object"]), name)
    one, two = B.read_hop(X(d["sent_on"]["by_station"])), B.read_hop(X(d["sent_on"]["by_station_two"]))
    note("E hop body", (one["hop_limit"], two["hop_limit"], two["previous"].hex()) == (3, 2, d["keys"]["station"]["public"])
         and one["object"] == two["object"] == X(d["bodies"]["carrier"]["object"]))
    for c in d["body_refused"]:
        note("E hop body refused", refuses(B.read_hop, X(c["body"])) == c["refused_as"], c["name"])
    k = d["hop_link"]
    r = B.check_stamp_proof(X(k["proof"]), B.GATEWAY, {}, heads.get, d["chain"]["tip"])
    rec = B.read_batch_record(r["payload"])
    gw_b, st = X(d["keys"]["gateway_b"]["public"]), X(d["keys"]["station"]["public"])
    key = B.suite1_key_receiver(int(d["keys"]["station_one_time"]["private"], 16), rec[7], gw_b, st, X(d["transit_topic"]["network"]))
    plain = B.gcm_open(key, B.seal_nonce(rec[3]), B.seal_aad(rec[1], rec[2], rec[5], rec[6], rec[7]), rec[8])
    note("E hop carrier", r["payload"].hex() == k["record"] and (rec[5], rec[6], rec[1]) == (5, 1, gw_b) and
         B.sha256(d["transit_topic"]["name"].encode()) == rec[2] and key.hex() == k["key"] and
         plain.hex() == k["body"] == d["bodies"]["carrier"]["bytes"])
    held = B.check_sheet_object(X(k["sheet_object"]), B.GATEWAY, {}, heads.get, d["chain"]["tip"])
    note("E hop carrier", B.check_carrier_on_sheet(X(k["carrier"]), held, B.GATEWAY, {}, d["chain"]["tip"])["vout"] == 1)
    # the origin's own carrier inside it, as a station checks it on the sheet the origin showed
    inner = B.read_hop(plain)
    held = B.check_sheet_object(X(d["bodies"]["sheet"]["object"]), B.GATEWAY, {}, heads.get, d["chain"]["tip"])
    got = B.check_carrier_on_sheet(inner["object"], held, B.GATEWAY, {}, d["chain"]["tip"])
    note("E hop carrier", B.read_batch_record(got["payload"])[1] == inner["origin"], "the publisher is the origin")


def own_wire():
    d = json.load(open(os.path.join(HERE, "a-wire.json")))
    for n, v in d["carrier_sizes"].items():
        lo, hi = B.carrier_size_range(v["payload"])
        note("A carrier sizes", [lo, hi] == v["table"], n)
        for c in v["carriers"]:
            raw = X(c["carrier"])
            tx = B.read_tx(raw)
            sig = B.read_pushes(tx["ins"][0][2])[0]
            rec = B.read_record_lock(tx["outs"][0][1])
            ok = len(raw) == c["size"] and tx["locktime"] == B.CARRIER_LOCKTIME and tx["ins"][0][3] == 0
            ok = ok and len(rec[1]) == v["payload"] and B.PAYLOAD_LEN[rec[1][:3]] == v["payload"]
            # the table's sizes, less a byte for each short R or S
            ok = ok and len(raw) == lo + (len(sig) - 71) + (len(rec[2]) - 70)
            ok = ok and (lo <= len(raw) <= hi) == (len(sig) >= 71 and len(rec[2]) >= 70)
            note("A carrier sizes", ok, "%s %d" % (n, len(raw)))
    for c in d["terms"]["accepted"]:
        got = B.read_terms(X(c["bytes"]))
        got["door"] = got["door"].hex()
        note("A terms", got == c["fields"], c["name"])
    for c in d["terms"]["refused"]:
        note("A terms refused", refuses(B.read_terms, X(c["bytes"])) is not None, c["name"])
    for c in d["proof"]["objects"]:
        st, obj = B.assemble_proof([X(p) for p in c["pieces"]], d["proof"]["max_object"])
        note("A PROOF", st == c["status"] and (st != 0 or obj.hex() == c["object"]), c["name"])
    for c in d["proof_extension"]:
        note("A proof extension", B.proof_extension_status(X(c["value"]), c["channel_source"]) == c["status"], c["name"])
    for c in d["evidence"]["accepted"]:
        got = B.read_evidence(X(c["value"]))
        note("A evidence", got is not None and [[k, v.hex()] for k, v in got] == c["entries"], c["name"])
    for c in d["evidence"]["skipped"]:
        note("A evidence skipped", B.read_evidence(X(c["value"])) is None, c["name"])

    d = json.load(open(os.path.join(HERE, "t-link.json")))
    s = X(d["stream"]["bytes"])
    for kinds, want in (((1, 2, 3), d["stream"]["kinds_1_to_3"]), ((1, 2, 3, 4, 5), d["stream"]["kinds_1_to_5"])):
        fr, sk, rest = B.read_frames(s, kinds)
        note("T frames", [{"kind": k, "object": o.hex()} for k, o in fr] == want["frames"] and sk == want["skipped"]
             and rest == b"", str(kinds))
    fr, sk, rest = B.read_frames(X(d["partial"]["bytes"]))
    note("T frames", len(fr) == d["partial"]["frames"] and len(rest) == d["partial"]["rest"], "a frame not finished")
    note("T frames", B.MAX_FRAME == d["max_frame"])
    for c in d["lengths"]:
        note("T frame lengths", (refuses(B.read_frames, X(c["prefix"])) is not None) == c["ends"], c["name"])


def first(root):
    import first_postage
    first_postage.read(root, note)
    # document C: the certified address vectors of bcommon
    d = json.load(open(os.path.join(root, "bcommon/testdata/vectors/bca-v1.json")))
    heads = {b["height"]: X(b["headerHex"]) for b in d["blocks"]}
    names = {"tx-proof": "transaction proof", "modifier-proof": "modifier proof"}
    for c in d["cases"]:
        rule = "test" if c["rule"] == "lab" else "mainnet"
        why = refuses(B.check_address, c["address"], X(c["keyHex"]), X(c["certHex"]), heads.get, rule, d["labZeroBits"])
        want = None if c["want"] == "VERIFIED" else names.get(c["want"], c["want"])
        note("C cases (first implementation's)", why == want, "%s: want %s, got %s" % (c["name"], want, why))
    for c in d["decode"]:
        why = refuses(B.read_certificate, X(c["certHex"]))
        if why is None and c["name"].startswith("collision count"):
            why = "encoding" if B.read_certificate(X(c["certHex"]))["collision"] > 2 else None
        note("C decode", why == "encoding", "%s: got %s" % (c["name"], why))
    for c in d["sec"]:
        note("C sec", B.sec_of_bits(c["bits"]) == c["sec"], str(c))
    for c in d["work"]:
        rule = "test" if c["rule"] == "lab" else "mainnet"
        note("C work", (refuses(B.check_work, X(c["headerHex"]), c["sec"], rule, d["labZeroBits"]) is None) == c["pass"], c["name"])
    for c in d["prefixes"]:
        import ipaddress
        net = B.derived_prefix(X(c["topicHex"]), None, c["root"], c["networkBits"])
        ok = str(ipaddress.ip_network((net + bytes(10), 48))) == c["network"]
        ok = ok and all(B.derived_prefix(X(c["topicHex"]), s["id"], c["root"], c["networkBits"]).hex() == s["prefixHex"] for s in c["subnets"])
        note("C prefixes", ok, c["network"])
    reg = B.child_pub(X(d["identityHex"]), B.ANYONE, B.CA_INVOICE)
    note("C lock", B.read_pushes(X(d["lockHex"]))[0] == reg, "the registration key")

    # document F: every signed envelope of bvpc
    tdir = os.path.join(root, "bvpc/vrec/testdata")
    for f in sorted(glob.glob(os.path.join(tdir, "*.hex"))):
        name = os.path.basename(f)
        if name.endswith(".body.hex") or "binding" in name:
            continue
        raw = X(open(f).read().strip())
        env = None
        why = refuses(B.read_envelope, raw, 65792)
        if why is None:
            env = B.read_envelope(raw, 65792)
            body = os.path.join(tdir, name.replace(".hex", ".body.hex"))
            same = not os.path.exists(body) or X(open(body).read().strip()) == env["body"]
            m = B.uncbor(env["body"], max_items=1024, max_depth=B.RECORD_DEPTH)
            note("F envelopes (bvpc)", same and m[0] == B.MAGIC[env["kind"]] and B.cbor(m) == env["body"], name)
        else:
            note("F envelopes (bvpc)", False, "%s: %s" % (name, why))
        if env and env["kind"] == 1:
            t = B.uncbor(env["body"], max_items=1024, max_depth=B.RECORD_DEPTH)
            why = refuses(B.read_static_file, raw, env["signer"], t[1], t[3] + 1)
            note("E static file (first implementation's)", why is None, "%s: %s" % (name, why))
        if env and env["kind"] == 2:
            why = refuses(B.read_grant, B.uncbor(env["body"], max_depth=B.RECORD_DEPTH))
            note("F grants (bvpc)", (why is not None) == name.startswith("refuse-"), "%s: %s" % (name, why))
        if env and env["kind"] == 3 and name in ("route.hex", "route-via.hex", "route-peering.hex", "route-default.hex", "refuse-route-via-self.hex"):
            why = refuses(B.read_route, B.uncbor(env["body"], max_depth=B.RECORD_DEPTH))
            note("F routes (bvpc)", (why is not None) == name.startswith("refuse-"), "%s: %s" % (name, why))
    f = os.path.join(root, "bgateway/internal/grants/testdata/static-v1.hex")
    raw = X(open(f).read().strip())
    env = B.read_envelope(raw)
    t = B.uncbor(env["body"], max_items=1024, max_depth=B.RECORD_DEPTH)
    note("E static file (first implementation's)", refuses(B.read_static_file, raw, env["signer"], t[1], t[3] + 1) is None, "bgateway static-v1")

    # document E: the hop carrier and suite 2 vectors of bgateway
    kv = dict(l.split(None, 1) for l in open(os.path.join(root, "bgateway/internal/record/testdata/hop.txt")).read().splitlines() if l.strip())
    for name in ("first", "second", "ask"):
        h = B.read_hop(X(kv[name]))
        ok = h["origin"].hex() in (kv["origin"], kv["destination"]) and h["kind"] in (2, 3)
        ok = ok and h["object"].hex() == (kv["txid"] if h["kind"] == 3 else kv["carrier"])
        note("E hop carrier (first implementation's)", ok, name)
    kv = dict(l.split(None, 1) for l in open(os.path.join(root, "bgateway/internal/seal/testdata/suite2.txt")).read().splitlines() if l.strip())
    pub, net, run = X(kv["publisher"]), X(kv["network"]), X(kv["run"])
    k1, r1 = B.suite2_key(X(kv["h1"]), pub, net, run, 1)
    k2, _ = B.suite2_key(X(kv["h2"]), pub, net, run, 2)
    note("E suite 2 (first implementation's)", k1.hex() == kv["k1"] and k2.hex() == kv["k2"] and r1.hex() == kv["ref1"])
    aad = B.seal_aad(pub, net, 1, 2, r1)
    note("E suite 2 (first implementation's)", aad.hex() == kv["aad"] and B.seal_nonce(7).hex() == kv["nonce7"] and
         B.gcm_open(k1, B.seal_nonce(7), aad, X(kv["sealed7"])).hex() == kv["plain"] and
         B.gcm_open(k1, B.seal_nonce(0x0102030405060708), aad, X(kv["sealed_long"])).hex() == kv["plain"])
    note("E suite 2 (first implementation's)", len(X(kv["handover"])) == 57 and X(kv["handover"])[21:53].hex() == kv["h2"])

def own_usage():
    """Document D sections 3.7 to 3.9 and 4.3."""
    def leaves_and_tree(d, schema):
        for c in d["leaves"]:
            raw = c["leaf"].encode()
            l = B.read_leaf(raw, schema)
            note("D leaf", (B.leaf_key(l).decode(), B.sha256(B.leaf_key(l)).hex(), B.sha256(raw).hex(), B.leaf_subject(l),
                            B.leaf_primary(l), B.leaf_dims(l)) ==
                 (c["key"], c["key_hash"], c["leaf_hash"], c["subject"], (c["primary_delta"], c["primary_cumulative"]), c["dims"]))
        order, root = B.usage_tree([c["leaf"].encode() for c in d["leaves"]], schema)
        note("D tree", [b.decode() for b in order] == d["tree"]["order"] and root.hex() == d["tree"]["root"] and
             [B.sha256(b).hex() for b in order] == d["tree"]["leaf_hashes"])
        return root
    d = json.load(open(os.path.join(HERE, "d-usage-flow5.json")))
    root = leaves_and_tree(d, "flow5-v1")
    note("D tree", B.usage_tree([], "flow5-v1")[1].hex() == d["empty_tree_root"])
    u = d["usage_root"]
    note("D usage root", B.usage_root({"egress": root}).hex() == u["egress_only"] and
         B.usage_root({"egress": root, "ingress": X(d["empty_tree_root"])}).hex() == u["egress_and_empty_ingress"])
    for k in ("proof", "proof_two_directions"):
        note("D proof", refuses(B.read_usage_proof, d[k]["document"].encode(), X(d[k]["usage_root"]), "flow5-v1") is None, k)
    for c in d["leaf_refused"]:
        schema = "gateway-v1" if c["name"].startswith("another schema") else "flow5-v1"
        note("D leaf refused", refuses(B.read_leaf, c["document"].encode(), schema) == c["refused_as"], c["name"])
    for c in d["tree_refused"]:
        note("D tree refused", refuses(B.usage_tree, [x.encode() for x in c["leaves"]], "flow5-v1") == c["refused_as"], c["name"])
    for c in d["proof_refused"]:
        r = u["egress_and_empty_ingress"] if c["name"] == "the other direction left out" else u["egress_only"]
        note("D proof refused", refuses(B.read_usage_proof, c["document"].encode(), X(r), "flow5-v1") == c["refused_as"], c["name"])

    d = json.load(open(os.path.join(HERE, "d-usage-gateway.json")))
    contract = B.read_contract(d["contract"]["document"].encode())
    note("D contract", B.sha256(d["contract"]["document"].encode()).hex() == d["contract"]["hash"], "usage contract")
    root = leaves_and_tree(d, "gateway-v1")
    ms = d["meter_summary"]
    payer = B.read_meter_summary(ms["payer"].encode(), contract)
    payee = B.read_meter_summary(ms["payee"].encode(), contract)
    B.read_meter_summary(ms["payee_with_off_channel"].encode(), contract)
    note("D meter summary", payer["directions"]["egress"]["leaf_root"] == root.hex() and
         B.usage_root({"egress": root}).hex() == ms["payer_usage_root"])
    theirs = {B.leaf_key(l): l for l in payee["leaves"]}
    period = (d["period"]["start"], d["period"]["end"])
    rec = [B.canon(B.settle_leaf(l, theirs[B.leaf_key(l)], {}, period)) for l in payer["leaves"]]
    order, r_root = B.usage_tree(rec, "gateway-v1")
    note("D reconciled", [b.decode() for b in order] == d["reconciled"]["order"] and r_root.hex() == d["reconciled"]["root"])
    s = B.read_summary(d["summary"]["document"].encode())
    e = s["directions"]["egress"]
    ls = [B.uncanon(b) for b in order]
    dims = {}
    for l in ls:
        for k, v in B.leaf_dims(l).items():
            dims[k] = dims.get(k, 0) + v
    note("D summary", (e["leaf_root"], e["leaf_count"], e["units_delta"], e["units_cumulative"], e["dims"]) ==
         (r_root.hex(), len(ls), sum(B.leaf_primary(l)[0] for l in ls), sum(B.leaf_primary(l)[1] for l in ls), dims))
    note("D summary", s["hash"].hex() == d["summary"]["hash"] and s["usage_root"].hex() == d["summary"]["usage_root"] and
         B.mch_payload(X(d["contract"]["hash"]), s["seq"], s["usage_root"], s["hash"]).hex() == d["summary"]["payload"] and
         s["channel_id"] == contract["channel_id"] and s["rate_schedule_ref"] == contract["pricing"]["rate_schedule_ref"])
    s = B.read_summary(d["summary_empty"]["document"].encode())
    note("D summary", s["hash"].hex() == d["summary_empty"]["hash"] and s["usage_root"].hex() == d["summary_empty"]["usage_root"], "empty")
    for c in d["leaf_refused"]:
        note("D leaf refused", refuses(B.read_leaf, c["document"].encode(), "gateway-v1") == c["refused_as"], c["name"])
    for c in d["summary_refused"]:
        note("D summary refused", refuses(B.read_summary, c["document"].encode()) == c["refused_as"], c["name"])
    for c in d["meter_summary_refused"]:
        note("D meter summary refused", refuses(B.read_meter_summary, c["document"].encode(), contract) == c["refused_as"], c["name"])

    d = json.load(open(os.path.join(HERE, "d-usage-pages.json")))
    contract = B.read_contract(d["contract"]["document"].encode())
    pages = [p.encode() for p in d["pages"]]
    m = B.read_meter_pages(pages, contract)
    order, root = B.usage_tree([B.canon(l) for l in m["leaves"]], "gateway-v1")
    t = d["tree"]
    note("D pages", len(order) == t["leaf_count"] == B.PAGE_LEAVES + 1 and root.hex() == t["root"] and
         B.usage_root({"egress": root}).hex() == t["usage_root"] and
         [len(B.uncanon(p)["leaves"]) for p in pages] == [B.PAGE_LEAVES, 1] and
         all(B.uncanon(p)["directions"]["egress"]["leaf_root"] == t["root"] for p in pages))
    note("D pages", refuses(B.read_meter_summary, pages[1], contract) is not None, "a page read alone")
    note("D pages", refuses(B.read_usage_proof, d["proof_of_the_last_leaf"].encode(), X(t["usage_root"]), "gateway-v1") is None,
         "proof of the last leaf")
    c4 = B.read_contract(d["contract_v4"]["document"].encode())
    for c in d["accepted"]:
        note("D pages", B.read_meter_pages([pages[x - 1] for x in c["pages"]], contract)["leaves"] == m["leaves"], c["name"])
    for c in d["refused"]:
        docs = [pages[x - 1] if isinstance(x, int) else x.encode() for x in c["pages"]]
        note("D pages refused", refuses(B.read_meter_pages, docs, contract if c["version"] == 5 else c4) == c["refused_as"], c["name"])
    # the paged period reconciled: the payee's pages, the reconciled tree, summary and payload
    q = B.read_meter_pages([p.encode() for p in d["payee_pages"]], contract)
    by_key = {B.leaf_key(l): l for l in q["leaves"]}
    p0 = d["period"]
    rec = [B.canon(B.settle_leaf(l, by_key[B.leaf_key(l)], {}, (p0["start"], p0["end"]))) for l in m["leaves"]]
    _, r_root = B.usage_tree(rec, "gateway-v1")
    rc = d["reconciled"]
    s = B.read_summary(rc["summary"].encode())
    note("D pages reconciled", r_root.hex() == rc["root"] == B.uncanon(rc["summary"].encode())["directions"]["egress"]["leaf_root"] and
         s["hash"].hex() == rc["hash"] and s["usage_root"].hex() == rc["usage_root"] and
         B.mch_payload(X(d["contract"]["hash"]), 2, s["usage_root"], s["hash"]).hex() == rc["payload"])
    # the edges, built again from the leaf rule
    ed = d["edges"]
    head = {"channel_id": contract["channel_id"], "leaf_schema": "gateway-v1", "seq": 2,
            "period_start": p0["start"], "period_end": p0["end"]}
    pub, pol = m["leaves"][0]["publisher"], m["leaves"][0]["policy"]
    lv = lambda k: [B.page_vector_leaf(i, pub, m["leaves"][0]["topic"], pol, p0["start"], p0["end"]) for i in range(k)]
    one, one_root, _ = B.meter_pages(lv(B.PAGE_LEAVES), head)
    note("D pages edges", len(one) == 1 and one_root.hex() == ed["unpaged_1024"]["root"] and
         B.sha256(one[0]).hex() == ed["unpaged_1024"]["document_sha256"] and
         refuses(B.read_meter_summary, one[0], contract) is None, "1,024 leaves unpaged")
    big, big_root, _ = B.meter_pages(lv(B.PERIOD_LEAVES), head)
    note("D pages edges", len(big) == 64 and big_root.hex() == ed["pages_64"]["root"] and
         refuses(B.read_meter_pages, big, contract) is None, "65,536 leaves in 64 pages")
    extra = B.page_vector_leaf(B.PERIOD_LEAVES, pub, m["leaves"][0]["topic"], pol, p0["start"], p0["end"])
    over = [B.canon(dict(B.uncanon(x), pages=65)) for x in big] + [B.canon(dict(B.uncanon(big[0]), page=65, pages=65, leaves=[extra]))]
    note("D pages edges", refuses(B.read_meter_pages, over, contract) == ed["refused_65537"]["refused_as"], "65,537 leaves refused")


if __name__ == "__main__":
    own()
    own_postage()
    own_wire()
    own_usage()
    if "--first" in sys.argv:
        first(sys.argv[sys.argv.index("--first") + 1])
    bad = 0
    for g in sorted(tally):
        p, f = tally[g]
        bad += f
        print("%-42s %3d pass %3d fail" % (g, p, f))
    sys.exit(1 if bad else 0)
