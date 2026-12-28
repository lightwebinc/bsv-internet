# Chapter 4: Postage

## In this chapter

After this chapter you will be able to:

- say why a station that answers strangers wants a cost on each request,
  and what a stamp gives that a password, a puzzle or a payment does not
- follow a stamp from the transaction that mints it to the transaction
  that takes its coin back
- read a carrier byte by byte: its one input, its one output, the record
  and the payload inside it
- explain to a colleague how a door proves a transaction was mined with
  nothing but block headers
- walk the ten checks a door runs, in order, and name the refusal each
  one gives
- tell the three profiles apart: a stamp that buys a topic, a host's
  open stamp, and a proof that a topic belongs to a key
- read a door's 59-byte terms and the messages that carry a proof
- state exactly what a stamp proves and what it does not

All integers in payloads and terms are big-endian. The integers inside a
transaction keep the transaction's own little-endian encoding.

## 4.1 Why put a cost on a stranger's request

In topic interest a receiver asks an edge for a topic (the multicast
guide, [Chapter 6, *Topic interest*](https://github.com/lightwebinc/bsv-multicast/blob/main/docs/guide/06-topic-interest.md)). The edge that grants the request spends something: a slot in a
table, a join upstream, a stream of traffic toward the receiver. A
request costs the asker one small datagram. Any service with that shape
can be exhausted by anyone who can send datagrams.

Network engineers have met this before, and each of the usual answers
gives up something.

| Answer | What it costs the asker | What it gives up |
|---|---|---|
| An access list or an account | nothing per request | strangers: someone must enroll every asker first |
| A puzzle (hash work per request) | electricity, burned | the work is gone, and a phone pays more than a server farm |
| A payment per request | money, to the receiver | the receiver must be known, online and trusted before the first request |
| A rate limit per source address | nothing | it limits the address, and a source address is easy to change |

A **stamp** takes a fourth road. The asker commits coin on the chain,
where everyone can see it was committed, and then shows a signed proof of
that commitment with each request. The proof cannot be faked, it names a
key that can be held to account, and no account or service stands in the
middle. By default the coin is not spent by being shown: the asker gets
it back when it is done.

> **Privacy and provenance.** A stamp names a key, not a person. The key
> is one its holder made for the purpose; nothing in a stamp says who
> that is. What a stamp adds to a request is provenance: this request
> comes from whoever holds that key, and that key tied up coin to send
> it.

## 4.2 The parts, and one life

![Life of a stamp](figures/fig-04-life-of-a-stamp.svg)

*Figure 4-1. A stamp's life in the default form. Amber boxes are on the
chain and provable from block headers.*

Five terms carry the whole chapter.

| Term | What it is |
|---|---|
| **Sheet** | one mined transaction whose outputs include stamps |
| **Stamp** | one output of a sheet, locked to a key that the minter derives from its identity key |
| **Carrier** | the default way to use a stamp: a small transaction that spends the stamp, can never be mined, and holds one signed record |
| **Record** | the carrier's one output: a key, a payload and a signature over the payload |
| **Door** | whoever checks a stamp before acting on a request: an edge, a relay, a gateway |

The **minter** is the party that made the sheet. Its **identity** is its
long-lived public key, 33 bytes in compressed form.

Read figure 8-1 from the left. The minter builds one transaction with
many small outputs and has it mined (1, 2). That is the only step that
touches the chain until the end. To use a stamp the minter signs a
carrier (3) and hands it to a door, which checks it (4) and holds the
request for a period (5). When the minter is done it spends all its
stamps back to itself in one more mined transaction (6).

The step that surprises people is 3. A carrier is a real transaction
that spends the stamp, with a real signature. It is built so that no
miner may include it in a block for decades, so the stamp it spends
stays unspent on the chain. The signature proves the minter authorized
this use; the coin does not move. That is what "paid to oneself" means:
in the default form, using a stamp costs the minter the use of its coin
for a while, and a signature.

"By default" matters. The stamp and the check do not depend on the
carrier never being mined. Section 4.13 lists forms that are left room
and not specified yet, where a stamp is spent on the chain or pays the
door.

## 4.3 Proving a transaction was mined, from headers alone

Everything in this chapter rests on one technique that most networking
texts never needed. It is worth five minutes.

![Proving a transaction was mined from block headers](figures/fig-04-spv.svg)

*Figure 4-2. The door holds headers. The proof brings the transaction
and the hashes beside its path to the root.*

A block is a list of transactions and an 80-byte **header**. The header
holds the hash of the header before it, one 32-byte **Merkle root** that
summarizes every transaction in the block, a time, and the proof of work
that made the block expensive to produce (the multicast guide, Chapter 4, *Block, subtree, header, manifest and
bundle frames*, shows the header's layout).

The Merkle root is the top of a tree of hashes. The transaction IDs are
the leaves; each pair is hashed together, and so on upward until one
hash is left. To show that one transaction is in the tree you do not
need the other transactions. You need the sibling hash at each level:
the **Merkle path**. A checker hashes its way up and compares the result
with the root in the header.

So a door needs two things to know a sheet was mined:

- **Block headers**, which it keeps itself. They are 80 bytes each, the
  same for everyone, and can be fetched from several independent
  sources and compared.
- **The sheet and its Merkle path**, which the minter hands over. They
  are public data and need no protection in transit.

The door asks its **header source** exactly one question: is this root
the root of the block at this height on the chain with the most work?
No server is asked about the minter, the stamp or the request. A lookup
service being down does not stop a door from checking, and a lookup
service lying cannot make a door accept.

> **Privacy and provenance.** The door learns nothing from a third party
> and tells a third party nothing. The check is local arithmetic over
> data the asker supplied and headers the door already had.

## 4.4 The sheet and the stamp

A sheet is an ordinary transaction. What makes it a sheet is that some
of its outputs are stamps. It may hold other outputs too, such as
change.

![The 40-byte locking script of a stamp](figures/a-stamp-script.svg)

*Figure 4-3. A stamp's locking script: a key, a signature check, and a
tag that is pushed and dropped.*

In script notation the stamp is:

```text
<key> OP_CHECKSIG <tag> OP_DROP
```

| Part | Bytes | Meaning |
|---|---|---|
| `21` | 1 | push the next 33 bytes |
| key | 33 | a compressed public key **derived** from the minter's identity |
| `ac` | 1 | `OP_CHECKSIG`: spending the stamp needs a signature by that key |
| `03` | 1 | push the next 3 bytes |
| tag | 3 | which profile the stamp belongs to. All three profiles in this chapter use `74 69 02` (`ti` and `0x02`) |
| `75` | 1 | `OP_DROP`: the tag is data, not a condition |

Two properties of the key do the work.

**It is derived, and anyone can re-derive it.** The key is not the
identity key. It is a child of the identity key under a named protocol,
a key ID and a counterparty (BRC-42 and BRC-43; this chapter uses the
protocol `[2, "topic interest"]`). The derivation is public arithmetic:
given the identity key, the key ID and the counterparty, a door computes
the same child key and compares it with the one in the script. Only the
holder of the identity's private key can sign for it.

**The counterparty decides who can check it.** A stamp derived with a
door's key as the counterparty is **made out** to that door: only that
door, using its own private key, can recompute the child key, so the
stamp is worth nothing anywhere else. A stamp derived with the public
counterparty called *anyone* is an **open** stamp: every station can
check it.

The **face value** of a stamp is the amount of its output. The
specification sets no value. A door may set a floor.

**How many stamps on a sheet.** At most 1,023, its change outputs aside.
The limit is there so that one transaction of at most 1,024 inputs (the
stamps and one input for the fee) can take every stamp of a sheet back
at once.

## 4.5 The carrier

![A carrier transaction](figures/a-carrier.svg)

*Figure 4-4. A carrier. Rows after a variable-length field count from
that field (`+n`).*

A carrier must have exactly this shape. A door refuses anything else.

| Field | Rule | Why |
|---|---|---|
| Inputs | exactly one, spending a stamp | one stamp, one use |
| Unlocking script | one push of one signature, nothing after it | no second reading of who signed |
| Sequence | `0` | with the lock time, keeps it out of blocks |
| Outputs | exactly one: the record | one statement per carrier |
| Value | the stamp's whole value; the fee is zero | no coin leaves the stamp |
| Lock time | exactly `4102444800` (2100-01-01 00:00:00 UTC) | one rule, so two doors never disagree about one carrier |

A transaction with a lock time in the future and an input whose sequence
is below the maximum is not valid in a block before that time. With the
lock time in the year 2100 a carrier cannot be mined in the life of any
network built today.

The signature in the unlocking script is the minter's signature over the
whole carrier, made with the stamp's key. It must be **canonical**: one
push with a one-byte length opcode, a strict DER signature with a low S
value, and the signature-hash byte `0x41` (sign everything, with the
fork ID). Canonical form means one stamp use has exactly one byte
string, so two doors that compare carriers compare like with like.

![The record's locking script](figures/a-record-script.svg)

*Figure 4-5. The record, shown for the interest profile.*

The record is the carrier's one output:

```text
<key> OP_CHECKSIG <payload> <signature> OP_2DROP
```

| Part | Meaning |
|---|---|
| key | a second derived key, under the profile's record key ID, with counterparty *anyone* |
| payload | what the stamp is for, in the profile's fixed layout (sections 4.6 and 4.9) |
| signature | by the record key over the SHA-256 of the payload |

There are two signatures in a carrier and they prove different things.
The record's signature says "the identity named in this payload wrote
this payload". The input's signature says "the holder of this stamp
attached it to this carrier". Section 4.8 shows why the check needs
both, and in which order.

## 4.6 A worked example: one carrier, byte by byte

This is the case `interest: pass` from the public vector file
`postage-v1.json` of the reference implementation. The bytes were
printed by this chapter's generator
(`tools/examples-ch04-05/`), which also ran the reference verifier on
them. Every key and transaction is on a test chain built for the
vectors.

```text
0000  01 00 00 00 01 cc ce 51 8a fd b1 e0 3d e9 79 27
0010  8c 89 08 2a 56 63 2b 7a 7f 86 25 63 22 65 7c 2a
0020  a4 dc 7a 61 6b 00 00 00 00 49 48 30 45 02 21 00
0030  ec 60 a0 e0 29 d4 3e 42 fe a9 80 33 25 a7 cf 29
0040  2f 21 52 8a ae 6a 20 3f 8f 3e a1 44 9a 81 02 c8
0050  02 20 0a 8f 09 bd e2 0a 87 38 87 77 ec 99 58 bd
0060  f2 70 c7 2c 17 07 8c db ae 3d 31 fc b7 e7 b5 54
0070  10 f7 41 00 00 00 00 01 e8 03 00 00 00 00 00 00
0080  e7 21 02 03 9b 45 8f cd d3 b9 b0 7a c0 aa a2 17
0090  2e 6b 34 30 34 67 33 91 bd 34 79 ac 72 14 9d 02
00a0  81 55 29 ac 4c 7a 74 69 72 01 fd 2f 6f 60 92 4c
00b0  32 db 93 72 58 fd b1 19 24 ef 58 d2 96 4d a5 f2
00c0  e7 c9 92 41 6f 87 c9 c6 88 c2 03 24 65 3e ac 43
00d0  44 88 00 2c c0 6b bf b7 f1 0f e1 89 91 e3 5f 9f
00e0  e4 30 2d be a6 d2 35 3d c0 ab 1c 02 7f 31 eb c5
00f0  46 2c 1f dc e1 b7 37 ec ff 52 d3 7d 75 de a4 3c
0100  e1 1c 74 d2 5a a2 97 16 5f aa 20 07 a5 a5 a5 a5
0110  a5 a5 a5 a5 a5 a5 a5 a5 a5 a5 a5 a5 00 00 00 00
0120  46 30 44 02 20 44 f4 80 d4 d3 5f 1e 5f 44 3a e4
0130  47 33 64 10 90 5a 69 32 ba 45 b6 57 43 72 96 57
0140  57 66 d1 43 d4 02 20 07 b1 e2 ff fd db cd 89 31
0150  b0 cb c9 29 3f 99 7d 12 51 ac ad 15 fd 91 ab 7f
0160  d1 44 6f 61 fe 6e 40 6d 00 57 86 f4
```

The carrier is 364 bytes. Decoded:

| Offset | Bytes | Field | Reading |
|---|---|---|---|
| `0000` | `01 00 00 00` | version | 1 |
| `0004` | `01` | input count | 1 |
| `0005` | `cc ce 51 .. 61 6b` (32) | sheet's transaction ID, as hashed | displayed in reverse: `6b617adc...8a51cecc` |
| `0025` | `00 00 00 00` | output index | stamp 0 of the sheet |
| `0029` | `49` | unlocking script length | 73 |
| `002a` | `48` | push 72 bytes | one push, one-byte opcode |
| `002b` | `30 45 .. 10 f7` (71) | DER signature | by the stamp's key, over the carrier |
| `0072` | `41` | signature-hash byte | all, with fork ID |
| `0073` | `00 00 00 00` | sequence | 0 |
| `0077` | `01` | output count | 1 |
| `0078` | `e8 03 00 00 00 00 00 00` | value | 1000, the stamp's whole value |
| `0080` | `e7` | locking script length | 231 |
| `0081` | `21`, then 33 bytes | record key | `02039b45...02815529` |
| `00a3` | `ac` | `OP_CHECKSIG` | |
| `00a4` | `4c 7a` | push 122 bytes | the payload |
| `00a6` | `74 69 72 01 ..` (122) | payload | decoded below |
| `0120` | `46`, then 70 bytes | signature | by the record key over SHA-256 of the payload |
| `0167` | `6d` | `OP_2DROP` | |
| `0168` | `00 57 86 f4` | lock time | `0xF4865700` = 4102444800 |

The stamp this carrier spends is output 0 of the sheet. Its locking
script is the 40 bytes of figure 8-3:

```text
21 033791ff1b51de0b83eb9229fa0bdb99a5c0e3cad3908db111c89a6197cba414f2 ac 03 746902 75
```

It holds 1000 satoshis, and the carrier's record holds the same 1000:
the fee is zero.

![The 122-byte interest payload](figures/a-interest-payload.svg)

*Figure 4-6. The interest payload.*

The payload, from offset `00a6` of the carrier:

| Offset | Size | Field | Value in the example |
|---|---|---|---|
| 0 | 4 | magic and version | `74 69 72 01`: `tir`, 1 |
| 4 | 32 | Topic | `fd2f6f60...c9c688c2`: the TopicID the stamp buys |
| 36 | 33 | Identity | `0324653e...3dc0ab1c`: the minter |
| 69 | 33 | Door | `027f31eb...5faa2007`: the door the stamp is made out to |
| 102 | 16 | SheetKeyID | `a5a5...a5`: the key ID the stamp was derived under, one per sheet |
| 118 | 4 | NotAfter | 0: use the door's own period |

Handed to the reference verifier as a door holding the key
`027f31eb...`, with the sheet and its Merkle path, the carrier is
answered `VERIFIED`: minter `0324653e...`, value 1000, sheet at height
102, made out to this door.

## 4.7 The stamp proof

![The stamp proof](figures/fig-04-stamp-proof.svg)

*Figure 4-7. One object: the sheet's Merkle path, the sheet, and the
carrier that spends one of its outputs.*

A door that has never seen the sheet needs three things together: the
carrier, the sheet, and the sheet's Merkle path. They travel as one
object in the Atomic BEEF format (chapter 2, *Architecture from top to
bottom*, introduces BEEF), which begins with the four bytes
`01 01 01 01` and names the carrier as its subject. A stamp proof holds
exactly two transactions and one Merkle path. In the example it is 819
bytes.

Two rules about that path are easy to get wrong:

- The **sheet** must carry its own path. A path belonging to some
  ancestor of the sheet proves nothing about the stamp's output.
- The **carrier** must carry none. It was never mined, so a path on it
  is forged, and a door refuses it.

A sheet is used many times, once per stamp. Sending it with every
carrier would be wasteful, so a door can be handed the sheet once, as a
**sheet object**: the sheet alone with its own Merkle path, one
transaction and one path. The door checks it once and holds it. After
that a carrier alone is enough: it names its sheet by the output it
spends, and the door checks it against the sheet it holds without asking
its header source again.

A door should bound the size of a proof it will read. The reference
bound is 1 MiB.

## 4.8 The check

![The check as a ladder of ten steps](figures/fig-04-check-ladder.svg)

*Figure 4-8. Ten steps, in this order. The first failure ends the check
and names itself.*

A door runs the same ten steps in the same order as every other door,
and stops at the first one that fails. Each failure has a code, so two
implementations given the same bad proof report the same reason.

| # | The door checks | Code on failure |
|---|---|---|
| 1 | the bytes are within bounds and parse as a stamp proof; the carrier spends an output the sheet has; the fee is zero; the one output is a record of the profile | `REFUSED-DECODE`; `REFUSED-BUMP` for a carrier with a path, a missing sheet, or a sheet with no path |
| 2 | the carrier cannot be mined: lock time and sequence as in section 4.5 | `REFUSED-MINEABLE` |
| 3 | the input is unlocked by exactly one canonical signature | `REFUSED-UNLOCKING` |
| 4 | the payload obeys its profile's layout | `REFUSED-DECODE` |
| 5 | the record's key is the one the payload's identity derives, and the signature over the payload verifies | `REFUSED-KEY-DERIVE`, `REFUSED-SIG` |
| 6 | the spent output is a stamp with the profile's tag, and its key is the one the same identity derives; where the door asks for stamps made out to it, with the door as counterparty | `REFUSED-DECODE`, `REFUSED-KEY-DERIVE`, `REFUSED-UNBOUND` |
| 7 | the door's policy, by arithmetic: face value at least the floor; the sheet not below the height from which the door's record of stamps was cleared; this same carrier not used here before | `REFUSED-VALUE`, `REFUSED-STALE`, `REFUSED-REPLAY` |
| 8 | the carrier's input satisfies the stamp's script, and the sheet's Merkle path leads to a root the door's header source holds at that height | `REFUSED-SIG`, `REFUSED-BUMP` |
| 9 | the door's policy: the sheet's age below the tip, and its confirmations | `REFUSED-STALE` |
| 10 | the door's policy, where it has a view of spends: the stamp is unspent | `REFUSED-RETRACTED` |

**Why this order.** Steps 1 to 7 are arithmetic on bytes the door
already has. Step 8 is the first that asks the header source anything.
Whatever can be got wrong cheaply is refused before it costs a lookup,
so a flood of bad proofs costs the door arithmetic and nothing else. A
network engineer will recognize the shape: it is the same reason an
access list is evaluated before a route lookup.

**One code is not a refusal.** `ERROR` means the header source, the view
of spends or the door's own wallet could not answer. It is no verdict. A
door must not treat it as a refusal of the stamp, and must not treat it
as a pass.

**Two carriers on one stamp.** A door that keeps a record of stamps used
allows one carrier per stamp. The same carrier arriving again is
`REFUSED-REPLAY` at step 7. A *different* carrier on a stamp already
used is `REFUSED-FORK`, and that one is reported only after step 8. The
reason is subtle: before the input's signature is checked, a second
carrier may be an observer's copy of someone's record with a signature
of its own, so it proves nothing about the minter. After step 8 it
proves the minter signed two carriers on one stamp.

The public vector file exercises each step with a proof that is whole up
to that step and wrong at it. A sample, as the generator lists them:

```text
step  1  REFUSED-DECODE         fee not zero
step  1  REFUSED-BUMP           carrier with a Merkle path
step  2  REFUSED-MINEABLE       lock time one second early
step  2  REFUSED-MINEABLE       sequence not zero
step  3  REFUSED-UNLOCKING      high S
step  4  REFUSED-DECODE         payload version 2
step  5  REFUSED-KEY-DERIVE     payload names another identity
step  5  REFUSED-SIG            signature over other bytes
step  6  REFUSED-UNBOUND        stamp made out to another door
step  7  REFUSED-VALUE          under the floor
step  8  REFUSED-SIG            input does not satisfy the stamp
step  8  REFUSED-BUMP           sheet in a block no header source holds
step  9  REFUSED-STALE          not deep enough
```

### The door's policy

Nothing that is minted carries these settings. They are each door's own
choice. Two doors may differ, and a minter cannot argue with them.

| Knob | Meaning | Step |
|---|---|---|
| Floor | a stamp's least face value | 7 |
| Made out | the stamp must be derived with this door as counterparty | 6 |
| Record of stamps used | one carrier per stamp at this door | 7, 8 |
| Max age | the sheet lies no more than this many blocks below the tip | 9 |
| Min confirmations | the sheet has at least this many; the block that mined it is the first | 9 |
| Spends | a view of spends: the stamp must be unspent | 10 |

A door that follows several header sources may see more than one tip. It
refuses on age or confirmations only when every tip agrees the limit is
broken; when they disagree it gives no verdict. A lagging source must
not cause a refusal and a lying one must not cause a pass.

## 4.9 Three profiles

A **profile** is what makes a stamp belong to an application: which
derivations, which tag, which payload layout. A profile is frozen the
first time anyone mints under it, because its names are hashed into
every key.

![Three profiles of one stamp](figures/fig-04-profiles.svg)

*Figure 4-9. The three profiles defined for topic interest.*

| Profile | Magic | Payload | Record key ID | Stamp is made out to | Checked by |
|---|---|---|---|---|---|
| Interest | `tir` 1 | 122 bytes | `record` | one door | that door |
| Host | `tih` 1 | 89 bytes | `host` | anyone | any hop |
| Ownership | `tio` 1 | 73 bytes | `owner` | (spends any stamp of the sheet) | anyone |

Each payload starts with a three-byte magic, `ti` and a letter, and a
version byte. Every key in a payload is 33 bytes and must be a point on
the curve.

### Interest: a stamp that buys a topic at one door

Figure 4-6 and section 4.6 showed this payload. **One stamp buys one
topic at one door for one period.** The door holds the topic until the
earlier of its own period and the payload's NotAfter, however often the
sender refreshes with the same carrier. Withdrawing the topic frees the
topic, not the stamp.

Before a door checks the stamp it checks that the payload is addressed
to this request: the Topic is the topic asked for, the Door is the
door's own key, the Identity is the key that signed the request, and
NotAfter has not passed. A carrier that fails any of these is refused
without the stamp being looked at.

### Host: an open stamp as evidence

![The 89-byte host payload](figures/a-host-payload.svg)

*Figure 4-10. The host payload.*

A host stamp is **evidence, not a fee**. It shows that a host tied coin
to the chain because it wants a topic. It buys nothing at a door. Its
purpose is upstream: a relay that announces a topic toward the core on
behalf of many hosts can pass along proof that real hosts, each with
coin committed, asked for it.

Because the hops upstream are not known in advance, a host stamp is
derived with counterparty *anyone*. Any hop checks it with no key of its
own.

The case `pass with an end` from `host-v1.json`:

```text
0000  74 69 68 01 74 5a de 80 a0 38 c6 a3 9c 06 c4 4a
0010  d7 c2 93 12 78 8a 68 44 b0 70 01 ea 10 4b 6d a5
0020  90 15 79 14 03 24 65 3e ac 43 44 88 00 2c c0 6b
0030  bf b7 f1 0f e1 89 91 e3 5f 9f e4 30 2d be a6 d2
0040  35 3d c0 ab 1c b6 b6 b6 b6 b6 b6 b6 b6 b6 b6 b6
0050  b6 b6 b6 b6 b6 f4 86 56 ff
```

| Offset | Size | Field | Value |
|---|---|---|---|
| 0 | 4 | magic and version | `tih`, 1 |
| 4 | 32 | Topic | `745ade80...90157914` |
| 36 | 33 | Identity | `0324653e...3dc0ab1c`: the host, the sheet's minter |
| 69 | 16 | SheetKeyID | `b6b6...b6` |
| 85 | 4 | NotAfter | `0xF48656FF` = 4102444799 (unix seconds) |

A hop takes a host carrier only when its Topic is the topic of the
record that carries it, and its NotAfter is in the future and no further
ahead than one period plus the renewal window. NotAfter must not be 0
here: evidence must have an end. The hop holds the evidence until
NotAfter.

Two differences from the interest profile follow from "evidence":

- **The same carrier arriving again is taken again.** After a restart, a
  chain reorganization or by a second path, a hop may see a carrier it
  already holds. That is a pass, and the evidence still ends at the same
  NotAfter, so one stamp never stands for more than one period. A
  *different* carrier on the same stamp is still `REFUSED-FORK`.
- **Hosts do not compete.** A hop holds evidence per sender, topic and
  host. A second host's evidence for a topic is as good as the first's.
  No host claims a topic.

A hop's policy for host evidence is to ignore it, record it, or require
it. Nothing is refused for lack of evidence unless that hop requires it.
A hop that requires it must tie it to the sender that presented it,
because a host carrier is open: a hop that saw one could otherwise
present it as its own.

### Ownership: a topic named from a sheet

![The 73-byte ownership payload](figures/a-owner-payload.svg)

*Figure 4-11. The ownership payload.*

Chapter 3, *Addressing scopes*, introduced the **provable topic**, whose
name is built from a sheet:

```text
name    = "tm_pt_" + txid + "_" + n
TopicID = SHA-256(name)
```

`txid` is the sheet's transaction ID as 64 lowercase hex digits in
display order, and `n` is a decimal number from 0 to 4294967295 with no
leading zero. Any other spelling must be refused, so that every reader
derives the same TopicID. From the vector file:

```text
name     tm_pt_6b617adca42a7c65226325867f7a2b63562a08898c2779e93de0b1fd8a51cecc_0
TopicID  80213c311c9cecc1fb379cced91e81301f10c5357aed27c537e1f3428547362a
```

The vector file's refused spellings show how strict "any other spelling"
is: `_07` (a leading zero), `_4294967296` (out of range), an uppercase
hex digit, a doubled underscore, a trailing underscore.

One sheet names as many topics as its minter wants, and a topic outlives
the stamps that pay for its periods.

An **ownership proof** shows that such a topic belongs to a key. It is a
stamp proof whose carrier holds an ownership record and spends any stamp
of the sheet that the name is built from. The payload of the passing
case:

| Offset | Size | Field | Value |
|---|---|---|---|
| 0 | 4 | magic and version | `tio`, 1 |
| 4 | 32 | Sheet | `ccce518a...dc7a616b`: the sheet's ID as hashed (the name shows it reversed) |
| 36 | 4 | N | 0 |
| 40 | 33 | Identity | `0324653e...3dc0ab1c`: the owner |

Its check is shorter than the ten steps, because it pays for nothing:

| # | Check | Code on failure |
|---|---|---|
| 1 | bounds and shape, with an ownership record | `REFUSED-DECODE` |
| 2 | cannot be mined; one canonical signature | `REFUSED-MINEABLE`, `REFUSED-UNLOCKING` |
| 3 | the payload parses; the owner's record key and signature verify | `REFUSED-DECODE`, `REFUSED-KEY-DERIVE`, `REFUSED-SIG` |
| 4 | the carrier spends a stamp with the tag on the sheet | `REFUSED-DECODE` |
| 5 | the payload names that sheet; the topic formed from it and N is the one asked about, when one was asked about | `REFUSED-TOPIC` |
| 6 | the input satisfies the stamp's script, and the sheet's path leads to a held root | `REFUSED-SIG`, `REFUSED-BUMP` |

There is no floor, no record of stamps used, no age and no view of
spends. A topic does not end with its sheet.

An ownership proof says only "this topic is this key's". Acting for the
key still takes the key's signature on the request.

> **Privacy and provenance.** A provable topic is not secret. Anyone who
> sees a sheet can compute its topics, and all topics of a sheet are
> linked to each other and to the sheet's key. A station that wants
> unlinked topics mints separate sheets under separate identities.

## 4.10 A door's terms

A sender needs to know what a door asks before it mints: which modes the
door accepts, the floor, how long one stamp holds a topic. The door says
so in a 59-byte value called its **terms**.

![The 59-byte terms value](figures/a-terms.svg)

*Figure 4-12. A door's terms.*

| Offset | Size | Field | Meaning |
|---|---|---|---|
| 0 | 1 | Version | 1 |
| 1 | 33 | Door | the door's key: what a stamp is made out to |
| 34 | 1 | Accepts | the modes the hop accepts |
| 35 | 1 | Requires | the modes the hop requires |
| 36 | 1 | Flags | bit 0: stamps must be made out to the door; bit 1: a bought topic must be the sender's own provable topic |
| 37 | 8 | Floor | a stamp's least face value, in satoshis |
| 45 | 4 | Period | seconds one stamp holds a topic |
| 49 | 4 | MaxAge | blocks a sheet may lie below the tip; 0 for no limit |
| 53 | 4 | MaxObject | the largest proof object the hop takes, in bytes |
| 57 | 2 | LanePort | the port of a payment channel lane; 0 for none |

![Mode bits of Accepts and Requires](figures/a-terms-modes.svg)

*Figure 4-13. The mode bits. Bit 0 is the least significant.*

| Bit | Mode | The sender shows |
|---|---|---|
| 0 | open | nothing |
| 1 | signed | a signature on its messages (the multicast guide, Chapter 6) |
| 2 | postage | a stamp per topic beyond its free bound |
| 3 | channel | a funded payment channel with this hop (chapter 7, *The payment channel*) |

A reader takes any version of 1 or more and refuses a value shorter than
59 bytes. It ignores bytes after these and flag bits it does not know,
so a later version can append fields without breaking older readers.

A worked example, built with the reference encoder and parsed back:

```text
0000  01 02 7f 31 eb c5 46 2c 1f dc e1 b7 37 ec ff 52
0010  d3 7d 75 de a4 3c e1 1c 74 d2 5a a2 97 16 5f aa
0020  20 07 0e 02 01 00 00 00 00 00 00 03 e8 00 00 0e
0030  10 00 00 00 90 00 10 00 00 00 00
```

| Bytes | Field | Reading |
|---|---|---|
| `01` | Version | 1 |
| `02 7f 31 .. 20 07` | Door | the door's key |
| `0e` | Accepts | `1110`: channel, postage and signed; not open |
| `02` | Requires | `0010`: every sender must sign |
| `01` | Flags | stamps must be made out to this door |
| `00 00 00 00 00 00 03 e8` | Floor | 1000 |
| `00 00 0e 10` | Period | 3600 seconds |
| `00 00 00 90` | MaxAge | 144 blocks |
| `00 10 00 00` | MaxObject | 1048576 bytes |
| `00 00` | LanePort | none |

## 4.11 How postage rides in topic interest

> **Status.** This section describes wire version 1 of BRC-223, its
> signed mode. Wire version 1 is an amendment that is still open
> upstream. The published BRC-223 is wire version 0, which reserves
> these code points and assigns none of them. Sections 4.2 to 4.10 and
> 4.12 do not depend on it: a door of any protocol can run the check of
> section 4.8.

The multicast guide's Chapter 6 shows the interest messages and their
extension areas.
Postage uses code points that wire version 1 sets aside for admission by
proof. A sender sends none of them unless it signs its messages.

| Code point | Use |
|---|---|
| Message type `0x54` | PROOF: one piece of a proof object |
| Flag `0x04` in ANNOUNCE, DIGEST and PROOF | the sender asks for the hop's terms |
| Extension `0x06`, in an ACK | terms (section 4.10). Not critical |
| Extension `0x88`, in a record's area | proof: what admits the topic at this hop. Critical |
| Extension `0x08`, in a record's area | evidence: host carriers for the topic. Not critical |
| Status `0x07` | proof required |
| Status `0x08` | proof unknown: the door does not hold the sheet (send it), or cannot decide now |
| Status `0x09` | proof refused |
| Status `0x83` | a note: held, and the proof that admits it ends soon (renew) |

![Buying a topic with a stamp](figures/fig-04-wire-ladder.svg)

*Figure 4-14. One topic bought with one stamp. Amber arrows carry
proofs.*

### PROOF: handing over an object in pieces

A sheet with its Merkle path does not fit one datagram. A proof object
travels in pieces, one per PROOF message.

![A PROOF message after the BRC-223 header](figures/a-proof-piece.svg)

*Figure 4-15. A PROOF message, from offset 40. The hash is an integrity
check on the object, not a proof of who sent it; the message's own
signature is that.*

| Offset | Size | Field |
|---|---|---|
| 40 | 1 | Kind |
| 41 | 3 | Reserved, zero |
| 44 | 4 | Total: the object's length |
| 48 | 4 | Offset of this piece |
| 52 | 32 | Hash: SHA-256 of the whole object |
| 84 | 2 | PieceLen |
| 86 | PieceLen | the piece, then the message's extensions, the signature last |

Pieces may arrive in any order. The object is whole when every byte of
Total has arrived, and it is then compared with Hash. Only the piece
that completes the object is answered with a status.

| Kind | Object |
|---|---|
| 1 | a sheet object (section 4.7) |
| 2, 3, 4 | reserved |
| 5 | an ownership proof, handed over by its owner: the proof's owner must be the key that signs the PROOF message |

A sender hands a sheet over once, before its first carrier on it, and
again whenever the door answers `0x08`. It keeps the objects that hops
above it need, and hands them over again after an upstream restarts.

### The proof extension

The value of extension `0x88` is a kind byte and then that kind's value.

| Kind | Value |
|---|---|
| 1 | a carrier of the interest profile, raw, made out to this hop |
| 2 | the ID of a funded payment channel with this hop, 32 bytes |
| 3 | reserved |

With kind 1 the door runs the check of section 4.8 against the sheet it
holds. With kind 2 the door does not speak the channel's protocol at
all: it asks the hop's channel agent whether the channel that the
message's signer funds is in good standing, and holds the topic only
while that answer stands. Chapter 7 covers the channel.

The door answers in BRC-223's statuses.

| Status | Meaning here |
|---|---|
| `0x00` | held |
| `0x83` | held, and ending soon: renew |
| `0x07` | no proof where one is needed |
| `0x08` | the sheet is not held, or no verdict now |
| `0x09` | refused |
| `0x05` | a kind this hop does not take, or a proof extension with no value |

A topic inside the sender's free bound needs no proof. A refresh with no
proof is held while the sender's grant for the topic, under the same
key, is live.

### The evidence extension

The value of extension `0x08` is a list of entries: a kind byte, a
two-byte length, a value. Kind 1 is a host carrier (section 4.9), raw;
its sheet travels as a PROOF object of kind 1.

The rules keep evidence from ever getting in the way of delivery:

- A hop that does not know the extension skips it. Evidence never admits
  or refuses a topic by itself, except at a hop that requires it.
- A value that does not parse is skipped, not refused.
- A hop still announces each topic once upward, however many hosts asked
  for it. It passes upward the evidence of at least one host, and when
  that host leaves it presents another's, so delivery to the hosts that
  remain does not stop.
- A sender that cannot fit a record with its evidence in one datagram
  sends the record without it.
- A hop does not age evidence by its own clock while the record that
  carried it stands. The carrier's NotAfter is its only end.

## 4.12 Taking the coin back

In the default form the minter takes its coin back by spending its
stamps to an output of its own. This is the second and last mined
transaction of figure 8-1. One transaction can sweep a whole sheet.

From then on, those stamps fail at any door that has a view of spends
(step 10). A door without one never learns of the sweep; it bounds its
exposure with max age and its period. A minter should not spend a stamp
that backs a topic until that topic's period has passed.

## 4.13 Forms not specified yet

The carrier was shaped for broadcast: many receivers, no answer coming
back, and no spend wanted on the chain. Nothing in the stamp or the
check depends on that. Three forms are left room for and are **not
specified** in this version. An implementation must not claim them.

| Form | What it would add |
|---|---|
| A spent stamp | on a direct link between two parties the stamp is spent on the chain, so one use is one use for everyone, and "unspent" is proven by the mined spend |
| A stamp that pays | the stamp's value goes to the door, by terms both sides know beforehand |
| A receipt | the door's signed word that it took a stamp |

A later version adds a form as a new profile or a new proof kind. The
stamp of section 4.4 and the check order of section 4.8 do not change.

## 4.14 What a stamp proves, and what it does not

This is the section to reread before you design around postage.

| A stamp proves | A stamp does not prove |
|---|---|
| a key committed coin in a block at a known height | who the key belongs to: no person, company or address is named |
| the holder of that key signed for this use (this topic, this door, this period) | that the coin is still there, unless the door has a view of spends |
| the use was not altered on the way: the record is signed | that the request is wanted or harmless |
| under a record of stamps used, that this stamp was not used at this door before | that the same stamp was not shown at another door, for an open stamp |

Three consequences deserve plain words.

**A minter may take its coin back the moment after a door accepts.**
Block headers alone cannot show that. A door bounds the exposure with
max age and its period, or it gets a view of spends.

**A value floor binds only at a door that checks stamps are unspent.**
It is tempting to read "floor of 1000 per stamp" as "a flood of a
million requests ties up a thousand million". With block headers alone a
door cannot see a take-back, and the same coin can be minted, taken back
and minted again inside one block. At a door without a view of spends a
stamp is a count, a key to hold responsible, and the fee of a mined
transaction. At a door with one, the floor is real: the coin behind
every live stamp is locked for as long as the stamp is shown.

**A door trusts its header source for one thing only**: which roots are
on the chain with the most work. A door should follow several
independent sources. On a chain reorganization a door rechecks the roots
of the sheets, ownership proofs and host evidence it holds and drops the
ones no longer on the chain; topics already bought stay held until their
period ends.

> **Privacy and provenance.** Postage is pseudonymous by design. A door
> can say "key K committed coin and asked for topic T" and can prove it
> to anyone later with the carrier and the sheet. It cannot say who K
> is. All stamps of one sheet are linked to one key, so a station that
> wants its requests unlinked mints under more than one identity.

## Summary

| Item | Value |
|---|---|
| Sheet | one mined transaction; at most 1,023 stamps beside its change |
| Stamp script | `<key> OP_CHECKSIG <tag> OP_DROP`, 40 bytes; tag `74 69 02` |
| Stamp key | derived from the identity under protocol `[2, "topic interest"]`; counterparty a door (made out) or anyone (open) |
| Carrier | one input, one output, fee zero, sequence 0, lock time 4102444800; never mined, by default |
| Record script | `<key> OP_CHECKSIG <payload> <signature> OP_2DROP` |
| Payloads | interest `tir` 122 bytes; host `tih` 89 bytes; ownership `tio` 73 bytes |
| Stamp proof | Atomic BEEF: the carrier, the sheet, the sheet's Merkle path |
| Sheet object | Atomic BEEF: the sheet and its path alone; handed over once |
| The check | ten ordered steps; arithmetic first, the header source at step 8 |
| No verdict | `ERROR`: never a refusal, never a pass |
| Door's policy | floor, made out, record of stamps used, max age, min confirmations, spends |
| Terms | 59 bytes; modes open, signed, postage, channel |
| On the wire | BRC-223 wire version 1 (open amendment): PROOF `0x54`, extensions `0x06`, `0x08`, `0x88`, statuses `0x07` to `0x09` and `0x83` |
| Provable topic | `tm_pt_<txid>_<n>`; TopicID is the SHA-256 of the name |
| Coin back | one mined transaction spends the stamps to the minter |

## Review questions

1. A door has block headers and nothing else. List what a sender must
   hand it so that it can accept a stamp it has never seen.
2. Why can a carrier not be mined? Name the two fields that ensure it
   and their required values.
3. A carrier holds two signatures. What does each one prove, and which
   key made each?
4. A proof fails with `REFUSED-BUMP` at step 1. Give two different
   faults that produce it.
5. Why does the check run the Merkle path at step 8 and not at step 1?
6. A door receives a second, different carrier that spends a stamp it
   has already recorded. Why is `REFUSED-FORK` reported only after
   step 8?
7. A stamp is derived with door D as the counterparty. A sender shows it
   to door E. At which step does E refuse it, with which code, and why
   can E not check it at all?
8. How does a host stamp differ from an interest stamp in who can check
   it and in what it buys?
9. A terms value has Accepts `0x06` and Requires `0x02`. What may a
   sender do, and what must it do?
10. An operator sets a floor of 1000 at a door that has no view of
    spends. What does the floor guarantee? What would change with a view
    of spends?
11. Why must a reader refuse the topic name
    `tm_pt_<txid>_07`?
12. A relay's upstream restarts. What must the relay do about the sheets
    it handed over earlier?

### Answers

1. The carrier, the sheet, and the sheet's own Merkle path, as one stamp
   proof. The door supplies the header at the path's height.
2. Its lock time is 4102444800 (the year 2100) and its input's sequence
   is 0, below the maximum, so the lock time is in force. Both are
   required exactly.
3. The record's signature, by the record key, proves the identity named
   in the payload wrote the payload. The input's signature, by the
   stamp's key, proves the stamp's holder attached this stamp to this
   carrier. Both keys derive from the same identity.
4. Any two of: the carrier carries a Merkle path; the sheet is missing
   from the proof; the sheet has no Merkle path of its own.
5. Because it needs the header source. Steps 1 to 7 are arithmetic, so a
   proof that is wrong in any cheap way is refused before the door
   spends a lookup on it.
6. Until its input signature is checked, the second carrier might be
   anyone's copy of a record with a signature of their own. Only after
   step 8 does it show the minter itself signed two carriers on one
   stamp.
7. Step 6, `REFUSED-UNBOUND`. The stamp's key is derived with D's key as
   counterparty; recomputing it needs D's private key (or the minter's),
   which E does not have.
8. Any hop can check a host stamp, because it is derived with
   counterparty anyone; only the door it is made out to can check an
   interest stamp. A host stamp buys nothing: it is evidence that a host
   wants a topic. An interest stamp buys one topic at one door for one
   period.
9. It may use signed mode or postage (bits 1 and 2). It must sign its
   messages (bit 1).
10. Only that each stamp shown had at least 1000 in it when its sheet
    was mined. The coin may already have been taken back and reused.
    With a view of spends, step 10 refuses a stamp whose coin has moved,
    so the coin behind every live stamp stays locked.
11. Because `07` and `7` would otherwise be two names for one topic with
    two different TopicIDs. One spelling means every reader derives the
    same TopicID.
12. Hand them over again. A sender keeps the objects that hops above it
    need for exactly this case; the upstream answers `0x08` for a
    carrier whose sheet it no longer holds.

## Specifications

| Document | Used for |
|---|---|
| [Internet Postage](../brc-tbd-internet-postage.md) (draft), sections 1 to 4 | sections 4.4 to 4.7 |
| Internet Postage, sections 5 and 6 | section 4.8 |
| Internet Postage, section 7 | section 4.9 |
| Internet Postage, section 8 | sections 4.10 and 4.11 |
| Internet Postage, sections 9 and 10 and its security considerations | sections 4.12 to 4.14 |
| BRC-223, Multicast Topic Interest Protocol; its wire version 1 amendment (open) | section 4.11 (the multicast guide, Chapter 6, covers BRC-223 in full) |
| BRC-42, BRC-43 | key derivation, protocols, key IDs and counterparties |
| BRC-62, BRC-95, BRC-74 | BEEF, Atomic BEEF and the Merkle path |

The reference implementation is
[bcommon](https://github.com/lightwebinc/bcommon): packages `postage`
(the check and the profiles), `carrier` and `mint` (building carriers
and sheets) and `door` (a hop's side, and the terms). Its vector files
`postage-v1.json`, `host-v1.json` and `topic-v1.json` hold every case
quoted in this chapter. The worked examples are printed by
`tools/examples-ch04-05/`, which runs the reference verifier on each
before it prints it.
