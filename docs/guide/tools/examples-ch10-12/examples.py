#!/usr/bin/env python3
"""Worked examples of chapters 10, 11 and 12.

Every example is read from a published vector file and decoded back with
the repository's second reader (vectors/beefip.py). Nothing here is typed
by hand except two things built from a specification's layout, each marked
"built here": the hop carrier of section 10.8 and the usage tree of
section 11.6.

  python3 examples.py                 chapters 10 and 11
  python3 examples.py --bvpc DIR      also chapter 12, from a checkout of
                                      bvpc (its vrec/testdata directory)
"""
import ipaddress, json, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
VEC = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "vectors"))
sys.path.insert(0, VEC)
import beefip as B  # noqa: E402

H = bytes.fromhex


def load(name):
    return json.load(open(os.path.join(VEC, name)))


def dump(b, indent="  ", width=16):
    for i in range(0, len(b), width):
        print(f"{indent}{i:04x}  {b[i:i + width].hex(' ')}")


def head(s):
    print("\n" + "=" * 72 + "\n" + s + "\n" + "=" * 72)


def short(b, n=8):
    h = b.hex()
    return h if len(b) <= n * 2 else f"{h[:n * 2]}...{h[-8:]} ({len(b)} bytes)"


def show_map(m, names, indent="  "):
    for k in sorted(m):
        v = m[k]
        if isinstance(v, bytes):
            try:
                t = v.decode("ascii")
                v = f"{short(v)}" + (f'  "{t[:-1]}" 0x{v[-1]:02x}' if k == 0 and len(v) == 4 else "")
            except UnicodeDecodeError:
                v = short(v)
        print(f"{indent}{k:>2}  {names.get(k, '(unknown, kept)'):<16} {v}")


def ipv6_packet(p):
    plen, nh, hl = struct.unpack(">HBB", p[4:8])
    return (f"IPv6 {ipaddress.ip_address(p[8:24])} -> {ipaddress.ip_address(p[24:40])}, "
            f"next header {nh}, hop limit {hl}, payload {plen} bytes, {len(p)} bytes in all")


def pfx(m):
    fam, addr, ln = m[1], m[2], m[3]
    full = addr + bytes((4 if fam == 1 else 16) - len(addr))
    s = f"{ipaddress.ip_address(full)}/{ln}"
    return s + (f" max {m[4]}" if 4 in m else "")


def loc(m):
    s = f"{ipaddress.ip_address(m[2])} priority {m[4]} weight {m[5]} transport {m[6]}"
    return s + (f" via {short(m[7])}" if 7 in m else "")


def terms(m):
    return ", ".join(f"{k}: " + (v if isinstance(v, str) else (v.hex() or "(empty)")) for k, v in sorted(m.items()))


REC = {0: "magic", 1: "publisher", 2: "network", 3: "seq", 4: "sheet key", 5: "payload type",
       6: "suite", 7: "key reference", 8: "body", 9: "created", 10: "probe interval"}


# ------------------------------------------------------------ chapter 10

