# Chapter 17: The Internet at large

**In this chapter** you will learn to:

- say what the Internet will and will not forward for this traffic, and
  why
- explain, briefly and fairly, why multicast between networks never
  spread, and what changed
- choose a way to join two islands of multicast across the Internet, and
  say what each way costs and keeps
- compute what a tunnel leaves of a 1500-byte path, and what that does
  to frames and fragments
- design a shared submit address that fails over, and say what a sender
  sees when it does
- say why repair stays inside an island
- say, for each kind of crossing, what a network in the middle can read
  and what it can prove

Part III built one site. This chapter steps back to the whole Internet.
Chapter 18, *Tiers*, then places the roles in the networks that make it
up.

## 17.1 The Internet as it is

![Islands of native multicast joined across a unicast Internet](figures/fig-17-internet.svg)

*Figure 17-1. The whole picture. Multicast runs inside islands; the
Internet between them carries unicast.*

The Internet is some tens of thousands of **autonomous systems** (ASes):
networks, each under one operator, each with its own routing policy.
They connect in two ways.

| Relationship | What it is | Who pays |
|---|---|---|
| **Transit** | one network carries another's traffic to and from the whole Internet | the customer pays the provider |
| **Peering** | two networks exchange traffic for each other's customers only | often nobody (settlement-free), sometimes one side |

Many networks meet at **exchange points**: shared switches in a
building, where one port reaches many peers. The routing protocol
between ASes, BGP, carries unicast prefixes. What one AS agrees to carry
for another is unicast packets toward those prefixes.

Three facts about this Internet shape everything in Part IV.

1. **It forwards unicast, and only that.** A multicast packet handed to
   a transit provider, an exchange switch or an access network is
   dropped at the first router.
2. **The usable packet size is 1500 bytes or less.** Larger frames exist
   inside one operator's network. Between networks, plan for 1500, and
   for less inside a tunnel.
3. **Nothing in a packet says who answers for it.** A network in the
   middle can read addresses, which may be false, and nothing else it
   can check. Chapter 1, *The problem and the properties*, started
   there.

This system does not ask the Internet to change any of the three. It
runs native multicast where one operator controls every router, joins
those islands with ordinary unicast, and puts the missing answers in the
traffic.

## 17.2 Why multicast between networks never spread

A network engineer has heard that "the Internet does not do multicast."
It is true, and the reasons matter, because they say what to avoid.

| Period | What was tried | What went wrong |
|---|---|---|
| Early 1990s | The **MBone**: an experimental multicast network laid over the Internet with tunnels between research sites | it stayed a research network. The reason usually given is that its flood-and-prune routing and hand-built tunnels suited a few hundred sites, not a provider's production network |
| Late 1990s | **Any-source multicast** between providers: PIM sparse mode with a rendezvous point in each domain, joined by a source discovery protocol (MSDP) and BGP extensions | any host could send to any group, so state and traffic could be forced on others; source discovery flooded; faults crossed domains and were hard to find; nobody could bill for it |
| 2000s | **Source-specific multicast** (SSM, RFC 4607): a receiver joins one named source and group, (S,G) | technically sound, and it removed the rendezvous point and source discovery. By then providers had stopped offering multicast to customers |
| 2010s | **Automatic Multicast Tunneling** (AMT, RFC 7450): a receiver on a unicast-only network reaches a relay at the edge of a multicast network | works; little deployed |
| Today | multicast **inside** one operator's network, for that operator's own traffic, such as television over IP and market data | it stops at the operator's border |

The lessons, as the standards bodies drew them: between domains, use
source-specific joins only (RFC 8815 deprecates any-source multicast
between domains), and where a peering point cannot carry multicast,
tunnel across it (RFC 8313 describes both cases).

Two more lessons are not in those documents. The earlier attempts had no
answer to *who pays for a copy* and no answer to *who answers for a
sender*. A network asked to carry another's multicast had no bound on
what it was agreeing to. Chapters 8 and 11 are this system's answers to
those two.

> **Fair notice.** Nothing here claims the Internet will start
> forwarding multicast between networks. The design assumes it will
> not, and gains where two networks choose to do so natively.

## 17.3 Islands

An **island** is a set of routers under one operator that forward this
system's groups natively: PIM in its source-specific form between
routers, MLDv2 toward hosts, a route back to every source. Chapters 13
to 15 built one. A campus, a data center, a provider's backbone or a
whole provider can be one island.

Inside an island:

