# Chapter 2: Architecture from top to bottom

**In this chapter** you will learn to:

- name each plane of the system, what it carries and what it depends on
- place every part against the layer model you already use
- follow one IP packet from host to host through two gateways
- say what the system asks of the multicast network underneath it, and
  where that network is described
- name the four roles a station can play
- explain how a few mined transactions root a station

## 2.1 The whole in one figure

![The system against the layer model](figures/fig-02-layers.svg)

*Figure 2-1. Everything above the dashed line runs on stations.
Everything below it is ordinary networking, unchanged. Amber boxes are
proofs; the green box seals. The two gray boxes belong to the multicast
network, which has a guide of its own.*

Read Figure 2-1 from the bottom.

**Below the line** is the network you have: links, IPv6, UDP and TCP. A
gateway link needs nothing more than a TCP stream between two addresses.
Part III covers a site, the providers between sites, and clouds.

**Above the line** the system is built in three steps.

1. **Carriers of batches.** *IP over BEEF* puts IP packets into signed,
   sealed batches between gateways. A batch travels on a *link*, a TCP
   stream between two gateways, or on a *topic* of the multicast network
   (Section 2.3).
2. **Four kinds of proof** that ride in or beside the batches: *postage*
   (who answers), *certified addresses* (whose address), the *payment
   channel* (who pays), and *virtual network records* (whose network, and
   who may join or reach it).
3. **A site's own packets** on top. Hosts send plain IPv6 and never know
   the system is there. Layer 3 appears twice in the figure for that
   reason: once as the underlay that moves batches, once as the traffic
   inside them.

**Beside every layer** above the line stands **settlement**: the BSV chain
and its block headers. No layer calls a server to check a proof. Each
reads headers it already holds.

| Term | Meaning in this guide |
|---|---|
| Underlay | the IP network that carries streams and frames between stations |
| Overlay | what stations build on it: virtual networks and links between gateways |
| Station | any host that takes part above the line and checks proofs |
| Object | one unit moved whole. Here it is a BEEF object: a batch in its carrier |
| BEEF | a transaction packaged with the Merkle paths that prove its ancestors were mined (BRC-62, BRC-95, BRC-96) |

## 2.2 The settlement plane

The chain does two jobs for the network.

| Job | How the network uses it |
|---|---|
| A public, ordered record | a sheet, a registration or a channel's funding is a mined transaction that anyone can find and no one can backdate |
| A compact proof | an 80-byte header per block, plus a Merkle path, proves a transaction was mined |

A station needs a **header source**: its own view of the chain's headers
by height. Headers are small. A station should take them from several
independent upstreams and follow the chain with the most work, so that no
single upstream decides what it believes. Chapter 9, *Gateways at a
site*, places the header service beside a gateway.

> **Privacy and provenance.** A station checks proofs against headers it
> holds. It asks no third party "is this key good?", so no third party
> learns whom the station talks to. This is what "from block headers
> alone" buys beyond independence.

## 2.3 The network underneath

