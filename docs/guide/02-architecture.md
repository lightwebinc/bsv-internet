# Chapter 2: Architecture from top to bottom

**In this chapter** you will learn to:

- name each plane of the system, what it carries and what it depends on
- place every part against the layer model you already use
- follow one object from a sender to many receivers, and one IP packet
  from host to host through two gateways
- name the eight roles a host can play
- explain how a few mined transactions root a station

## 2.1 The whole in one figure

![The system against the layer model](figures/fig-02-layers.svg)

*Figure 2-1. Everything above the dashed line is this system. Everything
below it is ordinary networking, unchanged. Amber boxes are proofs; the
green box seals.*

Read Figure 2-1 from the bottom.

**Below the line** is the network you have: links, IPv6 unicast and
multicast, UDP and TCP. The system asks three things of it: IPv6
forwarding, multicast listener discovery (MLDv2), and multicast routing
with source-specific trees where traffic crosses routers. Part III covers
the LAN and Part IV the WAN.

**Above the line** the system is built in three steps.

1. **Three carriers of objects.** The *multicast object plane* moves
   numbered objects from one sender to every receiver that joined a group.
   *Topic interest* lets a receiver say which topics it wants. *IP over
   BEEF* puts IP packets into those same objects, between gateways.
2. **Four kinds of proof** that ride in or beside the objects: *postage*
   (who answers), *certified addresses* (whose address), the *payment
   channel* (who pays), and *virtual network records* (whose network, and
   who may join or reach it).
3. **A site's own packets** on top. Hosts send plain IPv6 and never know
   the system is there. Layer 3 appears twice in the figure for that
   reason: once as the underlay that moves objects, once as the traffic
   inside them.

**Beside every layer** above the line stands **settlement**: the BSV chain
and its block headers. No layer calls a server to check a proof. Each
reads headers it already holds.

| Term | Meaning in this guide |
|---|---|
| Underlay | the IP network that carries frames and streams between stations |
| Overlay | what stations build on it: topics, virtual networks, links between gateways |
| Station | any host that takes part above the line and checks proofs |
| Object | one unit the system moves whole: a transaction, a block part, a BEEF object |
| BEEF | a transaction packaged with the Merkle paths that prove its ancestors were mined (BRC-62, BRC-95, BRC-96) |

## 2.2 The settlement plane

The chain does two jobs for the network.

| Job | How the network uses it |
|---|---|
| A public, ordered record | a sheet, a registration or a channel's funding is a mined transaction that anyone can find and no one can backdate |
| A compact proof | an 80-byte header per block, plus a Merkle path, proves a transaction was mined |

A station needs a **header source**: its own view of the chain's headers
by height. Headers are small and arrive on the multicast plane itself
(Chapter 5, *Block, subtree, header, manifest and bundle frames*). A
station should take them from several independent upstreams and follow
the chain with the most work, so that no single upstream decides what it
believes.

The system also carries the chain's own traffic. Transactions, block
announcements and subtree data are the first objects the multicast plane
was built for, on the *transaction plane* of the index space (Chapter 3,
*Addressing scopes*).

> **Privacy and provenance.** A station checks proofs against headers it
> holds. It asks no third party "is this key good?", so no third party
> learns whom the station talks to. This is what "from block headers
> alone" buys beyond independence.

## 2.3 The multicast object plane

![Life of an object](figures/fig-02-life-of-an-object.svg)

*Figure 2-2. One object, many receivers. The proxy numbers the frame and
picks its group; the network delivers it to whoever joined; a gap in the
numbers is repaired on request.*

The object plane gives one service: **numbered, loss-free delivery of
objects from one sender to many receivers**. Three ideas make it work.

**Shards.** The plane is not one firehose. It is a set of multicast
groups, and each object goes to exactly one, picked from the object's own
key: a transaction by its ID, a BEEF object by its topic. A receiver joins
only the groups it needs. Chapter 3 gives the arithmetic.

**Numbers.** A **proxy** at the ingress stamps every frame with a flow
key and a sequence number that rises by one. A **listener** watches the
numbers. A hole in the sequence is a lost frame, known at once, with no
timer and no acknowledgment from the many receivers back to the sender.

