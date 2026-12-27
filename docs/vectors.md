# Vectors from a second generator

> **Status:** draft, unpublished, like the documents it tests.

`vectors/` holds a second reader and generator for the drafts in this
directory. It was written from the text of the documents and shares no
code with the first implementations. Each format in the set freezes only
with vectors from an independent generator; these are the first for the
key offer and its carrier, the signed static file, the version 4 contract,
net settlement, and the stamp, carrier and stamp proof of Internet
Postage.

## Running it

```sh
cd vectors
python3 gen.py      # writes the six JSON files again, byte for byte
python3 check.py    # reads them: accepted ones accepted, refused ones refused
python3 check.py --first DIR   # also reads the first implementations' vectors
```

Python 3 and the `cryptography` package (AES-256-GCM only). The curve,
RFC 6979 signatures, BRC-42 derivation, deterministic CBOR, canonical
JSON, transactions and the signature digest are written by hand in
`beefip.py`. Nothing in it runs in constant time: it is a test tool.

`DIR` holds checkouts named `bcommon`, `bgateway` and `bvpc`. The reader of
bcommon's postage vectors is `first_postage.py`.

## What is generated

| File | Document | Holds |
|---|---|---|
| `e-offer.json` | E, sections 3.2 to 3.6, 3.9 | a key offer body and its batch record (with and without the probe interval, key 10); an answering offer; 5 offer bodies and 8 records a reader refuses; a batch of two packets sealed under suite 1 to the offer, with the key, key reference, nonce and associated data; the same body under suite 2; a handover sealed on the link |
| `e-offer-carrier.json` | E, sections 3.1 and 3.5; A, sections 2 to 5 | the same key offer in its carrier: the gateway's sheet and its open stamps, the stamp's key and lock, the carrier, the stamp proof and the sheet object; 4 proofs a gateway refuses, each with its code |
| `e-static-file.json` | E, sections 3.8 and 7.4; F, sections 3.1 to 3.3, 3.6 | 3 signed static files a gateway takes (one with an unknown key below 64, one nested 16 levels below the table's map); 20 it refuses, each with the check that refuses it |
| `a-postage.json` | A, sections 2 to 5 and 7 | for the interest profile (a stamp made out to a door) and the host profile (an open stamp): the sheet, the stamp key and lock, the payload, the carrier, the stamp proof, the sheet object and the stamp a door reports; an ownership proof with its provable topic name; 20 stamp proofs a door refuses, one or more for each code of section 5, and 4 ownership proofs and names a reader refuses |
| `d-contract-v4.json` | D, sections 2 and 3.2 | 3 version 4 contracts with their hashes (both halves of one link, and one without `settle_blocks`); 11 a reader refuses |
| `d-net-settlement.json` | D, sections 3.3, 3.4, 3.10, 3.11 and 5 | one net period: the position, the net period document and its hash, the net key from both sides, the 104-byte payload, the 142-byte token, the whole signed net transaction with the coin it spends, a signed `NET_ACK` envelope, 4 tokens a reader refuses |

Every key is SHA-256 of a fixed label (`gen.py`, `key`). Addresses are from
the documentation ranges. Nothing comes from a real chain: the coin the
net transaction spends does not exist, and the sheets sit in a made-up
block of four transactions whose root the files give.

## Checked both ways

| Direction | What | Result |
|---|---|---|
| These vectors, read by bgateway | offer record and body, refusals, suite 1 and suite 2 opened with the receiver's keys, the handover; the offer's carrier checked under the gateway's own profile (the proof, the sheet object, the carrier on the held sheet, 4 refusals); static files accepted, written back byte for byte, and refused | all agree; each of the 20 static file refusals is for the same reason, and each carrier refusal has the same code |
| These vectors, read by bcommon | `a-postage.json`: both stamp proofs with the stamp reported, both sheet objects, both carriers on held sheets, the 20 refusals by code, the ownership proof and its 4 refusals | all agree |
| bcommon's postage vectors (document A), read here | `postage-v1.json`: 49 stamp proofs, 10 sheet objects, 12 carriers on held sheets; `host-v1.json`: 18; `topic-v1.json`: 14 names and 21 ownership proofs; each with the code it names and, where it passes, the stamp or topic reported | 124 of 124 |
| These vectors, read by bflow | contracts and hashes, refusals; the net period, net key (both sides), payload, token, the transaction's shape and its input script, the envelope's signature | all agree |
| bcommon's certified address vectors (document C), read here | 32 cases (checks 0 to 10 in order, the name of each refusal), 13 encodings, 8 `sec` values, 4 work rules, 4 derived prefixes, the registration key | 62 of 62 |
| bvpc's record vectors (document F), read here | 32 signed envelopes (signature, magic, exact re-encoding), grants and route records by form, 2 static files | all agree |
| bgateway's vectors (document E), read here | the hop carrier (3), suite 2 keys and sealed bodies, a static file | all agree |

## What this is, and is not

A second reader of the formats: it encodes, decodes, signs, verifies,
seals and opens, and it builds and checks stamps, carriers, stamp proofs
and sheet objects ([document A](brc-tbd-internet-postage.md) sections 2 to
5 and 7). It is not a second gateway or a second door. It does not keep a
record of stamps used or a view of spends (a case states them), follow a
chain (a case gives the roots), check that a Merkle path has the height of
its block's tree, speak BRC-223 (document A section 8), speak a link, run
the forwarding checks of document E section 7.1 and 7.2 or a transit station's, run a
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

### Resolved in the text, second pass (document A and the offer's carrier)

The reader of document A was first written from its text alone and then
run on the first implementation's 124 cases: 110 agreed. The 14 that did
not, and what else the text left open, came to the gaps below; each is now
in the text.

| Document | Was missing or unclear | Now in |
|---|---|---|
| A | which refusal wins inside step 1 when a proof has more than one fault (a carrier with a path, a missing sheet and a sheet with no path are refused before the count of transactions) | A 5, steps 1a to 1g |
| A | a host record's NotAfter of 0 was written as a rule of the layout; the check takes it and a hop refuses it | A 7.2 |
| A | which BEEF version a proof is in (either; the first implementation's vectors use version 2), and that a transaction given by its txid only is refused | A 4 |
| A | what makes a payload "a record of the profile" at step 1, and that another version or length of the profile's record is refused there, not at step 4 | A 7 |
| A | an identity that is not a key is refused at step 5 with REFUSED-DECODE | A 5, step 5 |
| A | the first implementation's main vector file runs the check under a sample profile that only the file describes | A, "Test vectors" |
| A, E | the carrier's lock time: A said exactly 4102444800, E said that or later. The check takes exactly that value and sequence 0 for every profile of this set | E 3.1 |
| E | the offer could not be produced past its record | `e-offer-carrier.json` |
| E, F | how nesting levels are counted. A batch record counts its own map as level 1 and allows 8; a signed file and a record of document F allow 16 levels below the outermost item, which is 17 counted the same way | E 3.2, 3.8; F 2 |

One refusal name in `e-static-file.json` changed and no byte of the file
did: "a route under another site than its grant's" is now refused as
`site` (it was `authority`), as section 7.4 step 14 names it. The first
version of this tool checked the site inside the authority step.

### Still open

| Document | Section | What is missing |
|---|---|---|
| A | 5, step 8 | "a path of the wrong height" is named as a forgery to refuse, and the text does not say how a door knows the right height. This tool refuses a 64-byte sheet and a path that does not lead to the root, and nothing more |
