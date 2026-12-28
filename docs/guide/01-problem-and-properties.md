# Chapter 1: The problem and the properties

**In this chapter** you will learn to:

- name the four questions an IP network cannot answer about a packet it
  forwards
- define accountability, provenance and privacy as this guide uses them,
  and say what proves each
- say what each property does not claim
- place the tools you already run (ingress filtering, RPKI, IPsec, MACsec,
  flow records) against the same four questions

## 1.1 What a packet cannot say

![Four questions an IP packet cannot answer](figures/fig-01-four-questions.svg)

*Figure 1-1. The same four questions, answered beside the network today
and inside the traffic in this system.*

An IP router forwards a packet because it arrived and a route exists.
The header holds a source address, a destination address and little else.
Nothing in it lets the router check any of these:

| Question | Why the header cannot answer |
|---|---|
| Who answers for this packet? | The source address names an interface, not a party. No field is signed |
| Is the source address true? | The sender writes it. The network does not check it unless an operator configured a filter at that edge |
| Which network does it belong to? | A VLAN tag, a VRF or a tunnel number is a local label. It means something only to the devices configured with it |
| Who pays to carry it? | Payment is a contract between operators, settled later from counters that only one side holds |

The answers exist. They live in contracts, filter lists, routing
registries and invoices: beside the network, not in it. A router in the
middle cannot check them for itself, so each network trusts its neighbor
to have checked, and a packet that passed one careless edge is trusted
everywhere after it.

The design in this guide moves the answers into the traffic. Every unit a
station forwards carries proof that any other station can check with no
server to ask.

## 1.2 The one tool: a proof checked from block headers

Every proof in this guide rests on the same footing. A party publishes one
transaction on the BSV chain. A block that holds it is summarized by an
80-byte **block header**, and a short **Merkle path** ties the transaction
to that header. A station that keeps the chain's headers, which are small
and public, can check that the transaction was mined without asking
anyone and without keeping the chain itself. This is simplified payment
verification, SPV.

What the transaction commits to differs by purpose: a key that answers
for traffic, a key that owns an address, a name that identifies a network,
coin that funds a channel. The check is always the same shape:

1. the object is signed by a key;
2. the key is tied to a mined transaction;
3. the transaction is tied to a header the station already holds.

Chapter 2, *Architecture from top to bottom*, shows where each of these
proofs sits. The rest of this chapter defines what they add up to.

## 1.3 The three properties

![The three properties](figures/fig-01-properties.svg)

*Figure 1-2. What each property means, what proves it, and what it does
not claim. Amber marks what a station can prove; green marks what a
station in the middle cannot read. The colors mean the same in every
figure of this guide.*

### Accountability

**Definition.** For every unit of traffic a station accepts, there is a
key that answers for it, and that key has committed coin on the chain.

**What proves it.** The sender spends a **stamp**: one output of a mined
transaction called a **sheet**, locked to a key derived from the sender's
identity key. The traffic travels in a small signed transaction, the
**carrier**, that spends the stamp. A receiver checks the signature, the
stamp and the sheet's Merkle path against its own headers. By default the
carrier is never mined, so the stamp's coin stays the sender's and is
taken back later: the sender pays itself. Chapter 4, *Postage*, gives the
formats.

**What it gives an operator.** A cost on each request that cannot be
faked, a key to rate-limit, refuse or bill, and a record of which stamps
were already used at this station, so the same proof cannot be replayed
as new traffic.

**What it does not claim.** It does not name a person or a company. The
design is pseudonymous first: a key answers, and what stands behind the
key is a separate matter between parties. It also does not make traffic
wanted or harmless. It makes it attributable to a key that has something
at stake.

### Provenance

**Definition.** A station can prove where traffic came from in three
senses: which key sent it, that the source address is one that key may
use, and which network it belongs to.

**What proves it.**

| Claim | Proof | Chapter |
|---|---|---|
| This key sent the batch | the carrier's signature on a stamp of a mined sheet | 4, 6 |
| This interface identifier belongs to this key | a **certified address**: the identifier is a hash over the key's mined registration | 5 |
| This key may send from this prefix | a **grant** signed by the network's owner | 8 |
| This batch belongs to this network | the network field of the signed batch record, a 32-byte TopicID | 6 |

**What it gives an operator.** Source address validation that does not
depend on every other network's filters: a packet whose source is outside
its sender's grant is refused at the receiving gateway and counted.

**What it does not claim.** Provenance says who sent a thing and under
which authority. It does not say the content is true. A certified address
proves the last 64 bits under a key; it never proves the right to a
prefix. That right is a grant or an ordinary assignment.

### Privacy

**Definition.** A station that forwards traffic it is not the destination
of cannot read the packets inside.

**What gives it.** A gateway seals each batch of packets before it leaves
the site. On a link between two gateways the batch is sealed to one-time
keys that only those two hold. On a network's multicast topic it is
sealed to a key for one period that each sender hands only to members.
Chapter 6, *IP over BEEF*, gives both sealing suites.

**What it gives an operator.** Transit and peering through parties that
need not be trusted with content. A transit station checks stamps and
signatures and reads no packet.

**What it does not claim.** Sealing hides the packets, not the fact of
traffic. A station in the middle still sees which gateway keys exchange
batches, how many, how large and when. A network may also allow clear
traffic on its topic by its own rule. And privacy here is between
gateways: a host's packets cross its own site unsealed, as on any LAN.

> **Privacy and provenance.** The two properties pull in opposite
> directions on most networks: proving who sent a packet usually means
> exposing it to whoever checks. Here the proof is on the outside of the
> batch (the carrier and its signed record) and the packets are on the
> inside (the sealed body). A station can check the first without opening
> the second.

