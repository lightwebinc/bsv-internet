# The Accountable Internet: IP over BEEF

> **Status:** the specifications are proposed as BRC-283 to BRC-288. The full architecture is
> [docs/architecture.md](docs/architecture.md); this is the short overview.

## The problem

An IP network forwards a packet because it arrived. Nothing in the packet
says who answers for it, whether its source address is true, which network
it belongs to, or who pays to carry it. Those answers live beside the
network, in contracts, filters and registries, and a router cannot check
them for itself.

## The idea

Put the answers in the traffic. Every batch of packets a station forwards
carries a proof that any other station can check from block headers
alone, with no server to ask.

| A station asks | The answer | Document |
|---|---|---|
| Does someone answer for this? | a stamp from a mined sheet, used by a signed carrier | A |
| Who asked for it? | topic interest | BRC-223 |
| Is the source address really the sender's? | a certified address | C |
| How does a carrier cross an IP network? | a unicast link or a multicast topic, each carrier checked once | T |
| How do IP packets ride in these objects? | the batch record and its checks | E |
| Is the carrying paid for? | a funded payment channel and two meters | D |
| Whose network is this, and who may join or reach it? | network, member, route and peering records | F |

Mined transactions root a station, and nothing else does. A sheet roots
its stamps and the names of its networks (a network is a topic named from
a sheet). A registration roots its certified address; it may be an output
of any mined transaction, and the first implementation mines it in a
transaction of its own. A prepaid channel's deposit is a funding
transaction of its own (document D); a channel settled both ways holds no
deposit.

## The set, in reading order

| Order | Document | What it says |
|---|---|---|
| 1 | BRC-129 to 135, 139, 142 to 144, 148, 149 ([bsv-multicast](https://github.com/lightwebinc/bsv-multicast)) | a network that moves numbered, loss-free objects to many receivers |
| 2 | BRC-223 | a receiver says which topics it wants |
| 3 | [A: Internet Postage](docs/brc-283-internet-postage.md) | a sender shows it answers for its traffic: stamps, by default paid to oneself and taken back |
| 4 | [T: BEEF over IP](docs/brc-284-beef-over-ip.md) | carriers cross an IP network between two stations or on a topic |
| 5 | [C: Certified addresses](docs/brc-285-certified-addresses.md) | an address is provably its owner's, and a network prefix follows from its name |
| 6 | [E: IP over BEEF](docs/brc-286-ip-over-beef.md) | IP packets ride inside carriers, sealed, checked in a fixed order, forwarded with proof across stations |
| 7 | [D: Payment channel](docs/brc-287-payment-channel.md) | carrying is paid as it is metered: prepaid, or both ways with the difference settled |
| 8 | [F: Virtual networks](docs/brc-288-virtual-networks.md) | networks of members built from the parts above: grants, routes, peering, transit, borders to the Internet |

Read in order, the set says: a network moves objects; a receiver says what
it wants; a sender shows it answers for what it sends; carriers cross
IP; an address is
provably its owner's; packets ride in the same objects; carrying is paid
as it is metered; and networks of members are built from those parts.

## How the pieces fit

A host sends ordinary IPv6. Its gateway batches, seals and signs the
packets and spends a stamp on them; the far gateway checks it all from
its own block headers. The layers, transactions, addresses, routing and
security are in [docs/architecture.md](docs/architecture.md).

Example addresses in every document use the documentation ranges
(`2001:db8::/32`, `192.0.2.0/24`) and the documentation AS numbers
(64496 to 64511).

## What is fixed and what is not

| Fixed in every document | Left open on purpose |
|---|---|
| each check can be done from block headers alone | which chain tip a station trusts (it follows the most work) |
| one check lives in one place: every implementation runs the same steps in the same order | prices, rates and terms between stations |
| a format is frozen only with test vectors from a second, independent generator | the root of derived prefixes is a versioned setting |
| a source outside its sender's grant is refused and counted | how routes are learned at very large scale |
| layer 3 only; layer 2 and other carriers are left as room to grow | address authorities beyond the ones named |

## Status

The six specifications are proposed as BRC-283 to BRC-288 in a
[pull request](https://github.com/bsv-blockchain/BRCs/pull/419) to the BRC repository. Nothing is frozen. Open
implementations: [bcommon](https://github.com/lightwebinc/bcommon)
(Internet Postage, certified addresses), [bvpc](https://github.com/lightwebinc/bvpc)
(virtual network records), [bgateway](https://github.com/lightwebinc/bgateway)
(BEEF over IP, IP over BEEF) and [bflow](https://github.com/lightwebinc/bflow)
(the payment channel). No document yet has a second, independent
implementation.
