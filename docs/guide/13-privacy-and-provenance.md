# Chapter 13: Privacy and provenance, end to end

> **Status:** draft, unpublished.

## In this chapter

After this chapter you will be able to:

- say, for any party that touches the traffic, what it can see, what it
  can prove and to whom, and what is closed to it
- follow a proof from one packet back to a block header, link by link
- name what links two keys to each other, and what an operator does to
  keep them apart
- list what is not private in this system, without softening it
- say what stays on the chain for good
- point to the chapter and the specification section that delivers each
  property

Earlier chapters each carried short notes marked *Privacy and
provenance*. This chapter puts them side by side. It adds no new format
and no new rule. Where it states a fact, the chapter that owns the fact
is named.

The network underneath has observers of its own: switches, routers,
tunnels and the edges that hear topic interest. They are the subject of
the multicast guide,
[Chapter 13, *Privacy and provenance, end to end*](https://github.com/lightwebinc/bsv-multicast/blob/main/docs/guide/13-privacy-and-provenance.md).
Section 13.2 keeps only what a gateway operator needs of it.

## 13.1 Three questions for every observer

Chapter 1, *The problem and the properties*, defined three properties:
accountability, provenance and privacy. To use them in a
design, ask three questions of every party that can observe the traffic.

| Question | What an answer looks like |
|---|---|
| What can it **see**? | addresses, keys, topics, sizes, timing, content |
| What can it **prove**, and to whom? | a statement a third party can check from block headers alone, with nothing but the bytes the observer kept |
| What is **closed** to it? | things it cannot read, and things it cannot show to be true |

Seeing and proving are different powers. A switch sees every frame on
its ports and can prove almost nothing about who sent them. A transit
network sees almost nothing inside a sealed batch and can still prove
that a key with coin at stake signed it. Most networks give an observer
the first power without the second. This one separates them on purpose:
the proof is on the outside of a batch and the packets are on the
inside (Chapter 1).

![Seven observers and what each can see, prove and not see](figures/fig-13-observer-matrix.svg)

*Figure 13-1. The whole chapter in one table. Each row is an observer;
the sections below take the rows in turn.*

## 13.2 The network underneath

Batches cross networks this guide does not build: a site's LAN, a
transit network, a tunnel, a cloud, and sometimes a multicast fabric
when a batch rides a network's topic. Three facts about those networks
are enough here; the multicast guide teaches them.

- **Frames and objects on a multicast fabric are in the clear and prove
  themselves.** A switch, a router or a capture reads every header and
  every object, and can check that an object is what its frame names.
  Nothing in a frame proves who sent it. The one thing closed to such
  an observer is the body of a sealed batch, if one rides the fabric
  (Chapter 6, *IP over BEEF*).
- **Topic interest is readable by every hop that carries it.** Each hop
  learns which address, or in signed mode which key, wants which
  topic. With postage it can also prove that the key committed coin
  (Section 13.3). Interest is not encrypted.
- **A tunnel or a cloud changes who sees, not what is provable.** Under
  an encrypted tunnel the carrier of the packets sees outer addresses,
  sizes and timing, and can prove nothing about the traffic.

A cloud provider is an observer of a particular kind. It carries your
packets like any transit network, and it also runs the machines. This
guide's proofs protect traffic between stations; they do not protect a
station from the party that hosts it. Keys held in a cloud instance are
as private as that instance (Chapter 11, *Cloud*).

## 13.3 At a door

A door is the party that checks a stamp (Chapter 4, *Postage*).

**Sees.** The asking key, the sheet, the stamp used, and the use: this
topic, this door, this period.

**Proves.** A door can say "key K committed coin in a block at height h
and signed for this use", and it can prove that to anyone, later, by
showing the carrier and the sheet. The check is local arithmetic over
data the asker supplied and headers the door already had. The door asks
no third party and tells none (Chapter 4).

**Closed.** Who K is. And, with block headers alone, whether the coin
is still there: a minter may take its coin back the moment after a door
accepts, and only a door with a view of spends sees that (Chapter
4).

## 13.4 Between gateways: sealed batches

This is the one crossing where a network in the middle can attribute
traffic without being able to read it (Chapter 10, *The Internet and
its tiers*).

**Sees.** The carrier and its signed record: the publisher's key, the
network's TopicID, a sequence number, the sealing suite, and the stamp
with its sheet. Also the sizes and the timing of batches (Chapter
6).

**Proves.** From block headers alone: that this key committed coin in a
mined sheet and signed this batch.

**Closed.** Every inner address, port and protocol, and every byte of
payload. Which hosts are talking. On a link between two gateways the
seal uses one-time keys that only those two hold, so a key or a disk
taken later opens nothing (Chapter 6). On a network's topic the seal
uses a key for one period, handed only to members, and a removed member
reads on only to the end of the last period it was handed.

![IP over BEEF: clear, provable, hidden](figures/fig-13-plane-ip.svg)

*Figure 13-2. Compare a plain IP network, where every hop reads both
addresses of every packet.*

A **paid transit station** is the same observer with a meter. It also
knows which two gateways it carries between and how much, and it holds
usage records that both sides signed (Chapter 7, *The payment
channel*). It cannot forge, because it cannot sign as the origin, and
it cannot replay, because the origin's stamp is used once at the
destination (Chapter 6). It can drop or delay. Nothing proves that
it did.

## 13.5 At a border, and at the receiving gateway

**The receiving gateway** is the destination of a batch, so it sees
everything: the inner packets are for its site. It can prove the sender
key, that each source address was inside the sender's live grant, and
which network the batch belonged to (Chapter 6). It cannot say
which person or host stands behind the sending gateway. Past it,
packets cross the site as plain IPv6. Privacy here is between gateways
(Chapter 1).

**A border gateway** opens what it passes, and signs what leaves.

| Border | What its signature covers | Where the first sender's proof ends |
|---|---|---|
| Between two peered networks | the batch it sends into the far network | at the border. Across a peering, provenance is two signed hops joined by the border's records, not one signature (Chapter 8, *Virtual network records*) |
| To the Internet | the batch that carries a packet from outside into the network | nowhere: nothing proves who first sent a packet that came from the Internet. Outbound, a member's packet leaves as plain IPv6 (Chapter 8) |

Accountability stops at an Internet border in both directions. What
remains inside is narrower and still real: every member knows which
gateway let an outside packet in, and that the owner allowed that
gateway to do so.

## 13.6 The chain, for good

A reader of the chain is the one observer who never goes away. What is
mined stays readable by anyone, indefinitely. Design for that.

| Mined | Shows | Does not show |
|---|---|---|
| A sheet | its outputs, amounts and height; the key its stamps are derived for can be linked to every use that is shown to someone | the uses themselves: by default a carrier is never mined (Chapter 4) |
| A registration for certified addresses | one output, signed by a key only the identity derives | which addresses are in use |
| A channel's funding and settlements | a contract hash, a sequence number, two roots, amounts, one-time keys | units, rates, flows, and both parties' identity keys (Chapter 7) |
| A take-back | that the stamps were spent to the minter's own output | why |

Three things follow.

- **Records are public even though they are not mined.** Grants, routes
  and network records travel on a control topic. Member keys, prefixes,
  site names and locators are readable by anyone who reads that topic
  (Chapter 8). The structure of a network is public; its traffic is
  sealed.
- **A provable topic is not secret.** Anyone who sees a sheet can
  compute the topic names derived from it (Chapter 4).
- **Selective proof is possible for usage.** A party can show one usage
  record with its path to a mined root, and the other records stay
  private (Chapter 7).

![The payment channel on the chain: clear, provable, hidden](figures/fig-13-plane-payment.svg)

*Figure 13-3. The chain shows that something was settled, not what was
carried.*

## 13.7 From a packet to a block header

Provenance is a chain of checks, each one done by the checking station
itself.

![Three chains of proof from one packet to block headers](figures/fig-13-provenance-chain.svg)

*Figure 13-4. Who sent it, whether it may use that source prefix, and
whose address it is. All three end at block headers.*

| Chain | Links | Chapters |
|---|---|---|
| Who sent it | the batch record is signed in a carrier; the carrier spends a stamp; the stamp is an output of a sheet locked to a key derived from the publisher's identity; the sheet has a Merkle path to a header | 4, 6 |
| May it use that source prefix | the source is inside a grant; the owner signed the grant; the owner is proven from the network's topic, whose name is derived from the owner's sheet | 8, 4 |
| Whose address is it | the interface identifier is a hash over a mined registration, recomputed from the certificate | 5 |

For registry address space the second chain can start further back: the
registry certified the resource holder, and the holder signed a binding
for one gateway key (Chapter 8). Ordinary origin validation stops at
"this AS may originate this prefix" and proves nothing about a packet.

What no chain proves:

- **The person behind a key.** Every proof ends at a key.
- **That content is true, wanted or harmless.** Provenance says who
  sent a thing and under which authority (Chapter 1).
- **The right to a prefix** beyond a grant or an ordinary assignment. A
  certified address proves the last 64 bits under a key, never the
  prefix (Chapter 5, *Certified addresses*).
- **Who relayed a frame** on a multicast fabric underneath (Section
  13.2).

## 13.8 Pseudonymous first, and what links keys

A key answers, not a named person. Nothing in a stamp, a certified
address, a grant or a settlement names a person or an organization.
Tying a key to an organization is done elsewhere, by the parties that
need it: a contract, a customer record, a certificate from some
authority. This guide specifies none of that.

A pseudonym is not anonymity. Uses of one key can be joined to each
other, and some keys are joined to each other by construction.

![What links keys and how an operator keeps them apart](figures/fig-13-linkability.svg)

*Figure 13-5. Left: what is linked whether you want it or not. Right:
the separation you can choose.*

| Linked by construction | Why | Chapter |
|---|---|---|
| Every use of the stamps of one sheet | all point at one transaction and one key | 4 |
| Every address of one registration | they share a transaction and a key; new modifiers give fresh addresses, not unlinked ones | 5 |
| Every batch a gateway sends in one network | one publisher key signs them | 6 |
| Every settlement of one channel | the contract hash; the outputs themselves pay one-time keys | 7 |
| Every provable topic of one sheet | the names are derived from it | 4 |

What an operator does about it:

- **An identity per unit.** Mint separate sheets, and register
  separately, under separate identities for uses that must not be
  joined. A gateway already holds one identity and one set of stamps
  per network.
- **A key per relationship.** In signed interest, a different key at
  each hop. In a channel, derived one-time keys, so no identity key
  appears on chain.
- **A topic per unit.** One topic per zone, bucket, site or log, so
  that interest in one says nothing about another.

Separation costs coin and keys to manage, and it has a limit, which is
the next section.

## 13.9 What is not private

Stated once, plainly.

| Not private | Detail |
|---|---|
| The fact, size and timing of traffic | sealing hides packets, not that a gateway is sending, how much or when. Padding is the seam left for hiding sizes; how much to pad is not yet specified (Chapter 6) |
| Which gateway keys exchange batches | visible to every station in between |
| Topic names and identifiers, and who wants which topic | in the clear on the network underneath (Section 13.2) |
| A virtual network's structure | member keys, prefixes, sites, locators (Chapter 8) |
| Anything mined | permanently (Section 13.6) |
| Uses of one sheet, to anyone shown two of them | linked (Section 13.8) |
| A site's own LAN | a host's packets cross its own site unsealed |
| Traffic to and from the Internet at a border | plain IPv6 outside |
| Clear traffic on a network's topic | a network may allow it by its own rule (Chapter 1) |

**Traffic analysis** deserves its own sentence. An observer who sees
sizes and timing at two places can join flows that keys keep apart.
Nothing built here prevents that. A design that needs it must add cover
traffic or padding of its own and should not claim the property until
it has measured it.

## 13.10 Where each property comes from

| Property | Delivered by | Chapter | Specification |
|---|---|---|---|
| A key answers for traffic | a stamp spent by a signed carrier | 4 | [Internet Postage](../brc-tbd-internet-postage.md), sections 2 to 5 |
| A request cannot be replayed as new | a record of stamps used | 4, 6 | Internet Postage, section 5; [IP over BEEF](../brc-tbd-ip-over-beef.md), section 11 |
| A source address belongs to its sender | a grant, checked at sender and receiver | 6, 8 | IP over BEEF, section 7; [Virtual Networks](../brc-tbd-virtual-networks.md), section 3.2 |
| An interface identifier belongs to one key | a certified address | 5 | [Certified Addresses](../brc-tbd-certified-addresses.md), sections 3 and 4 |
| A batch belongs to a named network | the network field of the signed record | 6 | IP over BEEF, section 3.2 |
| The middle cannot read packets | sealing, suites 1 and 2 | 6 | IP over BEEF, sections 3.4 to 3.6 and 3.9 |
| A key taken later opens nothing on a link | one-time keys from the offer | 6 | IP over BEEF, section 3.5 |
| Carriage is paid as metered, and neither side's count rules | two meters, the lower settles | 7 | [Payment Channel](../brc-tbd-payment-channel.md), section 4 |
| One usage record can be shown and no other | a leaf and its path to a mined root | 7 | Payment Channel, section 3.7 |

The properties of the network underneath (an object is what it claims,
an object is number *n* of its flow, an asker of a topic is a key) are
in the same table of the multicast guide's Chapter 13.

## Summary

| Point | In one line |
|---|---|
| Seeing and proving | separate powers; the proof is outside the batch, the packets inside |
| The network underneath | objects clear and self-proving, interest readable by every hop; the sender of a frame is not proven |
| A door | proves a key committed coin and signed for a use; never who the key is |
| A sealed batch | attributable by anyone in between, readable only at the far gateway |
| A border | the first sender's proof ends there |
| The chain | permanent and public: sheets, registrations, settlements |
| Records | public by design: a network's structure is not secret |
| Linking | one sheet, one registration, one contract hash, one publisher key |
| Separation | an identity per unit, a key per relationship, a topic per unit |
| Not offered | anonymity, hiding sizes and timing, secrecy past the last gateway |

## Review questions

1. A transit network carries sealed batches between two gateways. Name
   two things it can see, one thing it can prove to a third party, and
   two things closed to it.
2. A sealed batch rides a network's topic across a multicast fabric.
   What can a switch on that fabric read, and what is closed to it?
3. A door accepted a stamp an hour ago. What can it prove now, and what
   can it not know without a view of spends?
4. A station uses one sheet for interest at three doors. What do the
   three doors learn if they compare notes? What should the station
   have done to prevent it?
5. Where does the first sender's proof end when a packet crosses a
   peering between two networks? What takes its place?
6. An owner wants the list of its network's members kept secret. What
   does this system offer?
7. Which mined transactions does a payment channel leave on the chain,
   and what do they reveal about the traffic?
8. Follow the proof that a source prefix may be used by a sending
   gateway, back to a block header.
9. Give two things in this system that an observer learns from sizes
   and timing alone.

### Answers

1. It sees the publisher's key and the network's TopicID (also the
   sequence number, the stamp's sheet, sizes and timing). It can prove
   that a key with coin committed in a mined sheet signed the batch. It
   cannot see inner addresses or payload, and it cannot tell which
   hosts are talking (Section 13.4).
2. It reads the frame header and the carrier with its signed record,
   as any station in between does. The body of the batch is closed to
   it (Sections 13.2, 13.4).
3. It can prove that key K committed coin in a mined sheet and signed
   for that topic, door and period. It cannot know whether the coin has
   since been taken back (Section 13.3).
4. They learn that one key asked for all three topics, because the
   stamps share a sheet and a key. It should have minted separate
   sheets under separate identities (Section 13.8).
5. At the border. The border signs the batch that enters the far
   network, and the border's records join the two signed hops (Section
   13.5).
6. Nothing, if the records are published on a topic others can ask
   for. Records are readable by anyone who reads the control topic. The
   traffic stays sealed; the structure does not (Section 13.6).
7. The funding transaction and the settlements (and a refund if one is
   used). They show a contract hash, a sequence number, two roots,
   amounts and one-time keys. They show no units, rates or flows
   (Section 13.6).
8. The source is inside a prefix of a member grant. The owner signed
   the grant. The owner is proven from the network's topic, whose name
   is derived from the owner's sheet. The sheet has a Merkle path to a
   block header (Section 13.7).
9. Any two of: that two gateways are in contact; how much traffic a
   site sends; when it is busy; that two flows with different keys
   belong together (Section 13.9).

## Specifications

- [Internet Postage](../brc-tbd-internet-postage.md): security
  considerations
- [Certified Addresses](../brc-tbd-certified-addresses.md): section 7
- [IP over BEEF](../brc-tbd-ip-over-beef.md): section 11
- [Payment Channel](../brc-tbd-payment-channel.md): section 10
- [Virtual Networks](../brc-tbd-virtual-networks.md): section 12
- [Design overview](../../DESIGN.md)
- The multicast guide,
  [Chapter 13](https://github.com/lightwebinc/bsv-multicast/blob/main/docs/guide/13-privacy-and-provenance.md):
  the observers of the network underneath
