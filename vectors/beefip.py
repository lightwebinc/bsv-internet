"""Second reader and vector generator for the BEEF over IP drafts.

Written from the text of the documents in ../docs, and from nothing else.
It shares no code with the first implementations (bgateway, bflow, bvpc,
bcommon). Python 3 standard library, plus the `cryptography` package for
AES-256-GCM only: the curve, the signatures, the key derivation, the CBOR,
the canonical JSON and the transactions are written here by hand.

Not for production use: nothing here runs in constant time.
"""
import hashlib
import hmac
import json
import struct

# --------------------------------------------------------------- secp256k1

P = 2**256 - 2**32 - 977
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
G = (0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
     0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8)


class Refused(Exception):
    """A reader's refusal. The first argument is a short name."""


def sha256(b):
    return hashlib.sha256(b).digest()


def hash256(b):
    return sha256(sha256(b))


def hash160(b):
    return hashlib.new("ripemd160", sha256(b)).digest()


def _add(a, b):
    if a is None:
        return b
    if b is None:
        return a
    if a[0] == b[0]:
        if (a[1] + b[1]) % P == 0:
            return None
        m = 3 * a[0] * a[0] * pow(2 * a[1], -1, P) % P
    else:
        m = (b[1] - a[1]) * pow(b[0] - a[0], -1, P) % P
    x = (m * m - a[0] - b[0]) % P
    return (x, (m * (a[0] - x) - a[1]) % P)


def _mul(k, pt):
    out = None
    while k:
        if k & 1:
            out = _add(out, pt)
        pt = _add(pt, pt)
        k >>= 1
    return out


def compress(pt):
    return bytes([2 + (pt[1] & 1)]) + pt[0].to_bytes(32, "big")


