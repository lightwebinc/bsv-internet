# Appendix D: Map of BRCs

> **Status:** draft, unpublished.

Every specification the guide draws on, what it specifies, where it
stands, and the chapters that teach it. "Published" means the document is
in the public BRC repository. A draft has no number yet and lives in this
repository's [docs/](../README.md).

![Eight steps: multicast frames, topic interest, Internet Postage, BEEF over IP, certified addresses, IP over BEEF, the payment channel, virtual networks](figures/fig-d-reading-order.svg)

*Figure D-1. The specifications in reading order, with the chapters that
teach each.*

## D.1 The multicast network

| BRC | Title | Specifies | Status | Chapters |
|---|---|---|---|---|
| 124 | Data-Plane Frame Format | the 92-byte transaction frame, HashKey and SeqNum, and the legacy 44-byte frame | published | 2, 4 |
| 126 | Retransmission Protocol | gaps, the repair request and its answers, the beacon of a retry endpoint | published | 2, 6, 14 |
| 127 | Subtree Group Announcement | the control message that ties subtrees to groups of interest | published | 5 |
| 128 | Extended Format (EF) Payload for Multicast Frames | a transaction payload that carries the outputs it spends | published | 4 |
| 129 | Multicast Group Addressing | the `FF0X::B` group form, scopes, shard groups, service groups | published; a clean-up of the source-specific text is proposed upstream | 3, 14 |
| 130 | Multicast Transaction Frame Fragmentation | the 104-byte fragment header and reassembly | published | 4 |
| 131 | Block Announcement Frame Format | the block frame | published | 5 |
| 132 | Subtree Data Frame Format | a subtree's list of transaction IDs as a frame | published | 5 |
| 133 | Coinbase Transaction Frame Format | how a block's coinbase travels | published | 5 |
| 134 | Chained Anchor Transaction Frame Format | the anchor transaction frame | published | 5 |
| 135 | Multicast Block Header Frame Format | the block header frame | published | 5, 16 |
| 139 | Shard Manifest Announcement | the network's statement of its groups, sources and shard bits | published | 3, 5, 14 |
| 142 | Multicast Transaction Bundle Frame Format | many small transactions in one datagram | published | 5 |
| 143 | Subtree Data Frame Format (push) | the subtree object on push links | published | 5 |
| 144 | Block Frame Format (push) | the block object on push links | published | 5 |
| 148 | Multicast Shard Domain Partitioning and the BEEF Object Plane | planes of the group index, the object plane | published | 3, 6 |
| 149 | Multicast BEEF Object Frame Format | the object frame, the submission and delivery records | published | 6 |

## D.2 Interest

| BRC | Title | Specifies | Status | Chapters |
|---|---|---|---|---|
| 223 | Multicast Topic Interest Protocol | how a receiver says which topics it wants, and how an edge answers | published at wire version 0 | 7 |
| 223, wire version 1 | signed mode | signed requests, and the code points that carry admission by proof | open amendment, not merged | 7, 8 |

## D.3 The drafts of this repository

No number is assigned to any of these. The letters are this set's own.

| Draft | Title | Specifies | Status | Chapters |
|---|---|---|---|---|
| A | [Internet Postage](../brc-tbd-internet-postage.md) | the sheet, the stamp, the carrier, a door's check and terms | draft, unpublished | 8 |
| T | [BEEF over IP](../brc-tbd-beef-over-ip.md) | link frames, the unicast link, the carrier on a topic, the same carrier twice | draft, unpublished | 10, 17, 20 |
| C | [Certified Addresses on BSV](../brc-tbd-certified-addresses.md) | an IPv6 address only one key can claim; derived network prefixes | draft, unpublished | 3, 9 |
| D | [Payment Channel for Metered Service](../brc-tbd-payment-channel.md) | the contract, two meters, commitments, net settlement | draft, unpublished | 11, 18 |
| E | [IP over BEEF](../brc-tbd-ip-over-beef.md) | the batch record, seals, the key offer, the hop carrier, forwarding; cites T | draft, unpublished | 10, 20 |
| F | [Virtual Networks](../brc-tbd-virtual-networks.md) | network, grant, route, peering and transit records; borders | draft, unpublished | 12, 20 |

There is no draft B: the second document of the set is the BRC-223
amendment above. The overview of the set is [DESIGN.md](../../DESIGN.md), the
architecture is [architecture.md](../architecture.md),
and the independent test vectors are described in
[vectors.md](../vectors.md).

## D.4 Standards the set builds on

| BRC | Title | Used for | Chapters |
|---|---|---|---|
| 42 | BSV Key Derivation Scheme (BKDS) | every derived key: stamps, records, seals, channel keys | 8 to 12 |
| 43 | Security Levels, Protocol IDs, Key IDs and Counterparties | naming what a derived key is for | 8, 10, 11, 12 |
| 62 | Background Evaluation Extended Format (BEEF) Transactions | a transaction with the proofs of its ancestors | 2, 6, 8 |
| 74 | BSV Unified Merkle Path (BUMP) Format | the path from a transaction to a block header | 2, 8, 9 |
| 77 | Message Signature Creation and Verification | the signature of a signed interest request | 7 |
| 95 | Atomic BEEF Transactions | one subject transaction with its proofs | 2, 6, 10, 11 |
| 96 | BEEF V2, Txid Only Extension | a BEEF that names a known transaction by ID | 2, 6 |
| 100 | Unified, Vendor-Neutral, Unchanging, and Open BSV Blockchain Standard Wallet-to-Application Interface | the wallet an application home uses | 16 |
| 103 | Peer-to-Peer Mutual Authentication and Certificate Exchange Protocol | the authenticated session of the channel | 11, 16 |

## D.5 Internet standards

The RFCs each chapter draws on are listed at the end of that chapter. One
note applies to several: MLDv2 is cited as RFC 9777, which obsoleted
RFC 3810 in March 2025 with the same protocol. Older equipment manuals
still give the old number.