def chapter10():
    v = load("e-offer.json")
    o = v["offer"]

    head("10.A  A key offer body (document E 3.5), 87 bytes")
    body = H(o["body"])
    dump(body)
    f = B.read_offer(body)
    print(f"  version      0x{body[0]:02x}")
    print(f"  one-time key {body[1:34].hex()}")
    print(f"  receiver     {body[34:67].hex()}")
    print(f"  answers      {body[67:83].hex()}")
    print(f"  not after    {struct.unpack('>I', body[83:87])[0]}")
    print(f"  reference of the one-time key = first 16 bytes of SHA-256 = {B.key_reference(body[1:34]).hex()}")
    assert B.key_reference(body[1:34]).hex() == o["reference"] and f

    head("10.B  The batch record that carries the offer (document E 3.2)")
    rec = H(o["record"]["bytes"])
    print(f"  {len(rec)} bytes of deterministic CBOR; first 24:")
    dump(rec[:24])
    m = B.uncbor(rec)
    show_map(m, REC)
    B.read_batch_record(rec)
    rec10 = B.uncbor(H(o["record_with_probe_interval"]["bytes"]))
    print(f"  the same offer's next record states key 10 = {rec10[10]} ms")

    head("10.C  Sealing two packets on a link, suite 1 (document E 3.6)")
    s = v["suite_1"]
    key_ref = H(s["key_reference"])
    print(f"  key reference ({len(key_ref)} bytes)")
    print(f"    sender's one-time key    {key_ref[:33].hex()}")
    print(f"    reference of the offer   {key_ref[33:].hex()}")
    print(f"  key   {s['key']}")
    print(f"  nonce {s['nonce']}   (4 zero bytes, then seq {s['seq']})")
    aad = H(s["associated_data"])
    print(f"  associated data ({len(aad)} bytes)")
    print(f"    magic        {aad[:4].hex()}")
    print(f"    publisher    {short(aad[4:37])}")
    print(f"    network      {short(aad[37:69])}")
    print(f"    payload type {aad[69]}")
    print(f"    suite        {aad[70]}")
    print(f"    key ref      {short(aad[71:])}")
    plain = H(s["body"])
    print(f"  body before sealing ({len(plain)} bytes)")
    dump(plain)
    for i, p in enumerate(B.read_packets(plain)):
        print(f"    packet {i}: {ipv6_packet(p)}")
    print(f"    then {s['padding']} zero bytes of padding")
    sealed = H(s["sealed"])
    print(f"  sealed body: {len(sealed)} bytes = {len(plain)} + 16-byte tag")
    keys = v["keys"]
    k = B.suite1_key_receiver(int(keys["b_one_time"]["private"], 16), key_ref,
                              H(keys["gateway_a"]["public"]), H(keys["gateway_b"]["public"]), H(v["network"]))
    assert k.hex() == s["key"]
    assert B.gcm_open(k, H(s["nonce"]), aad, sealed) == plain
    print("  opened again with the receiver's one-time private key: same bytes")
    r = B.uncbor(H(s["record"]))
    print(f"  the record: {len(H(s['record']))} bytes; payload type {r[5]}, suite {r[6]}, seq {r[3]}")

    head("10.D  The same body on the topic, suite 2 (document E 3.9)")
    t = v["suite_2"]
    kr = H(t["key_reference"])
    print(f"  key reference ({len(kr)} bytes): run id {kr[:16].hex()}, period {struct.unpack('>I', kr[16:])[0]}")
    k2, _ = B.suite2_key(H(t["secret"]), H(keys[t["publisher"]]["public"]), H(v["network"]), kr[:16], t["period"])
    assert k2.hex() == t["key"]
    assert B.gcm_open(k2, B.seal_nonce(t["seq"]), H(t["associated_data"]), H(t["sealed"])) == H(t["body"])
    print(f"  key {t['key']}")
    print("  derived from the period's secret; opens the sealed body to the same two packets")

    head("10.E  A handover of the period secret (document E 3.9), 57 bytes")
    h = H(v["handover"]["body"])
    dump(h)
    print(f"  version   0x{h[0]:02x}")
    print(f"  run id    {h[1:17].hex()}")
    print(f"  period    {struct.unpack('>I', h[17:21])[0]}")
    print(f"  secret    {short(h[21:53])}")
    print(f"  not after {struct.unpack('>I', h[53:57])[0]}")
    assert len(h) == 57 and h[21:53].hex() == t["secret"]

    head("10.F  A hop carrier (document E 3.10); built here from the layout")
    a, b = H(keys["gateway_a"]["public"]), H(keys["gateway_b"]["public"])
    sheet = B.sha256(b"guide chapter 10 example sheet")
    hop = bytes([1, 4]) + a + b + a + struct.pack(">Q", 1) + bytes([3]) + sheet
    dump(hop)
    d = B.read_hop(hop)
    print(f"  version 0x{hop[0]:02x}, hop limit {d['hop_limit']}")
    print(f"  origin      {short(d['origin'])}")
    print(f"  destination {short(d['destination'])}")
    print(f"  previous    {short(d['previous'])}")
    print(f"  stream {d['stream']}, frame kind {d['kind']} (send me this sheet), object {len(d['object'])} bytes")
    print(f"  header {len(hop) - len(d['object'])} bytes")
    onward = bytes([1, hop[1] - 1]) + hop[2:68] + a + hop[101:]
    assert B.read_hop(onward)["hop_limit"] == 3
    print("  sent on by a station: hop limit 3; previous is the neighbor it came from")

    head("10.G  A signed static file (document E 3.8, 7.4)")
    sf = load("e-static-file.json")
    acc = sf["accepted"][0]
    raw = H(acc["file"])
    env = B.uncbor(raw)
    print(f"  file: {len(raw)} bytes. Envelope:")
    show_map(env, {0: "magic", 1: "kind", 2: "body", 3: "signer", 4: "signature"})
    tb = B.uncbor(env[2], max_items=1024, max_depth=16)
    print("  Table:")
    for k2_, nm in ((0, "magic"), (1, "network"), (2, "sequence"), (3, "issued"), (4, "expiry")):
        x = tb[k2_]
        print(f"    {k2_}  {nm:<9} {short(x) if isinstance(x, bytes) else x}")
    print(f"    5  grants    {len(tb[5])}")
    print(f"    6  routes    {len(tb[6])}")
    for g in tb[5]:
        print(f"  grant:  member {short(g[2])}  prefixes {[pfx(p) for p in g[3]]}  role {g[4]}  "
              f"evidence kind {g[5]}  site {g.get(10, b'').decode() or '-'}")
    for r_ in tb[6]:
        print(f"  route:  gateway {short(r_[2])}  prefixes {[pfx(p) for p in r_[3]]}  "
              f"site {r_.get(6, b'').decode() or '-'}  preference {r_[7]}")
        for l in r_[4]:
            print(f"          locator {loc(l)}")
    got = B.read_static_file(raw, H(acc["owner"]), H(acc["network"]), acc["now"], acc["min_sequence"])
    assert got
    print(f"  all checks of 7.4 pass at clock {acc['now']} with sequence floor {acc['min_sequence']}")
    print("  the same reader refuses, with the check that refuses:")
    for c in sf["refused"]:
        try:
            B.read_static_file(H(c["file"]), H(c["owner"]), H(c["network"]), c["now"], c["min_sequence"])
            raise SystemExit("accepted a refused file: " + c["name"])
        except B.Refused as e:
            print(f"    {c['refused_as']:<10} {c['name']}")


    head("10.H  How much a batch adds (sizes worked from the layouts)")
    a_, n_ = H(keys["gateway_a"]["public"]), H(v["network"])
    # document A section 3: the largest carrier around a record of r bytes
    def carrier_max(r):
        push = 1 if r <= 75 else 2 if r <= 255 else 3 if r <= 65535 else 5
        script = 1 + 33 + 1 + push + r + 1 + 72 + 1
        vi = 1 if script < 253 else 3 if script <= 65535 else 5
        return 4 + 1 + (36 + 1 + 1 + 72 + 1 + 4) + 1 + 8 + vi + script + 4
    print("  inner packets          body   sealed   record   carrier (at most)   added per packet")
    for count, size in ((1, 1280), (16, 1280), (256, 1280), (1, 9000)):
        body = B.packets_body([bytes(size)] * count)
        rec = B.batch_record(a_, n_, 1, bytes(16), 1, 1, bytes(49), bytes(len(body) + 16), 1767225600000000)
        if len(rec) > 1 << 20:
            print(f"  {count:>3} x {size:<5}  the record would be {len(rec)} bytes: over the 1 MiB bound")
            continue
        car = carrier_max(len(rec))
        print(f"  {count:>3} x {size:<5}       {len(body):>7}  {len(body) + 16:>7}  {len(rec):>7}  {car:>9}"
              f"            {(car - count * size) / count:>8.1f}")
    print("  a link frame adds 5 bytes (length and kind) to each carrier")