- a frame is sent once and copied only where a tree branches
- loss is seen as a gap in a numbered flow and repaired from a cache
  nearby (Chapter 6, *The object plane, gaps and repair*)
- the island's operator answers for every router on the path

Between islands there are five ways to cross. They are not rivals; a
real network uses several at once.

| Crossing | What crosses the Internet | Multicast at the far side? | Section |
|---|---|---|---|
| A tunnel between two routers | the island's own packets, wrapped in unicast | yes: the tree continues | 17.4 |
| An AMT relay | the same, wrapped in UDP, asked for by the receiver | yes, for one receiver or one site | 17.5 |
| Unicast delivery from an edge | whole objects in a TCP stream | no: multicast ends at the edge | 17.6 |
| A shared submit address | a sender's submission, by unicast, to the nearest ingress | not applicable: this is the way in | 17.7 |
| Sealed batches between gateways | IP packets inside signed, stamped objects | no: plain unicast, or a topic | 17.8 |

## 17.4 Tunnels: a link made of unicast

Multicast routing runs on interfaces. It does not care whether an
interface is a cable or a tunnel. A tunnel wraps each of the island's
packets in an outer unicast header addressed to the router at the far
end, which unwraps it and forwards the inner packet as if it had arrived
on a cable. The two routers run PIM across the tunnel, and a tree spans
it like any other link. The Internet sees unicast between two fixed
addresses.

| Tunnel | Standard | Adds | Gives |
|---|---|---|---|
| **GRE** | RFC 2784, RFC 7676 for IPv6 | an outer IP header and 4 bytes (4 more each for a key or a sequence number) | a plain link. No secrecy, no proof of the far end beyond its address |
| **IPsec ESP**, tunnel mode | RFC 4303 | an outer IP header, 8 bytes of ESP header, an initialization value, padding and an integrity value | secrecy and integrity between the two routers. Multicast inside needs a routed (interface-style) tunnel, or GRE inside ESP |
| **WireGuard** | its own published protocol | an outer IP header, UDP, 16 bytes of data message header (type, receiver index, counter) and a 16-byte tag | secrecy and integrity between two keys; UDP outside, so it passes most middleboxes. Its allowed-address list must admit the group range and the sources |

### What a tunnel leaves of the path

![What each kind of crossing leaves of a 1500-byte path](figures/fig-17-tunnel-mtu.svg)

*Figure 17-2. Outer headers come out of the same 1500 bytes. What is
left is the inner packet.*

Chapter 4, *Transaction frames and fragmentation*, worked out what fits
on a 1500-byte path: an IPv6 header (40), a UDP header (8), a 92-byte
frame header and up to 1360 bytes of payload, or a 104-byte fragment
header and up to 1348 bytes of fragment data. A tunnel takes its outer
headers from the same 1500. The table is the output of
`tools/examples-ch17-18/mtu.py`:

```console
$ python3 tools/examples-ch17-18/mtu.py
path MTU 1500
crossing          outer  inner  frame payload  fragment data
native link       -       1500           1360           1348
GRE               IPv6    1456           1316           1304
GRE with key      IPv6    1452           1312           1300
AMT               IPv6    1450           1310           1298
ESP tunnel mode   IPv6    1426           1286           1274
WireGuard         IPv6    1420           1280           1268
GRE               IPv4    1476           1336           1324
GRE with key      IPv4    1472           1332           1320
AMT               IPv4    1470           1330           1318
ESP tunnel mode   IPv4    1446           1306           1294
WireGuard         IPv4    1440           1300           1288
```

The ESP row assumes an 8-byte initialization value and a 16-byte
integrity value, as AES-GCM uses (RFC 4106), and gives the largest inner packet that needs no extra
padding. Other ciphers change it by a few bytes; run the numbers for the
one in use.

Four rules follow.

1. **Size the whole island to its smallest link.** A frame is built once
   at the ingress and must fit every link its tree will cross. If any
   branch crosses a WireGuard tunnel over IPv6, the fabric's packet size
   is 1420 everywhere that tree goes, and the ingress must fragment at
   1268 bytes of data, not 1348.
2. **Never rely on a router to fragment.** IPv6 routers do not fragment
   (RFC 8200). A packet too large for the tunnel is dropped, and the
   error message that reports it often does not make it back through a
   multicast tree. Set the size by configuration.
3. **Mind the floor.** Every IPv6 link must carry 1280-byte packets. A
   tunnel inside a tunnel, or a tunnel over a path already below 1500,
   can fall under that; the script flags it. Do not stack tunnels.
