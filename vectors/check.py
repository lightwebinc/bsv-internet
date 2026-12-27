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

    d = json.load(open(os.path.join(HERE, "d-net-settlement.json")))
    doc = d["net_period"]["document"].encode()
    n = B.uncanon(doc)
    note("D net period", B.sha256(doc).hex() == d["net_period"]["hash"] and n["a"] < n["b"] and
         n["net_sat"] == abs(n["a_to_b"]["owed_sat"] - n["b_to_a"]["owed_sat"] - d["position"]["previous_a_over_b"]))
    a_priv, b_priv = int(d["keys"]["a"]["private"], 16), int(d["keys"]["b"]["private"], 16)
    inv = d["net_key"]["invoice"].encode()
    note("D net key", B.child_pub(X(n["b"]), a_priv, inv).hex() == d["net_key"]["public"] ==
         B.pub_of(B.child_priv(b_priv, X(n["a"]), inv)).hex())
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


if __name__ == "__main__":
    own()
    own_postage()
    if "--first" in sys.argv:
        first(sys.argv[sys.argv.index("--first") + 1])
    bad = 0
    for g in sorted(tally):
        p, f = tally[g]
        bad += f
        print("%-42s %3d pass %3d fail" % (g, p, f))
    sys.exit(1 if bad else 0)
