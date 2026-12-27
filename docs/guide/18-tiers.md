# Chapter 18: Tiers

**In this chapter** you will learn to:

- name the tiers of the Internet and say which roles of this system fit
  each
- say what each tier carries natively and what it tunnels
- number a provider's fabric and write its border policy
- compare peering and transit, as they are paid today, with a metered
  channel between two stations
- say what grants and certified addresses add to the filtering an
  operator already does
- lay out four deployments: a regional provider, an enterprise over two
  providers, an exchange point, and a wholesale carrier

Chapter 17, *The Internet at large*, showed the crossings between
islands. This chapter walks down the Internet's tiers and puts the roles
of Chapter 2, *Architecture from top to bottom*, where they belong.

## 18.1 The tiers

![The tiers of the Internet and the roles each would run](figures/fig-18-tiers.svg)

*Figure 18-1. The tiers, and the roles that fit each.*

"Tier" describes who pays whom, not how good a network is.

| Tier | What it is | Buys transit? | Typical reach |
|---|---|---|---|
| **Transit-free backbone** (tier 1) | a network that reaches the whole Internet by peering alone | no | continents |
| **Regional or national provider** (tier 2) | peers where it can and buys transit for the rest | yes, some | a country or region |
| **Access network** (tier 3) | connects homes and offices; buys transit | yes | a city or area |
| **Content and cloud networks** | hold services, peer widely at exchange points | little or none | wherever their users are |
| **Exchange point** | a shared switch fabric where networks meet; not a network that carries traffic for pay | not applicable | one metro |
| **Customer site** | an enterprise, a mining operation, a data center tenant | from one or more providers | its own buildings |

A real network is often several of these at once. Read the rest of the
chapter as "a network acting as" each tier.

## 18.2 Roles by tier

| Role (Chapter 2) | Backbone | Regional provider | Access network | Customer site |
|---|---|---|---|---|
| Ingress proxy | at major sites, behind a shared address | at its core sites, behind a shared address | rarely; senders reach the provider's | only for its own senders |
| Multicast routers (spine) | where trees branch between regions | core and aggregation | aggregation, if it runs the fabric natively | the site's own switches and routers |
| Repair (retry) endpoints | a tier at each site | tier 0 at the core, tier 1 at aggregation | a tier close to consumers | one, if it runs listeners |
| Edge | few: its customers are networks | at aggregation, for customers who take streams | at the access edge | none: it is the consumer |
| Listener | none | none of its own | none of its own | yes, if it takes the trees natively |
| Interest relay | none | optional, in front of an edge | at the customer boundary | optional, one per site |
| Gateway | none of its own | for its own virtual networks | at the customer boundary, as a service | one per site |
| Transit station | yes: carrying batches between neighbors is its business | yes | rarely | no |
| Border (to another network or the Internet) | yes | yes | rarely | one marked gateway, if the network has its own way out |

Two patterns stand out. **The fabric roles follow the routers**: any
network that controls every router on a path can run that path natively.
**The gateway roles follow the keys**: a gateway belongs to whoever holds
its key and its grant, and it needs nothing from the provider under it
except unicast.

## 18.3 What each tier carries natively

| Tier | Natively | By tunnel or unicast |
|---|---|---|
| Backbone | the object plane between its own sites, on its own links | to a customer or peer that has no multicast port: a tunnel, or sealed batches through a transit station |
| Regional provider | the object plane on every internal link | upstream to a far island: a tunnel over transit. To customers: streams from an edge, native joins on an access port, or AMT |
| Access network | to the customer port, if its access gear snoops MLDv2 with source filters (Chapter 13, *Physical design*) | most often it carries only unicast, and the customer takes a stream or runs a tunnel |
| Exchange point | a multicast peering segment, where it offers one | otherwise members tunnel across its unicast segment |
| Customer site | inside its own switches | everything that leaves the site |

The rule from Chapter 17 holds at each line of the table: where one
operator controls the routers, run it natively; where it does not, cross
with unicast.

## 18.4 Numbering a provider