# ------------------------------------------------------------ chapter 11

def chapter11():
    c = load("d-contract-v4.json")
    head("11.A  A version 4 contract (document D 3.2)")
    doc = c["accepted"][0]["contract"].encode()
    j = json.loads(doc)
    print(f"  {len(doc)} bytes of canonical JSON; contract_hash = SHA-256 = {B.sha256(doc).hex()}")
    assert B.sha256(doc).hex() == c["accepted"][0]["contract_hash"]
    B.read_contract(doc)
    for sec in ("arrangement", "settlement", "enforcement"):
        print(f"  {sec}")
        for k, x in j[sec].items():
            print(f"    {k:<28} {json.dumps(x)}")
    print(f"  pricing.rate_schedule_ref      {j['pricing']['rate_schedule_ref'][:16]}... (a hash; no rate is in the contract)")
    print(f"  version {j['version']}, channel_id {j['channel_id'][:16]}...")
    print("  the same reader refuses:")
    for r in c["refused"]:
        try:
            B.read_contract(r["contract"].encode())
            raise SystemExit("accepted a refused contract")
        except B.Refused:
            print(f"    {r['refused_as']:<14} {r['name']}")

    n = load("d-net-settlement.json")
    head("11.B  One net period (document D 5)")
    p = n["position"]
    print(f"  position before this period (a over b): {p['previous_a_over_b']}")
    print(f"  cumulative floor, a pays b: {p['owed_a_to_b']}; b pays a: {p['owed_b_to_a']}")
    pos = p["owed_a_to_b"] - p["owed_b_to_a"]
    print(f"  position now: {p['owed_a_to_b']} - {p['owed_b_to_a']} = {pos}")
    print(f"  change: {pos} - {p['previous_a_over_b']} = {pos - p['previous_a_over_b']}: "
          f"{p['payer']} pays {p['net_sat']}")
    assert pos - p["previous_a_over_b"] == p["net_sat"]
    doc = n["net_period"]["document"].encode()
    print("  net period document:")
    for k, x in json.loads(doc).items():
        print(f"    {k:<8} {json.dumps(x)[:100]}")
    print(f"  SHA-256 of the document: {B.sha256(doc).hex()}")
    assert B.sha256(doc).hex() == n["net_period"]["hash"]

    head("11.C  The 104-byte payload and the 142-byte token (document D 3.10)")
    pay = H(n["payload"])
    dump(pay)
    print(f"  tag           {pay[:3].decode()}")
    print(f"  version       0x{pay[3]:02x}")
    print(f"  contract hash {pay[4:36].hex()}")
    print(f"  seq           {struct.unpack('>I', pay[36:40])[0]}   (the period, in a net settlement)")
    print(f"  usage root    {pay[40:72].hex()}")
    print(f"  summary hash  {pay[72:104].hex()}")
    assert pay[72:104].hex() == n["net_period"]["hash"]
    lock = H(n["token_lock"])
    print(f"  token lock, {len(lock)} bytes:")
    print(f"    21          push 33 bytes")
    print(f"    {short(lock[1:34])}   the recipient's one-time key")
    print(f"    ac          OP_CHECKSIG")
    print(f"    4c 68       OP_PUSHDATA1, 104 bytes")
    print(f"    4d434803... the payload above")
    print(f"    75          OP_DROP")
    t = B.read_token_lock(lock)
    assert t["key"].hex() == n["net_key"]["public"]
    print(f"  key id of that key: \"{n['net_key']['key_id'][:16]}... net 5\"")
    for r in n["token_refused"]:
        try:
            B.read_token_lock(H(r["lock"]))
            raise SystemExit("accepted a refused token")
        except B.Refused:
            print(f"  refused: {r['name']}")

    head("11.D  The net transaction (document D 3.11)")
    tx = B.read_tx(H(n["transaction"]["bytes"]))
    print(f"  {len(H(n['transaction']['bytes']))} bytes, version {tx['version']}, lock time {tx['locktime']}")
    for txid, vout, script, seq in tx["ins"]:
        print(f"  input:  {txid[::-1].hex()[:16]}...:{vout}  sequence 0x{seq:08x}")
    for i, (sat, script) in enumerate(tx["outs"]):
        kind = "the token" if len(script) == 142 else "change"
        print(f"  output {i}: {sat} satoshis, {len(script)}-byte lock ({kind})")
    spent = n["transaction"]["spends"]["satoshis"]
    print(f"  {spent} in, {sum(s for s, _ in tx['outs'])} out, fee {n['transaction']['fee_sat']}")
    assert tx["outs"][0][1] == lock and tx["outs"][0][0] == p["net_sat"]

    head("11.E  A usage tree (document D 3.8); built here from the layout")
    leaves = []
    for topic, pk, by in (("tm_guide_files", 40, 51200), ("tm_guide_index", 12, 9600), ("tm_guide_notes", 3, 2400)):
        leaves.append(B.canon({"schema": "gateway-v1", "dst_class": "2001:db8:0:2::/64",
                               "policy": "00" * 32, "publisher": n["keys"]["a"]["public"], "topic": topic,
                               "batches": 1, "batches_cumulative": 1, "packets": pk, "packets_cumulative": pk,
                               "bytes": by, "bytes_cumulative": by}))
    hs = [B.sha256(x) for x in leaves]
    for x, h_ in zip(leaves, hs):
        print(f"  leaf {len(x)} bytes  SHA-256 {h_.hex()[:16]}...")
    n0, n1, n2 = (B.sha256(b"\x00" + h_) for h_ in hs)
    i01 = B.sha256(b"\x01" + n0 + n1)
    root = B.sha256(b"\x01" + i01 + n2)
    assert root == B.tree_root(hs)
    print(f"  leaf nodes     {n0.hex()[:16]}...  {n1.hex()[:16]}...  {n2.hex()[:16]}...")
    print(f"  interior (0,1) {i01.hex()[:16]}...")
    print(f"  egress root    {root.hex()[:16]}...")
    print(f"  usage root     {B.sha256(bytes([2]) + root).hex()[:16]}...   (one metered direction)")
    assert B.audit_root(n2, 2, 3, [i01]) == root
    print("  disclosure of leaf 2: its node, index 2 of 3, audit path [interior (0,1)] gives the root")
    print("  (the order of leaves here is as listed; the specification sorts by the hash of the leaf key)")


