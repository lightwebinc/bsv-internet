"""Second reader and vector generator for the BEEF over IP drafts.

Written from the text of the documents in ../docs, and from nothing else.
It shares no code with the first implementations (bgateway, bflow, bvpc,
bcommon). Python 3 standard library, plus the `cryptography` package for
AES-256-GCM only: the curve, the signatures, the key derivation, the CBOR,
the canonical JSON and the transactions are written here by hand.

Not for production use: nothing here runs in constant time.
"""
import calendar
import datetime
import hashlib
import hmac
import ipaddress
import json
import re
import struct
import time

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


def parse_der(sig, low_s=True):
    """Strict DER, 8 to 72 bytes; a low S unless low_s is False."""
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
    if not (1 <= r < N and 1 <= s <= (N // 2 if low_s else N - 1)):
        raise Refused("signature", "out of range or high S")
    return r, s


def verify_digest(pub, digest, sig, low_s=True):
    r, s = parse_der(sig, low_s)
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


def hop_body(hop_limit, origin, destination, previous, stream, kind, obj):
    """Section 3.10."""
    return bytes([1, hop_limit]) + origin + destination + previous + struct.pack(">Q", stream) + bytes([kind]) + obj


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


RECORD_DEPTH = 17   # a signed file or a record of document F: 16 levels below the outermost item


def read_envelope(b, max_len=1 << 20):
    m = uncbor(b, max_len=max_len, max_depth=RECORD_DEPTH)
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
    t = uncbor(env["body"], max_items=1024, max_depth=RECORD_DEPTH)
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
    for r in routes:                                                           # step 13
        covering = []
        for p in r["prefixes"]:
            under = [g for g in grants if g["member"] == r["gateway"] and g["evidence_kind"] == 1 and
                     any(p.version == gp.version and p.subnet_of(gp) and p.prefixlen <= mx for gp, mx in g["prefixes"])]
            if not under:
                raise Refused("authority", "a route outside its gateway's grant")
            covering.append(under)
        r["_covering"] = covering
    for r in routes:                                                           # step 14
        for under in r.pop("_covering"):
            if not any(g["site"] == r["site"] for g in under):
                raise Refused("site", "a route under another site than its grant's")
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


NET_TRIES = 4


def net_try(key_id, channel_id, period, version=5):
    """Section 5: the try a net key id names (1 for `net <n>`), or refused."""
    base = "%s net %d" % (channel_id, period)
    if key_id == base:
        return 1
    if version == 5 and key_id.startswith(base + " "):
        c = key_id[len(base) + 1:]
        if c.isdigit() and c[0] != "0" and 2 <= int(c) <= NET_TRIES:
            return int(c)
    raise Refused("net", "not a key of this period's tries")


def net_output0(net_sat, credit):
    """Section 5, version 5: what every try of a period pays in output 0, and
    the credit reserved for it, from the credit the net payer was told of."""
    reserved = min(credit, net_sat - 1) if net_sat > 0 else 0
    return net_sat - reserved, reserved


def net_step6(paid, net_sat, reserved):
    """Section 5, step 6, as the net payee checks it against its own credit."""
    if paid < max(net_sat - reserved, 1):
        raise Refused("underpaid", "output 0 below net_sat less the credit reserved")
    return max(net_sat - paid, 0)       # the credit used


def read_token_lock(s):
    if len(s) != 142 or s[0] != 0x21 or s[34] != 0xAC or s[35:37] != b"\x4c\x68" or s[141] != 0x75:
        raise Refused("token", "not the 142-byte commitment token")
    p = s[37:141]
    if p[:4] != b"MCH\x03":
        raise Refused("token", "tag or version")
    parse_pub(s[1:34])
    return {"key": s[1:34], "contract_hash": p[4:36], "seq": struct.unpack(">I", p[36:40])[0],
            "usage_root": p[40:72], "summary_hash": p[72:104]}


SETTLEMENT_KEYS = {"interval_sec", "interval_jitter_pct", "lookahead_periods", "max_unsettled_periods",
                   "confirmation_depth", "reconciliation_tolerance_bp", "amount_threshold_sat",
                   "units_threshold", "prepay_cap_sat"}
# Version 5 party limits (section 3.2) and their bounds; min_refund_blocks
# has a lower bound that depends on the contract, checked below.
SETTLEMENT_LIMITS = {"safety_blocks": (1, 144), "min_refund_blocks": (1, 52560), "reanchor_cap_bp": (0, 10000)}
ENFORCEMENT_LIMITS = {"refusal_budget": (1, 1000), "freshness_sec": (1, 3600),
                      "dispute_after_flags": (1, 1000), "header_stale_sec": (7200, 604800)}
TERMS_KIND = re.compile(r"[a-z][a-z0-9_-]{0,31}")


def _contract_v5(c, s, e):
    for d, lims in ((s, SETTLEMENT_LIMITS), (e, ENFORCEMENT_LIMITS)):
        for k, (lo, hi) in lims.items():
            v = d[k]
            if isinstance(v, bool) or not isinstance(v, int) or not lo <= v <= hi:
                raise Refused("field", k)
    if s["min_refund_blocks"] < s["confirmation_depth"] + s["safety_blocks"] + 2:
        raise Refused("field", "min_refund_blocks below confirmation_depth + safety_blocks + 2")
    t = c["terms"]
    if not isinstance(t, list) or len(t) > 16:
        raise Refused("terms", "0 to 16 entries")
    for x in t:
        if not isinstance(x, dict) or set(x) != {"kind", "ref"}:
            raise Refused("terms", "an entry is {kind, ref}")
        if not isinstance(x["kind"], str) or not TERMS_KIND.fullmatch(x["kind"]):
            raise Refused("terms", "kind")
        if not isinstance(x["ref"], str) or not re.fullmatch(r"[0-9a-f]{64}", x["ref"]):
            raise Refused("terms", "ref is not 32 bytes of lowercase hex")
    order = [(x["kind"].encode(), x["ref"]) for x in t]
    if order != sorted(set(order)):
        raise Refused("terms", "not sorted by kind then ref, or an entry twice")


def read_contract(b):
    """Section 3.2: the rules a reader can check from the bytes alone."""
    if len(b) > 32 << 10:
        raise Refused("bounds", "over 32 KiB")
    c = uncanon(b)
    top = {"version", "channel_id", "arrangement", "parties", "pricing", "settlement", "enforcement",
           "segments", "effective_from", "expires_at"}
    if not top <= set(c) <= top | {"terms"}:
        raise Refused("unknown key", "top level")
    a, e, s = c["arrangement"], c["enforcement"], c["settlement"]
    if c["version"] not in (3, 4, 5):
        raise Refused("version", "3, 4 or 5")
    v4only = [k for k in ("stale_windows", "settle_blocks") if k in e]
    if c["version"] == 3 and (v4only or a["discipline"] == "net-settle"):
        raise Refused("version", "a version 3 contract with a version 4 term")
    v5only = [k for k in SETTLEMENT_LIMITS if k in s] + [k for k in ENFORCEMENT_LIMITS if k in e]
    if c["version"] < 5 and (v5only or "terms" in c):
        raise Refused("version", "a version 3 or 4 contract with a version 5 term")
    if c["version"] == 5 and ("terms" not in c or len(v5only) != len(SETTLEMENT_LIMITS) + len(ENFORCEMENT_LIMITS)):
        raise Refused("version", "a version 5 contract without every version 5 term")
    if c["version"] >= 4 and not 1 <= e.get("stale_windows", 0) <= 4:
        raise Refused("field", "stale_windows")
    if "settle_blocks" in e and not 1 <= e["settle_blocks"] <= 144:
        raise Refused("field", "settle_blocks")
    if set(e) - {"lapse_action", "delinquency_action", "dispute_window_sec", "stale_windows", "settle_blocks"} - set(ENFORCEMENT_LIMITS):
        raise Refused("unknown key", "enforcement")
    if set(s) - SETTLEMENT_KEYS - set(SETTLEMENT_LIMITS):
        raise Refused("unknown key", "settlement")
    dw = e.get("dispute_window_sec")
    if isinstance(dw, bool) or not isinstance(dw, int) or not 0 <= dw <= 31622400:
        raise Refused("field", "dispute_window_sec")
    if c["version"] == 5:
        _contract_v5(c, s, e)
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


# ------------------------------------------- document D: leaves, trees, summaries

EMPTY_ROOT = sha256(b"")
COARSE = ("ipv6_multicast", "ipv6_unicast", "ipv4_multicast", "ipv4_unicast", "unparsed")
FLOW5 = {"key": ("dport", "dst", "link", "proto", "sport", "src"),
         "units": ("bytes_ab", "bytes_ba", "packets_ab", "packets_ba"),
         "other": ("first_seen", "last_seen")}
GATEWAY_V1 = {"key": ("dst_class", "policy", "publisher", "topic"),
              "units": ("batches", "bytes", "packets"),
              "other": ("period_end", "period_start")}
LEAF_SCHEMAS = {"flow5-v1": FLOW5, "gateway-v1": GATEWAY_V1}


def _uint(v, bits=64):
    if isinstance(v, bool) or not isinstance(v, int) or not 0 <= v < 1 << bits:
        raise Refused("leaf", "not an unsigned integer of %d bits" % bits)
    return v


def _hex(v, n):
    if not isinstance(v, str) or len(v) != 2 * n or v != v.lower():
        raise Refused("leaf", "not %d bytes of lowercase hex" % n)
    try:
        return bytes.fromhex(v)
    except ValueError:
        raise Refused("leaf", "not hex")


def _time(v):
    if not isinstance(v, str) or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", v):
        raise Refused("leaf", "time is not RFC 3339 UTC with whole seconds")
    try:
        datetime.datetime.strptime(v, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        raise Refused("leaf", "time")
    return v


def _addr_text(a):
    return "::ffff:" + str(a.ipv4_mapped) if a.version == 6 and a.ipv4_mapped else a.compressed


def _addr6(v):
    try:
        if not isinstance(v, str) or not 1 <= len(v) <= 64 or "%" in v:
            raise ValueError
        a = ipaddress.IPv6Address(v)
    except ValueError:
        raise Refused("leaf", "address is not IPv6")
    if _addr_text(a) != v:
        raise Refused("leaf", "address is not in RFC 5952 form")


def _dst_class(v):
    if v in COARSE:
        return
    try:
        if not isinstance(v, str) or not 1 <= len(v.encode()) <= 64:
            raise ValueError
        n = ipaddress.ip_network(v, strict=True)
    except ValueError:
        raise Refused("leaf", "dst_class is neither a class nor a masked prefix")
    if "%s/%d" % (_addr_text(n.network_address), n.prefixlen) != v:
        raise Refused("leaf", "dst_class is not in canonical form")


def read_leaf(b, schema):
    """Section 3.7. Returns the leaf as a dict."""
    if len(b) > 2048:
        raise Refused("bounds", "leaf over 2,048 bytes")
    l = uncanon(b)
    if not isinstance(l, dict) or any(isinstance(v, (dict, list)) for v in l.values()):
        raise Refused("leaf", "not a flat object")
    if l.get("schema") != schema or schema not in LEAF_SCHEMAS:
        raise Refused("schema", "not the contract's leaf schema")
    f = LEAF_SCHEMAS[schema]
    want = set(f["key"]) | set(f["units"]) | {u + "_cumulative" for u in f["units"]} | set(f["other"]) | {"schema"}
    if set(l) != want:
        raise Refused("leaf", "members")
    for u in f["units"]:
        if _uint(l[u]) > _uint(l[u + "_cumulative"]):
            raise Refused("units", "a delta above its cumulative")
    if schema == "flow5-v1":
        _uint(l["dport"], 16), _uint(l["sport"], 16), _uint(l["proto"], 8)
        _addr6(l["src"]), _addr6(l["dst"])
        s = l["link"]
        if not isinstance(s, str) or not 1 <= len(s) <= 128 or any(not 0x21 <= ord(c) <= 0x7e for c in s):
            raise Refused("leaf", "link")
        if _uint(l["first_seen"]) > _uint(l["last_seen"]):
            raise Refused("leaf", "first_seen after last_seen")
        for u in ("bytes", "packets"):
            if l[u + "_ab_cumulative"] + l[u + "_ba_cumulative"] >= 1 << 64:
                raise Refused("units", "the two ways together overflow")
    else:
        parse_pub(_hex(l["publisher"], 33))
        _hex(l["policy"], 32)
        t = l["topic"]
        if not isinstance(t, str) or not 1 <= len(t.encode()) <= 64 or \
                any(ord(c) < 0x20 or 0x7f <= ord(c) < 0xa0 for c in t):
            raise Refused("leaf", "topic")
        _dst_class(l["dst_class"])
        if not _time(l["period_start"]) < _time(l["period_end"]):
            raise Refused("leaf", "period_end is not after period_start")
    return l


def leaf_key(l):
    return canon({k: l[k] for k in LEAF_SCHEMAS[l["schema"]]["key"]})


def leaf_subject(l):
    return l["link"] if l["schema"] == "flow5-v1" else l["publisher"]


def leaf_primary(l):
    """The primary unit's (delta, cumulative)."""
    if l["schema"] == "flow5-v1":
        return l["bytes_ab"] + l["bytes_ba"], l["bytes_ab_cumulative"] + l["bytes_ba_cumulative"]
    return l["bytes"], l["bytes_cumulative"]


def leaf_dims(l):
    """The leaf's cumulative per dimension."""
    if l["schema"] == "flow5-v1":
        return {"egress.bytes": l["bytes_ab_cumulative"] + l["bytes_ba_cumulative"],
                "egress.packets": l["packets_ab_cumulative"] + l["packets_ba_cumulative"]}
    return {"egress." + u: l[u + "_cumulative"] for u in ("batches", "bytes", "packets")}


def usage_tree(leaves, schema):
    """Section 3.8: the leaves in tree order, and the direction's root."""
    if len(leaves) > 65536:
        raise Refused("tree", "over 65,536 leaves")
    keyed = sorted((sha256(leaf_key(read_leaf(b, schema))), b) for b in leaves)
    for i in range(1, len(keyed)):
        if keyed[i][0] == keyed[i - 1][0]:
            raise Refused("tree", "two leaves with one key")
    ordered = [b for _, b in keyed]
    return ordered, tree_root([sha256(b) for b in ordered])


def audit_path(hashes, index):
    """RFC 6962 section 2.1.1 over leaf hashes (each is a tree leaf's data)."""
    if len(hashes) <= 1:
        return []
    k = 1
    while k * 2 < len(hashes):
        k *= 2
    if index < k:
        return audit_path(hashes[:k], index) + [tree_root(hashes[k:])]
    return audit_path(hashes[k:], index - k) + [tree_root(hashes[:k])]


def usage_root(roots):
    """roots: direction name to 32-byte root, one or two of egress, ingress."""
    if not roots or set(roots) - {"egress", "ingress"}:
        raise Refused("tree", "directions")
    return sha256(b"\x02" + b"".join(roots[d] for d in ("egress", "ingress") if d in roots))


def _dim_name(name, direction=None):
    p = name.split(".") if isinstance(name, str) else []
    if len(name.encode()) > 64 or len(p) not in (2, 3) or p[0] not in ("egress", "ingress") or \
            p[1] not in ("bytes", "packets", "txs", "batches") or (direction and p[0] != direction):
        raise Refused("summary", "dimension name")
    if len(p) == 3 and (p[2] == "all" or not re.fullmatch(r"[a-z][a-z0-9_-]{0,31}", p[2])):
        raise Refused("summary", "dimension class")


def _directions(d, members, max_count):
    if not isinstance(d, dict) or not 1 <= len(d) <= 2 or set(d) - {"egress", "ingress"}:
        raise Refused("summary", "directions")
    for name, v in d.items():
        if not isinstance(v, dict) or set(v) != members:
            raise Refused("summary", "direction members")
        if _uint(v["units_delta"]) > _uint(v["units_cumulative"]):
            raise Refused("summary", "units_delta above units_cumulative")
        if _uint(v["leaf_count"]) > max_count:
            raise Refused("summary", "leaf_count")
        _hex(v["leaf_root"], 32)


def read_summary(b):
    """Section 3.9: the committed usage summary."""
    if len(b) > 64 << 10:
        raise Refused("bounds", "summary over 64 KiB")
    s = uncanon(b)
    if not isinstance(s, dict) or set(s) != {"channel_id", "directions", "leaf_schema", "period_end", "period_start",
                                              "rate_schedule_ref", "segment_base", "seq"}:
        raise Refused("summary", "members")
    _hex(s["channel_id"], 32), _hex(s["rate_schedule_ref"], 32)
    if s["leaf_schema"] not in LEAF_SCHEMAS:
        raise Refused("schema", "leaf_schema")
    if _time(s["period_end"]) < _time(s["period_start"]):
        raise Refused("summary", "period_end before period_start")
    if not 1 <= _uint(s["seq"], 32):
        raise Refused("summary", "seq 0")
    _directions(s["directions"], {"dims", "leaf_count", "leaf_root", "units_cumulative", "units_delta"}, 65536)
    for name, v in s["directions"].items():
        if not isinstance(v["dims"], dict) or len(v["dims"]) > 256:
            raise Refused("summary", "dims")
        for dim, n in v["dims"].items():
            _dim_name(dim, name), _uint(n)
        if (v["leaf_count"] == 0) != (v["leaf_root"] == EMPTY_ROOT.hex()):
            raise Refused("summary", "leaf_count against leaf_root")
    sb = s["segment_base"]
    if not isinstance(sb, dict) or set(sb) != {"sat", "units"} or not isinstance(sb["units"], dict) or len(sb["units"]) > 512:
        raise Refused("summary", "segment_base")
    _uint(sb["sat"])
    for dim, n in sb["units"].items():
        _dim_name(dim), _uint(n)
    s["hash"] = sha256(b)
    s["usage_root"] = usage_root({d: bytes.fromhex(v["leaf_root"]) for d, v in s["directions"].items()})
    return s


PAGE_LEAVES, PERIOD_LEAVES = 1024, 65536


def _meter_page(b):
    """Section 3.9: one METER_SUMMARY message, a whole summary or one page,
    without the contract."""
    if len(b) > (1 << 20) - (16 << 10):
        raise Refused("bounds", "meter summary over the bound")
    m = uncanon(b)
    must = {"channel_id", "directions", "leaf_schema", "leaves", "period_end", "period_start", "seq"}
    if not isinstance(m, dict) or not must <= set(m) or set(m) - must - {"off_channel", "page", "pages"}:
        raise Refused("summary", "members")
    _hex(m["channel_id"], 32)
    if m["leaf_schema"] not in LEAF_SCHEMAS:
        raise Refused("schema", "leaf_schema")
    if not 1 <= _uint(m["seq"]):
        raise Refused("summary", "seq 0")
    if not _time(m["period_start"]) < _time(m["period_end"]):
        raise Refused("summary", "period_end is not after period_start")
    if not isinstance(m["leaves"], list) or len(m["leaves"]) > PAGE_LEAVES:
        raise Refused("summary", "leaves")
    if ("page" in m) != ("pages" in m):
        raise Refused("summary", "page without pages")
    if "pages" in m:
        if not 2 <= _uint(m["pages"]) <= PERIOD_LEAVES // PAGE_LEAVES or not 1 <= _uint(m["page"]) <= m["pages"]:
            raise Refused("summary", "page or pages out of range")
        if m["page"] < m["pages"] and len(m["leaves"]) != PAGE_LEAVES:
            raise Refused("summary", "a page before the last that is not full")
        if m["page"] == m["pages"] and not m["leaves"]:
            raise Refused("summary", "an empty last page: pages is not the least")
        if m["page"] > 1 and "off_channel" in m:
            raise Refused("summary", "off_channel after page 1")
    off = m.get("off_channel")
    if off is not None:
        if not isinstance(off, list) or not 1 <= len(off) <= 1024:
            raise Refused("summary", "off_channel")
        last = None
        for o in off:
            if not isinstance(o, dict) or set(o) != {"period", "subject"} or not isinstance(o["subject"], str):
                raise Refused("summary", "off_channel mark")
            if not 1 <= len(o["subject"].encode()) <= 256:
                raise Refused("summary", "off_channel subject")
            if not (1 <= _uint(o["period"]) <= m["seq"] and o["period"] + 64 > m["seq"]):
                raise Refused("summary", "off_channel period")
            k = (o["period"], o["subject"].encode())
            if last is not None and last >= k:
                raise Refused("summary", "off_channel is not sorted and unique")
            last = k
    _directions(m["directions"], {"leaf_count", "leaf_root", "units_cumulative", "units_delta"}, PERIOD_LEAVES)
    if sum(v["leaf_count"] for v in m["directions"].values()) > PERIOD_LEAVES:
        raise Refused("summary", "leaf_count over all directions above 65,536")
    return m


def read_meter_summary(b, contract=None):
    """Section 3.9: a METER_SUMMARY of one page. With the contract, the
    leaves are checked too. A page of a paged summary is read with
    read_meter_pages."""
    m = _meter_page(b)
    if contract is None:
        return m
    if "pages" in m:
        raise Refused("summary", "one page of several")
    if contract.get("version") != 5 and sum(v["leaf_count"] for v in m["directions"].values()) > PAGE_LEAVES:
        raise Refused("summary", "leaf_count above 1,024 under a version 3 or 4 contract")
    return _meter_whole(m, contract)


def read_meter_pages(pages, contract):
    """Section 3.9: every page of one party's summary of a period, joined in
    page order and read as one METER_SUMMARY."""
    if contract.get("version") != 5:
        raise Refused("summary", "pages under a version 3 or 4 contract")
    held, first = {}, None
    for b in pages:                      # in the order they arrived
        m = _meter_page(b)
        if "pages" not in m:
            raise Refused("summary", "an unpaged summary and pages for one period")
        if m["page"] in held:
            if held[m["page"]][0] != b:
                raise Refused("summary", "a page that differs from the copy held")
            continue                     # the same body again: ignored
        held[m["page"]] = (b, m)
        first = first or m
    if first is None:
        raise Refused("summary", "not a paged summary")
    shared = ("channel_id", "leaf_schema", "seq", "period_start", "period_end", "pages", "directions")
    ms = [held[k][1] for k in sorted(held)]
    if any(tuple(m[k] for k in shared) != tuple(first[k] for k in shared) for m in ms):
        raise Refused("summary", "pages that differ in a shared member")
    if sorted(held) != list(range(1, first["pages"] + 1)):
        raise Refused("summary", "not every page")
    whole = dict(ms[0])
    del whole["page"], whole["pages"]
    whole["leaves"] = [l for m in ms for l in m["leaves"]]
    if len(whole["leaves"]) <= PAGE_LEAVES:
        raise Refused("summary", "pages for a period that fits one")
    return _meter_whole(whole, contract)


def _meter_whole(m, contract):
    a = contract["arrangement"]
    if m["channel_id"] != contract["channel_id"] or m["leaf_schema"] != a["leaf_schema"] or \
            sorted(m["directions"]) != a["metered_directions"]:
        raise Refused("summary", "not the contract's channel, schema or directions")
    start = calendar.timegm(time.strptime(contract["effective_from"], "%Y-%m-%dT%H:%M:%SZ")) + \
        (m["seq"] - 1) * contract["settlement"]["interval_sec"]
    fmt = lambda t: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))
    if (m["period_start"], m["period_end"]) != (fmt(start), fmt(start + contract["settlement"]["interval_sec"])):
        raise Refused("summary", "not period seq's bounds")
    raw = [canon(l) for l in m["leaves"]]
    for l in m["leaves"]:
        read_leaf(canon(l), m["leaf_schema"])
        if leaf_subject(l) not in a["subjects"]:
            raise Refused("summary", "a leaf of another subject")
        if "period_start" in l and (l["period_start"], l["period_end"]) != (m["period_start"], m["period_end"]):
            raise Refused("summary", "a leaf of another period")
    # both public schemas meter egress only. Where D 3.9 marks the sender
    # inconsistent (root, count, totals or order not the leaves'), this
    # reference reader refuses: refusal is its way of flagging, not the rule.
    order, root = usage_tree(raw, m["leaf_schema"])
    e = m["directions"].get("egress")
    if e is None or len(m["directions"]) != 1 or (e["leaf_count"], e["leaf_root"]) != (len(raw), root.hex()):
        raise Refused("summary", "the declared root or count is not the leaves'")
    if (e["units_delta"], e["units_cumulative"]) != (sum(leaf_primary(l)[0] for l in m["leaves"]),
                                                     sum(leaf_primary(l)[1] for l in m["leaves"])):
        raise Refused("summary", "the declared totals are not the leaves'")
    if raw != order:
        raise Refused("summary", "the leaves are not in tree order")
    return m


def settle_leaf(payer, payee, settled, period=None):
    """Section 4.3: the reconciled leaf of a key both sides report. settled
    maps each unit to its last settled cumulative (absent: 0)."""
    f = LEAF_SCHEMAS[payer["schema"]]
    if leaf_key(payer) != leaf_key(payee):
        raise ValueError("two keys")
    out = dict(payer)
    for u in f["units"]:
        before = settled.get(u, 0)
        cum = max(before, min(payer[u + "_cumulative"], payee[u + "_cumulative"]))
        out[u], out[u + "_cumulative"] = cum - before, cum
    if payer["schema"] == "flow5-v1":
        out["first_seen"] = min(payer["first_seen"], payee["first_seen"])
        out["last_seen"] = max(payer["last_seen"], payee["last_seen"])
    else:
        out["period_start"], out["period_end"] = period
    return out


def read_usage_proof(b, root, schema):
    """Section 3.8: a disclosure proof against a usage root."""
    if len(b) > 2048 + 4096:
        raise Refused("bounds", "proof over the bound")
    p = uncanon(b)
    if not isinstance(p, dict) or set(p) != {"count", "direction", "index", "leaf", "others", "path"}:
        raise Refused("proof", "members")
    if p["direction"] not in ("egress", "ingress") or not isinstance(p["path"], list) or len(p["path"]) > 16 or \
            not isinstance(p["others"], dict) or len(p["others"]) > 1:
        raise Refused("proof", "direction, path or others")
    l = read_leaf(canon(p["leaf"]), schema)
    if p["direction"] != "egress":
        raise Refused("proof", "the leaf's direction")
    try:
        tree = audit_root(sha256(b"\x00" + sha256(canon(p["leaf"]))), _uint(p["index"]), _uint(p["count"]), [_hex(x, 32) for x in p["path"]])
    except Refused as e:
        raise Refused("proof", e.args[1])
    roots = {p["direction"]: tree}
    for d, x in p["others"].items():
        if d == p["direction"] or d not in ("egress", "ingress"):
            raise Refused("proof", "other direction")
        roots[d] = _hex(x, 32)
    if usage_root(roots) != root:
        raise Refused("proof", "not the usage root")
    return l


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


# ------------------------------------------------- document A: Internet Postage

CARRIER_LOCKTIME = 4102444800
TOPIC_INTEREST = "topic interest"
TI_TAG = b"ti\x02"
ATOMIC = b"\x01\x01\x01\x01"
MAX_PROOF = 1 << 20


def stamp_lock(key, tag):
    """Section 2: <key> OP_CHECKSIG <tag> OP_DROP."""
    return push(key) + b"\xac" + push(tag) + b"\x75"


def read_stamp_lock(s):
    """(key, tag), or None when the script is not a stamp in canonical form."""
    try:
        ops = read_pushes(s)
    except (Refused, IndexError, struct.error):
        return None
    if (len(ops) == 4 and isinstance(ops[0], bytes) and len(ops[0]) == 33 and ops[1] == 0xAC
            and isinstance(ops[2], bytes) and ops[3] == 0x75 and s == stamp_lock(ops[0], ops[2])):
        return ops[0], ops[2]
    return None


def record_lock(key, payload, sig):
    """Section 3: <key> OP_CHECKSIG <payload> <signature> OP_2DROP."""
    return push(key) + b"\xac" + push(payload) + push(sig) + b"\x6d"


def read_record_lock(s):
    """(key, payload, signature), or None when not a record in canonical form."""
    try:
        ops = read_pushes(s)
    except (Refused, IndexError, struct.error):
        return None
    if (len(ops) == 5 and isinstance(ops[0], bytes) and len(ops[0]) == 33 and ops[1] == 0xAC
            and isinstance(ops[2], bytes) and isinstance(ops[3], bytes) and ops[4] == 0x6D
            and s == record_lock(ops[0], ops[2], ops[3])):
        return ops[0], ops[2], ops[3]
    return None


def _bump_at(b, at):
    """One BRC-74 path starting at b[at]: (height, levels, end)."""
    height, at = read_varint(b, at)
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
                    raise IndexError
                level[off] = b[at:at + 32]
                at += 32
        levels.append(level)
    return height, levels, at


def bump_bytes(height, levels):
    """levels: a list of lists of (offset, flags, hash or None)."""
    b = varint(height) + bytes([len(levels)])
    for level in levels:
        b += varint(len(level))
        for off, flags, h in level:
            b += varint(off) + bytes([flags]) + (h or b"")
    return b


def _tx_end(b, at):
    start = at
    at += 4
    n, at = read_varint(b, at)
    for _ in range(n):
        ln, at = read_varint(b, at + 36)
        at += ln + 4
    n, at = read_varint(b, at)
    for _ in range(n):
        ln, at = read_varint(b, at + 8)
        at += ln
    at += 4
    if at > len(b):
        raise IndexError
    return b[start:at], at


def atomic_beef(subject_txid, bumps, txs):
    """Atomic BEEF (BRC-95) around BEEF version 2 (BRC-96). txs: (raw, bump
    index or None), parents first."""
    b = ATOMIC + subject_txid + b"\x02\x00\xbe\xef" + varint(len(bumps)) + b"".join(bumps) + varint(len(txs))
    for raw, idx in txs:
        b += (b"\x00" if idx is None else b"\x01" + varint(idx)) + raw
    return b


def read_atomic_beef(b):
    """(subject txid, [(height, levels)], [(raw tx, bump index or None)]).
    Refuses REFUSED-DECODE."""
    try:
        if b[:4] != ATOMIC or len(b) < 40:
            raise Refused("REFUSED-DECODE", "not Atomic BEEF")
        subject, ver, at = b[4:36], b[36:40], 40
        if ver not in (b"\x01\x00\xbe\xef", b"\x02\x00\xbe\xef"):
            raise Refused("REFUSED-DECODE", "not BEEF")
        n, at = read_varint(b, at)
        bumps = []
        for _ in range(n):
            h, lv, at = _bump_at(b, at)
            bumps.append((h, lv))
        n, at = read_varint(b, at)
        txs = []
        for _ in range(n):
            if ver[0] == 2:
                fmt = b[at]
                at += 1
                idx = None
                if fmt == 1:
                    idx, at = read_varint(b, at)
                elif fmt != 0:
                    raise Refused("REFUSED-DECODE", "a transaction given by its id only")
                raw, at = _tx_end(b, at)
            else:
                raw, at = _tx_end(b, at)
                has = b[at]
                at += 1
                idx = None
                if has == 1:
                    idx, at = read_varint(b, at)
                elif has != 0:
                    raise Refused("REFUSED-DECODE", "BEEF")
            if idx is not None and idx >= len(bumps):
                raise Refused("REFUSED-DECODE", "a path index past the paths")
            txs.append((raw, idx))
        if at != len(b):
            raise Refused("REFUSED-DECODE", "bytes after the BEEF")
    except (IndexError, KeyError, struct.error):
        raise Refused("REFUSED-DECODE", "cut short")
    return subject, bumps, txs


class Profile:
    """What makes a stamp an application's (section 7)."""

    def __init__(self, level, protocol, record_key_id, tag, classify, layout, identity_of,
                 stamp_key_id, made_out=False, at_least=False, shape=None):
        self.level, self.protocol, self.record_key_id, self.tag = level, protocol, record_key_id, tag
        self.classify, self.layout, self.identity_of = classify, layout, identity_of
        self.stamp_key_id = stamp_key_id      # payload -> key id text
        self.made_out = made_out              # the profile's stamps are always made out to a door
        self.at_least = at_least              # the older "at least" rule; informative vectors only
        self.shape = shape                    # payload -> refuses a record of the profile in another version or length


def _key_ok(b):
    try:
        parse_pub(b)
    except Refused:
        raise Refused("REFUSED-DECODE", "a key that is not a point on the curve")


def _fixed_layout(magic, size, keys, extra=None):
    def layout(p):
        if len(p) != size or p[:4] != magic:
            raise Refused("REFUSED-DECODE", "payload version or length")
        for off in keys:
            _key_ok(p[off:off + 33])
        if extra:
            extra(p)
    return layout


def _shape(magic, size):
    def shape(p):
        if p[:4] != magic or len(p) != size:
            raise Refused("REFUSED-DECODE", "the profile's record in another version or length")
    return shape


INTEREST = Profile(2, TOPIC_INTEREST, "record", TI_TAG, lambda p: p[:3] == b"tir",
                   _fixed_layout(b"tir\x01", 122, (36, 69)), lambda p: p[36:69],
                   lambda p: p[102:118].hex(), made_out=True, shape=_shape(b"tir\x01", 122))
HOST = Profile(2, TOPIC_INTEREST, "host", TI_TAG, lambda p: p[:3] == b"tih",
               _fixed_layout(b"tih\x01", 89, (36,)), lambda p: p[36:69],
               lambda p: p[69:85].hex(), shape=_shape(b"tih\x01", 89))
OWNER_PROFILE = Profile(2, TOPIC_INTEREST, "owner", TI_TAG, lambda p: p[:3] == b"tio",
                        _fixed_layout(b"tio\x01", 73, (40,)), lambda p: p[40:73], None, shape=_shape(b"tio\x01", 73))


def _is_batch(p):
    try:
        m = uncbor(p)
    except Refused:
        return False
    return isinstance(m, dict) and isinstance(m.get(0), bytes) and m[0][:3] == b"gwr"


def _batch_layout(p):
    try:
        read_batch_record(p)
    except Refused as e:
        raise Refused("REFUSED-DECODE", "the batch record: %s" % (e.args[1] if len(e.args) > 1 else e.args[0]))


# Document E section 3.1: the gateway's profile. The stamp is open.
GATEWAY = Profile(1, "ip gateway", "batch", b"gw\x01", _is_batch, _batch_layout,
                  lambda p: uncbor(p)[1], lambda p: uncbor(p)[4].hex(), shape=_batch_layout)


def interest_payload(topic, identity, door, sheet_key_id, not_after):
    return b"tir\x01" + topic + identity + door + sheet_key_id + struct.pack(">I", not_after)


def host_payload(topic, identity, sheet_key_id, not_after):
    return b"tih\x01" + topic + identity + sheet_key_id + struct.pack(">I", not_after)


def owner_payload(sheet_txid, n, identity):
    return b"tio\x01" + sheet_txid + struct.pack(">I", n) + identity


def provable_topic(name):
    """Section 7.3: (sheet txid as displayed, n, TopicID). Refuses any other spelling."""
    import re
    m = re.fullmatch(r"tm_pt_([0-9a-f]{64})_(0|[1-9][0-9]{0,9})", name)
    if not m or int(m.group(2)) > 0xFFFFFFFF:
        raise Refused("name", "not a provable topic name")
    return m.group(1), int(m.group(2)), sha256(name.encode())


def provable_name(sheet_txid_hashed, n):
    return "tm_pt_%s_%d" % (sheet_txid_hashed[::-1].hex(), n)


def stamp_pub(profile, identity, key_id, counterparty_priv=ANYONE):
    return child_pub(identity, counterparty_priv, invoice(profile.level, profile.protocol, key_id))


def build_carrier(profile, identity_priv, payload, sheet_txid, vout, stamp_script, value,
                  stamp_priv, record_key_id=None, locktime=CARRIER_LOCKTIME, sequence=0,
                  signed_bytes=None, high_s=False):
    """A carrier (section 3) on one stamp. stamp_priv is the stamp's private
    key. The last four arguments build carriers a door refuses."""
    anyone = pub_of(ANYONE)
    rec_priv = child_priv(identity_priv, anyone,
                          invoice(profile.level, profile.protocol, record_key_id or profile.record_key_id))
    rec_sig = sign(rec_priv, payload if signed_bytes is None else signed_bytes)
    out = [(value, record_lock(pub_of(rec_priv), payload, rec_sig))]
    ins = [(sheet_txid, vout, b"", sequence)]
    digest = sighash_all_forkid(1, ins, out, locktime, 0, stamp_script, value)
    sig = sign_digest(stamp_priv, digest)
    if high_s:
        r, s_ = parse_der(sig)
        body = _der_int(r) + _der_int(N - s_)
        sig = b"\x30" + bytes([len(body)]) + body
    return tx_bytes(1, [(sheet_txid, vout, push(sig + b"\x41"), sequence)], out, locktime)


def stamp_priv(profile, identity_priv, key_id, counterparty_pub=None):
    """The minter's own key for a stamp (section 2)."""
    return child_priv(identity_priv, counterparty_pub or pub_of(ANYONE),
                      invoice(profile.level, profile.protocol, key_id))


def block_paths(txids):
    """A made-up block of these transactions: (root, [path levels for each])."""
    assert len(txids) & (len(txids) - 1) == 0 and len(txids) > 1
    rows = [list(txids)]
    while len(rows[-1]) > 1:
        r = rows[-1]
        rows.append([hash256(r[i] + r[i + 1]) for i in range(0, len(r), 2)])
    paths = []
    for i in range(len(txids)):
        levels = [sorted([(i, 2, txids[i]), (i ^ 1, 0, txids[i ^ 1])])]
        for h in range(1, len(rows) - 1):
            j = (i >> h) ^ 1
            levels.append([(j, 0, rows[h][j])])
        paths.append(levels)
    return rows[-1][0], paths


def _carrier_shape(raw, profile, sheet_txid, sheet):
    """Step 1 on the carrier against its sheet: (tx, stamp output, payload, record)."""
    try:
        tx = read_tx(raw)
    except (Refused, IndexError, struct.error):
        raise Refused("REFUSED-DECODE", "the carrier does not parse")
    if len(tx["ins"]) != 1 or len(tx["outs"]) != 1:
        raise Refused("REFUSED-DECODE", "not one input and one output")
    txid, vout, _, _ = tx["ins"][0]
    if txid != sheet_txid or vout >= len(sheet["outs"]):
        raise Refused("REFUSED-DECODE", "spends an output the sheet does not have")
    spent = sheet["outs"][vout]
    if tx["outs"][0][0] != spent[0]:
        raise Refused("REFUSED-DECODE", "the fee is not zero")
    rec = read_record_lock(tx["outs"][0][1])
    if rec is None or not profile.classify(rec[1]):
        raise Refused("REFUSED-DECODE", "no record of the profile")
    if profile.shape is not None:
        profile.shape(rec[1])       # the profile's version and length belong to step 1
    return tx, spent, rec


def _canonical_unlock(u):
    """Section 3: one push of 1 to 75 bytes, strict DER, low S, then 0x41."""
    if not u or not 1 <= u[0] <= 75 or len(u) != 1 + u[0] or u[-1] != 0x41:
        raise Refused("REFUSED-UNLOCKING", "not one canonical signature")
    try:
        parse_der(u[1:-1])
    except Refused:
        raise Refused("REFUSED-UNLOCKING", "not one canonical signature")
    return u[1:-1]


def _steps_2_to_7(raw, tx, spent, rec, profile, policy, door_priv, sheet_txid, height):
    key, payload, sig = rec
    _, vout, unlock, seq = tx["ins"][0]
    if profile.at_least:
        if tx["locktime"] < CARRIER_LOCKTIME or seq == 0xFFFFFFFF:
            raise Refused("REFUSED-MINEABLE", "could be mined")
    elif tx["locktime"] != CARRIER_LOCKTIME or seq != 0:
        raise Refused("REFUSED-MINEABLE", "could be mined")
    stamp_sig = _canonical_unlock(unlock)
    profile.layout(payload)                                                    # step 4
    identity = profile.identity_of(payload)                                    # step 5
    _key_ok(identity)
    if key != child_pub(identity, ANYONE, invoice(profile.level, profile.protocol, profile.record_key_id)):
        raise Refused("REFUSED-KEY-DERIVE", "the record's key")
    try:
        verify_digest(key, sha256(payload), sig, low_s=False)
    except Refused:
        raise Refused("REFUSED-SIG", "the record's signature")
    st = read_stamp_lock(spent[1])                                             # step 6
    if st is None or st[1] != profile.tag:
        raise Refused("REFUSED-DECODE", "the spent output is not a stamp of the profile")
    made_out = False
    if profile.stamp_key_id is not None:
        kid = profile.stamp_key_id(payload)
        if policy.get("to") or profile.made_out:
            if door_priv is None or st[0] != stamp_pub(profile, identity, kid, door_priv):
                raise Refused("REFUSED-UNBOUND", "the stamp is not made out to this door")
            made_out = True
        elif st[0] != stamp_pub(profile, identity, kid):
            raise Refused("REFUSED-KEY-DERIVE", "the stamp's key")
    carrier_id = hash256(raw)
    seen = policy.get("seen")
    other = False
    if profile.stamp_key_id is not None:                                       # step 7
        if spent[0] < policy.get("minValue", 0):
            raise Refused("REFUSED-VALUE", "under the floor")
        if seen is not None:
            if height < seen.get("floor", 0):
                raise Refused("REFUSED-STALE", "below the record's floor")
            for e in seen.get("entries", ()):
                if e["sheetTxid"] == sheet_txid[::-1].hex() and e["vout"] == vout:
                    if e["carrier"] == carrier_id[::-1].hex():
                        raise Refused("REFUSED-REPLAY", "used here before")
                    other = True
    return {"identity": identity, "payload": payload, "vout": vout, "value": spent[0], "made_out": made_out,
            "carrier": carrier_id, "stamp_key": st[0], "stamp_sig": stamp_sig, "other": other}


def _script_check(tx, spent, r):
    digest = sighash_all_forkid(tx["version"], tx["ins"], tx["outs"], tx["locktime"], 0, spent[1], spent[0])
    try:
        verify_digest(r["stamp_key"], digest, r["stamp_sig"])
    except Refused:
        raise Refused("REFUSED-SIG", "the input does not satisfy the stamp")


def _sheet_root(raw_sheet, bump, header_at):
    height, levels = bump
    if len(raw_sheet) == 64:
        raise Refused("REFUSED-BUMP", "a 64-byte transaction")
    try:
        root = bump_root(levels, hash256(raw_sheet))
    except Refused:
        raise Refused("REFUSED-BUMP", "the path does not lead from the sheet")
    if header_at(height) != root:
        raise Refused("REFUSED-BUMP", "no header holds this root at that height")
    return height


def _depth(policy, height, tip):
    if "maxAge" in policy and tip - height > policy["maxAge"]:
        raise Refused("REFUSED-STALE", "older than the door allows")
    if "minConf" in policy and tip - height + 1 < policy["minConf"]:
        raise Refused("REFUSED-STALE", "not deep enough")


def _proof_parts(proof):
    if len(proof) > MAX_PROOF:
        raise Refused("REFUSED-DECODE", "larger than the bound")
    return read_atomic_beef(proof)


def _parse_tx(raw, what):
    try:
        return read_tx(raw)
    except (Refused, IndexError, struct.error):
        raise Refused("REFUSED-DECODE", "the %s does not parse" % what)


def _proof_step_1(proof):
    """Section 5 step 1, in its own order: (carrier raw, tx, sheet txid, sheet raw, sheet tx, path)."""
    subject, bumps, txs = _proof_parts(proof)
    by_id = {hash256(raw): (raw, idx) for raw, idx in txs}
    if subject not in by_id:
        raise Refused("REFUSED-DECODE", "the subject is not in the proof")
    raw, c_idx = by_id[subject]
    tx = _parse_tx(raw, "carrier")
    if c_idx is not None:
        raise Refused("REFUSED-BUMP", "a carrier with a Merkle path")
    if len(tx["ins"]) != 1 or len(tx["outs"]) != 1:
        raise Refused("REFUSED-DECODE", "not one input and one output")
    sheet_txid = tx["ins"][0][0]
    if sheet_txid not in by_id:
        raise Refused("REFUSED-BUMP", "the sheet is not in the proof")
    raw_sheet, s_idx = by_id[sheet_txid]
    if s_idx is None:
        raise Refused("REFUSED-BUMP", "the sheet has no path of its own")
    if len(txs) != 2 or len(bumps) != 1:
        raise Refused("REFUSED-DECODE", "not two transactions and one path")
    return raw, sheet_txid, raw_sheet, _parse_tx(raw_sheet, "sheet"), bumps[0]


def check_stamp_proof(proof, profile, policy, header_at, tip, door_priv=None):
    """Section 5, steps 1 to 10, in order. Returns the stamp; refuses with the code."""
    raw, sheet_txid, raw_sheet, sheet, bump = _proof_step_1(proof)
    tx, spent, rec = _carrier_shape(raw, profile, sheet_txid, sheet)
    height = bump[0]
    r = _steps_2_to_7(raw, tx, spent, rec, profile, policy, door_priv, sheet_txid, height)
    _script_check(tx, spent, r)                                                # step 8
    _sheet_root(raw_sheet, bump, header_at)
    if r["other"]:
        raise Refused("REFUSED-FORK", "another carrier on a stamp used here")
    _depth(policy, height, tip)                                                # step 9
    sp = policy.get("spends")                                                  # step 10
    if sp is not None and sp.get("spender") and sp["spender"] != r["carrier"][::-1].hex():
        raise Refused("REFUSED-RETRACTED", "the stamp is spent")
    r.update(sheet=sheet_txid, height=height)
    return r


def check_sheet_object(proof, profile, policy, header_at, tip):
    """Section 4: a sheet alone with its own path. Returns (sheet, height, stamps at or above the floor)."""
    subject, bumps, txs = _proof_parts(proof)
    by_id = {hash256(raw): (raw, idx) for raw, idx in txs}
    if subject not in by_id:
        raise Refused("REFUSED-DECODE", "the subject is not in the proof")
    raw_sheet, idx = by_id[subject]
    if idx is None:
        raise Refused("REFUSED-BUMP", "the sheet has no path of its own")
    if len(txs) != 1 or len(bumps) != 1:
        raise Refused("REFUSED-DECODE", "not one transaction and one path")
    sheet = _parse_tx(raw_sheet, "sheet")
    stamps = [i for i, (_, lock) in enumerate(sheet["outs"])
              if (read_stamp_lock(lock) or (None, None))[1] == profile.tag]
    if not stamps:
        raise Refused("REFUSED-DECODE", "no stamp of the profile")
    good = [i for i in stamps if sheet["outs"][i][0] >= policy.get("minValue", 0)]
    if not good:
        raise Refused("REFUSED-VALUE", "every stamp is under the floor")
    height = bumps[0][0]
    if "seen" in policy and height < policy["seen"].get("floor", 0):
        raise Refused("REFUSED-STALE", "below the record's floor")
    _sheet_root(raw_sheet, bumps[0], header_at)
    _depth(policy, height, tip)
    return {"txid": subject, "tx": sheet, "height": height, "stamps": good}


def check_carrier_on_sheet(raw, held, profile, policy, tip, door_priv=None):
    """Section 4: a carrier alone, against a sheet the door holds. No root lookup."""
    tx, spent, rec = _carrier_shape(raw, profile, held["txid"], held["tx"])
    r = _steps_2_to_7(raw, tx, spent, rec, profile, policy, door_priv, held["txid"], held["height"])
    _script_check(tx, spent, r)
    if r["other"]:
        raise Refused("REFUSED-FORK", "another carrier on a stamp used here")
    _depth(policy, held["height"], tip)
    sp = policy.get("spends")
    if sp is not None and sp.get("spender") and sp["spender"] != r["carrier"][::-1].hex():
        raise Refused("REFUSED-RETRACTED", "the stamp is spent")
    r.update(sheet=held["txid"], height=held["height"])
    return r


def check_ownership(proof, header_at, want=None):
    """Section 7.3, steps 1 to 6. Returns the topic."""
    raw, sheet_txid, raw_sheet, sheet, bump = _proof_step_1(proof)
    bumps = [bump]
    tx, spent, rec = _carrier_shape(raw, OWNER_PROFILE, sheet_txid, sheet)
    r = _steps_2_to_7(raw, tx, spent, rec, OWNER_PROFILE, {}, None, sheet_txid, bumps[0][0])
    p = r["payload"]
    n = struct.unpack(">I", p[36:40])[0]
    name = provable_name(p[4:36], n)
    topic = sha256(name.encode())
    if p[4:36] != sheet_txid or (want is not None and want != topic):
        raise Refused("REFUSED-TOPIC", "another sheet or another topic")
    _script_check(tx, spent, r)
    _sheet_root(raw_sheet, bumps[0], header_at)
    return {"name": name, "topic": topic, "sheet": sheet_txid, "n": n, "height": bumps[0][0],
            "owner": r["identity"], "carrier": r["carrier"]}


# ------------------------------------------- document A: sizes, section 8

PAYLOAD_LEN = {b"tir": 122, b"tih": 89, b"tio": 73}


def carrier_size_range(payload_len):
    """Section 3, table by profile: one input signature of 71 or 72 bytes
    (the sighash byte counted) and a record signature of 70 to 72 bytes."""
    pay_push = payload_len + (1 if payload_len <= 75 else 2)
    script = 34 + 1 + pay_push + 1 + 1  # key push, CHECKSIG, payload, sig push opcode, 2DROP
    fixed_part = 4 + 1 + 36 + 1 + 1 + 4 + 1 + 8 + 1 + 4  # version .. lock time
    return fixed_part + 71 + script + 70, fixed_part + 72 + script + 72


TERMS_LEN = 59


def terms(door, accepts, requires, flags, floor, period, max_age, max_object, lane_port, version=1):
    """Section 8.2."""
    return (bytes([version]) + door + bytes([accepts, requires, flags]) + struct.pack(">QIIIH", floor, period,
                                                                                         max_age, max_object, lane_port))


def read_terms(b):
    """Section 8.2: any version of 1 or more, at least 59 bytes, later bytes
    and unknown flag bits ignored."""
    if len(b) < TERMS_LEN:
        raise Refused("length", "terms shorter than 59 bytes")
    if b[0] < 1:
        raise Refused("version", "terms version 0")
    floor, period, max_age, max_object, lane = struct.unpack(">QIIIH", b[37:59])
    return {"version": b[0], "door": b[1:34], "accepts": b[34], "requires": b[35],
            "made_out": bool(b[36] & 1), "owned": bool(b[36] & 2), "floor": floor, "period": period,
            "max_age": max_age, "max_object": max_object, "lane_port": lane}


PROOF_HEADER = 40  # the BRC-223 header before a PROOF piece


def proof_piece(kind, total, offset, whole_hash, piece):
    """Section 8.1: the bytes from offset 40 of a PROOF message (the piece; no extensions)."""
    return bytes([kind]) + bytes(3) + struct.pack(">II", total, offset) + whole_hash + struct.pack(">H", len(piece)) + piece


def read_proof_piece(b):
    """Section 8.1, the piece from offset 40. Returns the fields; the
    extensions after the piece are left to BRC-223."""
    if len(b) < 46:
        raise Refused("length", "short PROOF piece")
    total, offset = struct.unpack(">II", b[4:12])
    plen = struct.unpack(">H", b[44:46])[0]
    if len(b) < 46 + plen:
        raise Refused("length", "piece runs past the message")
    return {"kind": b[0], "reserved": b[1:4], "total": total, "offset": offset, "hash": b[12:44],
            "piece": b[46:46 + plen], "rest": b[46 + plen:]}


PROOF_KINDS_TAKEN = (1, 5)


def assemble_proof(pieces, max_object, kinds=PROOF_KINDS_TAKEN):
    """Section 8.1: pieces in any order, judged Total, then Hash, then the
    kind. Returns (status, object or None); status None means not whole yet."""
    kind = total = h = None
    buf, have = None, set()
    for p in pieces:
        q = read_proof_piece(p)  # Reserved is ignored
        if q["total"] == 0 or q["total"] > max_object:
            return 0x09, None
        if q["offset"] + len(q["piece"]) > q["total"]:
            return 0x09, None
        if buf is None or (q["kind"], q["total"], q["hash"]) != (kind, total, h):
            # another object starts; the unfinished one is dropped
            kind, total, h = q["kind"], q["total"], q["hash"]
            buf, have = bytearray(total), set()
        buf[q["offset"]:q["offset"] + len(q["piece"])] = q["piece"]
        have.update(range(q["offset"], q["offset"] + len(q["piece"])))
    if len(have) < total:
        return None, None
    if sha256(bytes(buf)) != h:
        return 0x09, None
    if kind not in kinds:
        return 0x05, None
    return 0x00, bytes(buf)


def proof_extension_status(value, channel_source=False):
    """Section 8.3, what the shape alone decides: 0x05 empty or a kind not
    taken, 0x09 a channel id that is not 32 bytes (at every door, before
    the kind); None goes on to the kind's own check."""
    if not value:
        return 0x05
    if value[0] == 1:
        return None
    if value[0] == 2:
        if len(value) != 33:
            return 0x09  # shape before kind
        return None if channel_source else 0x05
    return 0x05


def evidence(entries):
    """Section 8.4."""
    return b"".join(bytes([k]) + struct.pack(">H", len(v)) + v for k, v in entries)


def read_evidence(b):
    """Section 8.4: a list of (kind, value), or None when the value does
    not parse (it is skipped, not refused)."""
    out, at = [], 0
    if not b:
        return None
    while at < len(b):
        if at + 3 > len(b):
            return None
        n = struct.unpack(">H", b[at + 1:at + 3])[0]
        if n == 0 or at + 3 + n > len(b):
            return None
        out.append((b[at], b[at + 3:at + 3 + n]))
        at += 3 + n
    return out


# ---------------------------------------- document T: link frames (section 2)

MAX_FRAME = (1 << 20) + (64 << 10) + 1
T_KINDS = {1: "sheet", 2: "carrier", 3: "send me this sheet"}


def frame(kind, obj):
    """Section 2: a 4-byte big-endian length of the kind byte and the object."""
    return struct.pack(">I", 1 + len(obj)) + bytes([kind]) + obj


def read_frames(stream, kinds=(1, 2, 3)):
    """Section 2: the frames of a stream, in order. A length outside 1 to
    MAX_FRAME ends the stream (Refused "length"); a frame of a kind this
    station does not use is skipped and counted. Returns (frames, skipped,
    rest), rest being the bytes of an unfinished frame."""
    out, skipped, at = [], 0, 0
    while len(stream) - at >= 4:
        n = struct.unpack(">I", stream[at:at + 4])[0]
        if n < 1 or n > MAX_FRAME:
            raise Refused("length", "frame length %d" % n)
        if len(stream) - at - 4 < n:
            break
        k, obj = stream[at + 4], stream[at + 5:at + 4 + n]
        if k in kinds:
            out.append((k, obj))
        else:
            skipped += 1
        at += 4 + n
    return out, skipped, stream[at:]


def page_vector_leaf(i, publisher, topic, policy, start, end, less=0):
    """The i-th gateway-v1 leaf of the page vectors (d-usage-pages.json): a
    /64 of 2001:db8::/32 per leaf, so any count up to 2^16 x 0xff is unique."""
    return {"schema": "gateway-v1", "publisher": publisher, "topic": topic,
            "dst_class": str(ipaddress.ip_network("2001:db8:%x:%x::/64" % (0xb + (i >> 16), i & 0xFFFF))),
            "policy": policy, "period_start": start, "period_end": end, "batches": 1, "batches_cumulative": 2,
            "bytes": 100 + i % 1000 - less, "bytes_cumulative": 300 + i % 1000 - less, "packets": 1, "packets_cumulative": 3}


def meter_pages(leaves, head, pages=None):
    """Section 3.9: one party's period as METER_SUMMARY pages, leaves in tree
    order already. head carries the members every page shares but
    directions; pages may be forced to break the least-number rule."""
    n = len(leaves)
    order, root = usage_tree([canon(l) for l in leaves], head["leaf_schema"])
    ls = [uncanon(b) for b in order]
    eg = {"leaf_count": n, "leaf_root": root.hex(), "units_delta": sum(leaf_primary(l)[0] for l in ls),
          "units_cumulative": sum(leaf_primary(l)[1] for l in ls)}
    k = pages or max(1, -(-n // PAGE_LEAVES))
    out = []
    for p in range(1, k + 1):
        m = dict(head, directions={"egress": eg}, leaves=ls[(p - 1) * PAGE_LEAVES:p * PAGE_LEAVES])
        if k > 1:
            m.update(page=p, pages=k)
        out.append(canon(m))
    return out, root, ls