The worked example is a regional provider, AS 64496, holding
`2001:db8::/32`. It reuses the site plan of Chapter 14, *Logical
design*, Section 14.9, as its first core site.

| Block | Use |
|---|---|
| `2001:db8::/48` | core site 1: fabric sources `:1::/64`, receivers `:2::/64`, delivery `:3::/64`, submit `:4::/64`, management `:f::/64` |
| `2001:db8:1::/48` | core site 2, same layout |
| `2001:db8:ff::/48` | the shared submit address, `2001:db8:ff::100`. A prefix of its own, so that it can be announced to other networks (Chapter 17, Section 17.7) |
| `2001:db8:fe::/48` | loopbacks and tunnel ends: border routers, gateways, transit stations |
| `2001:db8:1000::/36` | customers, a /48 each: `2001:db8:1001::/48`, `2001:db8:1002::/48`, and so on |

Multicast, with the forms of Chapter 3, *Addressing scopes*:

| Choice | Value | Why |
|---|---|---|
| Scope inside the provider | site, `FF05::B:idx` | the scope zone is the provider's fabric; its edge is set on border interfaces |
| Scope toward a peer that takes trees natively | global, `FF0E::B:idx`, source-specific joins only | a site-scoped group must not cross a zone boundary |
| Sources | each proxy, repair endpoint and manifest sender has its own address in `:1::/64` or `:2::/64` of its site | reverse path checks need one place per source |
| Source list given to listeners and customers | the proxies of both core sites | a receiver joins (S,G) for each |

A virtual network that the provider or a customer runs is numbered
separately: its derived prefix follows from its name (Chapter 3, Section
3.7). The example network `tm_example_network` has
`fda9:f134:533e::/48`. That space lives inside sealed batches and never
appears in the provider's routing table.

## 18.5 A border policy

A border has three planes to police. The provider of Section 18.4 would
apply the following; none of it is special to this system except the
last block.

**Unicast routing**

| Where | Policy | Reference |
|---|---|---|
| Every external BGP session | no routes in or out without an explicit policy | RFC 8212 |
| From customers | accept only the customer's prefixes; drop packets whose source is outside them | RFC 2827 and RFC 3704 (BCP 38 and BCP 84) |
| From peers and transit | validate route origins and drop invalid ones; limit the number of prefixes | RFC 6811, RFC 7454 |
| To everyone | announce `2001:db8::/32` and `2001:db8:ff::/48`; nothing more specific | Section 18.4 |

**Multicast**

| Where | Policy | Why |
|---|---|---|
| Every border interface | a scope boundary for `FF05::/16` | site scope ends at the fabric's edge |
| Customer and peer interfaces | source-specific only: no rendezvous point messages, no source discovery protocol, no any-source joins | RFC 8815 |
| Customer access ports | accept MLDv2 joins only for the fabric's group range and only for sources on the published list; bound the number of joins per port | a customer cannot make the fabric build state for sources that do not exist |
| Native peering | exchange source prefixes in the multicast address family only; accept joins from the peer only for `FF0E::B:0/112` and for sources this network announces | the peer learns how to reach the sources and nothing else |
| Tunnels to other islands | the same rules as a native peering interface; packet size set by configuration | Chapter 17, Section 17.4 |

**Gateways and stations**

| Where | Policy | Why |
|---|---|---|
| A gateway's or station's listening address | reachable by unicast from anywhere it serves; nothing else on that address | it checks every batch itself, from headers |
| A transit station | forwards only for neighbors whose channel is funded and whose network it allows | Chapter 10, *IP over BEEF* |
| The site router beside a gateway | accepts from the gateway only routes that pass origin validation against the network's grants | Section 18.7 |

## 18.6 How it is paid

Networks already have two commercial forms. The payment channel of
Chapter 11, *The payment channel*, is a third that can sit under either.

