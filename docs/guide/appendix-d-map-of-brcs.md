# Appendix D: Map of BRCs

Every specification the guide draws on, what it specifies, where it
stands, and the chapters that teach it. "Published" means the document is
in the public BRC repository. "Proposed" means it is in a pull request
there; its text is in this repository's [docs/](../README.md).

![Seven steps: the multicast network, then Internet Postage, BEEF over IP, certified addresses, IP over BEEF, the payment channel and virtual networks](figures/fig-d-reading-order.svg)

*Figure D-1. The specifications in reading order, with the chapters that
teach each.*

## D.1 The multicast network

These are specified in
[bsv-multicast](https://github.com/lightwebinc/bsv-multicast/tree/main/docs)
and taught in the multicast guide, whose
[Appendix D](https://github.com/lightwebinc/bsv-multicast/blob/main/docs/guide/appendix-d-map-of-brcs.md)
maps each to its chapter. This guide does not teach them. It uses the
three sets below, and only where a batch rides a topic or postage rides
in topic interest. Links between gateways need none of them.

| BRC | Specifies | This guide uses it for | Chapters |
|---|---|---|---|
| 129, 139 | group addressing and the shard manifest | the group a network's topic falls in | 2, 3 |
| 148, 149 | the object plane and the BEEF object frame | a carrier on a topic | 2, 6 |
| 223 | topic interest, at wire version 0 | asking for a network's topics | 2, 4 |
| 223, wire version 1 (an open amendment, not merged) | signed mode, and the code points that carry admission by proof | postage in topic interest | 4 |

## D.2 The specifications of this repository

Proposed together in one [pull request](https://github.com/bsv-blockchain/BRCs/pull/419); a number is final when
it merges. The letters are this set's own, used across the guide.

| Letter | Proposed as | Title | Specifies | Chapters |
|---|---|---|---|---|
| A | BRC-283 | [Internet Postage](../brc-283-internet-postage.md) | the sheet, the stamp, the carrier, a door's check and terms | 4 |
| T | BRC-284 | [BEEF over IP](../brc-284-beef-over-ip.md) | link frames, the unicast link, the carrier on a topic, the same carrier twice | 6, 10, 12 |
| C | BRC-285 | [Certified Addresses on BSV](../brc-285-certified-addresses.md) | an IPv6 address only one key can claim; derived network prefixes | 3, 5 |
| D | BRC-287 | [Payment Channel for Metered Service](../brc-287-payment-channel.md) | the contract, two meters, commitments, net settlement | 7, 10 |
| E | BRC-286 | [IP over BEEF](../brc-286-ip-over-beef.md) | the batch record, seals, the key offer, the hop carrier, forwarding; cites T | 6, 12 |
| F | BRC-288 | [Virtual Networks](../brc-288-virtual-networks.md) | network, grant, route, peering and transit records; borders | 8, 12 |

There is no document B: the second document of the set is the BRC-223
amendment of D.1. The overview of the set is [DESIGN.md](../../DESIGN.md), the
architecture is [architecture.md](../architecture.md),
and the independent test vectors are described in
[vectors.md](../vectors.md).

## D.3 Standards the set builds on

| BRC | Title | Used for | Chapters |
|---|---|---|---|
| 42 | BSV Key Derivation Scheme (BKDS) | every derived key: stamps, records, seals, channel keys | 4 to 8 |
| 43 | Security Levels, Protocol IDs, Key IDs and Counterparties | naming what a derived key is for | 4, 6, 7, 8 |
| 62 | Background Evaluation Extended Format (BEEF) Transactions | a transaction with the proofs of its ancestors | 2, 4 |
| 74 | BSV Unified Merkle Path (BUMP) Format | the path from a transaction to a block header | 2, 4, 5 |
| 95 | Atomic BEEF Transactions | one subject transaction with its proofs | 2, 6, 7 |
| 96 | BEEF V2, Txid Only Extension | a BEEF that names a known transaction by ID | 2 |
| 103 | Peer-to-Peer Mutual Authentication and Certificate Exchange Protocol | the authenticated session of the channel | 7, 9 |

## D.4 Internet standards

The RFCs each chapter draws on are listed at the end of that chapter.