## 1.4 What engineers already use

None of the four questions is new, and each has partial answers in
service today. The table sets them side by side. It is not a ranking: the
tools on the left are deployed and work for what they cover, and this
system runs over networks that use them.

| Tool | What it gives | What is still missing |
|---|---|---|
| Ingress filtering and uRPF (BCP 38, BCP 84) | a source address that is plausible at the edge where the filter is configured | proof travels nowhere: the next network cannot tell a filtered packet from an unfiltered one, and one edge without the filter is enough to spoof |
| RPKI and route origin validation | a signed statement of which AS may originate a prefix, checked by routers | it covers the route's origin, not the path and not any packet; a packet's source address is not checked against it |
| IPsec | confidentiality and integrity between two endpoints that share keys, and proof of the peer to the other endpoint | nothing a third party can check; no statement of who pays or which network a packet is for beyond local policy; one to one, not one to many |
| MACsec | confidentiality and integrity on one link | hop by hop: every device in the path reads the packet |
| Flow records (NetFlow, IPFIX) | counts of what crossed a device, for billing and forensics | one side's counters, unsigned; attribution is by address, which was not proven |
| CDNs and application relays in place of multicast | one-to-many delivery over unicast | a copy and a connection per receiver; reach depends on the operator's footprint, and delivery state grows with the audience |
| Private multicast (PIM in one domain, MVPN) | efficient one-to-many inside one operator or one VPN | no accountability for senders across domains, which is one reason any-source multicast is not carried between domains (RFC 8815) |

What the right-hand column has in common is the subject of this guide:
proof that travels with the traffic, that a third party can check, and
that covers the sender, the source, the network and the payment together.

Two cautions keep the comparison honest.

- This system does not remove cost. Senders commit coin in stamps,
  carriage is metered and paid through channels (Chapter 7, *The payment
  channel*), and whoever serves an answer is paid by someone. The claim is
  that payment becomes checkable, not that it disappears.
- This system does not replace the tools above. It rides on IPv6, can
  use a multicast network built on MLDv2 and PIM where one is present,
  and can export its grants to stock routers through the RPKI's own
  router protocol (Chapter 8, *Virtual network records*).

## 1.5 How the rest of the guide uses the properties

| Part | Where the properties show up |
|---|---|
| II Formats | every anatomy figure colors its proof fields amber and its sealed fields green |
| III Deployment | which station checks what at a site, and what a transit provider, a regional ISP or a cloud can prove and cannot read |
| IV Assurance | Chapter 13 walks one packet end to end and lists, hop by hop, what is visible and what is provable |

This guide covers the Accountable Internet: the proofs, and IP packets
carried between gateways on unicast links. Where a network's traffic
rides a multicast topic instead, the network that carries it is the
subject of a guide of its own,
[the multicast guide](https://github.com/lightwebinc/bsv-multicast/blob/main/docs/guide/README.md).
One fact from it is used in this chapter's sense of provenance: on that
network every object is numbered within its flow at ingress, so a
receiver knows when one is missing.

## Summary

| Idea | In one line |
|---|---|
| The gap | an IP packet cannot say who answers for it, whether its source is true, which network it belongs to, or who pays |
| The method | put the answers in the traffic as proofs checked from block headers alone |
| Accountability | a key with committed coin answers for every unit of traffic; not a named person |
| Provenance | sender key, source address and network are provable; the content's truth is not |
| Privacy | stations in between cannot read packets; they still see that traffic flows |
| Relation to existing tools | runs over them, and adds proof a third party can check |

## Review questions

1. Name the four questions a router cannot answer from an IP header.
2. Which three steps does every proof in this guide share?
3. A carrier is "never mined by default". What happens to the stamp's
   coin?
4. A certified address verifies. What has been proven, and what has not?
5. A transit station forwards a sealed batch. List two things it can
   check and two things it can observe without checking.
6. Why does ingress filtering at your own edge not protect you from
   spoofed sources arriving from a peer?
7. Does accountability, as defined here, identify the company that
   operates a gateway?

### Answers

1. Who answers for the packet, whether its source address is true, which
   network it belongs to, and who pays to carry it.
2. The object is signed by a key; the key is tied to a mined transaction;
   the transaction is tied, by a Merkle path, to a block header the
   station already holds.
3. Nothing moves. The stamp stays unspent on the chain and its minter
   takes the coin back later by spending the stamp itself.
4. Proven: the interface identifier (the last 64 bits) belongs to the key
   that made the registration. Not proven: the right to use the /64
   prefix, which is a grant or an assignment.
5. It can check the carrier's signature and that the stamp belongs to a
   mined sheet and was not used there before. It can observe which keys
   exchange batches and their size and timing. It cannot read the packets.
6. The filter proves nothing to anyone else and is not visible in the
   packet. A packet from a network that does not filter looks the same as
   one from a network that does.
7. No. It identifies a key that has committed coin. Who operates the key
   is outside the proof.

## Specifications

- [DESIGN.md](../../DESIGN.md): the overview of the set
- [Internet Postage](../brc-tbd-internet-postage.md): stamps, sheets,
  carriers
- [Certified Addresses on BSV](../brc-tbd-certified-addresses.md)
- [IP over BEEF](../brc-tbd-ip-over-beef.md): batches and sealing
- [Virtual Networks](../brc-tbd-virtual-networks.md): grants
- BCP 38 (RFC 2827), BCP 84 (RFC 3704, RFC 8704), RFC 6480 (RPKI),
  RFC 4301 (IPsec), IEEE 802.1AE (MACsec), RFC 7011 (IPFIX), RFC 8815