| | Settlement-free peering | Paid transit | A channel between two stations |
|---|---|---|---|
| What is carried | traffic for each other's customers | traffic to and from anywhere | batches or objects for a named neighbor |
| Who meters | each side, for its own planning | the provider | **both** sides, each with its own meter |
| What is billed | nothing | usually a rate derived from the provider's samples over a month | what crossed in each period; the **lower** of the two meters settles |
| When | not applicable | monthly, on invoice | each period, prepaid, or both ways with only the difference paid |
| A dispute | a conversation | the customer disputes the provider's numbers | a disagreement beyond a set tolerance is flagged as evidence for both sides; the flag stops nothing by itself |
| An unpaid neighbor | de-peered, in time | suspended after notice | the station's gate throttles or stops forwarding for it, as the contract says, and counts the refusals |
| What a third party can check | nothing | nothing | the funding and settlement transactions, from block headers |

Where the comparison stops:

- A channel is **between two neighbors**. There is no end-to-end bill. A
  batch that crosses three networks is paid on each hop under that hop's
  own contract, as transit is today.
- A channel meters what a station forwarded for a neighbor. It is not a
  measure of quality, and it does not guarantee delivery.
- Prices and terms are the two neighbors' business. Nothing in the
  specifications sets them, and this guide gives none.
- The channel pays for carriage between stations. Whether a network
  charges its own customers by channel, by invoice or not at all is its
  choice.

A transit station says which of the two relationships it offers in its
signed transit record: *customer* (it carries a neighbor's traffic
onward, for pay) or *peer* (Chapter 12, *Virtual network records*).

## 18.7 What accountability changes for an operator

An operator already filters. The table says what each tool proves, where
it has to be deployed to work, and what this system adds.

| Tool | Proves | Works only if | Gap it leaves |
|---|---|---|---|
| Source filtering at the customer edge (BCP 38, BCP 84) | that a packet's source belongs to the customer it came from | the **first** network on the path applies it | a network far away cannot tell whether it was applied |
| Route origin validation (RFC 6811) | that an AS is allowed to originate a prefix | the relying network runs a validator | says nothing about any single packet |
| A tunnel with keys | that the far end of the tunnel holds a key | you set up the tunnel | nothing about who sent the packets inside |
| Flow records and logs | what one network saw | you trust that network's records | not checkable by anyone else |
| **A stamp on a carrier** (Chapter 8, *Postage*) | that a key with coin committed in a mined sheet signed for this batch | the checker holds block headers | does not name a person |
| **A grant** (Chapter 12) | that a network's owner gave this gateway this source prefix | the checker holds the network's records | only inside a virtual network |
| **A certified address** (Chapter 9, *Certified addresses*) | that one key, and no other, can claim this address | the checker holds block headers | the address must be of the certified form |

What changes in daily work:

- **The check moves to the receiving end.** A gateway refuses a batch
  whose source is outside its sender's grant, and counts it. It does not
  depend on the sender's provider having filtered.
- **A network in the middle can refuse a stranger.** A transit station
  checks the origin's stamp and signature from headers before it
  forwards. Traffic with no key behind it does not get carried.
- **An abuse report can name a key.** The batch that carried the traffic
  is signed. The report does not rest on one network's logs.
- **Ordinary routers can enforce grants.** A network's grants that carry
  an AS number can be
  exported as local assertions for origin validation (RFC 8416) and
  served to routers over the usual protocol (RFC 8210). A stock router
  beside a gateway then accepts, in that network's routing table, only
  prefixes the owner granted.

What does not change: source filtering and origin validation are still
needed for all the traffic that is not in a batch, and a key is not a
name.

> **Privacy.** None of the added checks reads the traffic. A station
> checks the carrier and its signed record; the body stays sealed to the
> destination gateway.

## 18.8 Pattern: a regional provider

![A regional provider: native multicast inside, tunnels and gateways at the edge](figures/fig-18-regional-isp.svg)

*Figure 18-2. A regional provider offering the service to enterprise,
mining and application customers.*

| Layer | Runs | Notes |
|---|---|---|
| Core (two sites) | ingress proxies behind the shared submit address; repair tier 0; the manifest sender | the trees start here. Each core site announces `2001:db8:ff::/48` |
| Aggregation | edges; repair tier 1 | close to customers, so repair is local to the losses nearest them |
| Borders | tunnels to other islands over transit; native multicast at an exchange where offered | policy of Section 18.5 |
| Provider edge | a transit station; a gateway holding the Internet border for networks the provider hosts | both need only unicast and a funded channel per neighbor |

