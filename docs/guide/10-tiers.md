# Chapter 10: The Internet and its tiers

**In this chapter** you will learn to:

- say what the Accountable Internet asks of the networks that carry it,
  and what it does not ask
- name the tiers of the Internet and say which gateway roles fit each
- number a provider's gateways and stations and write its border policy
- compare peering and transit, as they are paid today, with a metered
  channel between two stations
- say what grants and certified addresses add to the filtering an
  operator already does
- lay out four deployments: a regional provider, an enterprise over two
  providers, an exchange point, and a wholesale carrier
- say what a network in the middle can read of a sealed batch, and what
  it can prove

Chapter 9, *Gateways at a site*, built one site. This chapter steps back
to the whole Internet: what it forwards, the networks that make it up,
and where the roles of Chapter 2, *Architecture from top to bottom*,
belong in them.

## 10.1 The Internet as it is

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

Three facts about this Internet shape Part III.

1. **It forwards unicast, and only that.**
2. **The usable packet size is 1500 bytes or less.** Larger frames exist
   inside one operator's network. Between networks, plan for 1500.
3. **Nothing in a packet says who answers for it.** A network in the
   middle can read addresses, which may be false, and nothing else it
   can check. Chapter 1, *The problem and the properties*, started
   there.

The Accountable Internet does not ask the Internet to change any of the
three. It asks every network on the path for unicast between fixed
addresses, and it puts the missing answers in the traffic.

Two questions have stopped networks from carrying each other's traffic
in new ways before, multicast between networks among them: *who pays
for it*, and *who answers for the sender*.
A network asked to carry something for a stranger had no bound on what
it was agreeing to. Chapter 4, *Postage*, and Chapter 7, *The payment
channel*, are this system's answers to those two, and the rest of this
chapter shows where they sit in real networks.

The multicast network under the object plane crosses the same Internet
in its own ways: islands of native multicast, tunnels, unicast delivery
from an edge. The multicast guide treats them in
[Chapter 11, *The Internet at large*](https://github.com/lightwebinc/bsv-multicast/blob/main/docs/guide/11-internet-at-large.md).
Nothing in this chapter needs them.

## 10.2 Sealed batches on plain unicast

A site's gateway packs IPv6 packets into a batch, seals the batch to the
gateway at the other end, signs it and spends a stamp on it (Chapter 6,
*IP over BEEF*). So the crossing carries **anything that speaks IP**.
The batch crosses the Internet in one of three ways.

| Way | What the networks in between carry |
|---|---|
| An ordinary TCP connection between two gateways | unicast between two locators |
| A topic on the multicast plane | objects, where both gateways sit at edges of that plane |
| A paid transit station | unicast to the station, then unicast from it |

This is how two sites of one virtual network reach each other across
providers that offer nothing but unicast (Chapter 12, *Virtual networks
across providers*). It needs no tunnel protocol and no agreement with
the networks in between. It has its own size arithmetic, for the packets
inside a batch, which Chapter 6 works through. On a TCP link, TCP
repairs loss on the path. On a topic, the object plane's repair fills
gaps (the multicast guide, Chapter 5).

## 10.3 The tiers

![The tiers of the Internet and the gateway roles each would run](figures/fig-10-tiers.svg)

*Figure 10-1. The tiers, and the gateway roles that fit each.*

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

| Role (Chapter 2) | Backbone | Regional provider | Access network | Customer site |
|---|---|---|---|---|
| Gateway | none of its own | for its own virtual networks | at the customer boundary, as a service | one per site |
| Transit station | yes: carrying batches between neighbors is its business | yes | rarely | no |
| Border (to another network or the Internet) | yes | yes | rarely | one marked gateway, if the network has its own way out |

**The gateway roles follow the keys**: a gateway belongs to whoever
holds its key and its grant, and it needs nothing from the provider
under it except unicast. That is the difference from the roles of the
multicast network, which follow the routers: a network runs those
natively only where it controls every router on the path (the multicast
guide, Chapter 11).

So every tier carries this traffic already. A backbone or a provider
that wants to do more than carry it runs a transit station, and reaches
a customer or peer that has no other path through one.

## 10.4 Numbering a provider

The worked example is a regional provider, AS 64496, holding
`2001:db8::/32`. The blocks that matter to gateways:

| Block | Use |
|---|---|
| `2001:db8:fe::/48` | loopbacks: border routers, gateways, transit stations |
| `2001:db8:1000::/36` | customers, a /48 each: `2001:db8:1001::/48`, `2001:db8:1002::/48`, and so on |

A gateway's locator is an address in one of these blocks and a port. It
is ordinary provider space, announced as part of `2001:db8::/32`.

A virtual network that the provider or a customer runs is numbered
separately: its derived prefix follows from its name (Chapter 3,
*Addressing scopes*). The example network `tm_example_network` has
`fda9:f134:533e::/48`. That space lives inside sealed batches and never
appears in the provider's routing table.

## 10.5 A border policy

The provider of Section 10.4 would apply the following. The first block
is what any careful network does today; only the second is special to
this system.

**Unicast routing**

| Where | Policy | Reference |
|---|---|---|
| Every external BGP session | no routes in or out without an explicit policy | RFC 8212 |
| From customers | accept only the customer's prefixes; drop packets whose source is outside them | RFC 2827 and RFC 3704 (BCP 38 and BCP 84) |
| From peers and transit | validate route origins and drop invalid ones; limit the number of prefixes | RFC 6811, RFC 7454 |
| To everyone | announce `2001:db8::/32`; nothing more specific for a gateway or a station | Section 10.4 |

**Gateways and stations**

| Where | Policy | Why |
|---|---|---|
| A gateway's or station's listening address | reachable by unicast from anywhere it serves; nothing else on that address | it checks every batch itself, from headers |
| A transit station | forwards only for neighbors whose channel is funded and whose network it allows | Chapter 6, *IP over BEEF* |
| The site router beside a gateway | accepts from the gateway only routes that pass origin validation against the network's grants | Section 10.7 |

## 10.6 How it is paid

Networks already have two commercial forms. The payment channel of
Chapter 7, *The payment channel*, is a third that can sit under either.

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
onward, for pay) or *peer* (Chapter 8, *Virtual network records*).