**Repair.** A **retry endpoint** joins the same groups and keeps recent
frames. A listener that sees a gap sends a negative acknowledgment (NACK)
naming the missing number, and the endpoint sends the frame again.
Endpoints announce themselves on a beacon group, so listeners find them
without configuration. Chapter 6, *The object plane, gaps and repair*,
follows a loss through its repair.

| Property | Where it comes from |
|---|---|
| One to many | IPv6 multicast: the sender transmits once, routers copy toward joined receivers |
| Bounded router state | groups are per shard, not per topic or per object; the number of groups is fixed by configuration |
| Loss-free | sequence numbers at ingress, NACK and retransmission |
| Large objects | fragmentation above the frame (Chapter 4, *Transaction frames and fragmentation*) |

The plane carries **the live feed**. It does not store history: a host
that joins late catches up by other means and then stays current here.

### Topic interest

Topics are unbounded in number; groups are not. So a topic maps to a
group by hashing, many topics share a group, and the last sorting is done
at the **edge**: a listener that serves consumers and forwards to each
only the topics it asked for.

A consumer asks with **topic interest** (BRC-223): small UDP messages,
hop by hop, toward the edge that serves it. Interest is soft state: it is
refreshed or it lapses. It stops at the edge. No router, group or proxy
ever holds a list of topics, so nothing in the fabric grows with the
number of topics. Chapter 7, *Topic interest*, gives the messages,
including the signed mode in which every message carries the sender's
signature.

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
name are all stamps of a sheet. Chapter 8, *Postage*, gives the formats.

## 2.5 Certified addresses: whose address

A **certified address** is an IPv6 address whose interface identifier is
a hash over a registration that its owner's key mined. Anyone who is
handed the certificate and holds headers can check that the address
belongs to that key. No registry is asked.

A network's **prefix** can also follow from its name with nothing
configured: a /48 inside `fd00::/8`, taken from the hash of the network's
topic name. Chapter 3 shows both layouts and Chapter 9, *Certified
addresses*, the checks.

## 2.6 IP over BEEF: packets in objects

![Life of a packet](figures/fig-02-life-of-a-packet.svg)

*Figure 2-3. One packet, host to host. The hosts see plain IPv6. Between
the gateways the packet rides in a signed, sealed batch that the middle
can attribute and cannot read.*

A **gateway** stands at the edge of a site and carries its IPv6 packets
to other sites of the same virtual network. Follow Figure 2-3:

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
| The **topic** | the multicast object plane | every member that asked for the network's topic | a key for one period that each sender hands to members |

Unicast traffic to a known site takes a link. Group traffic, and traffic
to a destination with no route yet, takes the topic. A gateway keeps one
verifier and one record of stamps used for both, so a batch that arrives
by both paths is delivered once.

A gateway is not a router for strangers. It delivers only to its own
granted prefixes and accepts only sources the sender was granted. The two
exceptions are roles an owner grants on purpose, described in 2.8.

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
once per period. Chapter 11, *The payment channel*, gives the messages,
and Chapter 18, *Tiers*, uses the channel for paid transit.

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

Chapter 12, *Virtual network records*, gives the formats and Chapter 20,
*Virtual networks across providers*, the designs.

## 2.9 The roles

![The roles](figures/fig-02-roles.svg)

*Figure 2-4. Eight roles. One host may play several.*

| Role | Plane | Listens or sends on | Holds |
|---|---|---|---|
| Sender | object | submits to a proxy | its objects |
| Proxy | object | sends to multicast groups | per-flow sequence counters |
| Listener | object | joins groups; sends NACKs | gap state per flow |
| Edge | object | a listener that also delivers to consumers and takes topic interest | each consumer's topics |
| Gateway | IP in objects | links to other gateways; the network's topic | grants, routes, stamps, record of stamps used |
| Door | any | wherever a request arrives | its policy and its record of stamps used |
| Transit station | IP in objects | hop links to its neighbors | channels with neighbors; no network's tables |
| Border | IP in objects | as a gateway, in two networks or toward the Internet | a border grant |

