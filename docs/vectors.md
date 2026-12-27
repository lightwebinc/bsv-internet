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
carrier or a stamp (they are laid out in
[document A](brc-tbd-internet-postage.md) sections 2 to 4; this tool does
not build them yet), speak a link, run the forwarding
checks of document E section 7.1 and 7.2 or a transit station's, run a
channel (commitments, refunds, summaries, leaves and reconciliation), or
run document F's checks across records (section 4) and its evidence kinds
2 and 3. No two implementations have exchanged traffic.

## Where the text was not enough

Writing from the text alone found the gaps below. Each was settled then by
reading the first implementation for that one point. The documents have
since been changed so that the tool could be written from the text alone.

### Resolved in the text

| Document | Was missing or unclear | Now in |
|---|---|---|
| E | a table's grants and route records are nested maps, not byte strings | E 3.8 |
| E, F | list order is bytewise over each element's whole encoding | E 3.8; F 2 |
| E | the file check refuses a route whose site is not its grant's | E 7.4, step 14 |
| E | which bounds hold inside a static file | E 3.8, "Bounds" |
| F | a record body carries its magic at key 0; nested maps do not | F 2, 3.2 to 3.5, 3.10 |
| F | the forms of an authority and of terms | F 3.6 |
| F | the grant prefix floor (/16 for IPv6, /8 for IPv4) | F 3.2 |
| D | the net period document's members | D 5 |
| D | which half-channel labels a net settlement | D 3.3, 5 |
| D | `owed_sat` is a cumulative floor; the position | D 5 |
| D | the net transaction's inputs and outputs | D 3.11; D 5, steps 3 to 6 |
| D | the lane signature's digest and the form of `sig` | D 3.4 |
| D | the credit keys | D 3.3, 4.5 |
| C | the vector file's names for two refusals and for the test rule; a collision count of 3 refused at decode | C 3.4, 4 |
| C | the vector file's second parameter set (version 9) | C 3.6 |

### Still open

| Document | Section | What is missing |
|---|---|---|
| E | 3.1, 3.5 | The carrier's signature is the offer's signature. The carrier and the stamp are laid out in [document A](brc-tbd-internet-postage.md) sections 2 to 4, but this tool does not build carriers yet, so the offer vectors stop at the record |