## 10.7 What accountability changes for an operator

An operator already filters. The table says what each tool proves, where
it has to be deployed to work, and what this system adds.

| Tool | Proves | Works only if | Gap it leaves |
|---|---|---|---|
| Source filtering at the customer edge (BCP 38, BCP 84) | that a packet's source belongs to the customer it came from | the **first** network on the path applies it | a network far away cannot tell whether it was applied |
| Route origin validation (RFC 6811) | that an AS is allowed to originate a prefix | the relying network runs a validator | says nothing about any single packet |
| A tunnel with keys | that the far end of the tunnel holds a key | you set up the tunnel | nothing about who sent the packets inside |
| Flow records and logs | what one network saw | you trust that network's records | not checkable by anyone else |
| **A stamp on a carrier** (Chapter 4, *Postage*) | that a key with coin committed in a mined sheet signed for this batch | the checker holds block headers | does not name a person |
| **A grant** (Chapter 8) | that a network's owner gave this gateway this source prefix | the checker holds the network's records | only inside a virtual network |
| **A certified address** (Chapter 5, *Certified addresses*) | that one key, and no other, can claim this address | the checker holds block headers | the address must be of the certified form |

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

## 10.8 Pattern: a regional provider

![A regional provider: a transit station and a border at the provider edge](figures/fig-10-regional-isp.svg)

*Figure 10-2. A regional provider serving an enterprise's gateways.*

| At the provider | Runs | Notes |
|---|---|---|
| Every access port | unicast for the customer's site gateways | the provider configures nothing for the customer's network |
| Provider edge | a transit station | it needs only unicast and a funded channel per neighbor |
| Provider edge | a gateway holding the Internet border for networks the provider hosts | the same needs; the border answers for what leaves |

An enterprise customer takes unicast for its site gateways, and
optionally carriage through the provider's transit station.

A regional provider that also runs the multicast network natively is a
complete island of it: the multicast guide, Chapter 11, lays that side
out with the same provider and the same numbers.

## 10.9 Pattern: an enterprise over two providers

![An enterprise with three sites over two providers](figures/fig-10-enterprise.svg)

*Figure 10-3. One virtual network across three sites. The providers
carry unicast and nothing else.*

The enterprise owns a virtual network (Chapter 8). Each site has a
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

Chapter 12, *Virtual networks across providers*, treats this pattern in
full.

## 10.10 Pattern: an exchange point

![A transit station at an exchange point](figures/fig-10-exchange.svg)

*Figure 10-4. Members' gateways meeting at an exchange.*

An exchange already gathers networks in one place. It can serve this
traffic in two steps, each useful alone.

| Step | The exchange offers | Members do |
|---|---|---|
| 1 | nothing new | hold direct links between their gateways across the unicast peering segment |
| 2 | a transit station in the building | reach any other member's gateways through it, each on its own funded channel |

Step 2 gives members that have no direct agreement a way to exchange
sealed batches. The station cannot read them and can prove who sent
each.

## 10.11 Pattern: a wholesale carrier

![Proof and payment across three networks](figures/fig-10-money-proof.svg)

*Figure 10-5. A batch crosses a carrier's transit station. Proof goes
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

## 10.12 What the middle can see and prove