What each customer takes:

| Customer | Takes | From |
|---|---|---|
| A miner with no multicast | whole objects as streams, inside its own tunnel, over two paths | an edge at aggregation |
| A miner with listeners | (S,G) joins on its access port; repair from tier 1 | the access router |
| An application host | the topics it asked for | an edge, by topic interest |
| An enterprise | unicast for its site gateways; optionally carriage through the provider's transit station | any access port |

A regional provider is the smallest network that can be a complete
island: senders in, trees across, repair nearby, streams and joins out.

## 18.9 Pattern: an enterprise over two providers

![An enterprise with three sites over two providers](figures/fig-18-enterprise.svg)

*Figure 18-3. One virtual network across three sites. The providers
carry unicast and nothing else.*

The enterprise owns a virtual network (Chapter 12). Each site has a
gateway; each gateway holds a grant for its site's prefix within the
network's derived space.

| Design point | Choice | Effect |
|---|---|---|
| Addresses inside | the network's derived prefix, one /64 or larger per site | the plan does not depend on either provider's space |
| Reaching a gateway | its route record lists a locator on each provider, with a priority and a weight | a sender chooses among them by priority and weight; losing a provider moves the link |
| Links | each pair of gateways holds a sealed link; site C reaches B directly and A directly | no hub is required |
| The way out | gateway B's grant carries the owner's Internet mark, and its route record holds the default route | members send other traffic to B; B answers for what leaves |
| The providers' part | unicast between the gateways' locators | neither provider configures anything for the network |

Compared with a provider-run private network: no provider holds the
routing table, no provider can read the traffic, and adding a third
provider is a new locator, not a new contract for the whole network.
What the enterprise takes on is its gateways and its keys.

Chapter 20, *Virtual networks across providers*, treats this pattern in
full.

## 18.10 Pattern: an exchange point

![An exchange point as a meeting place for multicast islands](figures/fig-18-exchange.svg)

*Figure 18-4. Islands meeting at an exchange.*

An exchange already gathers networks in one place. It can serve this
traffic in three steps, each useful alone.

| Step | The exchange offers | Members do |
|---|---|---|
| 1 | nothing new | tunnel to each other across the unicast peering segment |
| 2 | a second segment (its own VLAN) that forwards IPv6 multicast, with MLDv2 snooping and source filters | run PIM in source-specific mode on it; exchange source prefixes in the multicast address family; join each other's (S,G) |
| 3 | a transit station in the building | reach any other member's gateways through it, each on its own funded channel |

On a multicast peering segment the rules of Section 18.5 apply to every
member port: source-specific only, global scope, joins only toward
sources the other member announced. A segment built this way has no
rendezvous point and nothing to flood.

Step 3 gives members that have no direct agreement a way to exchange
sealed batches. The station cannot read them and can prove who sent
each.

## 18.11 Pattern: a wholesale carrier

![Proof and payment across three networks](figures/fig-18-money-proof.svg)

*Figure 18-5. A batch crosses a carrier's transit station. Proof goes
with the batch; payment is settled on each hop.*

A carrier whose customers are networks runs **transit stations**. A
station is a gateway that forwards a batch it cannot open, toward a
destination it has a path to, for a neighbor that pays.

| The station | Detail |
|---|---|
| Announces itself | a signed transit record on its own topic: its locators, the relationships it offers, its terms, optionally its AS number with evidence |
| Is chosen by the destination | a gateway lists the station as a *via* locator in its route record; a sender uses it only if its network's configuration names the station |
| Checks before it forwards | the origin's sheet, stamp and signature, from headers; that it is not being used in a loop; that the hop limit allows it |
| Is paid | on a channel with each neighbor; an unfunded or slow neighbor is refused and the refusal is counted |
| Cannot do | open the batch, sign as the origin, or replay it past the destination's record of used stamps |
| Can still do | drop or delay. The destination's answer is to list more than one way to reach it |