A gateway link is plain unicast and needs no other system. The second
way to move a batch, the topic, uses the **multicast network**: BSV
Layered Multicast, specified in BRC-124 to BRC-149 and BRC-223 and
taught in [the multicast guide](https://github.com/lightwebinc/bsv-multicast/blob/main/docs/guide/README.md). This guide does not
teach it. It relies on five facts about it.

| Fact | What it means here |
|---|---|
| One to many | a sender submits an object once; the network delivers it to every receiver that asked |
| Topics | an object is published on a **topic**, a name whose SHA-256 is its 32-byte **TopicID**. A virtual network is named by a topic |
| Numbered and repaired | every frame is numbered within its flow at ingress, and a receiver that sees a gap asks for the missing frame |
| Interest stops at the edge | a receiver asks an **edge** for topics with small UDP messages (BRC-223). No router ever holds a list of topics |
| It carries the live feed | it does not store history |

A gateway reaches that network as any consumer does: it submits objects
to an ingress, and asks an edge for the topic of its network. The
multicast guide gives the frames
([Chapter 5, *The object plane, gaps and repair*](https://github.com/lightwebinc/bsv-multicast/blob/main/docs/guide/05-object-plane-and-repair.md))
and the interest messages
([Chapter 6, *Topic interest*](https://github.com/lightwebinc/bsv-multicast/blob/main/docs/guide/06-topic-interest.md)).

## 2.4 Postage: who answers

A station that takes requests from strangers needs a cost on each request
that cannot be faked, and a key to hold responsible. **Postage** gives
both.

| Piece | What it is |
|---|---|
| Sheet | a mined transaction whose outputs include stamps |
| Stamp | one output of a sheet, locked to a key derived from the minter's identity key |
| Carrier | the default way to use a stamp: a small transaction that spends it, can never be mined, and holds one signed record |
| Door | whoever checks a stamp before acting on the request it came with |

Because the carrier is never mined, the stamp stays unspent on the chain.
By default a stamp is paid to oneself: the minter takes its coin back when
it is done. A door keeps a **record of stamps used**, so the same carrier
arriving twice is a duplicate, and a different carrier on a stamp already
used is refused.

Postage is the base the other proofs stand on: a gateway's batches, a
host's evidence of interest in a topic, and the ownership of a topic's
name are all stamps of a sheet. Chapter 4, *Postage*, gives the formats.

## 2.5 Certified addresses: whose address

A **certified address** is an IPv6 address whose interface identifier is
a hash over a registration that its owner's key mined. Anyone who is
handed the certificate and holds headers can check that the address
belongs to that key. No registry is asked.

A network's **prefix** can also follow from its name with nothing
configured: a /48 inside `fd00::/8`, taken from the hash of the network's
topic name. Chapter 3, *Addressing scopes*, shows both layouts and
Chapter 5, *Certified addresses*, the checks.

## 2.6 IP over BEEF: packets in objects

![Life of a packet](figures/fig-02-life-of-a-packet.svg)

*Figure 2-2. One packet, host to host. The hosts see plain IPv6. Between
the gateways the packet rides in a signed, sealed batch that the middle
can attribute and cannot read.*

A **gateway** stands at the edge of a site and carries its IPv6 packets
to other sites of the same virtual network. Follow Figure 2-2:

| Step | Gateway A (sending) |
|---|---|
| 1 | Checks the packet: whole, IPv6, sane scopes, **source inside a grant this gateway holds** |
| 2 | Puts up to 256 packets in one **batch**, seals the body, signs the record |
| 3 | Spends one stamp: the batch leaves in a carrier |

| Step | Gateway B (receiving) |
|---|---|
| 4 | Checks the carrier from headers: sheet mined, stamp the sender's, signature good, stamp not used here before |
| 5 | Opens the body and checks each packet: **source inside a live grant of the gateway that signed** |
| 6 | Delivers the packets to its site |

Two carriers move a batch, with the same record on both:

| Carrier | Underlay | Reaches | Sealed to |
|---|---|---|---|
| The **link** | a TCP stream between two gateways | one known gateway | one-time keys the two gateways exchange in signed offers |
| The **topic** | the multicast network (Section 2.3) | every member that asked for the network's topic | a key for one period that each sender hands to members |

Unicast traffic to a known site takes a link. Group traffic, and traffic
to a destination with no route yet, takes the topic. A gateway keeps one
verifier and one record of stamps used for both, so a batch that arrives
by both paths is delivered once.

A gateway is not a router for strangers. It delivers only to its own
granted prefixes and accepts only sources the sender was granted. The two
exceptions are roles an owner grants on purpose, described in Section
2.8.

## 2.7 The payment channel: who pays

Carrying traffic costs something, and the party that pays wants proof of
what was carried. A **payment channel** between a payer and a payee works
like this:

| Piece | What it does |
|---|---|
| Contract | signed terms; its hash is in every settlement |
| Deposit | coin the payer locks; it holds a timelocked refund before it funds |
| Two meters | both sides count the same traffic and sign their own summaries each period |
| Settlement | the **lower** of the two counts is paid; a mismatch beyond tolerance is flagged |
| On the chain | a payment that carries a Merkle root of the period's usage, so one usage record can be proven without showing the rest |

Two stations that carry for each other can instead settle the difference
once per period. Chapter 7, *The payment channel*, gives the messages,
and Chapter 10, *The Internet and its tiers*, uses the channel for paid
transit.

## 2.8 Virtual networks: whose network

A **virtual network** is a set of gateways that carry packets for one
owner. Everything a gateway must know about the network is in signed
**records**, and records prove themselves from headers, so any host may
serve them: a server can withhold a record but cannot forge one.

| Record | Signed by | Says |
|---|---|---|
| Network record | the owner | the network's settings: size limit, period, declared address space |
| Member grant | the owner | this key may use these prefixes, at this site, until this time |
| Route record | a gateway | these prefixes live here; reach me at these locators |
| Peering record | each owner | which prefixes of the other network are accepted, and which of its own are opened |
| Transit record | the station itself | this station carries batches for others, and on what terms |

The network itself is named by a **topic** whose owner is proven on
chain. The 32-byte hash of that name, the TopicID, is what every batch
record carries in its network field.

Three roles extend a network beyond its own gateways:

| Role | What it does | What it can read |
|---|---|---|
| **Border between two networks** | passes packets from one network to another where both owners' peering records allow it, and signs them again with its own stamp | the packets it passes: it is a member of both |
| **Internet border** | a gateway the owner marks; carries traffic between members and addresses outside the network; the only place a default route may live | the packets it passes |
| **Transit station** | carries batches between gateways that have no direct link, for payment | nothing: it checks stamps and signatures and holds no key of the link it carries |

Chapter 8, *Virtual network records*, gives the formats and Chapter 12,
*Virtual networks across providers*, the designs.

## 2.9 The roles

![The roles](figures/fig-02-roles.svg)

*Figure 2-3. Four roles. One host may play several.*

| Role | Listens or sends on | Holds |
|---|---|---|
| Gateway | links to other gateways; the network's topic | grants, routes, stamps, record of stamps used |
| Door | wherever a request arrives | its policy and its record of stamps used |
| Transit station | hop links to its neighbors | channels with neighbors; no network's tables |
| Border | as a gateway, in two networks or toward the Internet | a border grant |

"Door" is a role every checker plays, not a separate box: a gateway is a
door for batches, and an edge of the multicast network that asks for
postage is a door for topic interest.

The multicast network has roles of its own (sender, proxy, listener,
retry endpoint, edge, consumer). A gateway meets two of them: it submits
to a proxy and it is a consumer of an edge.

## 2.10 Mined transactions root a station

![Mined transactions root a station](figures/fig-02-sheet.svg)

*Figure 2-4. What a station's standing rests on.*

A new station needs very little on the chain: a few mined transactions,
and nothing else.

| Mined transaction | Roots |
|---|---|
| A sheet | its stamps, and so every carrier the station will send; and, through the sheet's own transaction ID, the names of provable topics, `tm_pt_<txid>_<n>`, and so the names and derived prefixes of its networks |
| A registration | the station's certified address. It may be an output of any mined transaction; a station may mine it in a transaction of its own |
| A funding transaction | a prepaid channel's deposit. It is the payer's own transaction. A channel settled both ways holds no deposit |

What matters to a network engineer is the dependency: **a station that
holds headers can check another station's whole standing from that
station's own mined transactions and signatures**. Nothing has to be
enrolled anywhere first.

## 2.11 What depends on what

| Part | Needs from below | Needs from the chain |
|---|---|---|
| Postage | nothing | a mined sheet; headers at the door |
| Certified addresses | nothing | a mined registration; headers at the checker |
| IP over BEEF | TCP between gateways; or, for a topic, an ingress and an edge of the multicast network | postage, plus the owner's signed grants |
| Payment channel | an authenticated session between the two stations | funding and settlement transactions |
| Virtual networks | a lookup service for records, or a static signed file | the owner's proven topic |

## Summary

| Plane or part | Carries | Proof it adds |
|---|---|---|
| Settlement | block headers | the footing for every other proof |
| The multicast network (its own guide) | objects on topics, one to many | a number per flow, so a loss is known |
| Postage | a stamp with each request | a key with committed coin answers |
| Certified addresses | nothing on the wire but a certificate | the address belongs to the key |
| IP over BEEF | IP packets in sealed batches | sender, network and source are checked; the middle cannot read |
| Payment channel | meter summaries and commitments | what was carried and what is owed |
| Virtual networks | grants, routes, peering, transit records | who may send from where, and who may reach whom |

## Review questions

1. What does a gateway link need from the underlay?
2. Why does Layer 3 appear twice in Figure 2-1?
3. Name the two ways a batch travels between gateways, and what each is
   sealed to.
4. Which facts about the multicast network does this guide rely on, and
   where are its frames taught?
5. A batch reaches a gateway both on a link and on the topic. How many
   times are its packets delivered, and why?
6. Which of these can read the packets it forwards: a transit station, a
   border between two networks, an Internet border?
7. Who signs a member grant? Who signs a route record?
8. A lookup server is compromised. What can it do to a network's records,
   and what can it not do?

### Answers

1. IPv6 forwarding and a TCP stream between the two gateways' addresses.
2. Once as the underlay that moves batches between stations, and once as
   the sites' own packets carried inside them.
3. A link, sealed to one-time keys the two gateways exchange in signed
   offers; and the network's topic, sealed to a key for one period that
   each sender hands to members.
4. Delivery is one to many; objects are published on topics named by a
   TopicID; frames are numbered and repaired; interest stops at the edge;
   only the live feed is carried. The frames and messages are in the
   multicast guide.
5. Once. One verifier and one record of stamps used serve every link and
   the topic, so the second arrival is a duplicate.
6. The two borders can, because each is a member that opens batches and
   signs them again. A transit station cannot: it holds no key of the
   link it carries.
7. The network's owner signs a grant. The gateway that holds the prefixes
   signs its own route record.
8. It can withhold records. It cannot forge one, because each record is
   signed and proves itself from block headers.

## Specifications

- [DESIGN.md](../../DESIGN.md)
- BRC-148, BRC-149 (the object plane) and BRC-223 (topic interest), in
  [bsv-multicast](https://github.com/lightwebinc/bsv-multicast/tree/main/docs),
  for Section 2.3 only
- [Internet Postage](../brc-tbd-internet-postage.md)
- [Certified Addresses on BSV](../brc-tbd-certified-addresses.md)
- [BEEF over IP](../brc-tbd-beef-over-ip.md)
- [IP over BEEF](../brc-tbd-ip-over-beef.md)
- [Payment Channel for Metered Service](../brc-tbd-payment-channel.md)
- [Virtual Networks](../brc-tbd-virtual-networks.md)
- BRC-62, BRC-74, BRC-95, BRC-96 (BEEF and Merkle paths)