4. **A larger outer path removes the cost.** Where both ends and the
   path between them carry larger frames (a cross-connect, a private
   circuit), raise the outer size by the tunnel's overhead and the
   island keeps a full 1500 inside.

### What a tunnel does not change

Groups, sources, flows, sequence numbers and the repair protocol are the
same on both sides. A tunnel can later be replaced by a cross-connect or
by native multicast peering with no change above the link.

A tunnel does copy more. Native multicast sends one copy down a shared
link no matter how many routers hang off it. An island joined by tunnels
sends one copy **per tunnel** at each branch point. It is still one send
by the publisher, and still only the groups a receiver joined.

## 17.5 AMT: a tunnel the receiver asks for

Automatic Multicast Tunneling (RFC 7450) is for a receiver, or a small
site, with no multicast path at all. It has two parts:

| Part | Where | Does |
|---|---|---|
| **Relay** | at the edge of an island | takes joins from gateways, joins the trees itself, and sends each matching packet to the gateway inside UDP |
| **Gateway** | on the receiver's host or site router | finds a relay (by a well-known anycast address or by configuration), sends its MLDv2 joins to it through the tunnel, and unwraps what comes back |

AMT adds an outer IP header, a UDP header and 2 bytes to each data
packet (Figure 17-2). It needs no agreement with the networks in
between, and it passes address translation because the gateway opens the
conversation.

What it keeps: source-specific joins, native frames, the receiver's
place in repair (it is a listener like any other, and its NACKs go by
unicast). What it costs: the relay sends one unicast copy per gateway,
so a relay is a fan-out point to be sized; and the path from relay to
gateway is plain Internet, with its loss.

Note that "gateway" here is AMT's word for the receiving end of its
tunnel. It is not the gateway of Chapter 10.

## 17.6 Unicast delivery: multicast ends at the edge

Most consumers should not run multicast at all. An **edge** (Chapter 2,
*Architecture from top to bottom*) joins the groups its consumers asked
for, repairs gaps, puts fragments back together, and writes whole
objects to each consumer over a unicast stream.

The consumer says where it wants them. In topic interest (Chapter 7,
*Topic interest*), a delivery address has a kind: a unicast host, a
multicast group, or a group with a source. A consumer across the
Internet gives a unicast address and takes its topics as a TCP stream.

| Keeps | Costs |
|---|---|
| the consumer runs no multicast routing, joins no group and sees no fragment or repair | one stream per consumer from the edge: the edge is a fan-out point |
| loss on the Internet path is handled by TCP, per consumer | one consumer's slow path does not slow the tree, but its stream can fall behind |
| objects still prove themselves on arrival | order across streams is the consumer's to reconcile, by flow and sequence |

The stream usually runs inside a tunnel the consumer controls, with a
second path for failover. To the Internet it is one more unicast flow.

A network that does run multicast can instead take the trees natively at
a border (Section 17.4, or true peering in Chapter 18). Both are
consumers of the same island; the difference is where multicast stops.

## 17.7 An anycast ingress

**Anycast** means one unicast address announced from several places.
Routing delivers each packet to the nearest announcer. RFC 4786
describes how to run services this way.

It suits the ingress because of how the ingress was built (Chapter 4,
Section 4.3, and Chapter 14, *Logical design*, Section 14.7):

- A sender submits a transaction or an object **once**, to one address.
- An ingress proxy keeps no state about other proxies. It stamps what it
  receives with its own flow and sequence number and sends it into the
  fabric from **its own** source address.
- Receivers already join for every proxy's source.

So any proxy can take any submission, and the shared address only has to
get the sender to one of them.

![An anycast ingress fails over](figures/fig-17-anycast-ladder.svg)

*Figure 17-3. Failover is a route withdrawal. The sender's address for
the service never changes.*

| Design point | Rule | Why |
|---|---|---|
| What is announced | a host route or a small covering prefix for the submit address, from each site that has a proxy | the address must be reachable from anywhere a sender is |
| Health | each proxy withdraws the route when it cannot stamp and send | a dead door must stop attracting senders |
| Fabric source | each proxy sends multicast from its own unique address, never from the shared one | routers accept a source's frames only from the interface that leads back to it; one address in two places breaks that |
| UDP submission | each datagram stands alone; after a route change the next one goes to the new proxy | no session to lose |
| TCP submission | a connection is to one proxy; after a route change it resets, and the sender reconnects to the same address | the sender resends what was not acknowledged |
| After failover | frames carry a new flow from a new source | a new flow starts at its own sequence number: it is not a gap in the old one |