![What a network in the middle can see and prove](figures/fig-10-middle-sees.svg)

*Figure 10-6. A sealed batch beside an encrypted tunnel, from the point
of view of a network that only carries the packets.*

| Crossing | The middle can read | The middle can prove |
|---|---|---|
| An encrypted tunnel (ESP, WireGuard) | outer addresses, sizes, timing | nothing about the traffic |
| Sealed batch in a carrier | the carrier: the sender's key, the network's name, a sequence number, and that the body is sealed | from block headers alone: that this key committed coin in a mined sheet and signed this batch. Not what is inside, and not which hosts are talking |

Two points for a designer.

- **A sealed batch is the one crossing where the middle can attribute
  traffic without being able to read it.** A transit network can check,
  with no one's help, that a key with coin at stake answers for the
  batch, and can refuse a sender that has none.
- **A key is not a name.** Every proof here ends at a key. Tying a key
  to an organization is done elsewhere, by those who need it.

Chapter 13, *Privacy and provenance, end to end*, follows a batch past
every observer.

## Summary

| Question | Answer |
|---|---|
| What does the Accountable Internet ask of a network in the middle? | unicast between fixed addresses, and nothing else |
| Where do gateways and stations run? | wherever their key holder has unicast |
| How does a batch cross? | a TCP link between two gateways, a topic on the multicast plane, or a transit station |
| Who is paid for carriage? | each station, by each neighbor, on that pair's channel |
| What settles? | the lower of the two meters |
| What does a grant add to source filtering? | a check at the receiving end, from the owner's signature |
| What can the middle prove about a sealed batch? | that a key with coin committed in a mined sheet signed it; not what is inside |

## Review questions

1. A colleague says a new kind of traffic cannot cross the Internet
   without the transit providers' agreement. What does this design ask
   of a transit provider?
2. Why can a customer site run a gateway without asking its provider for
   anything but an address?
3. Which tiers would run a transit station, and why those?
4. Give two things a channel between two stations has that a monthly
   transit invoice does not.
5. A batch crosses stations in three networks. Who bills whom?
6. Source filtering at the customer edge already stops spoofed sources.
   What does a grant check add?
7. An enterprise site loses one of its two providers. What changes for
   the hosts at that site, and for the other sites?
8. An exchange offers only a unicast peering segment. How can two
   members' gateways still exchange batches?
9. A transit station begins dropping batches for one destination. What
   can the station not do to those batches, and what should the
   destination have prepared?
10. A transit network carries sealed batches between two gateways. What
    can it prove that it could not prove about an encrypted tunnel?

### Answers

1. Unicast only: packets between the fixed addresses of two gateways,
   or of a gateway and a station.
2. A gateway needs only unicast to other gateways' locators. Its
   standing comes from its key, its stamps and its grant, not from the
   provider's routing.
3. Backbones and regional providers: carrying traffic between neighbors
   for pay is already their business. An exchange can host one. An
   access network rarely does, and a customer site does not.
4. Any two of: both sides meter; the lower meter settles; settlement
   each period; a disagreement is flagged as evidence; the
   funding and settlement can be checked from block headers by a third
   party.
5. Each station is paid by the neighbor it took the batch from, under
   that pair's contract. Nobody issues an end-to-end bill.
6. A check at the receiving gateway that does not depend on the first
   network: the source must lie inside a prefix the network's owner
   granted to the sending gateway, and the batch is signed by that
   gateway.
7. Nothing for the hosts: their addresses are the network's, not a
   provider's. Other gateways reach that site on its remaining locator.
8. By a direct link between the two gateways across the unicast
   segment, or through a transit station either can reach.
9. It cannot open them, sign as the origin, or replay them past the
   destination. The destination should list more than one locator, such
   as a second station or a direct one.
10. That a particular key committed coin in a mined sheet and signed
    this batch, checked from block headers alone. For the encrypted
    tunnel it could prove nothing about the traffic.

## Specifications

- [BEEF over IP](../brc-284-beef-over-ip.md) (document T): how a carrier
  crosses IP
- [IP over BEEF](../brc-286-ip-over-beef.md) (document E): transit
  stations, hop carriers, border roles
- [Payment Channel for Metered Service](../brc-287-payment-channel.md)
  (document D): contracts, meters, gates
- [Virtual Networks](../brc-288-virtual-networks.md) (document F):
  grants, route records and locators, transit records, stock routers,
  the Internet border
- [Internet Postage](../brc-283-internet-postage.md) (document A) and
  [Certified Addresses](../brc-285-certified-addresses.md) (document C)
- RFC 2827 and RFC 3704 (source filtering), RFC 6811 (route origin
  validation), RFC 8210 and RFC 8416 (router protocol and local
  assertions), RFC 8212 and RFC 7454 (BGP policy and operations)