For a carrier this is a familiar business, carriage between networks for
pay, with two differences: every unit carried has a key that answers for
it, and both sides hold a signed meter.

## Summary

| Question | Answer |
|---|---|
| Where does the fabric run natively? | wherever one operator controls every router on the path |
| Where do gateways and stations run? | wherever their key holder has unicast |
| Which scope inside a provider? | site, with the zone boundary at the borders |
| Which scope between networks? | global, source-specific joins only |
| How is a shared submit address numbered? | a prefix of its own, large enough to be announced |
| Who is paid for carriage? | each station, by each neighbor, on that pair's channel |
| What settles? | the lower of the two meters |
| What does a grant add to source filtering? | a check at the receiving end, from the owner's signature |

## Review questions

1. A network peers with most others and buys a little transit. Which
   tier is it, and which roles would it most likely run?
2. Why can a customer site run a gateway without asking its provider for
   anything but an address?
3. A provider wants its shared submit address reachable from other
   networks. What does Section 18.4 give it, and why?
4. A peer on a multicast peering segment sends a join for a group in
   `FF05::B:0/112`. What should the border do?
5. Give two things a channel between two stations has that a monthly
   transit invoice does not.
6. A batch crosses stations in three networks. Who bills whom?
7. Source filtering at the customer edge already stops spoofed sources.
   What does a grant check add?
8. An enterprise site loses one of its two providers. What changes for
   the hosts at that site, and for the other sites?
9. An exchange offers only a unicast peering segment. Name two ways its
   members can still exchange this traffic.
10. A transit station begins dropping batches for one destination. What
    can the station not do to those batches, and what should the
    destination have prepared?

### Answers

1. A regional or national provider. Ingress behind a shared address,
   multicast routers at core and aggregation, repair tiers, edges,
   borders, and possibly a transit station and gateways.
2. A gateway needs only unicast to other gateways' locators. Its
   standing comes from its key, its stamps and its grant, not from the
   provider's routing.
3. A /48 of its own. More specific announcements are widely filtered
   between networks, and a separate prefix can be announced from every
   site that has a proxy without touching the rest of the plan.
4. Refuse it. Site scope ends at the fabric's edge; a peer joins global
   scope groups, and only for sources this network announced.
5. Any two of: both sides meter; the lower meter settles; settlement
   each period; a disagreement is flagged as evidence; the
   funding and settlement can be checked from block headers by a third
   party.
6. Each station is paid by the neighbor it took the batch from, under
   that pair's contract. Nobody issues an end-to-end bill.
7. A check at the receiving gateway that does not depend on the first
   network: the source must lie inside a prefix the network's owner
   granted to the sending gateway, and the batch is signed by that
   gateway.
8. Nothing for the hosts: their addresses are the network's, not a
   provider's. Other gateways reach that site on its remaining locator.
9. Tunnels between members' routers across the unicast segment; sealed
   batches between members' gateways, directly or through a transit
   station.
10. It cannot open them, sign as the origin, or replay them past the
    destination. The destination should list more than one locator, such
    as a second station or a direct one.

## Specifications

- [IP over BEEF](../brc-tbd-ip-over-beef.md) (document E): transit
  stations, hop carriers, border roles
- [Payment Channel for Metered Service](../brc-tbd-payment-channel.md)
  (document D): contracts, meters, gates
- [Virtual Networks](../brc-tbd-virtual-networks.md) (document F):
  grants, route records and locators, transit records, stock routers,
  the Internet border
- [Internet Postage](../brc-tbd-internet-postage.md) (document A) and
  [Certified Addresses](../brc-tbd-certified-addresses.md) (document C)
- BRC-129 (group addressing) in
  [bsv-multicast](https://github.com/lightwebinc/bsv-multicast/tree/main/docs)
- RFC 2827 and RFC 3704 (source filtering), RFC 6811 (route origin
  validation), RFC 8210 and RFC 8416 (router protocol and local
  assertions), RFC 8212 and RFC 7454 (BGP policy and operations), RFC
  8815 and RFC 8313 (multicast between domains)