# ------------------------------------------------------------ chapter 12

ENV = {0: "magic", 1: "kind", 2: "body", 3: "signer", 4: "signature"}
KINDS = {1: "table", 2: "grant", 3: "route record", 4: "network record", 5: "peering record", 6: "transit record"}


def chapter12(bvpc):
    td = os.path.join(bvpc, "vrec", "testdata")

    def rd(name):
        return H(open(os.path.join(td, name)).read().strip())

    def env(name):
        raw = rd(name)
        e = B.read_envelope(raw, max_len=65792)
        return raw, e, B.uncbor(e["body"], max_len=65536, max_depth=16)

    head("12.A  A signed envelope around a grant (document F 3.1, 3.2)")
    raw, e, g = env("grant.hex")
    print(f"  {len(raw)} bytes; kind {e['kind']} ({KINDS[e['kind']]}); signer {short(e['signer'])}; signature verifies")
    dump(raw[:32])
    print("  grant body:")
    names = {0: "magic", 1: "network", 2: "member", 3: "prefixes", 4: "role", 5: "evidence kind",
             6: "evidence", 7: "AS number", 8: "expiry", 9: "sequence", 10: "site", 11: "Internet mark"}
    for k in sorted(g):
        x = g[k]
        if k == 3:
            x = [pfx(p) for p in x]
        elif isinstance(x, bytes):
            x = (x.decode() if k == 10 else short(x)) if x else "(empty)"
        print(f"    {k:>2}  {names.get(k, '(kept)'):<14} {x}")
    for nm in ("grant-border.hex", "grant-internet.hex"):
        _, _, gg = env(nm)
        print(f"  {nm}: role {gg[4]}, prefixes {[pfx(p) for p in gg[3]]}, Internet mark {gg.get(11, '-')}")

    head("12.B  Grants a decoder refuses (the prefix floor)")
    for nm in ("refuse-grant-default.body.hex", "refuse-grant-short6.body.hex", "refuse-grant-short4.body.hex"):
        m = B.uncbor(rd(nm), max_depth=16)
        print(f"  {nm}: {[pfx(p) for p in m[3]]}")

    head("12.C  A route record, direct and through a transit station (document F 3.3, 3.6)")
    rn = {0: "magic", 1: "network", 2: "gateway", 3: "prefixes", 4: "locators", 5: "origin AS", 6: "site",
          7: "preference", 8: "tags", 9: "authority", 10: "terms", 11: "expiry", 12: "sequence"}
    for nm in ("route.hex", "route-via.hex", "route-peering.hex"):
        raw, e, r = env(nm)
        print(f"  {nm}: {len(raw)} bytes, kind {e['kind']}, signed by its gateway: {e['signer'] == r[2]}")
        for k in sorted(r):
            x = r[k]
            if k == 3:
                x = [pfx(p) for p in x]
            elif k == 4:
                for l in x:
                    print(f"    {k:>2}  {'locator':<11} {loc(l)}")
                continue
            elif k == 9:
                x = [f"kind {a[1]}, evidence {short(a[2]) if a[2] else '(empty)'}" for a in x]
            elif k == 8:
                x = [t.decode() for t in x]
            elif k == 10:
                x = terms(x)
            elif isinstance(x, bytes):
                x = x.decode() if k == 6 else short(x)
            print(f"    {k:>2}  {rn.get(k, '(kept)'):<11} {x}")

    head("12.D  A network record (document F 3.4)")
    _, e, n = env("network-space.hex")
    nn = {0: "magic", 1: "network", 2: "control topic", 3: "group", 4: "inner size limit", 5: "period",
          6: "clear topic", 7: "prefix derivation", 8: "expiry", 9: "sequence", 10: "space"}
    for k in sorted(n):
        x = n[k]
        if k == 10:
            x = [pfx(p) for p in x]
        elif k == 3:
            x = {kk: (vv if isinstance(vv, str) else short(vv)) for kk, vv in x.items()}
        elif isinstance(x, bytes):
            x = short(x)
        print(f"    {k:>2}  {nn.get(k, '(kept)'):<17} {x}")

    head("12.E  A pair of peering records (document F 3.5, 9)")
    pn = {0: "magic", 1: "network", 2: "peer", 3: "import", 4: "borders", 5: "expiry", 6: "sequence", 7: "export"}
    for nm in ("peering.hex", "peering-far.hex", "peering-closed.hex"):
        _, e, p = env(nm)
        print(f"  {nm}: signed by {short(e['signer'])}")
        for k in sorted(p):
            x = p[k]
            if k in (3, 7):
                x = [pfx(q) for q in x]
            elif k == 4:
                x = [short(q) for q in x]
            elif isinstance(x, bytes):
                x = short(x)
            print(f"    {k:>2}  {pn.get(k, '(kept)'):<8} {x}")

    head("12.F  A transit record (document F 3.10)")
    tn = {0: "magic", 1: "topic", 2: "station", 3: "locators", 4: "relations", 5: "terms", 6: "AS number",
          7: "evidence kind", 8: "evidence", 9: "expiry", 10: "sequence"}
    _, e, t = env("transit.hex")
    for k in sorted(t):
        x = t[k]
        if k == 3:
            x = [loc(l) for l in x]
        elif k == 5:
            x = terms(x)
        elif isinstance(x, bytes):
            x = short(x)
        print(f"    {k:>2}  {tn.get(k, '(kept)'):<13} {x}")
    print(f"  signed by its station: {e['signer'] == t[2]}")


if __name__ == "__main__":
    chapter10()
    chapter11()
    if "--bvpc" in sys.argv:
        chapter12(sys.argv[sys.argv.index("--bvpc") + 1])
