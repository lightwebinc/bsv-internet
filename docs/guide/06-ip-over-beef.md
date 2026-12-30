# Chapter 6: IP over BEEF

## In this chapter

After this chapter you will be able to:

- say why a gateway puts IP packets inside signed objects, and what each
  layer of the encapsulation adds
- read a batch record key by key, and decode a packets body, a key offer,
  a handover and a hop carrier by hand
- explain what sealing hides from every station in the middle, and what
  it leaves in view
- follow a link from its first offer to sealed traffic, and say why a key
  taken later opens nothing
- run the ordered checks a receiving gateway makes, and name the counter
  each refusal lands in
- work out the size a batch adds to its packets, and choose the MTU a
  site should use

Fixed layouts in this chapter are big-endian. The records are CBOR maps,
which have keys and no offsets; they are drawn as key maps.

## 6.1 Why put IP packets in objects

An IP packet says where it is from. Nothing in it proves that. A router
forwards it on the word of the last hop, and a receiver that wants to know
who answers for a packet has to ask a chain of operators after the fact.

The object plane of the multicast network carries a different kind of
datagram (the multicast guide,
[Chapter 5, *The object plane, gaps and repair*](https://github.com/lightwebinc/bsv-multicast/blob/main/docs/guide/05-object-plane-and-repair.md)).
A BEEF object carries its own proof: a transaction, and the path that ties it to a mined block.
A stamp (chapter 4) is one output of a mined sheet, so a transaction that
spends a stamp is signed by a key that paid for it. Any station holding
block headers can check that, alone, with no registry to ask.

IP over BEEF uses this for ordinary traffic. A **gateway** at the edge of
a site takes the site's IPv6 packets, puts a batch of them in a signed
record, and sends the record on a **carrier**: a transaction that spends
one stamp. The gateway at the other end checks the carrier from block
headers, checks that the signing key may send from the packets' source
addresses, and only then writes the packets to its own site.

| Question a gateway asks | Answered by |
|---|---|
| Who sent this batch? | the carrier's signature, on a stamp of a mined sheet |
| Which network is it for? | the network field of the signed record |
| Was it seen here before? | the gateway's record of stamps used |
| May this gateway send from this source? | the member grant signed by the network's owner (chapter 8) |
| Where does a destination live? | the route records (chapter 8) |
| Can anyone in between read it? | no: the body is sealed |

Compare this with a tunnel you know. An IPsec tunnel between two sites
also encrypts and authenticates, but the keys come from a configuration
both ends share, and a third party cannot check afterward who sent what.
Here every batch is a signed object on a paid stamp. The proof travels
with the data, and it is the same proof on a private link as on a
multicast group.

The hosts in the site notice none of it. They send and receive plain
IPv6.

## 6.2 The encapsulation, layer by layer

![The layers from an inner packet to the wire](figures/fig-06-encapsulation.svg)

*Figure 6-1. The encapsulation. An inner packet is placed in a body, the
body is sealed, the sealed body is one field of a signed record, and the
record rides a carrier that spends one stamp.*

Read the figure from the inside out.

| Layer | What it is | What it adds |
|---|---|---|
| Inner packet | one whole IPv6 packet, with no link header | the traffic |
| Packets body | a CBOR array of 1 to 256 packets, then zero padding | batching; room to hide sizes |
| Sealed body | the body under AES-256-GCM | secrecy and a 16-byte tag |
| Batch record | a CBOR map of ten keys | who, which network, which key |
| Carrier | a transaction: one input that spends a stamp, one output that holds the record | the signature and the payment |
| Link frame, or BEEF object frame | the two ways a carrier travels | delivery |

Two words are used throughout. **Inner** means the packet's own
addresses, which belong to a site. **Outer** means the addresses at which
gateways reach each other, which the specification calls **locators**.
The inner addresses of one virtual network mean nothing to the network
underneath.

There are two carriers for a batch, and the record is the same on both.

| Carrier | Reaches | Sealed |
|---|---|---|
| The unicast link: a TCP stream between two gateways | one known gateway | always, at a site gateway |
| The network's topic on the object plane (the multicast guide, Chapter 5) | every member that asked for the topic (the multicast guide, Chapter 6) | by default, to a key that lasts one period |

A unicast packet for a known site goes on the link to that site's
gateway. A packet for a group, or for a destination that no route
record covers, goes to the topic and reaches every member at once.

## 6.3 The carrier and the stamp

Chapter 4 covers the stamp, the sheet and the carrier in full. A gateway
uses them with a profile of its own:

| Field | Value |
|---|---|
| Key derivation protocol | `[1, "ip gateway"]` |
| Key id of the record's key | `batch` |
| Key id of a stamp's key | the record's sheet key, 16 bytes written as 32 lowercase hex characters |
| Stamp tag | `gw` `0x01` |
| Record magic | `gwr` `0x02` |
| Made out to | no one: the stamp is open |

Three points follow from the profile.

**The stamp is open.** A postage stamp in chapter 4 is usually made out
to one door. A batch stamp is made out to no one, because one batch on a
topic reaches many gateways, and each of them checks it from headers and
keeps its own record of stamps used.

**Nothing is configured per sender.** The record names its publisher and
a sheet key. A reader derives the stamp's key from those two values, so
it needs no list of senders' keys.

**By default a batch spends no coin.** The carrier is built so that it
cannot be mined: its lock time lies far in the future and its input is
not final. The stamp is evidence that a funded key signed. Its minter
takes the coin back later with a sweep.

## 6.4 The batch record

![Key map of the batch record](figures/e-batch-record.svg)

*Figure 6-2. The batch record. A CBOR map has no byte offsets, so the
figure lists each key with its name, type and bound.*

| Key | Field | Type | Rule |
|---|---|---|---|
| 0 | magic | 4 bytes | `gwr` `0x02`. A record of another version is refused, never passed over |
| 1 | publisher | 33 bytes | the sending gateway's identity key |
| 2 | network | 32 bytes | the network's TopicID (chapter 8) |
| 3 | seq | unsigned integer | 1 or more. Never repeats for a publisher and network while the publisher runs |
| 4 | sheet key | 16 bytes | what the stamp's key is derived from |
| 5 | payload type | 0 to 255 | what the body is. 0 is refused |
| 6 | suite | 0 to 255 | how the body is sealed. 0 is not sealed |
| 7 | key reference | 0 to 64 bytes | which key opens the body. Empty when the suite is 0 |
| 8 | body | 1 or more bytes | the payload, sealed or not |
| 9 | created | unsigned integer | the publisher's clock, Unix microseconds |

All ten keys are present in every record. The encoding is deterministic
CBOR (RFC 8949 section 4.2.1), and a reader refuses anything that is not
the one exact encoding of what it decodes to: an indefinite length, a
tag, a float, a duplicate key or a trailing byte each refuse the record.
Every bound is checked before memory is allocated.

| Bound | Value |
|---|---|
| Encoded record | 1 MiB |
| Packets in a batch, and elements of any array | 256 |
| One inner packet | 1 to 9,000 bytes |
| Pairs in any map | 64 |
| Nesting | 8 levels |

Two fields are easy to misread.

**`seq` orders nothing.** It is the nonce of a sealed body and nothing
else. A number is used up when a body is sealed with it, whether the
batch is sent or not, and a gateway numbers all its links and its topic
on one network from a single count. Do not look for gaps in it the way
the object plane looks for gaps in a SeqNum (the multicast guide,
Chapter 5).

**`created` is advisory**, with one exception in section 6.7: the first
offer on a stream is judged by it.

The rule for keys a reader does not know is worth learning, because the
same rule returns in every record of chapter 8:

| Unknown key | A reader that does not know it |
|---|---|
| 10 to 63 | keeps it, writes it back, ignores it |
| 64 and above | refuses the record |

So a later field that a router must obey can be added above 63, and no
old router will pass it over in silence. A field that is only a hint
goes below 64.

### Payload types

| Value | Body, before sealing |
|---|---|
| 1 | packets: a CBOR array of 1 to 256 byte strings, each one packet, then zero or more zero bytes of padding |
| 2 | a key offer (section 6.7). Never sealed |
| 3 | a handover of a topic's period secret, 57 bytes (section 6.8). Always sealed, on a link only |
| 4 | a probe of a quiet link, or its answer, 1 to 64 bytes. Always sealed, on a link only |
| 5 | a hop carrier: one frame of a link that crosses a transit station (section 6.12) |

The record does not say which IP version a packet is. A site gateway
carries IPv6 only and drops anything else under a counter.

## 6.5 Packing packets

A packets body is a CBOR array. Each element is a byte string holding
one whole packet from its first header byte, with no Ethernet header.
After the array come zero bytes of padding, and nothing else.

The example below is the suite 1 body of the published vectors. It holds
two packets and seven bytes of padding.

```text
0000  82 58 30 60 00 00 00 00 08 3a 40 20 01 0d b8 01
0010  00 00 00 00 00 00 00 00 00 00 01 20 01 0d b8 02
0020  00 00 00 00 00 00 00 00 00 00 02 80 00 00 00 00
0030  01 00 01 58 28 60 00 00 00 00 00 00 00 00 00 00
0040  00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00
0050  00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00
0060  00 00 00 00
```

Decode it by hand:

| Bytes | Meaning |
|---|---|
| `82` | a CBOR array of 2 elements |
| `58 30` | a byte string of 48 bytes: packet 0 |
| `60 00 00 00` | IPv6, traffic class 0, flow label 0 |
| `00 08` | payload length 8 |
| `3a` | next header 58, ICMPv6 |
| `40` | hop limit 64 |
| 16 bytes | source `2001:db8:100::1` |
| 16 bytes | destination `2001:db8:200::2` |
| `80 00 00 00 00 01 00 01` | the 8-byte payload: an echo request |
| `58 28` | a byte string of 40 bytes: packet 1 |
| 40 bytes | a bare IPv6 header |
| 7 zero bytes | padding |

Packet 1 in this vector is a bare header with both addresses unspecified.
It exercises the body's format. A gateway that opened this batch would
write packet 0 to its site and drop packet 1 at the forwarding checks of
section 6.10, because a source must be a real unicast address inside
the sender's grant. Each packet of a batch is judged on its own.

Why batch at all? Each batch costs one stamp and one signature, so
sixteen packets in one batch cost a sixteenth of the proof each. Section
6.13 puts numbers on the bytes.

## 6.6 Sealing, and what the middle sees

![What a sealed batch shows and hides](figures/fig-06-seal.svg)

*Figure 6-3. One batch record. Amber fields are signed. The green field
is also encrypted. The fields marked as bound are tied to the sealed body
as associated data.*

Two things protect a batch, and they cover different fields.

**The signature covers the whole record.** The carrier's record key
signs SHA-256 of the record, so no field can be changed in flight. This
is the provenance half.

**The seal covers the body.** The body is encrypted with AES-256-GCM. Six
other fields are fed to the cipher as associated data, which means the
body opens only under the same publisher, network, payload type, suite
and key reference it was sealed with. A sealed body lifted out of one
record and placed in another does not open.

![The associated data of a sealed body](figures/e-seal-aad.svg)

*Figure 6-4. The associated data of a suite 1 body, 120 bytes: the
magic, the publisher, the network, one byte each for payload type and
suite, and the 49-byte key reference.*

There are three suites.

| Suite | Meaning | Key reference | Used on |
|---|---|---|---|
| 0 | not sealed | empty | offers; clear topic traffic where a network allows it |
| 1 | one-time keys on secp256k1, HKDF-SHA-256, AES-256-GCM | 49 bytes | links and hop links |
| 2 | a key for one period, handed to members pairwise | 20 bytes | the topic |

A record whose suite a reader does not know still decodes. The reader
drops it and counts it.

> **Privacy and provenance.** A station between two gateways, or a host
> on the multicast tree, sees the publisher's key, the network's TopicID,
> the sizes and the timing of batches. It does not see an inner address,
> a port, a protocol or a byte of payload. Compare a plain IP network,
> where every hop reads both addresses of every packet. The seal does not
> hide the fact that a gateway is sending, or how much. Batches on stamps
> of one sheet can be linked to one another. Padding after the array is
> the seam left for hiding sizes; how much to pad is not yet specified.

## 6.7 The key offer and forward secrecy

A gateway that will receive sealed traffic publishes an **offer**: a
one-time public key that one named peer may seal to. The offer is itself
a batch record, of payload type 2 and suite 0, on a stamp of the
offering gateway. The carrier's signature is the offer's signature.

![Anatomy of the 87-byte key offer body](figures/e-offer.svg)

*Figure 6-5. The key offer body, 87 bytes.*

| Offset | Size | Field | Rule |
|---|---|---|---|
| 0 | 1 | version | `0x02`. Version 1 named no receiver and is refused |
| 1 | 33 | one-time key | a fresh public key. Its private half is held in memory only |
| 34 | 33 | receiver | the identity key of the one gateway the offer is made out to |
| 67 | 16 | answers | the reference of the receiver's own one-time key that the offering end had taken on this stream, or zero |
| 83 | 4 | not after | Unix seconds. The offer, and every key made from it, ends here |

The **reference** of a one-time key is the first 16 bytes of its SHA-256.

**Worked example.** The offer of the published vectors, decoded:

```text
0000  02 03 4e e1 3e 12 c8 76 75 8e f3 12 5c 54 6c e0
0010  b3 07 fc ba 82 64 e6 05 68 4b 50 58 cc 1f 5e 93
0020  fe be 02 8f 55 75 a4 20 48 33 5e 68 c5 d4 ca 5a
0030  a2 b6 4a 5f a8 dd 43 48 d5 ac 78 96 a5 92 a8 c1
0040  b5 6c d5 00 00 00 00 00 00 00 00 00 00 00 00 00
0050  00 00 00 69 55 d5 20

version      0x02
one-time key 034ee13e...5e93febe
receiver     028f5575...c1b56cd5
answers      00000000000000000000000000000000
not after    1767232800
reference of the one-time key  6d863dd47360944123e73aae7c231f15
```

The answers field is zero: this is the first offer on a stream. The
record that carries it is 204 bytes, with payload type 2, suite 0, an
empty key reference and seq 1.

### From an offer to a key

To seal to receiver R on network N, sender S makes a one-time key of its
own for R's offer and computes:

```text
e       = a one-time key S makes for this offer
point   = ECDH(e private, R one-time public)
prk     = HKDF-Extract(salt = "ip gateway seal v1", input = point.x)
key     = HKDF-Expand(prk, info = suite | e public | R one-time public
                      | S identity | R identity | N, 32 bytes)
key ref = e public | first 16 bytes of SHA-256(R one-time public)
```

The key reference travels in the clear at key 7 of the record. Its first
33 bytes are S's one-time public key, and its last 16 name which of R's
offers was used. R reads it, finds its own one-time private key, and
derives the same key.

| Item | Value |
|---|---|
| Cipher | AES-256-GCM, 16-byte tag |
| Nonce | 4 zero bytes, then `seq` as 8 bytes |
| Associated data | figure 10.4 |
| Sealed | the whole body |

**Worked example.** The vectors seal the body of section 6.5 under the
offer above, with seq 7:

```text
key reference (49 bytes)
  sender's one-time key    024a050f...b841ef9b
  reference of the offer   6d863dd47360944123e73aae7c231f15
nonce 000000000000000000000007
body before sealing   100 bytes
sealed body           116 bytes = 100 + 16-byte tag
the record            283 bytes; payload type 1, suite 1, seq 7
```

The generator opens the sealed body again with the receiver's one-time
private key and gets the same 100 bytes back.

### Why a key taken later opens nothing

Neither one-time private key is ever written to disk, and each is
destroyed on a schedule:

| Event | What happens |
|---|---|
| A later offer of the peer's is taken | the sender destroys its one-time key and the key for the older offer |
| An offer ends | the receiver destroys its one-time key and every key agreed under it |
| A stream opens | both ends start clean and offer again |
| The process stops | nothing on disk opens anything that was sent |

This is **forward secrecy**. An identity key signs; it never decrypts. An
attacker who records a link for a month and then takes a gateway's disk
and identity key can open none of the recording. An attacker who takes a
running gateway's memory opens at most the offers that have not ended.

An offer lasts two periods, and a new one is made every period. The
period is the network's (one hour by default), and both ends of a link
use the same one. The rules for whoever is shown an offer:

| Rule | Why |
|---|---|
| An offer made out to another gateway is refused | one read off another stream is worth nothing elsewhere |
| An offer that has ended, or that ends more than two periods and one minute ahead, is refused | a wrong clock or a withheld offer cannot pin a key for long |
| Of a peer's offers, the one that ends last is sealed to | there is no counter to compare |
| Sealing to an offer stops one minute before it ends | clocks differ |
| At most 16 keys are agreed under one offer | a peer needs one, and a few more only if it restarts |

## 6.8 The link

A link is a TCP stream between two gateways of one network; its frames
and bounds are document T ([BEEF over IP](../brc-284-beef-over-ip.md)), sections 2 and 3. The stream
is trusted for nothing. Everything is checked from the carrier, its sheet
and block headers, so an attacker who takes over the stream can drop
frames and learn nothing more.

![Anatomy of a link frame](figures/e-link-frame.svg)

*Figure 6-6. A link frame: a 4-byte length that counts the kind byte and
the object, the kind byte, then the object.*

| Kind | Object |
|---|---|
| 1 | a sheet: Atomic BEEF of the sheet alone, with its Merkle path |
| 2 | a carrier: the raw transaction |
| 3 | "send me this sheet": its 32-byte transaction ID |
| 4 | a certificate of an inner address of the sender's (chapter 5) |
| 5 | "show me your certificates again": no object |
| 6 | reserved for a piece of a sheet; not defined, skipped like an unknown kind |
| 7 | a beat: no object and no stamp, sent only after the opening; it says only that the stream still carries, so a cut path can be noticed quickly. An end that does not know it skips it |

A frame of an unknown kind is skipped and counted. A length outside 1 to
1 MiB plus 64 KiB plus 1 ends the stream.

Kinds 4 and 5 matter only at a link end set to deliver packets from
certified addresses alone. Such an end looks at no certificate before
the peer's first offer on the stream has verified, checks at most 16 on a
stream, and runs the whole check of chapter 5 against the peer's identity
key. Each one that passes adds an address to the stream's set, and a
packet whose source is not in the set is dropped alone
(`forged_source`). A certificate that came too early is asked for again
with one kind 5 frame. A certificate taken is checked again at least
once a minute while the stream lasts, and one that no longer passes (its
registration spent, where the end sees spends, or its block reorganized
away) is dropped from the set (`certificates_dropped`), so a withdrawn
address stops counting within a minute. Such an end must have a view of
spends: with none it does not run, and a view that does not answer
refuses the certificate.

A site gateway may ask for certified sources too. It is an option, off
by default. Off, the site gateway skips kind 4 frames and judges a source
by grants alone. On, it must take certificates on its links as a link
end does, and it must refuse a packet whose source sits in the signer's
own grant unless the signer has shown a certificate for that exact
address on its current stream (`in_not_certified`). A source a border
gateway signs for on behalf of a peer network or the Internet is not the
border's own and needs no certificate.

Note what kind 1 saves. A carrier is checked against its sheet, and the
sheet is a mined transaction with a Merkle path. A gateway sends a sheet
once, before the first carrier that spends one of its stamps, and
afterward each carrier is only the raw transaction. If a stream lost its
start, the receiver holds the carrier for up to 30 seconds and asks for
the sheet with a kind 3 frame.

![Ladder from a stream opening to sealed traffic and rekey](figures/fig-06-link-ladder.svg)

*Figure 6-7. A link from its first offer to sealed traffic, and the new
offers of the next period.*

Follow the ladder.

1. **Who opens.** Of two gateways, the one with the lower identity key
   opens the stream. No negotiation is needed.
2. **The opener offers first.** It sends its sheet and an offer made out
   to the other end. The answering end spends no stamp until that offer
   has been verified, so connecting to a gateway costs its owner nothing.
   A stream that brings no offer within 10 seconds is ended.
3. **The first offer must be fresh.** Its `created` time must lie within
   the last 70 seconds and no more than one minute ahead. An offer names
   no stream, so without this rule an old offer read off the wire would
   serve anyone.
4. **The answer.** The answering end sends its own sheet and an offer
   whose answers field holds the reference of the opener's one-time key.
5. **The proof.** The opener offers a second time, naming the answering
   end's offer. Now both ends hold an offer that answers one they made on
   this stream. The link is **proven**, and only a proven link carries
   traffic.
6. **Traffic.** Each end seals to the other's offer that ends last.
7. **Rekey.** Every period each end makes a new offer. When the peer's
   new offer is taken, the keys of the older one are destroyed.

A quiet link is kept alive by **probes**: a sealed batch of payload type
4 whose first byte is `0x01` (asks) or `0x02` (answers). Each end states
its own probe interval in its offers, under key 10 of the batch record,
in milliseconds. Both use the longer of the two; the default is 30
seconds. In the vectors, an offer's record states `30000`. An end that
sees no sign of life for two intervals (three at the answering end) ends
the stream, and its flows move to another gateway of the same site if
there is one.

A probe is a batch, so it costs a stamp. A sign of life is a checked
record that only the peer could have made for this gateway on this
stream; a TCP acknowledgment is not one.

### The topic key and the handover

The topic has many receivers, so a one-time key per receiver does not
fit. Under suite 2 a sender draws a fresh random secret for each period
and hands it to each member over the link with that member.

```text
ctx     = suite (1 byte, 0x02) | publisher (33) | network (32)
          | run id (16) | period (4)
key     = HKDF-Expand(PRK = the period's secret,
                      info = "ip gateway topic seal v1" | ctx, 32 bytes)
key ref = run id (16) | period (4)
```

![Anatomy of the 57-byte handover body](figures/e-handover.svg)

*Figure 6-8. The handover body, 57 bytes. It travels sealed under suite
1, so the secret in it is never in the clear.*

**Worked example.** The handover of the vectors:

```text
0000  01 4f 21 2d cc ba c3 73 7f f8 97 e0 1c 4d 15 a4
0010  90 00 00 00 03 9b c3 ea 14 71 2c 5e bb 97 e4 8f
0020  b3 65 d9 23 a6 97 ac 38 b1 14 56 5a 17 01 f1 a8
0030  c6 75 64 13 67 69 55 d5 20

version   0x01
run id    4f212dccbac3737ff897e01c4d15a490
period    3
secret    32 bytes
not after 1767232800
```

A topic batch sealed with this secret carries the 20-byte key reference
`4f212dcc...4d15a490` then `00000003`. A member that holds the handover
finds the secret by that reference and derives the key itself.

No secret is derived from another, so a member that is removed reads on
only to the end of the last period it was handed. A restart is a new
run, with a new run id and new secrets. Secrets and keys live in memory
only: a sender destroys them when the period ends, a receiver two
minutes later.

## 6.9 The signed static file

A gateway must know two things before it forwards: which key may send
from which prefixes, and where each prefix lives. In the simplest
deployment the network's owner signs one file that lists both, and every
gateway reads it at start. Chapter 8 covers the same records looked up
one by one.

![Key map of the static file envelope and table](figures/e-static-file.svg)

*Figure 6-9. The static file: an envelope of five keys around a table of
seven.*

| Envelope key | Field | Form |
|---|---|---|
| 0 | magic | `gwf` `0x01` |
| 1 | kind | 1 a table. 2 and above are single records (chapter 8) |
| 2 | body | the table, as bytes |
| 3 | signer | 33-byte key |
| 4 | signature | DER, 8 to 72 bytes |

| Table key | Field | Form |
|---|---|---|
| 0 | magic | `gwt` `0x01` |
| 1 | network | the TopicID |
| 2 | sequence | 1 or more |
| 3 | issued | Unix seconds |
| 4 | expiry | Unix seconds, after issued |
| 5 | grants | a list of 0 to 1,024 member grants |
| 6 | routes | a list of 0 to 1,024 route records |

The signature is over SHA-256 of the envelope magic, the kind as two
bytes, and the body. It is made with the signer's child key for key id
`grants`, which anyone can compute from the signer's identity key. The
file is at most 1 MiB.

**Worked example.** The static file of the vectors is 763 bytes:

```text
Table: sequence 4, issued 1767225600, expiry 1767312000, 2 grants, 2 routes
grant:  member 02b60322...  192.0.2.0/24 max 32, 2001:db8:200::/48 max 56   role 1
grant:  member 028f5575...  2001:db8:100::/48 max 64    role 1   site site-a
route:  gateway 028f5575...  2001:db8:100:1::/64   site site-a   preference 100
        locator 2001:db8:ffff::a      priority 0
route:  gateway 02b60322...  2001:db8:200::/56     preference 100
        locator 198.51.100.7          priority 0  weight 5
        locator 2001:db8:ffff::b      priority 1
```

Read the first grant and its route together. The owner lets gateway
`028f5575...` use `2001:db8:100::/48`, in pieces no longer than /64. The
gateway says that `2001:db8:100:1::/64` lives behind it, and can be
reached at the outer address `2001:db8:ffff::a`. The route lies inside
the grant, so it is accepted.

A gateway runs fourteen checks on the file, in a fixed order, and refuses
the whole file at the first failure:

| Step | Check | Refused as |
|---|---|---|
| 1 | the file is at most 1 MiB | `bounds` |
| 2 | the envelope parses: five keys, no other | `form`, `critical` |
| 3 | the signature is the signer's, under its `grants` key | `signature` |
| 4 | the signer is the network's owner | `signer` |
| 5 | the envelope kind is 1 | `kind` |
| 6 | the table parses, with every grant and route: forms, bounds, list order | `field`, `critical` |
| 7 | every grant and route names the table's network, which is this network | `network` |
| 8 | the table was issued no more than five minutes ahead of the clock | `expired` |
| 9 | the table has not expired | `expired` |
| 10 | its sequence is not below the highest taken | `sequence` |
| 11 | no grant of evidence kind 1 carries evidence bytes | `field` |
| 12 | every route shows authority of kind 1, with no evidence bytes | `authority`, `field` |
| 13 | every prefix of every route lies inside a prefix its gateway was granted, and is no longer than that prefix's maximum length | `authority` |
| 14 | the route names the site of the grant that covers it, or neither names one | `site` |

The vectors carry 19 files that a reader must refuse, each with the check
that refuses it. A few of them:

```text
signer     signed by a gateway, not the owner
signature  signed with the identity key itself, not the grants key
expired    issued six minutes ahead of the clock
sequence   a sequence below the highest taken
authority  a route outside its gateway's grant
authority  a route longer than the grant's maximum length
authority  a route under another site than its grant's
field      unknown key 64 in the table
```

An expired grant or route inside a live table does not refuse the file.
It simply grants and reaches nothing. A gateway keeps the sequence and
the hash of the table it took on disk and refuses a different table
under the same sequence, so a restart cannot be used to roll it back.

## 6.10 Checks at a receiving gateway

A receiver stops at the first failure. Each failure has a counter, and
the counter names are the vocabulary you will use to diagnose a gateway in
chapter 15.

### A batch on a link

| Step | Check | Refused as |
|---|---|---|
| 1 | at a site gateway: the record is for this network, and is not packets under any suite but 1. The stamp is not looked at | `link_screened` |
| 2 | the carrier parses within bounds and its record is version 2 | `refused` |
| 3 | the record names the peer as publisher | `not_allowed` |
| 4 | the sheet is held; if not, the carrier waits and the sheet is asked for | `park_full`, `park_aged` |
| 5 | the carrier checks on its sheet: it cannot be mined, its keys derive from the publisher, the face value, the stamp was not used here, the signatures | `duplicate`, `double_use`, `stale`, `refused` |
| 6 | the record is for this network | `wrong_network` |
| 7 | the payload type is known; an offer, a handover and a probe go to their own handling | `skipped`, `bad_offer`, `other_offer`, `bad_handover` |
| 8 | packets are sealed | `clear_refused` |
| 9 | the body opens under a key agreed with one of this gateway's live offers | `unopened` |
| 10 | the opened body is 1 to 256 packets of at most 9,000 bytes, then only zero padding | `bad_body` |
| 11 | each packet passes the packet checks below | per packet |

Notice the order. Step 1 costs almost nothing and comes before any
signature. The stamp is taken at step 5, only after the record is known
to come from the peer.

### A batch on the topic

On the topic the record is judged before the stamp. A copy of a batch
shown under another name must leave the stamp unused, or anyone could
use up a publisher's stamps by replaying its batches where they do not
belong.

| Step | Check | Refused as |
|---|---|---|
| 1 | the delivery record parses and names this network's carry name | `topic_framing`, `topic_wrong_net` |
| 2 | the object is within the bound and parses as BEEF | `oversize`, `malformed` |
| 3 | its subject is a carrier: one input, no proof of its own, a version 2 record | `shape` |
| 4 | the publisher holds a live grant, and is not this gateway | `not_allowed` |
| 5 | the record is for this network and is packets; a clear batch is allowed here; a sealed one is suite 2 and its key is held | `wrong_network`, `type`, `topic_closed`, `sealed`, `no_key` |
| 6 | a clear body is 1 to 256 packets, then only zero padding | `bad_body` |
| 7 | the sheet is held, or came with the object and checks | `sheet_miss`, `bad_sheet`, `stale` |
| 8 | the carrier checks on its sheet, as on a link | `duplicate`, `double_use`, `stale`, `refused` |
| 9 | a sealed body opens and is well formed | `unopened`, `bad_body` |
| 10 | at a site gateway: the signer is a member | `topic_not_member` |
| 11 | each packet passes the packet checks below | per packet |

`no_key` at step 5 deserves a note. A sealed batch can arrive before the
handover of its period's secret. It is refused before the stamp is
looked at, so the same batch is accepted when the key arrives.

On the topic, a sheet does not travel with every batch. The first batch
a gateway sends on a sheet, and each batch whose stamp index is a
multiple of 16, carries the sheet with its Merkle path. The others name
the sheet by transaction ID.

### Each packet from the network

| Step | Check | Refused as |
|---|---|---|
| 1 | it parses as a whole IP packet | `in_malformed` |
| 2 | it is IPv6 | `in_not_ipv6` |
| 3 | it is no larger than the inner size limit | `in_oversize` |
| 4 | it carries no routing header with segments left | `in_source_routed` |
| 5 | its source is a unicast address of more than link-local scope, inside a live grant of the gateway that signed the batch | `in_source` |
| 6 | its destination is a group of more than link-local scope, or inside a live grant of this gateway's | `in_not_ours` |

Step 5 is the heart of the design. It is unicast reverse path forwarding
done with a signature in place of a routing table: the source address
must belong to the key that signed for the packet. A forged inner source
fails here at every receiver, and it failed before that at the sender's
own gateway.

Step 5 proves the prefix, not the host. A site gateway that asks for
certified sources (an option, off by default) goes one step further: a
source inside the signer's own grant must also be an address the signer
showed a certificate for on its current stream with this gateway. A
packet without one is dropped alone (`in_not_certified`). A site gateway
that does not ask stops at step 5.

Step 6 means a gateway is never a hop for another site. The network's
table ends in an unreachable default, so a packet with no route never
falls through to the host's own routing table.

### The same batch twice

| What arrived | Gateway does | Counter |
|---|---|---|
| The same carrier on a stamp used here | drops it quietly | duplicate |
| Another carrier on a stamp used here | drops it | double use |
| A stamp on a sheet too old or too young | drops it | stale |

A duplicate is normal: a batch may arrive on a link and on the topic, or
on two paths. A double use is not normal. It means the publisher signed
two different batches on one stamp. One verifier and one record of
stamps used serve every link and the topic of a network, so a batch that
arrives on both is delivered once.

The verifier's defaults: a stamp's face value is 1 satoshi; a sheet may
lie at most 144 blocks below the tip, with 1 confirmation. A gateway
holds block headers and has no view of spends, so it does not check that
a stamp is still unspent on chain. The age limit bounds that exposure.

## 6.11 Forwarding: where a packet from the site goes

A packet from the site is checked in this order. The first failure drops
it under its own counter.

| Step | Check | Refused as |
|---|---|---|
| 1 | it parses as a whole IP packet | `out_malformed` |
| 2 | it is IPv6 | `out_not_ipv6` |
| 3 | neither address is unspecified, loopback or link-local; the source is not a group; a group destination has more than link-local scope | `out_scope` |
| 4 | the source is inside a live grant of this gateway's | `out_source` |
| 5 | it carries no routing header with segments left | `out_source_routed` |
| 6 | it is no larger than the inner size limit | `out_too_big` |
| 7 | the forwarding table gives it a path | `out_local`, `out_no_path`, `out_no_route` |
| 8 | the path's queue has room | `out_queue_full` |

![Decision tree for a packet from the site](figures/fig-06-forwarding.svg)

*Figure 6-10. Step 7 in full: where a packet goes.*

| The destination | Goes | Counted as |
|---|---|---|
| a group | to the topic | sent, or `out_no_route` at a gateway with no topic to send on |
| inside a live route of this gateway, or of a gateway of its site | nowhere: the site carries its own | `out_local` |
| inside a live route of another site, with a gateway of it up | to that gateway, sealed, on its link | sent |
| inside a live route with no gateway up, or a route that has ended | nowhere | `out_no_path` |
| inside no route, but inside a grant of this gateway's | nowhere: the site carries its own | `out_local` |
| inside no route, but inside another member's grant, or inside the declared space with no grant | nowhere | `out_no_path` |
| outside the network, with an Internet border's default route live | to that border, sealed, on its link | sent, or `out_no_path` |
| anything else | to the topic | sent, or `out_no_route` at a gateway with no topic to send on |

The longest prefix with a live route decides, as in any router. A route
lives no longer than the table it came in, its own expiry, or the grant
that covers it.

The last row is the flood of a learning switch, done once and with
proof: an address nobody has claimed goes to every member, sealed to the
period key. The row above it stops that flood from covering for a
missing route. An address that a member was granted but has not
published a route for is dropped.

**More than one gateway for a prefix.** Among the gateways that hold the
longest matching prefix and whose link is proven up, the highest
preference wins. Among several with that preference, a seeded hash of
the flow picks one. The hash is scored per gateway, so when a gateway
goes down only its own flows move. This is equal-cost multipath with a
consistent hash. Gateways of one site do not link to each other.

**Tenancy.** A gateway may serve several networks. Each has its own
routing table, data device, identity, stamps, static file, verifier,
record of stamps used and counters. The hand-off to the site is bound to
exactly one network: the data device itself or an 802.1Q sub-interface.
Two networks may use the same inner prefix on one gateway, and a packet
never leaves the table of the network it arrived in. This is a VRF, with
the network's TopicID playing the part of the route distinguisher. The
difference is that the separator is under the publisher's signature.

### The two border roles

A gateway is a hop between networks in two roles only, and the network's
owner grants each. Chapter 8 gives the records.

| Role | What it does | Whose proof the far side sees |
|---|---|---|
| A border between two peered networks | runs a block for each network; a packet crosses inside the gateway and leaves in a new batch on the gateway's own stamp in the second network | the border's |
| The Internet border | carries between members and addresses outside the network, through its site | the border's, for packets from outside |

At both, the first sender's proof ends at the border, and the border
answers for what it passes. Only unicast crosses, the hop limit goes
down by one, and neither role carries a batch of the topic. Two counters
belong to the Internet border: `out_internet` counts packets from an
outside source that it signs for members, and `in_internet` counts
members' packets that it writes to its site for outside destinations.

## 6.12 Across a transit station

Two gateways may have no direct path, or may prefer to buy carriage. A
**transit station** forwards between its neighbors without belonging to
their network.

![Life of a batch across a transit station](figures/fig-06-transit.svg)

*Figure 6-11. A batch across a transit station. The link between the two
gateways stays sealed end to end.*

The link between gateways A and B is the same link as in section 6.8.
Only its stream is carried another way: each frame of it rides a **hop
carrier**, a batch of payload type 5 on a **hop link** between a gateway
and the station, or between two stations. A hop link is sealed under
suite 1 with keys of its own.

![Anatomy of the hop carrier header](figures/e-hop-carrier.svg)

*Figure 6-12. The hop carrier: a 110-byte header, then the object.*

| Offset | Size | Field | Rule |
|---|---|---|---|
| 0 | 1 | version | `0x01` |
| 1 | 1 | hop limit | 1 to 255. 4 by default at the origin |
| 2 | 33 | origin | the gateway the end-to-end stream is from |
| 35 | 33 | destination | the gateway it is for |
| 68 | 33 | previous | whoever sent the frame to the station now sending it |
| 101 | 8 | stream | not zero: one end-to-end stream |
| 109 | 1 | frame kind | 1 a sheet, 2 a carrier, 3 "send me this sheet" |
| 110 | varies | object | 1 or more bytes; exactly 32 for kind 3 |

**Worked example.** No vector is published for the hop carrier, so the
generator builds this one from the layout: a request for a sheet, from
gateway `028f5575...` to gateway `02b60322...`.

```text
0000  01 04 02 8f 55 75 a4 20 48 33 5e 68 c5 d4 ca 5a
0010  a2 b6 4a 5f a8 dd 43 48 d5 ac 78 96 a5 92 a8 c1
0020  b5 6c d5 02 b6 03 22 ff a5 c0 8b 95 c7 e4 11 48
0030  04 15 8c 6b 64 ac 85 71 9d e7 8f 2f 80 a1 2c 57
0040  72 35 5b 83 02 8f 55 75 a4 20 48 33 5e 68 c5 d4
0050  ca 5a a2 b6 4a 5f a8 dd 43 48 d5 ac 78 96 a5 92
0060  a8 c1 b5 6c d5 00 00 00 00 00 00 00 01 03 ac 58
0070  e4 4e 3e 85 dc 02 02 a6 4f 4f 89 0a d0 33 52 b8
0080  25 d5 de 8a 15 21 eb 15 19 10 7a e2 cb ac
```

Byte 1 is the hop limit, 4. At the origin the previous key equals the
origin. Bytes 101 to 108 are stream 1, byte 109 is frame kind 3, and the
last 32 bytes are the sheet's transaction ID. A station that sends this
on writes hop limit 3 and puts the neighbor it came from in the previous
field.

What a station checks, after the hop link's own carrier has passed as
any link batch does:

| Step | Check | Refused as |
|---|---|---|
| 1 | at a paying station: the channel gate admits the neighbor the frame came from (chapter 7) | `transit_refused_unfunded`, `transit_refused_slow` |
| 2 | the queue from that neighbor has room | `transit_queue_full` |
| 3 | the body parses | `transit_refused_malformed` |
| 4 | the station is not the origin, the destination or the previous key | `transit_refused_loop` |
| 5 | the hop limit is above 1 | `transit_refused_hops` |
| 6 | a neighbor is up toward the destination, and it is not where the frame came from | `transit_refused_no_path`, `transit_refused_loop` |
| 7 | at a paying station: the gate admits that next neighbor | `transit_refused_unfunded`, `transit_refused_slow` |
| 8 | a sheet checks from headers, and is held | `transit_refused_origin` |
| 9 | a carrier's publisher is the origin | `transit_refused_origin` |
| 10 | at a paying station: the carrier's network is allowed for both neighbors | `transit_refused_network` |
| 11 | the carrier's signature and stamp verify on a sheet that neighbor showed | `transit_refused_sheet`, `transit_refused_origin`, `transit_refused_duplicate`, `transit_refused_double_use` |
| 12 | at a paying station: the meter can count the frame's two links | `transit_refused_unmetered` |
| 13 | the queue to the next neighbor has room | `transit_queue_full` |

The order matters to an operator. The gate is asked about the sending
neighbor before the frame is even parsed, so an unfunded neighbor costs
the station almost nothing; and it is asked about the next neighbor
before the origin's stamp is used, so a frame refused there can be sent
again.

The destination gateway checks the hop carrier too (`transit_malformed`,
`transit_not_ours`, `transit_loop`, `transit_origin`, `transit_stranger`,
`transit_stream`, `transit_unverified`, `transit_queue_full`), and then
treats what is inside as a frame of the end-to-end link, checked in full
as in section 6.10.

Compare a station with a transit router. It forwards by destination
toward a neighbor, lowers a hop limit, and may charge. It differs in
three ways. It checks the origin's stamp and signature on every carrier,
so it never forwards a batch nobody answers for. It checks no grant and
holds no table of any network it carries. And it holds no key of the
end-to-end link: it reads offers and carriers, and no packet.

> **Privacy and provenance.** A transit station learns which two gateways
> talk, in which network, how much and when. It can drop or delay, and
> the answer to that is a route record that lists more than one way in.
> It cannot forge, because it cannot sign as the origin, and it cannot
> replay, because the origin's stamp is used once at the destination.

## 6.13 Size arithmetic and the MTU

The **inner size limit** is a setting of the network, not something a
gateway measures. It is 1280 bytes by default and may be set from 1280
to 9,000 in the network record (chapter 8). Every gateway of a network
reads the same value.

| A packet larger than the limit | What the gateway does |
|---|---|
| from the site | answers with ICMPv6 Packet Too Big (RFC 4443, type 2) carrying the limit, at most 100 answers a second (`out_too_big`) |
| from the network | drops it (`in_oversize`) |

So the answer to "what MTU should the site use toward the gateway" is
short: the network's inner size limit. Set the MTU of the hand-off
interface to it, and let the site's router advertise it. Path MTU
discovery then works as on any IPv6 path, and the Packet Too Big answers
become a safety net and not the normal case. Hosts need nothing special.
1280 is the IPv6 minimum link MTU, so the default limit is one every
IPv6 host already handles.

Why is the limit not derived from the outer path? Because neither
carrier needs it to be. A link is a TCP stream, which cuts the byte
stream into segments that fit its path. On the topic, a carrier is a
BEEF object, and an object too large for one datagram is fragmented and
reassembled by the object plane (the multicast guide, Chapters 3 and 5). A batch of 256
packets is a few hundred kilobytes and still travels.

What the outer path does feel is the overhead. The generator works it
out from the layouts, for a suite 1 batch with no padding:

| Inner packets | Body | Sealed | Record | Carrier, at most | Added per packet |
|---|---|---|---|---|---|
| 1 of 1,280 bytes | 1,284 | 1,300 | 1,468 | 1,716 | 436 |
| 16 of 1,280 bytes | 20,529 | 20,545 | 20,713 | 20,961 | 30.1 |
| 256 of 1,280 bytes | 328,451 | 328,467 | 328,637 | 328,889 | 4.7 |
| 1 of 9,000 bytes | 9,004 | 9,020 | 9,188 | 9,436 | 436 |

Follow the first row. The array header and the byte string header add 4
bytes. The seal adds its 16-byte tag. The record adds 168 bytes: the
publisher's key, the TopicID, the sheet key, the 49-byte key reference
and the CBOR framing. The carrier adds up to 248 more for the
transaction around the record, most of it the two signatures. A link
frame adds 5.

Two lessons for design:

- **A lone packet is expensive.** About 436 bytes ride with one packet,
  whatever its size. An interactive flow of small packets pays that on
  each one. Batching is how the cost falls: at 16 packets it is about 30
  bytes each, less than an IPsec tunnel header.
- **One inner packet does not fit one outer datagram.** A 1,280-byte
  packet makes a carrier of about 1,700 bytes. On a link TCP hides this.
  On the topic, with a 1,500-byte path, such an object is at least two fragments.
  Where the multicast path has jumbo frames (the multicast guide, Chapter 7), a single-packet
  batch fits one datagram.

## 6.14 The counters as a diagnosis vocabulary

Every refusal in this chapter has a name, and a gateway exposes each as
a counter, per network. Learn them by family.

| Family | Counts | Section |
|---|---|---|
| `out_*` | packets from the site, refused before sending | 10.11 |
| `in_*` | packets from the network, refused after a batch opened | 10.10 |
| link batch checks: `link_screened`, `not_allowed`, `park_full`, `park_aged`, `wrong_network`, `skipped`, `bad_offer`, `other_offer`, `bad_handover`, `clear_refused`, `unopened`, `bad_body` | batches refused on a link | 10.10 |
| topic batch checks: `topic_framing`, `topic_wrong_net`, `oversize`, `malformed`, `shape`, `type`, `topic_closed`, `sealed`, `no_key`, `sheet_miss`, `bad_sheet`, `topic_not_member` | batches refused on the topic | 10.10 |
| `duplicate`, `double_use`, `stale`, `refused` | the stamp and carrier check | 10.10 |
| `transit_refused_*`, `transit_*` | hop carriers, at a station and at the destination | 10.12 |

A short field guide, symptom first:

| You see | It usually means |
|---|---|
| `out_source` rising | a host in the site uses an address outside the gateway's grant |
| `out_no_path` rising | a route exists for the destination but no gateway of that site has a proven link |
| `in_source` rising for one peer | that peer sends from addresses its grant does not cover, or its grant has expired |
| `unopened` after a restart | the peer sealed to an offer this gateway no longer holds; a new stream starts clean and offers again |
| `no_key` on the topic | topic batches arrive before the handover of their period |
| `duplicate` steady | normal with more than one path |
| `double_use` above zero | a publisher signed two batches on one stamp: investigate that publisher |
| `stale` rising | the sender's sheets are older than the age limit, or this gateway's headers lag |
| `out_too_big` steady | the site's MTU is above the network's inner size limit |

## Summary

| Idea | What to remember |
|---|---|
| The batch | 1 to 256 inner IPv6 packets, or one control body, in a signed record on a carrier that spends one stamp |
| The record | ten CBOR keys, all present; unknown keys 10 to 63 are ignored, 64 and above refuse the record |
| Two carriers | the link (a TCP stream to one gateway) and the network's topic (every member) |
| Signed and sealed | the signature covers the whole record; the seal covers the body and binds six other fields |
| Suite 1 | one-time keys from an 87-byte offer; forward secret; used on links |
| Suite 2 | a random secret per sender and period, handed to members in a 57-byte handover; used on the topic |
| Proven link | traffic flows only after an offer made on this stream is answered |
| Source check | an inner source must lie inside a live grant of the key that signed the batch |
| Never a hop | a gateway delivers only to its own grant, except in a border role the owner granted |
| Transit | a station forwards hop carriers (110-byte header, hop limit 4), checks stamps and signatures, reads no packet |
| MTU | the network's inner size limit, 1280 by default; not derived from the outer path |
| Counters | every refusal has a name; the names are the diagnosis vocabulary |

## Review questions

1. A batch record arrives with a key 12 the reader has never seen, and
   another with a key 70. What does the reader do with each, and why are
   the two treated differently?
2. An attacker copies a sealed body out of a batch for network N and
   places it in a record of its own for network M, on its own stamp. At
   which step does the receiver refuse it?
3. An attacker records a link for a week, then obtains the identity key
   and the disk of the receiving gateway. What can it decrypt?
4. Why does the answering end of a stream spend no stamp until the
   opener's first offer has verified?
5. A gateway receives the same carrier on a link and on the topic. How
   many times are its packets delivered, and which counter moves?
6. A network's inner size limit is 1280. A host in a site sends a
   1,400-byte packet. What happens, and what should the operator change?
7. A site gateway receives a batch whose packets are destined for a
   prefix granted to another site. Which check drops them?
8. What can a transit station read of a batch it forwards, and what can
   it not?
9. Sixteen 1,280-byte packets are sent as one batch on a link. About how
   many bytes of overhead does each packet carry?
10. A topic batch arrives sealed under a period whose handover has not
    arrived. Is its stamp used up?

### Answers

1. It keeps key 12, writes it back and ignores it. It refuses the record
   with key 70. Keys below 64 are hints an old reader may pass over;
   keys of 64 and above are fields a reader must obey, so a reader that
   does not understand one must not act on the record.
2. At step 9 of the link checks or of the topic checks: the body does
   not open. The network and the publisher are part of the associated
   data, and the publisher's identity is part of the key derivation.
3. Nothing of the recording. One-time private keys are never on disk and
   are destroyed when their offers end. The identity key signs and
   derives stamp keys; it decrypts nothing.
4. So that connecting to a gateway costs its owner nothing. A stranger
   can open streams; it cannot make the gateway spend stamps without
   first showing a valid, fresh offer on a stamp of its own.
5. Once. One verifier and one record of stamps used serve every link
   and the topic. The second copy is the same carrier on a stamp used
   here: `duplicate`.
6. The gateway drops it, counts `out_too_big` and answers with ICMPv6
   Packet Too Big carrying 1280. The operator should set the MTU of the
   site's hand-off to 1280, or have the owner raise the limit in the
   network record.
7. Step 6 of the packet checks, `in_not_ours`. The destination is not
   inside a live grant of this gateway's.
8. It reads the hop carrier header (origin, destination, previous,
   stream, kind) and the carrier's record fields that are not sealed:
   publisher, network, payload type, suite, key reference, sizes and
   times. It cannot read any inner packet; it holds no key of the
   end-to-end link.
9. About 30 bytes each (20,961 less 20,480, over 16), plus 5 bytes of
   link frame for the whole batch.
10. No. It is refused as `no_key` before the stamp is looked at, so the
    same batch is taken once the key arrives.

## Specifications

| Document | Used for |
|---|---|
| BRC-286, IP over BEEF (document E of the set) | the whole chapter |
| BRC-283, Internet Postage (document A) | the stamp, the sheet and the carrier (chapter 4 covers them in full) |
| BRC-288, Virtual network records (document F) | grants, route records, borders and transit records (chapter 8) |
| BRC-287, Payment channel (document D) | the gate a paying transit station reads (chapter 7) |
| BRC-148, BRC-149 | the topic's carrier (the multicast guide, Chapter 5) |
| BRC-223 | interest in the topic (the multicast guide, Chapter 6) |
| BRC-42, BRC-43, BRC-95 | key derivation and Atomic BEEF |
| RFC 8949, RFC 5869, RFC 4443 | deterministic CBOR, HKDF, ICMPv6 |

The specifications are in the
[docs directory](../) of this repository, with the published vectors in
`vectors/` and a second, independent reader in `vectors/beefip.py`.
`tools/examples-ch06-08` builds every worked example of this chapter
from those vectors and decodes each one back. The first implementation
of the gateway is bgateway.
