# Appendix B: Ports and protocols

> **Status:** draft, unpublished.

One register of every magic value, tag, code point and refusal name the
guide uses. Each table names the chapter that teaches it and the
document that defines it. Where a value here and a specification
differ, the specification is right and this page has a fault.

The ports, frame versions, control message types and group indexes of
the multicast network are registered in the multicast guide,
[Appendix B](https://github.com/lightwebinc/bsv-multicast/blob/main/docs/guide/appendix-b-ports-and-protocols.md).

## B.1 Ports

A gateway of a virtual network claims no port of its own on a multicast
fabric. It reaches its peers over links it dials or accepts on the
locator its route record names ([Chapter 6](06-ip-over-beef.md)), and it
reaches the services below. Every port is a default; a site may move
any of them. Taught in [Chapter 9](09-gateways-at-a-site.md).

| Port | Transport | Service | What a gateway uses it for |
|---|---|---|---|
| 8280 | TCP | overlay engine | HTTP: submit and lookup of records |
| 8090 | TCP, loopback | header daemon (`bheaderd`) | HTTP: block roots |

## B.2 Magic values and tags

| Value | Where | Chapter | Defined by |
|---|---|---|---|
| `tir` `0x01` | stamp proof payload, interest profile | [4](04-postage.md) | document A |
| `tih` `0x01` | host stamp payload | [4](04-postage.md) | document A |
| `tio` `0x01` | ownership proof payload | [4](04-postage.md) | document A |
| `ca` `0x01` | certified address registration | [5](05-certified-addresses.md) | document C |
| `caa` `0x01` | acceptance of a registration outpoint | [5](05-certified-addresses.md) | document C |
| `gwr` `0x02` | batch record | [6](06-ip-over-beef.md) | document E |
| `gwf` `0x01` | signed envelope of a table or record | [6](06-ip-over-beef.md), [8](08-virtual-network-records.md) | documents E, F |
| `gwt` `0x01` | static table | [6](06-ip-over-beef.md) | document E |
| `gwn` `0x01` | network record | [8](08-virtual-network-records.md) | document F |
| `gwg` `0x01`, `gwo` `0x01`, `gwp` `0x01` | member grant, route record, peering record | [8](08-virtual-network-records.md) | document F |
| `MCH` `0x03` | channel settlement payload | [7](07-payment-channel.md) | document D |

## B.3 Topic interest code points that postage uses

Topic interest is defined by BRC-223 and registered in the multicast
guide's Appendix B. Its wire version 1 reserves the code points below;
document A gives them their meaning. Taught in
[Chapter 4](04-postage.md).

| Code point | Kind | Meaning |
|---|---|---|
| `0x54` | message type | PROOF: one piece of a proof object |
| `0x05` | status | with postage: kind not taken |
| `0x07` | status | no proof; not admitted |
| `0x08` | status | proof unknown: the sheet is not held, or no verdict now; not admitted |
| `0x09` | status | proof refused; not admitted |
| `0x83` | status | held, ending soon |
| `0x06` | extension, not critical | terms, in an ACK |
| `0x08` | extension, not critical | evidence: host carriers for the topic |
| `0x88` | extension, critical | proof: what admits the topic at this hop |

Admission modes in the terms: 0 open, 1 signed, 2 postage, 3 channel.

## B.4 Postage refusals

Taught in [Chapter 4](04-postage.md). Defined by
document A. The step is the one in the stamp check.

| Refusal | Step | Raised when |
|---|---|---|
| `REFUSED-DECODE` | 1, 4, 6 | bytes out of bounds, a fee that is not zero, a payload off its profile's layout, a spent output that is not a stamp |
| `REFUSED-BUMP` | 1, 8 | a carrier with a Merkle path of its own; a sheet whose path leads to no root the header source holds |
| `REFUSED-MINEABLE` | 2 | the carrier could be mined: lock time or sequence is off |
| `REFUSED-UNLOCKING` | 3 | the input is not exactly one canonical signature |
| `REFUSED-KEY-DERIVE` | 5, 6 | a key is not the one the payload's identity derives |
| `REFUSED-SIG` | 5, 8 | the payload's signature fails, or the input does not satisfy the stamp |
| `REFUSED-UNBOUND` | 6 | the stamp is made out to another door |
| `REFUSED-VALUE` | 7 | face value under the floor |
| `REFUSED-REPLAY` | 7 | this same carrier was used here before |
| `REFUSED-STALE` | 7, 9 | the sheet is below the height the door's record was cleared from, too old, or not deep enough |
| `REFUSED-FORK` | after 8 | a different carrier on a stamp already used |
| `REFUSED-RETRACTED` | 10 | the stamp is spent, where the door has a view of spends |
| `REFUSED-TOPIC` | ownership proof, step 5 | the proof names another sheet or topic |

## B.5 Certified address refusals

Taught in [Chapter 5](05-certified-addresses.md). Defined
by document C. The checks run in order and stop at the first failure.

| Step | Refused as |
|---|---|
| 0 | encoding |
| 1 | collision count |
| 2 | prefix |
| 3 | key |
| 4 | malformed, registration, key, prefix |
| 5 | consent, acceptance |
| 6 | transaction proof |
| 7 | chain |
| 8 | modifier proof |
| 9 | work |
| 10 | mismatch |
| 11 | withdrawn (optional, with a view of spends) |

## B.6 Gateway refusals and counters

Taught in [Chapter 6](06-ip-over-beef.md).
Defined by document E. A gateway counts each name, per network.

| Family | Names |
|---|---|
| Table file | `bounds`, `form`, `critical`, `signature`, `signer`, `kind`, `field`, `network`, `expired`, `sequence`, `authority`, `site` |
| Batch on a link | `link_screened`, `refused`, `not_allowed`, `park_full`, `park_aged`, `wrong_network`, `skipped`, `bad_offer`, `other_offer`, `bad_handover`, `clear_refused`, `unopened`, `bad_body` |
| Batch on the topic | `topic_framing`, `topic_wrong_net`, `oversize`, `malformed`, `shape`, `not_allowed`, `wrong_network`, `type`, `topic_closed`, `sealed`, `no_key`, `bad_body`, `sheet_miss`, `bad_sheet`, `unopened`, `topic_not_member` |
| Stamp and carrier | `duplicates` (on a link; `duplicate` on the topic), `double_use`, `stale`, `refused` |
| Packet from the network | `in_malformed`, `in_not_ipv6`, `in_oversize`, `in_source_routed`, `in_source`, `in_not_ours` |
| Packet from the site | `out_malformed`, `out_not_ipv6`, `out_scope`, `out_source`, `out_source_routed`, `out_too_big`, `out_local`, `out_no_path`, `out_no_route`, `out_queue_full` |
| Hop carrier at a station | `transit_refused_malformed`, `transit_refused_loop`, `transit_refused_hops`, `transit_refused_origin`, `transit_refused_sheet`, `transit_refused_duplicate`, `transit_refused_double_use`, `transit_refused_no_path`, `transit_refused_unfunded`, `transit_refused_slow`, `transit_refused_unmetered`, `transit_refused_network`, `transit_queue_full` |
| Hop carrier at its destination | `transit_malformed`, `transit_not_ours`, `transit_loop`, `transit_origin`, `transit_stranger`, `transit_stream`, `transit_unverified`, `transit_queue_full` |
| Certificates on a link | `certificates_taken`, `certificates_early`, `certificates_refused`, `certificates_dropped` |
| Packet at an end that asks for certified sources | `not_ipv6`, `outside_prefix`, `forged_source`, `in_not_certified` |
| Border | `in_internet`, `out_internet` |

Batch body types: 1 packets, 2 key offer, 3 handover, 4 probe, 5 hop
carrier. Suites: 0 not sealed, 1 one-time keys (links), 2 a key for one
period (the topic). Hop carrier frame kinds (link frame kinds, document T section 2): 1 a
sheet, 2 a carrier, 3 "send me this sheet".

## B.7 Channel refusals and states

Taught in [Chapter 7](07-payment-channel.md). Defined by document D.
The checks on a commitment run in this order.

| Step | Refused as |
|---|---|
| 2 | `channel_closed` |
| 3 | `ban_budget_exhausted` |
| 4 | `unknown_channel` |
| 5 | `leg_inactive`, `leg_frozen`, `leg_not_funded` |
| 6 | `leg_refund_window` |
| 7 | `seq_not_increasing` |
| 8 | `cumulative_decreased` |
| 9 | `output0_not_positive` |
| 10 | `above_deposit` |
| 11 | `sig_encoding` |
| 12 | `summary_mismatch` |
| 13 | `below_floor` |
| 14 | `above_prepay_cap` |
| 15 | `bad_signature` |

Step 1 is not a refusal: the same bytes as the best commitment are
answered `accepted` again.

Gate states: `funded` forwards; `lapsed` throttles or drops as the
contract says; `delinquent` and `closed` drop.

## B.8 Record refusals

Taught in [Chapter 8](08-virtual-network-records.md). Defined by
document F.

| Family | Names |
|---|---|
| A record from an overlay host | `form`, `unknown_kind`, `signer_mismatch`, `bad_signature`, `invalid_field`, `other_network`, `wrong_signer`, `not_owner`, `lower_sequence`, `different_record`, `no_authority`, `evidence_rsc`, `no_peering`, `not_exported`, `wrong_site` |
| Evidence by signed checklist | `form`, `key_differs`, `as_differs`, `prefix_not_bound`, `digest_not_listed`, `as_outside`, `prefix_outside`, `not_yet_valid`, `expired`, `no_validator`, `rsc_invalid`, `validator_down` |
| A packet crossing between two networks | `in_not_ours`, `cross_no_peering`, `cross_clash`, `cross_source`, `cross_hop_limit`, `cross_too_big`, `cross_transit`, `cross_not_exported`, `cross_no_path` |

Envelope kinds: 1 the static table, 2 grant, 3 route record, 4 network
record, 5 peering record, 6 transit record.