Two cautions. Between networks, an announcement more specific than a
/48 for IPv6 or a /24 for IPv4 is widely filtered, so a shared address
that must be reachable from the whole Internet needs a prefix of its own
that large. And anycast picks the nearest announcer by routing policy,
not by distance or load: check where senders actually land.

> **Provenance.** The shared address proves nothing about who answered.
> The frame does: its flow key and source name the proxy that stamped
> it, and the object inside proves itself.

## 17.8 Sealed batches on plain unicast

The four crossings above carry this system's own frames. The fifth
carries **anything that speaks IP**. A site's gateway packs IPv6 packets
into a batch, seals the batch to the gateway at the other end, signs it
and spends a stamp on it (Chapter 10, *IP over BEEF*). The batch crosses
the Internet over an ordinary TCP connection between two gateways, or
rides a topic on the multicast plane, or goes through a paid transit
station.

This is how two sites of one virtual network reach each other across
providers that offer nothing but unicast (Chapter 20, *Virtual networks
across providers*). It needs no tunnel protocol and no agreement with
the networks in between. It has its own size arithmetic, for the packets
inside a batch, which Chapter 10 works through.

## 17.9 Loss, and why repair stays local

The Internet loses packets: in queues at busy exchange ports, on access
links, during a route change. A tunnel between islands inherits that
loss. Every receiver behind the tunnel sees the same gap.

Repair in this system is asked for by unicast and answered from a retry endpoint, "the cache"
(Chapter 6). Where the cache sits decides what can be repaired.

| Cache position | Repairs | Does not repair |
|---|---|---|
| in the same island as the receiver, **behind** the lossy link | loss between the cache and the receiver | loss on the tunnel: the cache missed the frame too |
| in the island on the **far** side of the tunnel | loss on the tunnel, for every receiver behind it | nothing, but it is farther away: listeners try a nearer tier first |

A retry endpoint's beacons leave its segment only when its hop limit
is raised (`-egress-hoplimit`, Chapter 15), and they never need to
cross a tunnel: listeners find the far tier by configuration or through
their own island's endpoint.

So each island runs its own repair tier, and the tier nearest a lossy
crossing keeps a cache on the upstream side of it, reached by unicast.
A gap is filled from the nearest cache that has the frame. A NACK does
not travel back to the sender, and a sender never hears about loss three
networks away. That is what lets one send reach any number of islands.

Where the crossing is a TCP stream (Sections 17.6 and 17.8), TCP repairs
loss on that path itself, for that one consumer.

## 17.10 What the middle can see and prove

![What a network in the middle can see and prove](figures/fig-17-middle-sees.svg)

*Figure 17-4. Privacy and provenance at each kind of crossing, from the
point of view of a network that only carries the packets.*

| Crossing | The middle can read | The middle can prove |
|---|---|---|
| GRE or AMT tunnel | outer addresses; inside, groups, sources and every frame | that each object is what it claims: a transaction hashes to its ID, and a BEEF carries its own proof paths. Nothing about who relayed it |
| ESP or WireGuard tunnel | outer addresses, sizes, timing | nothing about the traffic |
| Unicast delivery inside the consumer's tunnel | outer addresses, sizes, timing | nothing about the traffic |
| Unicast submission to an ingress | whatever the submit transport exposes; a transaction is public data in any case | that the transaction is well formed |
| Sealed batch in a carrier | the carrier: the sender's key, the network's name, a sequence number, and that the body is sealed | from block headers alone: that this key committed coin in a mined sheet and signed this batch. Not what is inside, and not which hosts are talking |

Three points for a designer.

- **Frames on the object plane are not secret, and do not need to be.**
  They carry transactions and objects that prove themselves. A clear
  tunnel exposes which groups a site takes; if that matters, use an
  encrypted tunnel.
- **A sealed batch is the one crossing where the middle can attribute
  traffic without being able to read it.** A transit network can check,
  with no one's help, that a key with coin at stake answers for the
  batch, and can refuse a sender that has none.
- **A key is not a name.** Every proof here ends at a key. Tying a key
  to an organization is done elsewhere, by those who need it.

## Summary