"Door" is a role every checker plays, not a separate box: an edge is a
door for topic interest, a gateway is a door for batches.

## 2.10 Mined transactions root a station

![Mined transactions root a station](figures/fig-02-sheet.svg)

*Figure 2-5. What a station's standing rests on.*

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
| Multicast object plane | IPv6 multicast, MLDv2, source-specific trees across routers; UDP | nothing to deliver; headers ride on it |
| Topic interest | UDP to the edge | nothing at wire version 0; the sender's key in signed mode |
| Postage | nothing | a mined sheet; headers at the door |
| Certified addresses | nothing | a mined registration; headers at the checker |
| IP over BEEF | TCP between gateways, or the object plane | postage, plus the owner's signed grants |
| Payment channel | an authenticated session between the two stations | funding and settlement transactions |
| Virtual networks | a lookup service for records, or a static signed file | the owner's proven topic |

## Summary

| Plane or part | Carries | Proof it adds |
|---|---|---|
| Settlement | block headers | the footing for every other proof |
| Multicast object plane | numbered objects, one to many | order and completeness per flow |
| Topic interest | who wants which topic | in signed mode, who asked |
| Postage | a stamp with each request | a key with committed coin answers |
| Certified addresses | nothing on the wire but a certificate | the address belongs to the key |
| IP over BEEF | IP packets in sealed batches | sender, network and source are checked; the middle cannot read |
| Payment channel | meter summaries and commitments | what was carried and what is owed |
| Virtual networks | grants, routes, peering, transit records | who may send from where, and who may reach whom |

## Review questions

1. Which three things does the system need from the underlay?
2. Why does Layer 3 appear twice in Figure 2-1?
3. What picks the multicast group for a transaction? For a BEEF object?
4. How does a listener know a frame was lost, and what does it do?
5. Where does topic interest stop, and why does that matter to router
   state?
6. A batch reaches a gateway both on a link and on the topic. How many
   times are its packets delivered, and why?
7. Which of these can read the packets it forwards: a transit station, a
   border between two networks, an Internet border?
8. Who signs a member grant? Who signs a route record?
9. A lookup server is compromised. What can it do to a network's records,
   and what can it not do?

### Answers

1. IPv6 forwarding, MLDv2, and multicast routing with source-specific
   trees where traffic crosses routers (plus UDP and TCP as usual).
2. Once as the underlay that moves frames and streams between stations,
   and once as the sites' own packets carried inside batches.
3. The top bits of the transaction's ID; the top bits of the TopicID of
   the object's first topic.
4. Sequence numbers within a flow rise by one, so a hole is a loss. The
   listener sends a NACK naming the missing number to a retry endpoint,
   which sends the frame again.
5. At the delivery edge. Routers, groups and proxies never hold per-topic
   state, so their state is bounded by the number of groups however many
   topics exist.
6. Once. One verifier and one record of stamps used serve every link and
   the topic, so the second arrival is a duplicate.
7. The two borders can, because each is a member that opens batches and
   signs them again. A transit station cannot: it holds no key of the
   link it carries.
8. The network's owner signs a grant. The gateway that holds the prefixes
   signs its own route record.
9. It can withhold records. It cannot forge one, because each record is
   signed and proves itself from block headers.

## Specifications

- [DESIGN.md](../../DESIGN.md)
- BRC-124, BRC-126, BRC-129, BRC-130, BRC-148, BRC-149 (the multicast
  object plane), BRC-223 (topic interest), in
  [bsv-multicast](https://github.com/lightwebinc/bsv-multicast/tree/main/docs)
- [Internet Postage](../brc-tbd-internet-postage.md)
- [Certified Addresses on BSV](../brc-tbd-certified-addresses.md)
- [BEEF over IP](../brc-tbd-beef-over-ip.md)
- [IP over BEEF](../brc-tbd-ip-over-beef.md)
- [Payment Channel for Metered Service](../brc-tbd-payment-channel.md)
- [Virtual Networks](../brc-tbd-virtual-networks.md)
- BRC-62, BRC-74, BRC-95, BRC-96 (BEEF and Merkle paths)
