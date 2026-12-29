# Chapter 11: Cloud

**In this chapter** you will learn to:

- say what a cloud virtual network gives a gateway and what it
  withholds
- put cloud workloads on a virtual network with a gateway instance
- say why the packet size inside a cloud overlay does not change what a
  gateway carries
- write the filter rules a gateway instance needs
- lay gateways across zones and regions so that each failure stays
  where it happened

Chapter 10, *The Internet and its tiers*, placed gateways and stations
at providers and customers. A cloud is rented infrastructure inside one
provider: the network between your instances forwards unicast, and
whatever else you need you bring yourself. A gateway needs nothing
else, which makes this a short chapter.

## 11.1 What a cloud network gives and withholds

A **virtual private cloud** is a network the provider builds for one
tenant out of software: subnets, a routing table, filters. It looks
like a LAN and is not one. Instances do not share a wire. The provider
forwards each packet by looking up its destination address in a table
it controls.

Every statement in this chapter about how cloud networks and filters
behave is a general pattern. None was tested on a provider for this
guide. Treat each as a thing to check against your provider's own
documentation, and against a packet capture, before a design depends on
it.

| Property of the provider's network | Effect on a gateway |
|---|---|
| Forwards unicast between known addresses | links between gateways work unchanged |
| Usually accepts a packet only from the address, and the link-layer address, it assigned to that interface | a gateway forwards packets for other machines, so the provider must be told (a "source and destination check" setting on the instance) |
| Routing is a table the tenant edits | the virtual network's prefix is pointed at the gateway instance there |
| Filters are tenant rules | Section 11.4 |
| Path size is set by the provider | it shapes TCP segments, not what a batch may carry (Section 11.3) |
| Traffic that leaves a zone or a region is usually billed | Section 11.6 |

Two words collide here. A provider's *virtual network* (the virtual
private cloud) is rented address space inside one provider. A **virtual
network** in this guide (Chapter 8, *Virtual network records*) is a
network named by a topic and held together by signed records, across
any number of providers. This chapter writes "the provider's network"
for the first.