| Crossing | Use it when | Size on a 1500 path (IPv6 outside) | Repair |
|---|---|---|---|
| Native link or peering | one operator, or two that agree | 1500 | from a cache in the island |
| GRE tunnel | both ends are your routers and secrecy is not needed | 1456 | a cache on each side |
| ESP or WireGuard tunnel | both ends are yours and the path should not see inside | 1426 or 1420 | a cache on each side |
| AMT | a receiver or small site with no multicast path | 1450 | the receiver asks by unicast |
| Unicast delivery | the consumer wants streams, not multicast | not applicable: a TCP stream | TCP on the path; the edge repairs before it writes |
| Anycast ingress | senders anywhere must reach a door | not applicable: the way in | the sender resends |
| Sealed batches | IP between sites of a virtual network | Chapter 10 | TCP between gateways, or the plane's repair on a topic |

## Review questions

1. A colleague says the design cannot work because transit providers
   drop multicast. What does the design ask of a transit provider?
2. Name two things that made any-source multicast between providers
   hard to run, and say what source-specific multicast removed.
3. An island's ingress fragments large objects at 1348 bytes of data. A
   new branch is added over a WireGuard tunnel on an IPv6 path. What
   happens, and what must change?
4. Why does the fabric's packet size have to be set for the whole
   island and not per tunnel?
5. A GRE tunnel is run inside an ESP tunnel over IPv6 on a 1500-byte
   path. Use the method of Section 17.4 to find the inner packet size.
6. Two ingress proxies announce one submit address. Why must each send
   multicast from its own address?
7. A proxy fails while a sender has a TCP submission open to the shared
   address. What does the sender see, and what does a listener see?
8. Listeners behind a lossy tunnel all report the same gaps, and the
   island's retry endpoint cannot fill them. Why, and what is the fix?
9. A transit network carries GRE between two islands. What can it read?
   What can it prove about an object it sees?
10. The same transit network carries sealed batches between two
    gateways. What can it prove now that it could not prove about the
    encrypted tunnel?

### Answers

1. Unicast only: packets between fixed addresses of the tunnel ends, the
   edges and consumers, senders and the ingress, or two gateways.
2. Any two of: any host could send to any group; a rendezvous point per
   domain; source discovery between domains that flooded; faults that
   crossed domains; no way to bill. Source-specific joins name the
   source, so there is no rendezvous point, no source discovery, and no
   traffic from a source nobody asked for.
3. Fragments are 40 + 8 + 104 + 1348 = 1500 bytes. The tunnel carries
   at most 1420. The oversized packets are dropped at the tunnel, and
   every receiver behind it sees gaps that repair cannot fill by the
   same route. The fabric's size must be set to 1420 and the ingress
   must fragment at 1268 bytes of data.
4. A frame is built once and its tree may branch through any link. A
   router cannot fragment it on the way, so it must fit the smallest
   link any branch crosses.
5. ESP over IPv6 leaves 1426. GRE inside it takes a further IPv6 header
   and 4 bytes: 1426 - 40 - 4 = 1382.
6. Routers accept a source's frames only on the interface that leads
   back to that source. One address announced from two places has one
   way back from any router, so one proxy's frames would be dropped.
7. The sender's connection resets; it reconnects to the same address,
   reaches the other proxy and resends what was not acknowledged. A
   listener sees the old flow stop and a new flow, from the other
   proxy's source, begin at its own sequence number. No gap is recorded
   for the change.
8. The cache sits behind the same tunnel and missed the same frames.
   Give it, or a second tier, an upstream on the far side of the tunnel,
   reached by unicast.
9. Everything: outer addresses, groups, sources, frames. It can check
   that a transaction hashes to its ID and that a BEEF's proofs lead to
   block headers. It cannot prove who sent or relayed it.
10. That a particular key committed coin in a mined sheet and signed
    this batch, checked from block headers alone. For the encrypted
    tunnel it could prove nothing about the traffic.

## Specifications

- [BEEF over IP](../brc-tbd-beef-over-ip.md) (document T: how a carrier crosses IP),
  [IP over BEEF](../brc-tbd-ip-over-beef.md) (document E) and
  [Internet Postage](../brc-tbd-internet-postage.md) (document A), for
  Sections 17.8 and 17.10
- BRC-124 and BRC-130 (frames and fragments), BRC-126 (repair), BRC-129
  (groups), BRC-223 (topic interest and delivery addresses), in
  [bsv-multicast](https://github.com/lightwebinc/bsv-multicast/tree/main/docs)
- RFC 4607 (source-specific multicast), RFC 9777 (MLDv2), RFC 7761 (PIM
  sparse mode), RFC 8815 (any-source multicast between domains), RFC
  8313 (multicast across peering points), RFC 7450 (AMT)
- RFC 2784 and RFC 7676 (GRE), RFC 4303 (ESP), RFC 8200 (IPv6), RFC
  4786 (anycast services)