def parse_pub(b):
    """The key check: 33 bytes, prefix 02 or 03, x below the field prime,
    on the curve. One encoding per point."""
    if len(b) != 33 or b[0] not in (2, 3):
        raise Refused("key", "not a compressed key")
    x = int.from_bytes(b[1:], "big")
    if x >= P:
        raise Refused("key", "x is not below the field prime")
    y2 = (pow(x, 3, P) + 7) % P
    y = pow(y2, (P + 1) // 4, P)
    if y * y % P != y2:
        raise Refused("key", "not on the curve")
    if (y & 1) != (b[0] & 1):
        y = P - y
    return (x, y)


def pub_of(priv):
    return compress(_mul(priv, G))


def _rfc6979(priv, digest):
    x = priv.to_bytes(32, "big")
    v, k = b"\x01" * 32, b"\x00" * 32
    k = hmac.new(k, v + b"\x00" + x + digest, hashlib.sha256).digest()
    v = hmac.new(k, v, hashlib.sha256).digest()
    k = hmac.new(k, v + b"\x01" + x + digest, hashlib.sha256).digest()
    v = hmac.new(k, v, hashlib.sha256).digest()
    while True:
        v = hmac.new(k, v, hashlib.sha256).digest()
        c = int.from_bytes(v, "big")
        if 1 <= c < N:
            return c
        k = hmac.new(k, v + b"\x00", hashlib.sha256).digest()
        v = hmac.new(k, v, hashlib.sha256).digest()


def _der_int(n):
    b = n.to_bytes(33, "big").lstrip(b"\x00")
    if not b or b[0] & 0x80:
        b = b"\x00" + b
    return b"\x02" + bytes([len(b)]) + b


def sign_digest(priv, digest):
    """ECDSA over a 32-byte digest: RFC 6979 nonce, low S, strict DER."""
    k = _rfc6979(priv, digest)
    r = _mul(k, G)[0] % N
    s = pow(k, -1, N) * (int.from_bytes(digest, "big") + r * priv) % N
    if s > N // 2:
        s = N - s
    body = _der_int(r) + _der_int(s)
    return b"\x30" + bytes([len(body)]) + body


def parse_der(sig):
    """Strict DER, low S, 8 to 72 bytes."""
    if not 8 <= len(sig) <= 72 or sig[0] != 0x30 or sig[1] != len(sig) - 2:
        raise Refused("signature", "not strict DER")
    out, at = [], 2
    for _ in range(2):
        if at + 2 > len(sig) or sig[at] != 2:
            raise Refused("signature", "not strict DER")
        n = sig[at + 1]
        v = sig[at + 2:at + 2 + n]
        if n == 0 or len(v) != n or v[0] & 0x80 or (n > 1 and v[0] == 0 and not v[1] & 0x80):
            raise Refused("signature", "not a minimal positive integer")
        out.append(int.from_bytes(v, "big"))
        at += 2 + n
    if at != len(sig):
        raise Refused("signature", "bytes after the signature")
    r, s = out
    if not (1 <= r < N and 1 <= s <= N // 2):
        raise Refused("signature", "out of range or high S")
    return r, s


def verify_digest(pub, digest, sig):
    r, s = parse_der(sig)
    w = pow(s, -1, N)
    pt = _add(_mul(int.from_bytes(digest, "big") * w % N, G), _mul(r * w % N, parse_pub(pub)))
    if pt is None or pt[0] % N != r:
        raise Refused("signature", "does not verify")


def sign(priv, message):
    return sign_digest(priv, sha256(message))


def verify(pub, message, sig):
    verify_digest(pub, sha256(message), sig)


# ------------------------------------------------------------ BRC-42 / 43

ANYONE = 1  # BRC-43: the counterparty "anyone" is the private key 1


def invoice(level, protocol, key_id):
    return ("%d-%s-%s" % (level, protocol, key_id)).encode()


def _tweak(shared_pt, inv):
    return int.from_bytes(hmac.new(compress(shared_pt), inv, hashlib.sha256).digest(), "big")


def child_priv(owner_priv, counterparty_pub, inv):
    """The owner's own child key (BRC-42)."""
    return (owner_priv + _tweak(_mul(owner_priv, parse_pub(counterparty_pub)), inv)) % N


def child_pub(owner_pub, counterparty_priv, inv):
    """The owner's child public key, as the counterparty computes it."""
    opt = parse_pub(owner_pub)
    return compress(_add(opt, _mul(_tweak(_mul(counterparty_priv, opt), inv) % N, G)))


# -------------------------------------------------------------------- CBOR
# Deterministic CBOR (RFC 8949 section 4.2.1), the subset the documents
# use: unsigned integers, byte strings, text strings, arrays and maps with
# unsigned integer keys.

def _head(major, n):
    if n < 24:
        return bytes([major << 5 | n])
    for code, size in ((24, 1), (25, 2), (26, 4), (27, 8)):
        if n < 1 << (8 * size):
            return bytes([major << 5 | code]) + n.to_bytes(size, "big")
    raise ValueError("integer too large")


def cbor(v):
    if isinstance(v, bool):
        raise ValueError("no booleans")
    if isinstance(v, int):
        return _head(0, v)
    if isinstance(v, (bytes, bytearray)):
        return _head(2, len(v)) + bytes(v)
    if isinstance(v, str):
        b = v.encode()
        return _head(3, len(b)) + b
    if isinstance(v, list):
        return _head(4, len(v)) + b"".join(cbor(e) for e in v)
    if isinstance(v, dict):
        return _head(5, len(v)) + b"".join(cbor(k) + cbor(v[k]) for k in sorted(v))
    raise ValueError("type")


def sorted_list(items):
    """A list in ascending order of its elements' encodings, none twice."""
    enc = sorted((cbor(e), i) for i, e in enumerate(items))
    for a, b in zip(enc, enc[1:]):
        if a[0] == b[0]:
            raise ValueError("an element twice")
    return [items[i] for _, i in enc]


def uncbor(b, max_len=1 << 20, max_pairs=64, max_items=256, max_depth=8, trailing=False):
    """Decode and refuse anything that is not the exact deterministic
    encoding. Returns the value (and the offset when trailing is allowed)."""
    if len(b) > max_len:
        raise Refused("bounds", "too long")

    def item(at, depth):
        if depth > max_depth:
            raise Refused("bounds", "nesting")
        if at >= len(b):
            raise Refused("encoding", "cut short")
        major, info = b[at] >> 5, b[at] & 31
        at += 1
        if info < 24:
            n = info
        elif info <= 27:
            size = 1 << (info - 24)
            if at + size > len(b):
                raise Refused("encoding", "cut short")
            n = int.from_bytes(b[at:at + size], "big")
            at += size
            if n < 24 or (size > 1 and n < 1 << (4 * size)):
                raise Refused("encoding", "an integer not in its shortest form")
        else:
            raise Refused("encoding", "indefinite length or reserved")
        if major == 0:
            return n, at
        if major in (2, 3):
            if at + n > len(b):
                raise Refused("encoding", "cut short")
            raw = b[at:at + n]
            if major == 3:
                try:
                    return raw.decode("utf-8"), at + n
                except UnicodeDecodeError:
                    raise Refused("encoding", "text is not UTF-8")
            return bytes(raw), at + n
        if major == 4:
            if n > max_items:
                raise Refused("bounds", "array")
            out = []
            for _ in range(n):
                v, at = item(at, depth + 1)
                out.append(v)
            return out, at
        if major == 5:
            if n > max_pairs:
                raise Refused("bounds", "map")
            out, last = {}, -1
            for _ in range(n):
                if at >= len(b) or b[at] >> 5 != 0:
                    raise Refused("encoding", "a map key that is not an unsigned integer")
                k, at = item(at, depth + 1)
                if k <= last:
                    raise Refused("encoding", "map keys out of order or twice")
                last = k
                out[k], at = item(at, depth + 1)
            return out, at
        raise Refused("encoding", "a type the documents do not use")

    v, at = item(0, 1)
    if trailing:
        return v, at
    if at != len(b):
        raise Refused("encoding", "trailing bytes")
    return v


def check_list_order(lst):
    enc = [cbor(e) for e in lst]
    for a, c in zip(enc, enc[1:]):
        if a >= c:
            raise Refused("order", "a list out of order or with an element twice")


# ----------------------------------------------------------- HKDF, AES-GCM

def hkdf_extract(salt, ikm):
    return hmac.new(salt, ikm, hashlib.sha256).digest()


def hkdf_expand(prk, info, n):
    out, t, i = b"", b"", 1
    while len(out) < n:
        t = hmac.new(prk, t + info + bytes([i]), hashlib.sha256).digest()
        out += t
        i += 1
    return out[:n]


def _aes():
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    return AESGCM


def gcm_seal(key, nonce, aad, body):
    return _aes()(key).encrypt(nonce, body, aad)


def gcm_open(key, nonce, aad, sealed):
    try:
        return _aes()(key).decrypt(nonce, sealed, aad)
    except Exception:
        raise Refused("seal", "the body does not open")


# ------------------------------------------- document E: record, offer, seal

GWR = b"gwr\x02"
IP_GATEWAY = "ip gateway"


def batch_record(publisher, network, seq, sheet_key, payload_type, suite, key_ref, body, created, extra=None):
    m = {0: GWR, 1: publisher, 2: network, 3: seq, 4: sheet_key, 5: payload_type,
         6: suite, 7: key_ref, 8: body, 9: created}
    m.update(extra or {})
    return cbor(m)


def read_batch_record(b):
    m = uncbor(b)
    if not isinstance(m, dict):
        raise Refused("shape", "not a map")
    for k in m:
        if k >= 64:
            raise Refused("unknown key", "key %d" % k)
    if set(range(10)) - set(m):
        raise Refused("shape", "a key of 0 to 9 is missing")
    isb = lambda v, lo, hi: isinstance(v, bytes) and lo <= len(v) <= hi
    isu = lambda v, lo, hi: isinstance(v, int) and lo <= v <= hi
    if m[0] != GWR:
        raise Refused("version", "magic")
    if not (isb(m[1], 33, 33) and isb(m[2], 32, 32) and isu(m[3], 1, 2**64 - 1) and isb(m[4], 16, 16)
            and isu(m[5], 1, 255) and isu(m[6], 0, 255) and isb(m[7], 0, 64) and isb(m[8], 1, 1 << 20)
            and isu(m[9], 0, 2**64 - 1)):
        raise Refused("field", "a field of the wrong type or size")
    parse_pub(m[1])
    if m[6] == 0 and m[7]:
        raise Refused("field", "a key reference without a suite")
    if m[6] == 1:
        if len(m[7]) != 49 or len(m[8]) <= 16:
            raise Refused("field", "suite 1 key reference or body")
        parse_pub(m[7][:33])
    if m[6] == 2 and (len(m[7]) != 20 or m[7][16:] == b"\x00" * 4):
        raise Refused("field", "suite 2 key reference")
    if m[5] == 2 and m[6] != 0:
        raise Refused("field", "an offer that is sealed")
    if m[5] in (3, 4, 5) and m[6] == 0:
        raise Refused("field", "a control body that is not sealed")
    if m[5] == 5 and m[6] != 1:
        raise Refused("field", "a hop carrier outside suite 1")
    return m


def offer_body(one_time_pub, receiver, answers, not_after):
    return b"\x02" + one_time_pub + receiver + answers + struct.pack(">I", not_after)


def read_offer(b):
    if len(b) != 87 or b[0] != 2:
        raise Refused("field", "not a version 2 offer of 87 bytes")
    parse_pub(b[1:34])
    parse_pub(b[34:67])
    return {"one_time": b[1:34], "receiver": b[34:67], "answers": b[67:83],
            "not_after": struct.unpack(">I", b[83:])[0]}


def key_reference(pub):
    """The reference of a one-time key: the first 16 bytes of its SHA-256."""
    return sha256(pub)[:16]


def suite1_key(e_priv, r_one_time_pub, s_identity, r_identity, network):
    """Section 3.6, as the sender computes it. Returns (key, key ref)."""
    if e_priv % N == 0:
        raise Refused("seal", "a zeroed scalar")
    e_pub = pub_of(e_priv)
    point = _mul(e_priv, parse_pub(r_one_time_pub))
    prk = hkdf_extract(b"ip gateway seal v1", point[0].to_bytes(32, "big"))
    info = b"\x01" + e_pub + r_one_time_pub + s_identity + r_identity + network
    return hkdf_expand(prk, info, 32), e_pub + key_reference(r_one_time_pub)


def suite1_key_receiver(r_priv, key_ref, s_identity, r_identity, network):
    e_pub, r_pub = key_ref[:33], pub_of(r_priv)
    if key_ref[33:] != key_reference(r_pub):
        raise Refused("seal", "the key reference names another offer")
    point = _mul(r_priv, parse_pub(e_pub))
    prk = hkdf_extract(b"ip gateway seal v1", point[0].to_bytes(32, "big"))
    return hkdf_expand(prk, b"\x01" + e_pub + r_pub + s_identity + r_identity + network, 32)


def suite2_key(secret, publisher, network, run_id, period):
    ctx = b"\x02" + publisher + network + run_id + struct.pack(">I", period)
    return hkdf_expand(secret, b"ip gateway topic seal v1" + ctx, 32), run_id + struct.pack(">I", period)


def seal_nonce(seq):
    return b"\x00" * 4 + struct.pack(">Q", seq)


def seal_aad(publisher, network, payload_type, suite, key_ref):
    return GWR + publisher + network + bytes([payload_type, suite]) + key_ref


def packets_body(packets, pad=0):
    return cbor(list(packets)) + b"\x00" * pad


def read_packets(b):
    v, at = uncbor(b, max_len=1 << 21, trailing=True)
    if not isinstance(v, list) or not 1 <= len(v) <= 256:
        raise Refused("bounds", "1 to 256 packets")
    if any(not isinstance(p, bytes) or not 1 <= len(p) <= 9000 for p in v):
        raise Refused("bounds", "a packet of 1 to 9,000 bytes")
    if b[at:].strip(b"\x00"):
        raise Refused("encoding", "padding that is not zero bytes")
    return v


def read_hop(b):
    """Section 3.10."""
    if len(b) < 111 or b[0] != 1:
        raise Refused("field", "not a version 1 hop carrier")
    h = {"hop_limit": b[1], "origin": b[2:35], "destination": b[35:68], "previous": b[68:101],
         "stream": int.from_bytes(b[101:109], "big"), "kind": b[109], "object": b[110:]}
    for k in ("origin", "destination", "previous"):
        parse_pub(h[k])
    if h["hop_limit"] < 1 or h["origin"] == h["destination"] or h["stream"] == 0 or h["kind"] not in (1, 2, 3):
        raise Refused("field", "hop limit, destination, stream or frame kind")
    if h["kind"] == 3 and len(h["object"]) != 32:
        raise Refused("field", "a sheet request is 32 bytes")
    return h


# ----------------------------------- documents E and F: envelope and records

GWF = b"gwf\x01"
MAGIC = {1: b"gwt\x01", 2: b"gwg\x01", 3: b"gwo\x01", 4: b"gwn\x01", 5: b"gwp\x01", 6: b"gws\x01"}
GRANTS_INVOICE = invoice(1, IP_GATEWAY, "grants")


def envelope_message(kind, body):
    return GWF + struct.pack(">H", kind) + body


def signing_key(identity_priv):
    """The signer's child key for [1, "ip gateway"], key id grants,
    counterparty anyone."""
    return child_priv(identity_priv, pub_of(ANYONE), GRANTS_INVOICE)


def envelope(kind, body, identity_priv):
    sig = sign(signing_key(identity_priv), envelope_message(kind, body))
    return cbor({0: GWF, 1: kind, 2: body, 3: pub_of(identity_priv), 4: sig})


def read_envelope(b, max_len=1 << 20):
    m = uncbor(b, max_len=max_len)
    if not isinstance(m, dict) or set(m) != {0, 1, 2, 3, 4}:
        raise Refused("shape", "the envelope takes its five keys and no other")
    if m[0] != GWF or not isinstance(m[1], int) or not 1 <= m[1] <= 254:
        raise Refused("field", "magic or kind")
    if not isinstance(m[2], bytes) or not m[2] or not isinstance(m[3], bytes) or not isinstance(m[4], bytes):
        raise Refused("field", "body, signer or signature")
    parse_pub(m[3])
    verify(child_pub(m[3], ANYONE, GRANTS_INVOICE), envelope_message(m[1], m[2]), m[4])
    return {"kind": m[1], "body": m[2], "signer": m[3]}


def prefix(text, max_len=None):
    import ipaddress
    net = ipaddress.ip_network(text)
    fam = 1 if net.version == 4 else 2
    m = {1: fam, 2: net.network_address.packed[:(net.prefixlen + 7) // 8], 3: net.prefixlen}
    if max_len is not None:
        m[4] = max_len
    return m


def locator(addr, port, priority=0, weight=0, transport=1, via=None):
    import ipaddress
    a = ipaddress.ip_address(addr)
    m = {1: 1 if a.version == 4 else 2, 2: a.packed, 3: port, 4: priority, 5: weight, 6: transport}
    if via:
        m[7] = via
    return m


def grant(network, member, prefixes, expiry, sequence, role=1, evidence_kind=1, evidence=b"",
          as_number=None, site=None, internet=None):
    m = {0: MAGIC[2], 1: network, 2: member, 3: sorted_list(prefixes), 4: role, 5: evidence_kind,
         6: evidence, 8: expiry, 9: sequence}
    if as_number is not None:
        m[7] = as_number
    if site is not None:
        m[10] = site
    if internet:
        m[11] = 1
    return m


def route(network, gateway, prefixes, locators, expiry, sequence, authority, preference=100,
          tags=(), origin_as=None, site=None):
    m = {0: MAGIC[3], 1: network, 2: gateway, 3: sorted_list(prefixes), 4: sorted_list(locators),
         7: preference, 8: sorted_list(list(tags)), 9: sorted_list(authority), 11: expiry, 12: sequence}
    if origin_as is not None:
        m[5] = origin_as
    if site is not None:
        m[6] = site
    return m


def table(network, sequence, issued, expiry, grants, routes):
    return cbor({0: MAGIC[1], 1: network, 2: sequence, 3: issued, 4: expiry,
                 5: sorted_list(grants), 6: sorted_list(routes)})


def _read_prefix(m, in_grant):
    import ipaddress
    if not isinstance(m, dict) or any(k >= 64 for k in m) or not {1, 2, 3} <= set(m):
        raise Refused("field", "a prefix")
    fam, addr, length = m[1], m[2], m[3]
    if fam not in (1, 2):
        raise Refused("family", "a family other than 1 or 2")
    bits = 32 if fam == 1 else 128
    if not isinstance(addr, bytes) or not isinstance(length, int) or length > bits or len(addr) != (length + 7) // 8:
        raise Refused("field", "a prefix address that is not just the bytes its length needs")
    full = addr + b"\x00" * (bits // 8 - len(addr))
    n = int.from_bytes(full, "big")
    if n & ((1 << (bits - length)) - 1):
        raise Refused("field", "a bit past the prefix length")
    if fam == 2 and length >= 96 and full[:12] == b"\x00" * 10 + b"\xff\xff":
        raise Refused("field", "IPv4-mapped")
    if 4 in m:
        if not in_grant:
            raise Refused("field", "a maximum length in a route record")
        if not isinstance(m[4], int) or not length <= m[4] <= bits:
            raise Refused("field", "maximum length")
    elif in_grant:
        raise Refused("field", "a grant prefix without a maximum length")
    if in_grant and length < (8 if fam == 1 else 16):
        # A grant never holds a default prefix (document F section 11). The
        # floor of /8 and /16 is the first implementation's (bvpc); the
        # text of document F does not state it yet.
        raise Refused("field", "a grant prefix shorter than the floor")
    net = ipaddress.ip_network((full, length))
    return net, m.get(4)


def _lists(*lsts):
    for lst in lsts:
        if not isinstance(lst, list):
            raise Refused("field", "not a list")
        check_list_order(lst)


def read_grant(m):
    if not isinstance(m, dict) or any(k >= 64 for k in m) or not {1, 2, 3, 4, 5, 6, 8, 9} <= set(m):
        raise Refused("field", "a grant")
    parse_pub(m[2])
    _lists(m[3])
    if not 1 <= len(m[3]) <= 64 or m[4] in (0, 255) or m[5] in (0, 255) or m[9] < 1:
        raise Refused("field", "a grant's bounds")
    return {"network": m[1], "member": m[2], "prefixes": [_read_prefix(p, True) for p in m[3]],
            "role": m[4], "evidence_kind": m[5], "evidence": m[6], "site": m.get(10),
            "expiry": m[8], "sequence": m[9]}


def read_route(m):
    if not isinstance(m, dict) or any(k >= 64 for k in m) or not {1, 2, 3, 4, 7, 8, 9, 11, 12} <= set(m):
        raise Refused("field", "a route record")
    parse_pub(m[2])
    _lists(m[3], m[4], m[8], m[9])
    if not 1 <= len(m[3]) <= 64 or not 1 <= len(m[4]) <= 16 or len(m[8]) > 32 or not m[9] or m[12] < 1:
        raise Refused("field", "a route record's bounds")
    for loc in m[4]:
        if loc[1] not in (1, 2):
            raise Refused("family", "a family other than 1 or 2")
        if len(loc[2]) != (4 if loc[1] == 1 else 16) or not 1 <= loc[3] <= 65535:
            raise Refused("field", "a locator")
        if 7 in loc and loc[7] == m[2]:
            raise Refused("field", "a route through its own gateway")
    return {"network": m[1], "gateway": m[2], "prefixes": [_read_prefix(p, False)[0] for p in m[3]],
            "site": m.get(6), "authority": [(a[1], a[2]) for a in m[9]], "expiry": m[11], "sequence": m[12]}


def read_static_file(b, owner, network, now, min_sequence=0):
    """Document E section 7.4, in its order. Returns the table."""
    if len(b) > 1 << 20:
        raise Refused("bounds", "over 1 MiB")
    env = read_envelope(b)
    if env["signer"] != owner:
        raise Refused("signer", "not the network's owner")
    if env["kind"] != 1:
        raise Refused("kind", "not a table")
    t = uncbor(env["body"], max_items=1024)
    if not isinstance(t, dict) or any(k >= 64 for k in t) or not set(range(7)) <= set(t) or t[0] != MAGIC[1]:
        raise Refused("field", "the table")
    _lists(t[5], t[6])
    for g in t[5]:
        if g.get(0) != MAGIC[2]:
            raise Refused("field", "a grant without its magic")
    for r in t[6]:
        if r.get(0) != MAGIC[3]:
            raise Refused("field", "a route record without its magic")
    grants = [read_grant(g) for g in t[5]]
    routes = [read_route(r) for r in t[6]]
    if any(e["network"] != t[1] for e in grants + routes):
        raise Refused("network", "an entry of another network")
    if t[1] != network:
        raise Refused("network", "the table is for another network")
    if t[2] < 1 or t[4] <= t[3]:
        raise Refused("field", "sequence or expiry")
    if t[3] > now + 300 or now >= t[4]:
        raise Refused("expired", "issued ahead of the clock, or expired")
    if t[2] < min_sequence:
        raise Refused("sequence", "below the highest taken")
    if any(g["evidence_kind"] == 1 and g["evidence"] for g in grants):
        raise Refused("field", "a grant of evidence kind 1 with evidence bytes")
    for r in routes:
        for p in r["prefixes"]:
            if not any(g["member"] == r["gateway"] and g["evidence_kind"] == 1 and g["site"] == r["site"] and
                       any(p.version == gp.version and p.subnet_of(gp) and p.prefixlen <= mx
                           for gp, mx in g["prefixes"]) for g in grants):
                raise Refused("authority", "a route outside its gateway's grant")
    return {"sequence": t[2], "issued": t[3], "expiry": t[4], "grants": grants, "routes": routes,
            "hash": sha256(env["body"])}


# ------------------------------------------------- document D: canonical JSON

def canon(v):
    """Canonical JSON bytes (section 2)."""
    if isinstance(v, bool) or v is None or isinstance(v, float):
        raise ValueError("only objects, arrays, strings and integers")
    if isinstance(v, int):
        if not -2**63 <= v <= 2**64 - 1:
            raise ValueError("integer out of range")
        return str(v).encode()
    if isinstance(v, str):
        out = ['"']
        for ch in v:
            if ch in '"\\':
                out.append("\\" + ch)
            elif ord(ch) < 0x20:
                out.append("\\u%04x" % ord(ch))
            else:
                out.append(ch)
        return ("".join(out) + '"').encode("utf-8")
    if isinstance(v, list):
        return b"[" + b",".join(canon(e) for e in v) + b"]"
    if isinstance(v, dict):
        keys = sorted(v, key=lambda k: k.encode("utf-8"))
        return b"{" + b",".join(canon(k) + b":" + canon(v[k]) for k in keys) + b"}"
    raise ValueError("type")


def uncanon(b):
    """Parse, and refuse a document that is not already canonical."""
    def pairs(ps):
        d = dict(ps)
        if len(d) != len(ps):
            raise Refused("canonical", "a key twice")
        return d

    def nofloat(s):
        raise Refused("canonical", "a number that is not an integer")
    try:
        v = json.loads(b.decode("utf-8"), object_pairs_hook=pairs, parse_float=nofloat, parse_constant=nofloat)
        again = canon(v)
    except (ValueError, UnicodeDecodeError) as e:
        raise Refused("canonical", str(e))
    if again != b:
        raise Refused("canonical", "not in canonical form")
    return v


def domain_hash(domain, doc):
    return sha256(domain.encode() + doc)


METERED = "metered channel"


def channel_invoice(key_id):
    return invoice(2, METERED, key_id)


def mch_payload(contract_hash, seq, usage_root, summary_hash):
    return b"MCH\x03" + contract_hash + struct.pack(">I", seq) + usage_root + summary_hash


def token_lock(key, payload):
    """Section 3.10: 142 bytes."""
    assert len(key) == 33 and len(payload) == 104
    return b"\x21" + key + b"\xac" + b"\x4c\x68" + payload + b"\x75"


def read_token_lock(s):
    if len(s) != 142 or s[0] != 0x21 or s[34] != 0xAC or s[35:37] != b"\x4c\x68" or s[141] != 0x75:
        raise Refused("token", "not the 142-byte commitment token")
    p = s[37:141]
    if p[:4] != b"MCH\x03":
        raise Refused("token", "tag or version")
    parse_pub(s[1:34])
    return {"key": s[1:34], "contract_hash": p[4:36], "seq": struct.unpack(">I", p[36:40])[0],
            "usage_root": p[40:72], "summary_hash": p[72:104]}


def read_contract(b):
    """Section 3.2: the rules a reader can check from the bytes alone."""
    if len(b) > 32 << 10:
        raise Refused("bounds", "over 32 KiB")
    c = uncanon(b)
    top = {"version", "channel_id", "arrangement", "parties", "pricing", "settlement", "enforcement",
           "segments", "effective_from", "expires_at"}
    if set(c) != top:
        raise Refused("unknown key", "top level")
    a, e, s = c["arrangement"], c["enforcement"], c["settlement"]
    if c["version"] not in (3, 4):
        raise Refused("version", "3 or 4")
    v4only = [k for k in ("stale_windows", "settle_blocks") if k in e]
    if c["version"] == 3 and (v4only or a["discipline"] == "net-settle"):
        raise Refused("version", "a version 3 contract with a version 4 term")
    if c["version"] == 4 and not 1 <= e.get("stale_windows", 0) <= 4:
        raise Refused("field", "stale_windows")
    if "settle_blocks" in e and not 1 <= e["settle_blocks"] <= 144:
        raise Refused("field", "settle_blocks")
    if set(e) - {"lapse_action", "delinquency_action", "dispute_window_sec", "stale_windows", "settle_blocks"}:
        raise Refused("unknown key", "enforcement")
    if a["mode"] not in ("bound", "sovereign") or a["discipline"] not in ("prepay", "net-settle"):
        raise Refused("field", "mode or discipline")
    if a["discipline"] == "net-settle" and a["mode"] != "sovereign":
        raise Refused("field", "net-settle with mode bound")
    md, bd = a["metered_directions"], a["billed_directions"]
    if md not in (["egress"], ["ingress"], ["egress", "ingress"]) or not bd or bd != sorted(set(bd)) or set(bd) - set(md):
        raise Refused("field", "directions")
    subj = a["subjects"]
    if not 1 <= len(subj) <= 64 or subj != sorted(set(subj), key=lambda x: x.encode()):
        raise Refused("field", "subjects")
    pk = [bytes.fromhex(c["parties"][p]["identity_key"]) for p in ("payer", "payee")]
    for k in pk:
        parse_pub(k)
    if pk[0] == pk[1]:
        raise Refused("field", "the two parties are one key")
    if len(c["channel_id"]) != 64 or c["channel_id"] != c["channel_id"].lower():
        raise Refused("field", "channel_id")
    if c["pricing"]["rounding"] != "ceil" or s["prepay_cap_sat"] < 1 or not 1 <= s["interval_sec"] <= 31622400:
        raise Refused("field", "pricing or settlement")
    if not c["effective_from"] < c["expires_at"]:
        raise Refused("field", "effective_from is not before expires_at")
    return c


# -------------------------------------------------------- transactions

def varint(n):
    if n < 0xFD:
        return bytes([n])
    if n <= 0xFFFF:
        return b"\xfd" + struct.pack("<H", n)
    if n <= 0xFFFFFFFF:
        return b"\xfe" + struct.pack("<I", n)
    return b"\xff" + struct.pack("<Q", n)


def read_varint(b, at):
    f = b[at]
    if f < 0xFD:
        return f, at + 1
    size = {0xFD: 2, 0xFE: 4, 0xFF: 8}[f]
    n = int.from_bytes(b[at + 1:at + 1 + size], "little")
    if n < (0xFD, 0x10000, 0x100000000)[(0xFD, 0xFE, 0xFF).index(f)]:
        raise Refused("encoding", "a VarInt not in its shortest form")
    return n, at + 1 + size


def tx_bytes(version, ins, outs, locktime):
    """ins: (txid as hashed, vout, unlocking script, sequence); outs: (sat, lock)."""
    b = struct.pack("<I", version) + varint(len(ins))
    for txid, vout, unlock, seq in ins:
        b += txid + struct.pack("<I", vout) + varint(len(unlock)) + unlock + struct.pack("<I", seq)
    b += varint(len(outs))
    for sat, lock in outs:
        b += struct.pack("<Q", sat) + varint(len(lock)) + lock
    return b + struct.pack("<I", locktime)


def read_tx(b):
    at = 4
    version = struct.unpack("<I", b[:4])[0]
    n, at = read_varint(b, at)
    ins = []
    for _ in range(n):
        txid, vout = b[at:at + 32], struct.unpack("<I", b[at + 32:at + 36])[0]
        ln, at = read_varint(b, at + 36)
        ins.append((txid, vout, b[at:at + ln], struct.unpack("<I", b[at + ln:at + ln + 4])[0]))
        at += ln + 4
    n, at = read_varint(b, at)
    outs = []
    for _ in range(n):
        sat = struct.unpack("<Q", b[at:at + 8])[0]
        ln, at = read_varint(b, at + 8)
        outs.append((sat, b[at:at + ln]))
        at += ln
    if at + 4 != len(b):
        raise Refused("malformed", "transaction length")
    return {"version": version, "ins": ins, "outs": outs, "locktime": struct.unpack("<I", b[at:])[0]}


def sighash_all_forkid(version, ins, outs, locktime, index, prev_lock, prev_sat):
    """The digest a SIGHASH_ALL | FORKID (0x41) signature signs."""
    prevouts = hash256(b"".join(i[0] + struct.pack("<I", i[1]) for i in ins))
    seqs = hash256(b"".join(struct.pack("<I", i[3]) for i in ins))
    outh = hash256(b"".join(struct.pack("<Q", s) + varint(len(l)) + l for s, l in outs))
    i = ins[index]
    pre = (struct.pack("<I", version) + prevouts + seqs + i[0] + struct.pack("<I", i[1]) + varint(len(prev_lock))
           + prev_lock + struct.pack("<Q", prev_sat) + struct.pack("<I", i[3]) + outh
           + struct.pack("<I", locktime) + struct.pack("<I", 0x41))
    return hash256(pre)


def p2pkh(pub):
    return b"\x76\xa9\x14" + hash160(pub) + b"\x88\xac"


def push(data):
    n = len(data)
    if n < 0x4C:
        return bytes([n]) + data
    if n <= 0xFF:
        return b"\x4c" + bytes([n]) + data
    return b"\x4d" + struct.pack("<H", n) + data


def read_pushes(s):
    """A script as a list of pushes (bytes) and opcodes (int)."""
    out, at = [], 0
    while at < len(s):
        op = s[at]
        at += 1
        if 1 <= op < 0x4C:
            n = op
        elif op == 0x4C:
            n = s[at]
            at += 1
        elif op == 0x4D:
            n = struct.unpack("<H", s[at:at + 2])[0]
            at += 2
        else:
            out.append(op)
            continue
        if at + n > len(s):
            raise Refused("malformed", "a push past the end")
        out.append(s[at:at + n])
        at += n
    return out


# ---------------------------------------------- RFC 6962 trees, block headers

def tree_root(leaves, leaf_prefixed=True):
    if not leaves:
        return sha256(b"")
    if len(leaves) == 1:
        return sha256(b"\x00" + leaves[0])
    k = 1
    while k * 2 < len(leaves):
        k *= 2
    return sha256(b"\x01" + tree_root(leaves[:k]) + tree_root(leaves[k:]))


def audit_root(leaf_hash, index, size, path):
    """RFC 9162 section 2.1.3.2."""
    if index >= size:
        raise Refused("modifier proof", "index")
    fn, sn, r = index, size - 1, leaf_hash
    for p in path:
        if sn == 0:
            raise Refused("modifier proof", "path too long")
        if fn & 1 or fn == sn:
            r = sha256(b"\x01" + p + r)
            if not fn & 1:
                while fn and not fn & 1:
                    fn >>= 1
                    sn >>= 1
        else:
            r = sha256(b"\x01" + r + p)
        fn >>= 1
        sn >>= 1
    if sn != 0:
        raise Refused("modifier proof", "path too short")
    return r


def target_of_bits(bits):
    exp, man = bits >> 24, bits & 0x7FFFFF
    return man << (8 * (exp - 3)) if exp >= 3 else man >> (8 * (3 - exp))


def sec_of_bits(bits):
    """floor(log2(difficulty) / 16), 0 to 7, computed exactly."""
    t = target_of_bits(bits)
    one = 0xFFFF << 208
    if t == 0 or t > one:
        return 0
    # difficulty = one / t; the largest s with one / t >= 2^(16 s)
    s = 0
    while s < 7 and one >= t << (16 * (s + 1)):
        s += 1
    return s


def leading_zero_bits(header):
    h = int.from_bytes(hash256(header), "little")
    return 256 - h.bit_length()


# ------------------------------------------- document C: certified addresses

CA_TAG, CAC, CAA = b"ca\x01", b"cac\x02", b"caa\x01"
CA_INVOICE = invoice(1, "certified address", "registration")


def read_certificate(b):
    """Section 3.4. Step 0 of the checks: the certificate parses."""
    def take(n):
        nonlocal at
        if at + n > len(b):
            raise Refused("encoding", "cut short")
        at += n
        return b[at - n:at]

    def var():
        nonlocal at
        if at >= len(b):
            raise Refused("encoding", "cut short")
        try:
            n, at2 = read_varint(b, at)
        except (IndexError, KeyError):
            raise Refused("encoding", "cut short")
        at = at2
        if n > 4 << 20:
            raise Refused("encoding", "a length past the bound")
        return take(n)
    at = 0
    c = {}
    if take(4) != CAC:
        raise Refused("encoding", "magic or version")
    c["modifier"], c["identity"], c["prefix"] = take(16), take(33), take(8)
    try:
        parse_pub(c["identity"])
    except Refused:
        raise Refused("encoding", "an identity that is not a key")
    c["collision"] = take(1)[0]
    c["header"] = take(80)
    c["tx"], c["bump"] = var(), var()
    c["index"], c["count"] = take(1)[0], take(1)[0]
    n = take(1)[0]
    if not 1 <= c["count"] <= 32 or c["index"] >= c["count"] or n > 5:
        raise Refused("encoding", "modifier index, count or path length")
    c["path"] = [take(32) for _ in range(n)]
    n = take(1)[0]
    if not 8 <= n <= 72:
        raise Refused("encoding", "acceptance length")
    c["acceptance"] = take(n)
    if at != len(b):
        raise Refused("encoding", "bytes after the last field")
    try:
        parse_der(c["acceptance"])
    except Refused:
        raise Refused("encoding", "an acceptance that is not strict DER with low S")
    read_bump(c["bump"])
    return c


def read_bump(b):
    """BRC-74. Returns (height, levels); a level maps offset to hash, to
    None for a duplicate."""
    try:
        height, at = read_varint(b, 0)
        tree = b[at]
        at += 1
        levels = []
        for _ in range(tree):
            n, at = read_varint(b, at)
            level = {}
            for _ in range(n):
                off, at = read_varint(b, at)
                flags = b[at]
                at += 1
                if flags & 1:
                    level[off] = None
                else:
                    if at + 32 > len(b):
                        raise Refused("encoding", "the proof is cut short")
                    level[off] = b[at:at + 32]
                    at += 32
            levels.append(level)
    except (IndexError, KeyError):
        raise Refused("encoding", "the proof is cut short")
    if at != len(b):
        raise Refused("encoding", "bytes after the proof")
    return height, levels


def bump_root(levels, txid):
    if not levels:
        return txid
    off = [o for o, h in levels[0].items() if h == txid]
    if not off:
        raise Refused("transaction proof", "the path is of another transaction")
    off, cur = off[0], txid
    for level in levels:
        sib = off ^ 1
        if sib not in level:
            raise Refused("transaction proof", "a sibling is missing")
        s = level[sib] if level[sib] is not None else cur
        cur = hash256(s + cur) if off & 1 else hash256(cur + s)
        off >>= 1
    return cur


def _registration(tx, key):
    """The transaction's one registration: (vout, fields) (section 3.1)."""
    found = []
    for vout, (_, lock) in enumerate(tx["outs"]):
        try:
            ops = read_pushes(lock)
        except (Refused, IndexError, struct.error):
            continue
        if ops and ops[0] == 0x6A:
            continue
        lock_before = (len(ops) >= 3 and isinstance(ops[0], bytes) and len(ops[0]) == 33 and ops[1] == 0xAC
                       and ops[2] == CA_TAG)
        lock_after = bool(ops) and ops[0] == CA_TAG
        if not (lock_before or lock_after):
            continue
        f = ops[2:7]
        exact = (lock_before and len(ops) == 10 and ops[7:] == [0x6D, 0x6D, 0x75]
                 and all(isinstance(x, bytes) for x in f)
                 and [len(x) for x in f[:4]] == [3, 32, 32, 8] and 8 <= len(f[4]) <= 72
                 and lock == push(ops[0]) + b"\xac" + b"".join(push(x) for x in f) + b"\x6d\x6d\x75")
        if not exact:
            raise Refused("registration", "an output that claims the tag and is written another way")
        found.append((vout, ops[0], f))
    if len(found) != 1:
        raise Refused("registration", "%d registrations" % len(found))
    return found[0]


def check_address(address, key, cert, header_at, rule="mainnet", test_bits=None):
    """Document C section 4, steps 0 to 10, in order."""
    import ipaddress
    c = read_certificate(cert)                                             # 0
    if c["collision"] > 2:                                                 # 1
        raise Refused("collision count")
    try:                                                                   # 2
        addr = ipaddress.IPv6Address(address).packed
    except ValueError:
        raise Refused("prefix", "not an IPv6 address without a zone")
    if "%" in address or addr[:8] != c["prefix"]:
        raise Refused("prefix")
    if key != c["identity"]:                                               # 3
        raise Refused("key")
    try:                                                                   # 4
        tx = read_tx(c["tx"])
    except (Refused, IndexError, KeyError, struct.error):
        raise Refused("malformed")
    vout, lock_key, f = _registration(tx, key)
    if f[1] != sha256(key):
        raise Refused("key")
    if f[3] != c["prefix"]:
        raise Refused("prefix")
    reg = child_pub(key, ANYONE, CA_INVOICE)                               # 5
    if lock_key != reg:
        raise Refused("consent", "locked to another key")
    try:
        verify(reg, b"".join(f[:4]), f[4])
    except Refused:
        raise Refused("consent", "the field signature")
    txid = hash256(c["tx"])
    try:
        verify(reg, CAA + txid + struct.pack("<I", vout), c["acceptance"])
    except Refused:
        raise Refused("acceptance")
    height, levels = read_bump(c["bump"])                                  # 6
    if bump_root(levels, txid) != c["header"][36:68]:
        raise Refused("transaction proof")
    if header_at(height) != c["header"]:                                   # 7
        raise Refused("chain")
    if audit_root(sha256(b"\x00" + c["modifier"]), c["index"], c["count"], c["path"]) != f[2]:   # 8
        raise Refused("modifier proof")
    check_work(c["header"], addr[8] >> 5, rule, test_bits)                 # 9
    h1 = sha256(c["modifier"] + c["header"] + c["prefix"] + bytes([c["collision"]]) + c["tx"])[:8]
    if bytes([h1[0] & 0x1C]) + h1[1:] != bytes([addr[8] & 0x1C]) + addr[9:]:   # 10
        raise Refused("mismatch")
    return c


def check_work(header, sec, rule="mainnet", test_bits=None):
    need = test_bits if rule == "test" else 16 * (sec + 2)
    if leading_zero_bits(header) < need:
        raise Refused("work")


def derived_prefix(topic_id, subnet=None, root="fd00::/8", bits=40):
    """Section 3.6: the root, then the TopicID's first bits. Version 1 is
    fd00::/8 and 40 bits. Returns the /48 as 6 bytes, or a /64 as 8."""
    import ipaddress
    r = ipaddress.ip_network(root)
    if r.prefixlen + bits != 48:
        raise Refused("parameters", "the root and the network bits do not make a /48")
    top = int.from_bytes(topic_id, "big") >> (256 - bits)
    net = ((int(r.network_address) >> 80) | top).to_bytes(6, "big")
    return net if subnet is None else net + struct.pack(">H", subnet)
