# Vectors from a second generator

> **Status:** draft, unpublished, like the documents it tests.

`vectors/` holds a second reader and generator for the drafts in this
directory. It was written from the text of the documents and shares no
code with the first implementations. Each format in the set freezes only
with vectors from an independent generator; these are the first for the
key offer, the signed static file, the version 4 contract and net
settlement.

## Running it

```sh
cd vectors
python3 gen.py      # writes the four JSON files again, byte for byte
python3 check.py    # reads them: accepted ones accepted, refused ones refused
python3 check.py --first DIR   # also reads the first implementations' vectors
```

Python 3 and the `cryptography` package (AES-256-GCM only). The curve,
RFC 6979 signatures, BRC-42 derivation, deterministic CBOR, canonical
JSON, transactions and the signature digest are written by hand in
`beefip.py`. Nothing in it runs in constant time: it is a test tool.

`DIR` holds checkouts named `bcommon`, `bgateway` and `bvpc`.

## What is generated

| File | Document | Holds |
|---|---|---|
| `e-offer.json` | E, sections 3.2 to 3.6, 3.9 | a key offer body and its batch record (with and without the probe interval, key 10); an answering offer; 5 offer bodies and 8 records a reader refuses; a batch of two packets sealed under suite 1 to the offer, with the key, key reference, nonce and associated data; the same body under suite 2; a handover sealed on the link |
| `e-static-file.json` | E, sections 3.8 and 7.4; F, sections 3.1 to 3.3, 3.6 | 2 signed static files a gateway takes (one with an unknown key below 64); 19 it refuses, each with the check that refuses it |
| `d-contract-v4.json` | D, sections 2 and 3.2 | 3 version 4 contracts with their hashes (both halves of one link, and one without `settle_blocks`); 11 a reader refuses |
| `d-net-settlement.json` | D, sections 3.3, 3.4, 3.10, 3.11 and 5 | one net period: the position, the net period document and its hash, the net key from both sides, the 104-byte payload, the 142-byte token, the whole signed net transaction with the coin it spends, a signed `NET_ACK` envelope, 4 tokens a reader refuses |

Every key is SHA-256 of a fixed label (`gen.py`, `key`). Addresses are from
the documentation ranges. Nothing comes from a real chain: the coin the
net transaction spends does not exist.

## Checked both ways

| Direction | What | Result |
|---|---|---|
| These vectors, read by bgateway | offer record and body, refusals, suite 1 and suite 2 opened with the receiver's keys, the handover; static files accepted, written back byte for byte, and refused | all agree; each of the 19 refusals is for the same reason |
| These vectors, read by bflow | contracts and hashes, refusals; the net period, net key (both sides), payload, token, the transaction's shape and its input script, the envelope's signature | all agree |
| bcommon's certified address vectors (document C), read here | 32 cases (checks 0 to 10 in order, the name of each refusal), 13 encodings, 8 `sec` values, 4 work rules, 4 derived prefixes, the registration key | 62 of 62 |
| bvpc's record vectors (document F), read here | 32 signed envelopes (signature, magic, exact re-encoding), grants and route records by form, 2 static files | all agree |
| bgateway's vectors (document E), read here | the hop carrier (3), suite 2 keys and sealed bodies, a static file | all agree |

## What this is, and is not

A second reader of the formats: it encodes, decodes, signs, verifies,
seals and opens. It is not a second gateway. It does not build or check a
carrier or a stamp (document A is held), speak a link, run the forwarding
checks of document E section 7.1 and 7.2 or a transit station's, run a
channel (commitments, refunds, summaries, leaves and reconciliation), or
run document F's checks across records (section 4) and its evidence kinds
2 and 3. No two implementations have exchanged traffic.

## Where the text was not enough

Writing from the text alone found these. Each was settled by reading the
first implementation, and each is a place for the documents to say more.

| Document | Section | What is missing or unclear |
|---|---|---|
| E | 3.1, 3.5 | "The carrier's signature is the offer's signature", but the carrier's and the stamp's layouts are document A's, which is held: an offer cannot be produced past its record from this set |
| E | 3.8 | A table's grants and route records are nested maps (not byte strings holding an encoded record). "Byte for byte the same" does not say so |
| E, F | 3.8; 2 | "Ascending order of its elements' encodings" does not say the order is bytewise over the whole encoding (not shorter first) |
| E | 7.4 | The file check also refuses a route record whose site is not its grant's (document F section 3.3 states the rule; the ordered list here leaves it out) |
| E | 3.8 | Which bounds of section 3.2 (64 pairs, 8 levels, 256 elements) hold inside a static file, whose lists go to 1,024 |
| F | 3.2 to 3.5, 3.10 | A record that travels alone carries its magic at key 0 too; the tables start at key 1 and only document E says "at key 0", and only of table entries |
| F | 3.3 | The form of an authority (a map: 1 the kind, 2 the evidence bytes, present when empty) and of terms (a map: 1 bytes, 2 text) is not laid out |
| F | 3.2, 16 | The first implementation refuses a grant prefix shorter than /16 (IPv6) or /8 (IPv4); section 16 still says there is no floor |
| D | 5 | The net period document's members are named loosely. As built: `schema`, `period`, `a`, `b`, `a_to_b` and `b_to_a` (each `channel_id`, `owed_sat`, `summary_hash`, `usage_root`), `payer` (`a`, `b` or `none`), `net_sat` |
| D | 3.3, 3.10, 5 | Which half-channel labels a net settlement: the channel id of the `net <period>` key, the payload's contract hash and its usage root are those of the net payer's own half-channel |
| D | 5 | `owed_sat` is the half's cumulative rated floor, and the position is `a_to_b` less `b_to_a`; "the change in the net position" leaves both to the reader |
| D | 3.11, 5 | The net transaction's inputs: every input final (sequence `0xFFFFFFFF`), at most one change output. The form of the payer's coin is not stated (any) |
| D | 3.4 | The lane signature's digest is the domain hash itself, not hashed again; `sig` is the DER signature in hex |
| D | 3.3 | The key table is behind the first implementation, which also derives credit keys |
| C | 4 | No gap stopped the reader: all 32 cases passed as first written. The vector file names two refusals `tx-proof` and `modifier-proof` and the test rule `lab`; a collision count of 3 is refused at decode there, where the text gives it step 1 and a name of its own |
| C | 3.6 | The vector file carries a second parameter set (version 9, `2001:20::/28`, 20 bits) that the text does not list |