A cloud usually forwards no multicast at all. That matters to a site
that wants the multicast trees natively, and not to a gateway. The
multicast guide covers that side in
[Chapter 12, *Cloud*](https://github.com/lightwebinc/bsv-multicast/blob/main/docs/guide/12-cloud.md):
an island behind a tunnel, a unicast stream from an edge, packet sizes
inside overlays, and landing multicast on Kubernetes.

## 11.2 Pattern: a gateway onto a virtual network

![A gateway instance in a cloud, on a virtual network](figures/fig-11-cloud-gateway.svg)

*Figure 11-1. The cloud site is a member of a virtual network and takes
sealed batches.*

A gateway (Chapter 6, *IP over BEEF*) needs only unicast to other
gateways' locators. That makes it the natural way to put cloud
workloads on a virtual network when what they need is ordinary IPv6
reachability to other sites, with proof of who sent what.

| Part | In a cloud |
|---|---|
| The gateway | one instance, or two in different zones, each with its own key, grant and route, naming one site (Chapter 12, *Virtual networks across providers*, Section 12.4) |
| Its locator | a public address and port the provider maps to the instance; that address goes in the gateway's route record |
| The inside | the provider's routing table sends the network's prefix to the gateway instance; the source and destination check is off on that instance |
| The inner packet size | the network record's inner size limit, 1280 by default (document E, section 6.4) |
| Filters | inbound to the locator from anywhere the network's gateways are; nothing else on that address |

This carries any IPv6 traffic between member sites. It needs no
multicast router, no multicast routing and no tunnel. Chapter 12
builds a whole network this way.

> **Privacy and provenance.** The provider sees the gateway's address,
> the far locators, sizes and timing, and can read which key signed
> each batch. It cannot read the packets inside, and it cannot forge a
> batch: each carries a signature and a stamp.

## 11.3 Packet size

A cloud adds wrappers of its own. A cluster's pod network, or a segment
a tenant builds, is often an overlay: VXLAN (RFC 7348) or Geneve (RFC
8926) wraps a whole inner Ethernet frame in UDP and takes 70 bytes of
an IPv6 underlay packet, or 50 of an IPv4 one.

A gateway is indifferent to that. Its link is a TCP stream (document T,
section 3), and TCP cuts the stream into segments that fit whatever path
the provider gives. The size that matters is the **inner** one: the
largest IPv6 packet a member host may send through the network, set by
the network record and 1280 bytes by default (document E, section 6.4).
Chapter 6 works through that arithmetic. It is the same in a cloud as
anywhere.

One rule remains: read the path size your provider documents, do not
assume it. Inside one provider's network it may be well above 1500;
toward the Internet it is usually 1500 or less. A wrong assumption does
not break a link; it costs segments.

## 11.4 Filters: security groups and stateless lists

Clouds offer two kinds of filter. A **security group** is stateful: it
remembers a flow it allowed out and lets the answer back in. A
**network access list** is stateless: each direction needs its own
rule, including the answer's ephemeral ports.

Chapter 9, *Gateways at a site*, owns the port numbers. In a cloud the
flows sort as follows.

| Flow | Direction, seen from the cloud site | Stateful rule | Stateless list also needs |
|---|---|---|---|
| Gateway link | TCP between locators; the gateway with the lower key opens (document T, section 3; document E, section 4.1) | allow inbound to the locator, and outbound to the others | both directions |
| Block header source, overlay hosts | outbound from the gateway and its tools | allow outbound | return traffic |
| Probes and metrics | inside the provider's network | from the monitoring subnet only | return traffic |

Because either gateway of a pair may be the one that opens, a gateway
instance must accept inbound connections on its locator. A rule that
allows only outbound leaves down every link where the peer has the
lower key.

## 11.5 Zones and regions as failure domains

![A cloud site with a gateway in each zone](figures/fig-11-zones.svg)

*Figure 11-2. Two gateway instances, one per zone, sharing one site. A
far gateway links to both; when a zone is lost, the flows of its gateway
move to the other.*

A **zone** is one or more data centers with their own power and
network. A **region** is a group of zones a few milliseconds apart.

| Domain | Put in each one | So that losing it means |
|---|---|---|
| Instance | one gateway | the site's other gateway carries on |
| Zone | one locator of a gateway, or one gateway of the site with its own key, grant and route | far gateways move to another locator, or to the other gateway's route |

Chapter 12, Section 12.4, gives the two ways to multi-home a site. Both
apply to zones.

**Give a gateway a locator per zone.** A route record lists up to 16
locators with a priority and a weight; the far end moves to another when
one stops answering. This survives the loss of a path or a provider, but
not of the instance: one gateway is one process.

**Or give the site a gateway per zone.** Several gateways may share one
site, each with its own key, grant and route. This also survives the loss
of a gateway or a zone. Every far gateway that holds a route links to
each of them. It uses the route with the highest preference that has a
link up; among routes of equal preference it spreads flows by a hash, so
only the flows of the gateway that went down move. Two limits come with
it: gateways of one site do not link to each other, and a site with
several gateways delivers topic traffic more than once (Chapter 12).

Inside the cloud site the provider's routing table must follow, and
this is the part to test. A site's routers normally learn of a gateway
by BGP; a provider's routing table often has no such neighbor. How the
network's prefix comes to point at the instance that is still up is
yours to arrange, with whatever your provider offers.

A site in a second region is one more site of the network. It reaches
the others as any two sites do, by a sealed link (Chapter 12).

## 11.6 Egress cost as a design input

Clouds commonly bill for bytes that leave a zone, a region or the
provider. This guide gives no prices. It can say what decides the
bytes: a gateway carries what member hosts send each other, the
carrier around each batch, and the link's own upkeep: sheets, key
offers, handovers, and one probe an interval on a quiet link.

## Summary

| Question | Answer |
|---|---|
| What does a gateway need from a cloud? | unicast to other gateways' locators, a public address and port, and the source and destination check turned off |
| How do workloads reach the virtual network? | the provider's routing table sends the network's prefix to the gateway instance |
| What packet size applies? | the network record's inner limit, 1280 by default; the provider's path size only shapes TCP segments |
| Which filter rule is easy to miss? | inbound to the locator: either end of a link may open it |
| What are the failure domains? | instance and zone: a locator per zone, or a gateway per zone, all naming one site |
| What can the provider see? | addresses, sizes, timing and the signing key of each batch; not the packets inside |

## Review questions

1. Why does a gateway instance need the source and destination check
   turned off?
2. A pod network takes 70 bytes of every underlay packet. What does
   that change for the hosts of a virtual network whose gateway runs in
   that cluster?
3. A gateway instance's security group allows outbound TCP to every
   other locator and nothing inbound. What goes wrong, and why?
4. A cloud site has gateway instances in two zones. What must be true
   of their records, and of the provider's routing table, for the site
   to stay reachable when one zone is lost?
5. What can the cloud provider learn about traffic through a gateway,
   and what can it not do?
6. Workloads in a cloud need every frame of some multicast groups. Is a
   gateway the right pattern?

### Answers

1. It forwards packets whose source and destination are not its own
   addresses: packets from workloads toward other sites, and back. With
   the check on, the provider drops them.
2. Nothing they can see. The link is a TCP stream, and TCP fits its
   segments to the path. The inner packet size is still the network
   record's limit.
3. Every link where the peer has the lower key never comes up. The
   gateway with the lower key opens each link, so for some neighbors this instance is the one that must
   accept the connection.
4. Each gateway holds its own grant and route, and both name the same
   site, so far gateways use the surviving gateway's route. The routing
   table must send the network's prefix to the instance that is still
   up.
5. It learns the gateway's address, the far locators, sizes, timing and
   which key signed each batch. It cannot read the packets inside or
   forge a batch.
6. No. A gateway carries IPv6 packets between member sites. Taking the
   trees is the multicast guide's subject: an island behind a tunnel,
   or a unicast stream from an edge.

## Specifications

- [IP over BEEF](../brc-286-ip-over-beef.md) (document E): the link
  (section 4.1), the size limit (section 6.4)
- [BEEF over IP](../brc-284-beef-over-ip.md) (document T): link frames and
  the link (sections 2 and 3)
- [Virtual Networks](../brc-288-virtual-networks.md) (document F):
  locators, a site's gateways
- RFC 7348 (VXLAN), RFC 8926 (Geneve), RFC 8200 (IPv6)
