# Appendix A: Field reference

Every frame, message and record of Part II, one entry each: its figure, a
compact field table, the chapter of the guide that teaches it and the
specification that defines it. Nothing here is new. The tables are
written from the same sources as the figures in chapters 4 to 8, and the
specification is the authority for every byte.

How to read an entry: for a format with fixed offsets the table gives each
field's offset and size in bytes (bits where the entry says so); a field
of size "varies" has no fixed length, and offsets after it are counted
from it (`+n`). For a record with keys the table gives each key, its type
and its rule.

The frames and messages of the multicast network (transaction, block and
object frames, repair, the shard manifest, topic interest) are in the
field reference of
[the multicast guide](https://github.com/lightwebinc/bsv-multicast/blob/main/docs/guide/appendix-a-field-reference.md).
The PROOF message below rides behind the 40-byte topic interest header
that is drawn there.

## Contents

| Chapter | Entries |
|---|---|
| [4 Postage](04-postage.md) | Stamp locking script; Carrier transaction; Record locking script (interest profile); Interest payload; Host payload; Ownership payload; A door's terms; Mode bits of Accepts and Requires; PROOF message, after the BRC-223 header |
| [5 Certified addresses](05-certified-addresses.md) | First byte of the interface identifier; Registration output; What the acceptance signs; Certificate |
| [6 IP over BEEF](06-ip-over-beef.md) | The batch record; Associated data of a sealed body (suite 1); Key offer body; Link frame; Handover of a period secret; The static file: envelope and table; Hop carrier |
| [7 The payment channel](07-payment-channel.md) | The contract; Settlement payload; Commitment token |
| [8 Virtual network records](08-virtual-network-records.md) | Network record; Member grant; Prefix and locator; Route record; Transit record; Peering record |

## Stamp locking script

![The 40-byte locking script of a stamp: a push of the 33-byte derived key, OP_CHECKSIG, a push of the 3-byte profile tag, OP_DROP](figures/a-stamp-script.svg)

Taught in [Chapter 4, *Postage*](04-postage.md). Defined by Internet Postage.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 1 | 0x21 |  |
| 1 | 33 | Key | derived from the minter's identity |
| 34 | 1 | OP_CHECKSIG |  |
| 35 | 1 | 0x03 |  |
| 36 | 3 | Tag | 746902 |
| 39 | 1 | OP_DROP |  |

Fixed part: 40 bytes.

## Carrier transaction

![A carrier: version, one input that spends a stamp of the sheet with a single signature and sequence 0, one output holding the record with the stamp's whole value, and the lock time 4102444800](figures/a-carrier.svg)

Taught in [Chapter 4, *Postage*](04-postage.md). Defined by Internet Postage.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Version |  |
| 4 | 1 | In |  |
| 5 | 32 | Sheet txid | the sheet, as hashed |
| 37 | 4 | Output index | which stamp |
| 41 | 1 | Len |  |
| 42 | varies | Unlocking script | one push: a DER signature and the byte 0x41, 71 to 73 bytes; signs the whole carrier |
| +0 | 4 | Sequence | 0 |
| +4 | 1 | Out |  |
| +5 | 8 | Value | the stamp's value |
| +13 | 1 | Len |  |
| +14 | varies | Record locking script | key, payload, signature; figure 8-5 |
| +0 | 4 | Lock time | 4102444800 |

## Record locking script (interest profile)

![The record's locking script for the interest profile: a push of the 33-byte record key, OP_CHECKSIG, a push of the 122-byte payload, a push of the DER signature over the payload's SHA-256, OP_2DROP](figures/a-record-script.svg)

Taught in [Chapter 4, *Postage*](04-postage.md). Defined by Internet Postage.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 1 | 0x21 |  |
| 1 | 33 | Record key | derived, counterparty anyone |
| 34 | 1 | OP_CHECKSIG |  |
| 35 | 2 | PUSHDATA1 122 |  |
| 37 | varies | Payload | 122 bytes; figure 8-6 |
| +0 | 1 | Push |  |
| +1 | varies | Signature | DER, 70 to 72 bytes; by the record key over SHA-256 of the payload |
| +0 | 1 | OP_2DROP |  |

## Interest payload

![The 122-byte interest payload: magic tir and version 1, the topic, the minter's identity key, the door's key, the sheet key id and NotAfter](figures/a-interest-payload.svg)

Taught in [Chapter 4, *Postage*](04-postage.md). Defined by Internet Postage.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 3 | Magic | tir |
| 3 | 1 | Ver |  |
| 4 | 32 | Topic | the TopicID the stamp buys |
| 36 | 33 | Identity | the minter's key |
| 69 | 33 | Door | the door's key |
| 102 | 16 | SheetKeyID | one per sheet |
| 118 | 4 | NotAfter | unix s |

Fixed part: 122 bytes.

## Host payload

![The 89-byte host payload: magic tih and version 1, the topic, the host's identity key, the sheet key id and NotAfter](figures/a-host-payload.svg)

Taught in [Chapter 4, *Postage*](04-postage.md). Defined by Internet Postage.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 3 | Magic | tih |
| 3 | 1 | Ver |  |
| 4 | 32 | Topic | the TopicID the host wants |
| 36 | 33 | Identity | the host's key |
| 69 | 16 | SheetKeyID | one per sheet |
| 85 | 4 | NotAfter | unix s |

Fixed part: 89 bytes.

## Ownership payload

![The 73-byte ownership payload: magic tio and version 1, the sheet's txid as hashed, N and the owner's identity key](figures/a-owner-payload.svg)

Taught in [Chapter 4, *Postage*](04-postage.md). Defined by Internet Postage.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 3 | Magic | tio |
| 3 | 1 | Ver |  |
| 4 | 32 | Sheet | the sheet's txid, as hashed |
| 36 | 4 | N |  |
| 40 | 33 | Identity | the owner's key |

Fixed part: 73 bytes.

## A door's terms

![The 59-byte terms value: version, the door's key, the accepted and required modes, flags, the face value floor, the period, the maximum sheet age, the largest proof object and the channel lane port](figures/a-terms.svg)

Taught in [Chapter 4, *Postage*](04-postage.md). Defined by Internet Postage.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 1 | Ver |  |
| 1 | 33 | Door | the door's key |
| 34 | 1 | Accepts |  |
| 35 | 1 | Requires |  |
| 36 | 1 | Flags |  |
| 37 | 8 | Floor | satoshis |
| 45 | 4 | Period | s |
| 49 | 4 | MaxAge | blocks |
| 53 | 4 | MaxObject | bytes |
| 57 | 2 | LanePort |  |

Fixed part: 59 bytes.

## Mode bits of Accepts and Requires

![The mode byte, most significant bit first: four unassigned bits, then channel, postage, signed and open](figures/a-terms-modes.svg)

Taught in [Chapter 4, *Postage*](04-postage.md). Defined by Internet Postage.

| Offset | Size (bits) | Field | Note |
|---|---|---|---|
| bits 7 to 4 | 4 | unassigned |  |
| bit 3 | 1 | Channel |  |
| bit 2 | 1 | Postage |  |
| bit 1 | 1 | Signed |  |
| bit 0 | 1 | Open |  |

## PROOF message, after the BRC-223 header

![A PROOF message after the 40-byte BRC-223 header: the object kind, three reserved bytes, the object's total length, this piece's offset, the SHA-256 of the whole object, the piece length and the piece](figures/a-proof-piece.svg)

Taught in [Chapter 4, *Postage*](04-postage.md). Defined by Internet Postage.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 40 | 1 | Kind |  |
| 41 | 3 | Reserved |  |
| 44 | 4 | Total |  |
| 48 | 4 | Offset |  |
| 52 | 32 | Hash | SHA-256 of the whole object |
| 84 | 2 | PieceLen |  |
| 86 | varies | Piece | PieceLen bytes; then extensions, the signature last |

## First byte of the interface identifier

![The first byte of a certified address's interface identifier, most significant bit first: three bits of sec, three bits of Hash1, then the u and g bits, both zero](figures/c-iid-first-byte.svg)

Taught in [Chapter 5, *Certified addresses*](05-certified-addresses.md). Defined by Certified Addresses.

| Offset | Size (bits) | Field | Note |
|---|---|---|---|
| bits 7 to 5 | 3 | sec | work claimed |
| bits 4 to 2 | 3 | Hash1 bits | compared |
| bit 1 | 1 | u = 0 |  |
| bit 0 | 1 | g = 0 |  |

## Registration output

![The registration's locking script: the registration key and OP_CHECKSIG, then pushes of the tag, the identity hash, the modifier root, the /64 prefix and the field signature, then OP_2DROP OP_2DROP OP_DROP](figures/c-registration-output.svg)

Taught in [Chapter 5, *Certified addresses*](05-certified-addresses.md). Defined by Certified Addresses.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 1 | 0x21 |  |
| 1 | 33 | Registration key | derived from the identity key |
| 34 | 1 | OP_CHECKSIG |  |
| 35 | 1 | 0x03 |  |
| 36 | 3 | Tag | 636101 |
| 39 | 1 | 0x20 |  |
| 40 | 32 | Identity hash | SHA-256 of the identity key |
| 72 | 1 | 0x20 |  |
| 73 | 32 | Modifier root | commits to 1 to 32 modifiers |
| 105 | 1 | 0x08 |  |
| 106 | 8 | Prefix | the /64 |
| 114 | 1 | Push |  |
| 115 | varies | Field signature | DER, up to 72 bytes; by the registration key over SHA-256 of fields 1 to 4 |
| +0 | 3 | Drops | 6d 6d 75 |

## What the acceptance signs

![The 40-byte message the registration key signs to accept an outpoint: caa and 0x01, the registration's txid as hashed, and the output index little-endian](figures/c-acceptance-message.svg)

Taught in [Chapter 5, *Certified addresses*](05-certified-addresses.md). Defined by Certified Addresses.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Magic | caa 0x01 |
| 4 | 32 | Txid | of the registering transaction, as hashed |
| 36 | 4 | Index | LE |

Fixed part: 40 bytes.

## Certificate

![The certificate: magic, modifier, identity key, prefix, collision count, the 80-byte block header, the registering transaction, its Merkle path, the modifier's index, count and audit path, and the acceptance](figures/c-certificate.svg)

Taught in [Chapter 5, *Certified addresses*](05-certified-addresses.md). Defined by Certified Addresses.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Magic | cac 0x02 |
| 4 | 16 | Modifier | 16 random bytes |
| 20 | 33 | Identity key | compressed |
| 53 | 8 | Prefix | the /64 |
| 61 | 1 | CC |  |
| 62 | 80 | Block header | of the block that mined the registration |
| 142 | varies | Registering transaction | VarInt length, then the raw transaction |
| +0 | varies | Transaction proof | VarInt length, then the Merkle path (BRC-74) |
| +0 | 1 | Index |  |
| +1 | 1 | Count |  |
| +2 | 1 | Path length |  |
| +3 | varies | Modifier path | 0 to 5 hashes of 32 bytes |
| +0 | 1 | Len |  |
| +1 | varies | Acceptance | DER signature, 8 to 72 bytes; the registration key accepts this outpoint |

## The batch record

![The ten keys of a batch record: magic, publisher, network, seq, sheet key, payload type, suite, key reference, body and created](figures/e-batch-record.svg)

Taught in [Chapter 6, *IP over BEEF*](06-ip-over-beef.md). Defined by document E 3.2. Deterministic CBOR map, unsigned integer keys; any other encoding of the same value is refused; at most 1 MiB.

| Key | Field | Type | Rule |
|---|---|---|---|
| 0 | magic | bytes 4 | gwr 0x02; another version is refused, not passed over |
| 1 | publisher | bytes 33 | the sending gateway's identity key, in its one canonical encoding |
| 2 | network | bytes 32 | the network's TopicID: SHA-256 of the data topic's name |
| 3 | seq | uint | 1 or more; never repeats for a publisher and network in one run. The nonce of the seal, and nothing else |
| 4 | sheet key | bytes 16 | what the stamp's key is derived from |
| 5 | payload type | uint 0 to 255 | 1 packets, 2 key offer, 3 handover, 4 probe, 5 hop carrier; 0 refused |
| 6 | suite | uint 0 to 255 | 0 not sealed, 1 one-time keys (link), 2 period key (topic) |
| 7 | key reference | bytes 0 to 64 | 49 bytes under suite 1, 20 under suite 2, empty under suite 0 |
| 8 | body | bytes 1+ | the payload: sealed under suites 1 and 2 |
| 9 | created | uint | publisher clock, Unix microseconds; advisory, except on the first offer of a stream |
| 10 | probe interval (optional) | uint, ms | on an offer's record only; a reader may ignore it |
| 11-63 | (later fields) (optional) | any | kept, written back, ignored by a reader that does not know them |
| 64+ | (later fields) (optional) | any | a reader that does not know one refuses the record |

## Associated data of a sealed body (suite 1)

![The 120 bytes bound to a sealed body under suite 1: the record magic, the publisher, the network, the payload type, the suite and the 49-byte key reference](figures/e-seal-aad.svg)

Taught in [Chapter 6, *IP over BEEF*](06-ip-over-beef.md). Defined by document E 3.6.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Magic | gwr 0x02 |
| 4 | 33 | Publisher |  |
| 37 | 32 | Network | TopicID |
| 69 | 1 | PT |  |
| 70 | 1 | Suite |  |
| 71 | 33 | Sender one-time key | key reference, part 1 |
| 104 | 16 | Offer reference | key reference, part 2 |

Fixed part: 120 bytes.

## Key offer body

![The 87-byte body of a key offer: a version byte, a fresh one-time public key, the identity key of the one gateway it is made out to, the reference of the peer one-time key it answers, and the time it ends](figures/e-offer.svg)

Taught in [Chapter 6, *IP over BEEF*](06-ip-over-beef.md). Defined by document E 3.5.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 1 | Ver |  |
| 1 | 33 | One-time key | fresh; private half in memory only |
| 34 | 33 | Receiver | the one gateway it is made out to |
| 67 | 16 | Answers | reference of the peer's one-time key, or zero |
| 83 | 4 | Not after | Unix seconds |

Fixed part: 87 bytes.

## Link frame

![A link frame: a 4-byte big-endian length that counts the kind byte and the object, the kind byte, then the object](figures/e-link-frame.svg)

Taught in [Chapter 6, *IP over BEEF*](06-ip-over-beef.md). Defined by document T section 2; kinds 4 and 5 by document E 3.7.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Length | kind + object |
| 4 | 1 | Kind |  |
| 5 | varies | Object | length - 1 bytes; 1 a sheet, 2 a carrier, 3 a sheet request, 4 a certificate, 5 show certificates again |

Fixed part: 5 bytes.

## Handover of a period secret

![The 57-byte body of a handover: version, the sender's run id, the period number, the 32-byte period secret and the time the period ends](figures/e-handover.svg)

Taught in [Chapter 6, *IP over BEEF*](06-ip-over-beef.md). Defined by document E 3.9.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 1 | Ver |  |
| 1 | 16 | Run id | one run of the sender |
| 17 | 4 | Period | 1 or more |
| 21 | 32 | Secret | the period's secret |
| 53 | 4 | Not after | Unix seconds |

Fixed part: 57 bytes.

## The static file: envelope and table

![A static file is a signed envelope of five keys around a table of seven keys](figures/e-static-file.svg)

Taught in [Chapter 6, *IP over BEEF*](06-ip-over-beef.md). Defined by document E 3.8. Deterministic CBOR map, unsigned integer keys; any other encoding of the same value is refused; at most 1 MiB; nesting at most 16.

| Key | Field | Type | Rule |
|---|---|---|---|
| | **Envelope (the same envelope carries every record of chapter 12)** | | |
| 0 | magic | bytes 4 | gwf 0x01 |
| 1 | kind | uint | 1 a table; 2 to 6 single records |
| 2 | body | bytes 1+ | the table below, encoded |
| 3 | signer | bytes 33 | the owner's identity key |
| 4 | signature | DER, 8 to 72 bytes | by the signer's "grants" child key, over SHA-256 of magic, kind (2 bytes) and body |
| | **Table (envelope kind 1)** | | |
| 0 | magic | bytes 4 | gwt 0x01 |
| 1 | network | bytes 32 | the TopicID |
| 2 | sequence | uint | 1 or more; a gateway refuses one below the highest it took |
| 3 | issued | uint | Unix seconds; no more than five minutes ahead of the clock |
| 4 | expiry | uint | Unix seconds, after issued; no slack |
| 5 | grants | list, 0 to 1,024 | member grants as nested maps, in ascending order of their encodings |
| 6 | routes | list, 0 to 1,024 | route records as nested maps, in ascending order of their encodings |

## Hop carrier

![The 110-byte header of a hop carrier: version, hop limit, the origin, destination and previous keys, the stream number and the frame kind, followed by one frame of the end-to-end link](figures/e-hop-carrier.svg)

Taught in [Chapter 6, *IP over BEEF*](06-ip-over-beef.md). Defined by document E 3.10.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 1 | Ver |  |
| 1 | 1 | Hop |  |
| 2 | 33 | Origin | the gateway the stream is from |
| 35 | 33 | Destination | the gateway it is for |
| 68 | 33 | Previous | who sent it to the station now sending |
| 101 | 8 | Stream | not zero |
| 109 | 1 | Kind |  |
| 110 | varies | Object | 1 or more bytes; a sheet, a carrier, or a 32-byte sheet request: checked from headers, never opened |

Fixed part: 110 bytes.

## The contract

![The members of a channel contract grouped as identity, arrangement, pricing, settlement and enforcement](figures/d-contract.svg)

Taught in [Chapter 7, *The payment channel*](07-payment-channel.md). Defined by document D 3.2. Canonical JSON, at most 32 KiB; contract_hash is SHA-256 of these bytes; an unknown key is refused.

| Key | Field | Type | Rule |
|---|---|---|---|
| version |  | integer | 3 (prepaid), 4 (adds net settlement and block deadlines) or 5 (adds agreement documents and party limits) |
| channel_id |  | hex, 32 bytes | random; names the channel |
| parties | payer, payee | keys and roles | two different identity keys |
| arrangement | mode, discipline | strings | bound or sovereign; prepay or net-settle |
| arrangement | directions | arrays | what is metered and what is billed, relative to the payee |
| arrangement | leaf_schema, subjects | string, array | what one usage record looks like, and what it is counted for |
| pricing | rate_schedule_ref | hex, 32 bytes | SHA-256 of the rate schedule: the only thing the contract says about price |
| settlement | interval_sec | integer | the period |
| settlement | lookahead_periods | integer | how far ahead the payer must be paid |
| settlement | prepay_cap_sat | integer | the most a commitment pays above its floor |
| settlement | tolerance_bp | integer | how far two meters may differ before a period is flagged |
| settlement | confirmation_depth | integer | blocks before a transaction counts |
| settlement | safety_blocks, min_refund_blocks | integers | version 5: the refund-safety margin both sides use; the least distance from the tip to a refund's lock time |
| settlement | reanchor_cap_bp | integer | version 5: the most a re-anchor carries on, in basis points of the deposit; 0 forbids re-anchors |
| enforcement | lapse_action | string | throttle or drop |
| enforcement | stale / settle_blocks | integers | versions 4 and 5: how long a gate holds its last state; block deadline of a net period |
| enforcement | dispute_window_sec | integer | how long a settled period may be disputed, and how long its evidence is kept |
| enforcement | refusal_budget, freshness_sec, dispute_after_flags, header_stale_sec | integers | version 5: refusals counted per period; the envelope clock window; flagged periods that make a dispute; how old the newest header may be before the gate's inputs are stale |
| terms | kind, ref | array | version 5: 0 to 16 agreement documents, each by its SHA-256; the protocol never reads them |
| effective_from | expires_at | times | periods are counted from effective_from |

## Settlement payload

![The 104-byte record in every settlement: the tag MCH, a version byte, the contract hash, the commitment number, the usage root and the summary hash](figures/d-payload.svg)

Taught in [Chapter 7, *The payment channel*](07-payment-channel.md). Defined by document D 3.10.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 3 | MCH |  |
| 3 | 1 | Ver |  |
| 4 | 32 | Contract hash | what was agreed |
| 36 | 4 | Seq | or the period |
| 40 | 32 | Usage root | Merkle root of the period's usage |
| 72 | 32 | Summary hash | the reconciled summary |

Fixed part: 104 bytes.

## Commitment token

![The 142-byte lock of output 0 of a settlement: a push of the recipient's one-time key, OP_CHECKSIG, a push of the 104-byte payload and OP_DROP](figures/d-token.svg)

Taught in [Chapter 7, *The payment channel*](07-payment-channel.md). Defined by document D 3.10.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 1 | Push |  |
| 1 | 33 | Recipient key | a one-time key, derived for this payment |
| 34 | 1 | CHECKSIG |  |
| 35 | 2 | PUSHDATA1 104 |  |
| 37 | 104 | Payload | the 104-byte commitment payload |
| 141 | 1 | DROP |  |

Fixed part: 142 bytes.

## Network record

![The eleven keys of a network record: magic, network, control topic, group, inner size limit, period, clear topic, prefix derivation, expiry, sequence and space](figures/f-network.svg)

Taught in [Chapter 8, *Virtual network records*](08-virtual-network-records.md). Defined by document F 3.4. Deterministic CBOR map, unsigned integer keys; any other encoding of the same value is refused; envelope kind 4, signed by the owner.

| Key | Field | Type | Rule |
|---|---|---|---|
| 0 | magic | bytes 4 | gwn 0x01 |
| 1 | network | bytes 32 | the TopicID |
| 2 | control topic | text | the topic the network's records travel on; its owner is proven on chain |
| 3 | group | map | the organization record on chain that lists the members |
| 4 | inner size limit | uint | 1280 to 9000 bytes: the largest inner packet |
| 5 | period | uint, seconds | how long an offer and a topic key live; a gateway runs by 120 to 86,400 |
| 6 | clear topic | uint | 0 never, 1 allowed |
| 7 | prefix derivation | uint | 0 none, or the version of the derived prefix rule (chapter 9) |
| 8 | expiry | uint | Unix seconds |
| 9 | sequence | uint | 1 or more |
| 10 | space (optional) | list, 1 to 64 | the address space the owner declares; never a default route. Needed for an Internet border |

## Member grant

![The twelve keys of a member grant: magic, network, member, prefixes, role, evidence kind, evidence, AS number, expiry, sequence, site and the Internet mark](figures/f-grant.svg)

Taught in [Chapter 8, *Virtual network records*](08-virtual-network-records.md). Defined by document F 3.2. Deterministic CBOR map, unsigned integer keys; any other encoding of the same value is refused; envelope kind 2, signed by the owner.

| Key | Field | Type | Rule |
|---|---|---|---|
| 0 | magic | bytes 4 | gwg 0x01 |
| 1 | network | bytes 32 | the data topic's TopicID |
| 2 | member | bytes 33 | the key the grant is given to |
| 3 | prefixes | list, 1 to 64 | each with a maximum length. Never a default route; never shorter than /16 (IPv6) or /8 (IPv4) |
| 4 | role | uint, 1 byte | 1 gateway, 2 border gateway |
| 5 | evidence kind | uint, 1 byte | 1 the owner's grant; 2 a binding and its RSC; 3 origin validation |
| 6 | evidence | bytes 0 to 4,096 | empty for kind 1 |
| 7 | AS number (optional) | uint 32 bits | the gateway's AS number at its site router |
| 8 | expiry | uint | Unix seconds |
| 9 | sequence | uint | 1 or more; a higher one replaces, a lower one is refused |
| 10 | site (optional) | bytes 1 to 32 | gateways whose grants name the same site are one site |
| 11 | Internet mark (optional) | uint | 1: the member's gateway is an Internet border |

## Prefix and locator

![A prefix is a map of family, address, length and, in grants and lists, a maximum length](figures/f-prefix-locator.svg)

Taught in [Chapter 8, *Virtual network records*](08-virtual-network-records.md). Defined by document F 3.6. Nested CBOR maps inside a record; neither holds key 0.

| Key | Field | Type | Rule |
|---|---|---|---|
| | **Prefix** | | |
| 1 | family | uint | 1 IPv4, 2 IPv6 |
| 2 | address | bytes | only the bytes the length needs; no bit set past the length |
| 3 | length | uint | 0 to 32, or 0 to 128 |
| 4 | maximum length (optional) | uint | in grants, import and export lists; refused in a route record |
| | **Locator** | | |
| 1 | family | uint | 1 IPv4, 2 IPv6 |
| 2 | address | bytes 4 or 16 | an outer address |
| 3 | port | uint | 1 to 65535 |
| 4 | priority | uint 0 to 255 | lower first |
| 5 | weight | uint 0 to 255 | among equal priorities, chosen at random in proportion |
| 6 | transport | uint | 1 the link, over TCP |
| 7 | via (optional) | bytes 33 | route records only: the transit station the gateway is reached through |

## Route record

![The thirteen keys of a route record: magic, network, gateway, prefixes, locators, origin AS, site, preference, tags, authority, terms, expiry and sequence](figures/f-route.svg)

Taught in [Chapter 8, *Virtual network records*](08-virtual-network-records.md). Defined by document F 3.3. Deterministic CBOR map, unsigned integer keys; any other encoding of the same value is refused; envelope kind 3, signed by its gateway.

| Key | Field | Type | Rule |
|---|---|---|---|
| 0 | magic | bytes 4 | gwo 0x01 |
| 1 | network | bytes 32 | the TopicID |
| 2 | gateway | bytes 33 | the gateway that signs the record and holds the prefixes |
| 3 | prefixes | list, 1 to 64 | no maximum length; each inside a prefix its grant gives |
| 4 | locators | list, 1 to 16 | outer addresses the gateway is reached at; a locator may name a transit station (via) |
| 5 | origin AS (optional) | uint 32 bits |  |
| 6 | site (optional) | bytes 1 to 32 | must equal the grant's site |
| 7 | preference | uint 32 bits | higher wins; 100 by default |
| 8 | tags | list, 0 to 32 | each 1 to 32 bytes |
| 9 | authority | list | one entry in a record that travels alone: kind 1 (the grant) or kind 4 (peering, with the peer's TopicID) |
| 10 | terms (optional) | map | admission terms and a channel endpoint |
| 11 | expiry | uint | Unix seconds |
| 12 | sequence | uint | 1 or more |

## Transit record

![The eleven keys of a transit record: magic, topic, station, locators, relations, terms, AS number, evidence kind, evidence, expiry and sequence](figures/f-transit.svg)

Taught in [Chapter 8, *Virtual network records*](08-virtual-network-records.md). Defined by document F 3.10. Deterministic CBOR map, unsigned integer keys; any other encoding of the same value is refused; envelope kind 6, signed by its station.

| Key | Field | Type | Rule |
|---|---|---|---|
| 0 | magic | bytes 4 | gws 0x01 |
| 1 | topic | bytes 32 | the transit operator's own topic |
| 2 | station | bytes 33 | the station's key |
| 3 | locators | list, 1 to 16 | where the station is reached; no via key |
| 4 | relations | list, 1 to 8 | 1 customer (carries a neighbor's traffic onward, for pay), 2 peer |
| 5 | terms | map | admission terms and a channel endpoint |
| 6 | AS number (optional) | uint 32 bits |  |
| 7 | evidence kind (optional) | uint | with an AS number only, and then required: 2 or 3 |
| 8 | evidence (optional) | bytes 1 to 4,096 | with an AS number only |
| 9 | expiry | uint | Unix seconds |
| 10 | sequence | uint | 1 or more |

## Peering record

![The eight keys of a peering record: magic, network, peer, import list, borders, expiry, sequence and export list](figures/f-peering.svg)

Taught in [Chapter 8, *Virtual network records*](08-virtual-network-records.md). Defined by document F 3.5. Deterministic CBOR map, unsigned integer keys; any other encoding of the same value is refused; envelope kind 5, signed by the owner.

| Key | Field | Type | Rule |
|---|---|---|---|
| 0 | magic | bytes 4 | gwp 0x01 |
| 1 | network | bytes 32 | the signer's network |
| 2 | peer | bytes 32 | the other network |
| 3 | import | list, 1 to 64 | prefixes of the peer this network accepts as sources, each with a maximum length |
| 4 | borders | list, 1 to 16 | the gateway keys allowed to carry between the two |
| 5 | expiry | uint | Unix seconds |
| 6 | sequence | uint | 1 or more |
| 7 | export (optional) | list, 1 to 64 | prefixes of this network opened to the peer. Absent opens nothing |
