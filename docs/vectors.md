# Vectors from a second generator

> **Status:** the documents it tests are proposed as BRC-283 to BRC-288;
> no format is frozen yet.

`vectors/` holds a second reader and generator for the specifications in this
directory. It was written from the text of the documents and shares no
code with the first implementations. Each format in the set freezes only
with vectors from an independent generator; these are the first for the
key offer and its carrier, the hop carrier, the signed static file, the
version 4 and version 5 contracts, net settlement, usage leaves, trees, proofs and
summaries, and the stamp, carrier and stamp proof of Internet Postage.

## Running it

```sh
cd vectors
python3 gen.py      # writes the thirteen JSON files again, byte for byte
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
| `e-hop-carrier.json` | E, section 3.10 | the three hop carrier bodies (a sheet, a carrier, "send me this sheet") for the offer carrier above crossing a transit station; the carrier body as a first and a second station send it on; that body sealed under suite 1 on the hop link, in its batch record (payload type 5), carrier and stamp proof, with the key, key reference and associated data; 8 bodies a reader refuses |
| `e-static-file.json` | E, sections 3.8 and 7.4; F, sections 3.1 to 3.3, 3.6 | 3 signed static files a gateway takes (one with an unknown key below 64, one nested 16 levels below the table's map); 20 it refuses, each with the check that refuses it |
| `a-postage.json` | A, sections 2 to 5 and 7 | for the interest profile (a stamp made out to a door) and the host profile (an open stamp): the sheet, the stamp key and lock, the payload, the carrier, the stamp proof, the sheet object and the stamp a door reports; an ownership proof with its provable topic name; 20 stamp proofs a door refuses, one or more for each code of section 5, and 4 ownership proofs and names a reader refuses |
| `a-wire.json` | A, sections 3 and 8 | carriers of the three profiles at each size met (interest 362 to 365, host 330 to 332, ownership 313 to 315 bytes) with the table's range for each payload; 2 terms values taken (version 1, and version 2 with 3 more bytes and an unknown flag bit) and 2 refused; 12 PROOF objects in pieces (a sheet object in three pieces out of order, an ownership proof, and 10 more: total 0, above MaxObject, not its hash, a kind not taken, not yet whole, the order of answers, a piece of another object, Reserved bytes not zero); 7 proof extension values and the status their shape decides; 2 evidence values and 4 that are skipped |
| `t-link.json` | T, section 2 | a stream of six frames (a sheet object, its carrier, "send me this sheet", kinds 4, 9 and 5) read by a station of kinds 1 to 3 and by one of kinds 1 to 5; a stream cut inside a frame; 5 lengths taken or ending the stream |
| `d-contract-v4.json` | D, sections 2 and 3.2 | 3 version 4 contracts with their hashes (both halves of one link, and one without `settle_blocks`); 11 a reader refuses |
| `d-contract-v5.json` | D, section 3.2 | 2 agreement documents with their bytes and SHA-256; 4 version 5 contracts with their hashes (both halves of one link with two agreement documents, a prepaid one with none, and one with every limit at an edge of its range); 26 a reader refuses (version 5 terms in version 3 or 4, missing terms or limits, unsorted or malformed `terms`, limits out of range or of the wrong type, an unknown settlement key in version 4 or 5) |
| `d-net-settlement.json` | D, sections 3.3, 3.4, 3.10, 3.11 and 5 | one net period: the position, the net period document and its hash, the net key from both sides, the 104-byte payload, the 142-byte token, the whole signed net transaction with the coin it spends, a signed `NET_ACK` envelope; version 5: the keys of tries 2 to 4 (and of try 2 its token), 5 key ids a reader refuses (`net 5 1`, `net 5 5`, a leading zero, a re-pay key under version 4, another period), 5 credit cases with what output 0 pays and the credit reserved, used and left, 3 underpaid outputs step 6 refuses, a signed `NET_ACK` with `credit_sat`, a signed `NET_CREDIT_OWED`, the key and lock of a credit return, and a final period written off; 4 tokens a reader refuses |
| `d-usage-flow5.json` | D, sections 3.7 and 3.8 | 5 `flow5-v1` leaves (one with an IPv4 source written mapped), each with its key, key hash, leaf hash, subject, primary unit and dimensions; the tree order, leaf hashes and root; the empty tree's root; the usage root for one and for two directions; a disclosure proof for each; 12 leaves, 1 tree and 5 proofs a reader refuses |
| `d-usage-gateway.json` | D, sections 3.7 to 3.10 and 4.3 | a contract; 3 `gateway-v1` leaves of period 2 and their tree; the payer's and the payee's `METER_SUMMARY` (the payee counted less on one key), one with `off_channel`; the 3 reconciled leaves and their root; the usage summary both sides compute, its hash, usage root and 104-byte payload; the summary of an empty period; 8 leaves, 9 usage summaries and 11 `METER_SUMMARY` documents a reader refuses (3 whose totals or leaf order are not the leaves', 1 a page read alone) |
| `d-usage-pages.json` | D, section 3.9 | under a version 5 contract: one party's summary of a period of 1,025 `gateway-v1` leaves in two pages (1,024 and 1), each carrying the count, root and totals of all 1,025; the joined tree's root and usage root; a disclosure proof of the last leaf; the payee's pages, the reconciled root, usage summary, hash and payload of the paged period; the edges (1,024 leaves unpaged, 65,536 in 64 pages, 65,537 refused), built again from a stated leaf rule; 3 page sets accepted (out of order, identical repeats); 16 page sets a reader refuses (a page missing or changed, pages that disagree or are not the least number, an unpaged summary beside pages, a count above 65,536, pages under version 4) |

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
| These vectors, read by bflow | version 4 and version 5 contracts and hashes, the agreement documents, refusals; the net period, net key (both sides), payload, token, the transaction's shape and its input script, the envelope's signature | all agree |
| The usage vectors, read by bflow | both leaf files: every leaf's key, hashes, subject, primary unit and dimensions; tree order and roots, the empty root, both usage roots; both proofs built by bflow byte for byte and verified; the payer's and payee's `METER_SUMMARY` built by bflow byte for byte; periods 1 and 2 reconciled by bflow's reconciler, giving the empty summary and the usage summary byte for byte, the reconciled leaves and root, no fault and no flag; every refusal refused | all agree. bflow sets a bad leaf aside and keeps the rest of a `METER_SUMMARY` where this tool refuses the document (D 3.9). Where D marks the sender inconsistent (a root, count, total or order that is not its leaves'), this reference reader refuses the summary: refusal is the reader's way of flagging, not the rule; bflow keeps the leaves and draws no proof from that tree |
| The hop carrier vector, read by bgateway | the three bodies parsed and written back byte for byte; the two bodies sent on; 8 refusals; the stamp proof of the hop link's carrier, its record, the suite 1 key from the station's one-time key, the body opened; the origin's carrier inside checked on the sheet the origin showed, its publisher the origin | all agree |
| bcommon's certified address vectors (document C), read here | 32 cases (checks 0 to 10 in order, the name of each refusal), 13 encodings, 8 `sec` values, 4 work rules, 4 derived prefixes, the registration key | 62 of 62 |
| `a-wire.json`, read by bcommon and shard-common | terms parsed and version 1 written back (door); proof extension values answered by bcommon's door and shard-common's receiver; every PROOF object sent piece by piece to shard-common's receiver, with the status of the piece that completes it; evidence parsed, written back, and skipped | all agree |
| `t-link.json`, read by bgateway | the stream read frame by frame and written back byte for byte, the largest frame, the cut stream, the 5 lengths | all agree |
| bcommon, shard-common and bgateway's own, read here | 2 terms values (one with every integer at its largest); a PROOF object in three pieces and evidence of two entries; a stream of four frames with an unknown kind; the sizes of 38 carriers inside bcommon's proofs (interest 363 to 365, host 330 to 332, ownership 313 to 315) | all agree |
| bvpc's record vectors (document F), read here | 32 signed envelopes (signature, magic, exact re-encoding), grants and route records by form, 2 static files | all agree |
| bgateway's vectors (document E), read here | the hop carrier (3), suite 2 keys and sealed bodies, a static file | all agree |

## Notes on the certified address vectors

The certified address vectors name two refusals differently from the
text of document C (`tx-proof` for transaction proof, `modifier-proof`
for modifier proof) and call the test work rule `lab`; they mean the
same. They also derive prefixes under a parameter set made for the test
alone (version 9, root `2001:20::/28`, 20 bits), to show that the rule
does not depend on the root; that set is not assigned and MUST NOT be
used on a network.

## What this is, and is not

A second reader of the formats: it encodes, decodes, signs, verifies,
seals and opens, and it builds and checks stamps, carriers, stamp proofs
and sheet objects ([document A](brc-283-internet-postage.md) sections 2 to
5 and 7), the values of A section 8 (terms, PROOF pieces, the proof and
evidence extensions) and link frames ([document T](brc-284-beef-over-ip.md)
section 2). It is not a second gateway or a second door. It does not keep a
record of stamps used or a view of spends (a case states them), follow a
chain (a case gives the roots), check that a Merkle path has the height of
its block's tree, speak BRC-223 beyond the values of document A section 8
(its header, signatures and messages), run a link (opening, locators,
liveness, document T sections 3 to 5), run
the forwarding checks of document E section 7.1 and 7.2 or a transit
station's, run a channel (commitments, refunds, the flags and disputes of
reconciliation, settled state across periods), or
run document F's checks across records (section 4) and its evidence kinds
2 and 3. No two implementations have exchanged traffic.

## Still open

| Document | Section | What is missing |
|---|---|---|
| D | 3.11 | whole commitment, re-anchor and refund transaction vectors |
