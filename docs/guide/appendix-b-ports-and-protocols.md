# Appendix B. Ports and protocols

One register of every port, magic value, message type, group index,
extension and refusal name the guide uses. Each table names the chapter
that teaches it and the document that defines it. Where a value here and
a specification differ, the specification is right and this page has a
fault.

Every port is a default. A site may move any of them, and the chapters
name the setting that does.

## B.1 Ports

### The multicast fabric

Taught in [Chapter 15](15-configuration.md), section 15.6.

| Port | Transport | What | Set by |
|---|---|---|---|
| 9001 | UDP, multicast | frames on every shard group and service group; shard manifests on the beacon group. Hop limit 1 by default at every sender (`-egress-hoplimit`) | ingress proxy `-egress-port`, listener `-listen-port`, retry endpoint `-listen-port` and `-egress-port`, manifest sender `-port` |
| 9300 | UDP, multicast | retry endpoint beacons, on the beacon group | retry endpoint `-beacon-port` (default 9300) and listener `-beacon-port`, which must match |
| 9300 | UDP, unicast | NACKs to a retry endpoint, and its answers | retry endpoint `-nack-port`; announced in each beacon |

### Submitting to an ingress proxy

| Port | Transport | What | Set by |
|---|---|---|---|
| 8725 | UDP | transactions | `-udp-listen-port` (on by default) |
| 8725 | TCP | transactions and BEEF objects, on a reliable lane | `-tcp-listen-port` (off unless set) |
| 8726 | TCP | subtrees, privileged | `-subtree-listen-port` (off unless set) |
| 8727 | TCP | blocks, privileged | `-block-listen-port` (off unless set) |
| 8728 | TCP | BEEF objects on a lane of their own | `-beef-listen-port` (off unless set) |

### Topic interest

| Port | Transport | What | Set by |
|---|---|---|---|
| 8729 | UDP | topic interest, the same number at every hop | interest relay `-listen` |

### Delivery from a listener

| Port | Transport | What |
|---|---|---|
| 8725 | TCP | the consumer's transaction lane |
| 9143 | TCP | subtree lane |
| 9144 | TCP | block lane |
| 9171 | TCP | BEEF delivery lane |
| 9172 | TCP | block header lane |
| 9100 | UDP, loopback | plain forwarding target when no lane is set (`-egress-addr`) |
| 9101 | UDP, loopback | block header stream when enabled (`-header-egress-addr`) |

### Metrics and health

Management segment only.

| Port | Transport | Daemon |
|---|---|---|
| 9100 | TCP | ingress proxy (`shard-proxy`) |
| 9200 | TCP | listener (`shard-listener`) |
| 9400 | TCP | retry endpoint (`retry-endpoint`) |
| 9091 | TCP | manifest sender (`shard-manifest`) |
| 9600 | TCP | interest relay (`interest-relay`) |
| 9179 | TCP | overlay bridge |

Port 9100 appears twice, as the proxy's metrics port (TCP) and as a
listener's plain forwarding target (UDP, loopback). The two do not
clash, but a host that runs both daemons should know which is which.

### Components that join the fabric

Taught in [Chapter 16](16-joining-the-b-stack.md).

| Port | Transport | Component | What | Reached by |
|---|---|---|---|---|
| 8280 | TCP | overlay engine | HTTP: submit, lookup, catch-up, health | the bridge, applications, gateways, peer hosts |
| 8294 | TCP | overlay engine | a module's priced lookup route. Off until set; this number is the convention for the storage module | askers of priced lookups |
| 9171 | TCP | overlay bridge | BEEF delivery lane, in | the listener |
| 9172 | TCP | overlay bridge | block header lane, in | the listener |
| 9175 | TCP | overlay bridge | HTTP: the submit facade | publishers |
| 9178 | TCP | overlay bridge | HTTP: block roots for the engine | the engine, local readers |
| 8090 | TCP, loopback | header daemon (`bheaderd`) | HTTP: block roots | the engine, commands, a wallet |
| 9000 | TCP, loopback | storage gateway | S3 over HTTP, behind a TLS front | the TLS front |
| 8095 | TCP, loopback | storage provider | blobs, challenges, upload sessions, behind its public URL | its front |
| 8480 | TCP, loopback | web node (`bweb`) | HTTP | the front server |
| 8250 | TCP, loopback | secret reader (`bsecret serve`) | verified values | programs on the same machine |
| 53 | UDP and TCP | an ordinary DNS server | the zones the renderer wrote | resolvers |
| 443, 80 | TCP | TLS fronts | storage, providers, web sites; 80 for redirects and certificate challenges | clients |

A gateway of a virtual network claims no port of its own on the fabric.
It reaches overlay hosts on 8280 and its peers over links it dials or
accepts on the address its grant names
([Chapter 10](10-ip-over-beef.md)).

## B.2 Magic values and tags

| Value | Where | Chapter | Defined by |
|---|---|---|---|
| `0xE3E1F3E8` | first four bytes of every frame and control message on the fabric | [4](04-transaction-frames.md) | BRC-124 |
| `tir` `0x01` | stamp proof payload, interest profile | [8](08-postage.md) | document A |
| `tih` `0x01` | host stamp payload | [8](08-postage.md) | document A |
| `tio` `0x01` | ownership proof payload | [8](08-postage.md) | document A |
| `ca` `0x01` | certified address registration | [9](09-certified-addresses.md) | document C |
| `caa` `0x01` | acceptance of a registration outpoint | [9](09-certified-addresses.md) | document C |
| `gwr` `0x02` | batch record | [10](10-ip-over-beef.md) | document E |
| `gwf` `0x01` | signed envelope of a table or record | [10](10-ip-over-beef.md), [12](12-virtual-network-records.md) | documents E, F |
| `gwt` `0x01` | static table | [10](10-ip-over-beef.md) | document E |
| `gwn` `0x01` | network record | [12](12-virtual-network-records.md) | document F |
| `gwg` `0x01`, `gwo` `0x01`, `gwp` `0x01` | member grant, route record, peering record | [12](12-virtual-network-records.md) | document F |
| `MCH` `0x03` | channel settlement payload | [11](11-payment-channel.md) | document D |

## B.3 Frame versions

The version byte follows the magic. Taught in
[Chapter 4](04-transaction-frames.md), Table 4-1.

| Version | Frame |
|---|---|
| `0x01` | legacy |
| `0x02` | transaction |
| `0x03` | fragment |
| `0x04` | block |
| `0x05` | subtree data |
| `0x06` | anchor |
| `0x07` | block header |
| `0x08` | bundle |
| `0x09` | BEEF object |

## B.4 Control message types

The type byte sits at offset 6.

| Type | Message | Chapter |
|---|---|---|
| `0x10` | NACK | [6](06-object-plane-and-repair.md) |
| `0x11` | MISS | [6](06-object-plane-and-repair.md) |
| `0x12` | ACK (repair) | [6](06-object-plane-and-repair.md) |
| `0x13` | THROTTLED | [6](06-object-plane-and-repair.md) |
| `0x20` | ADVERT, the retry endpoint's beacon | [6](06-object-plane-and-repair.md) |
| `0x30` | subtree group announcement | [5](05-block-and-control-frames.md) |
| `0x40` | shard manifest | [5](05-block-and-control-frames.md) |
| `0x50` | ANNOUNCE | [7](07-topic-interest.md) |
| `0x51` | DIGEST | [7](07-topic-interest.md) |
| `0x52` | ACK (interest) | [7](07-topic-interest.md) |
| `0x53` | RESYNC | [7](07-topic-interest.md) |
| `0x54` | PROOF, wire version 1 | [8](08-postage.md) |

## B.5 Group indexes

The index is the last 16 bits of a group address. Taught in
[Chapter 3](03-addressing-scopes.md).

| Index | Use |
|---|---|
| below `0x1000` | plane 0, transaction shards |
| `0x1000` upward | plane 1, BEEF objects; may widen as far as `0x8FFF` |
| `0xF800` to `0xFFFF` | reserved for network service groups |
| `0xFFFA` | block headers re-sent by a listener for local consumers; off by default |
| `0xFFFB` | subtree data |
| `0xFFFC` | subtree group announcements |
| `0xFFFD` | the beacon: retry endpoint ADVERTs and shard manifests |
| `0xFFFE` | block broadcast |
| `0xFFFF` | reserved |

`0xFFF8` and `0xFFF9` are flow names only. They feed a flow key so that
frame kinds sharing the block broadcast group keep separate sequence
numbers, and they never appear in an address.

## B.6 Topic interest: statuses and extensions

Taught in [Chapter 7](07-topic-interest.md). Defined by BRC-223; the
rows marked v1 belong to its wire version 1 amendment and to
[Chapter 8](08-postage.md).

| Status | Name | Class |
|---|---|---|
| `0x00` | ok | held |
| `0x01` | not served | refused |
| `0x02` | outside bound | refused |
| `0x03` | over cap | refused |
| `0x04` | rate limited | refused |
| `0x05` | unsupported; with postage, kind not taken | refused |
| `0x06` | bad address | refused |
| `0x07` | no proof (v1) | not admitted |
| `0x08` | proof unknown: the sheet is not held, or no verdict now (v1) | not admitted |
| `0x09` | proof refused (v1) | not admitted |
| `0x80` | address not honored | held |
| `0x81` | unserved | held |
| `0x82` | upstream refused | held |
| `0x83` | held, ending soon (v1) | held |

A status with the high bit set is a held topic with a note. One without
it, other than `0x00`, means the topic is not held.

| Extension | Name | Critical |
|---|---|---|
| `0x01` | delivery | no |
| `0x02` | scope | no |
| `0x03` | notice | no |
| `0x04` | assign | no |
| `0x05` | reach, reserved | no |
| `0x06` | terms, in an ACK (v1) | no |
| `0x08` | evidence: host carriers for the topic (v1) | no |
| `0x87` | signature | yes |
| `0x88` | proof: what admits the topic at this hop (v1) | yes |

An extension code with the high bit set is critical: a hop that does not
implement it refuses the record with status `0x05`.

Admission modes in the terms: 0 open, 1 signed, 2 postage, 3 channel.

## B.7 Postage refusals

Taught in [Chapter 8](08-postage.md), section 8.8. Defined by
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

## B.8 Certified address refusals

Taught in [Chapter 9](09-certified-addresses.md), section 9.6. Defined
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

## B.9 Gateway refusals and counters

Taught in [Chapter 10](10-ip-over-beef.md), sections 10.9 to 10.14.
Defined by document E. A gateway counts each name, per network.

| Family | Names |
|---|---|
| Table file | `bounds`, `form`, `critical`, `signature`, `signer`, `kind`, `field`, `network`, `expired`, `sequence`, `authority`, `site` |
| Batch on a link | `link_screened`, `refused`, `not_allowed`, `park_full`, `park_aged`, `wrong_network`, `skipped`, `bad_offer`, `other_offer`, `bad_handover`, `clear_refused`, `unopened`, `bad_body` |
| Batch on the topic | `topic_framing`, `topic_wrong_net`, `oversize`, `malformed`, `shape`, `not_allowed`, `wrong_network`, `type`, `topic_closed`, `sealed`, `no_key`, `bad_body`, `sheet_miss`, `bad_sheet`, `unopened`, `topic_not_member` |
| Stamp and carrier | `duplicates`, `double_use`, `stale`, `refused` |
| Packet from the network | `in_malformed`, `in_not_ipv6`, `in_oversize`, `in_source_routed`, `in_source`, `in_not_ours` |
| Packet from the site | `out_malformed`, `out_not_ipv6`, `out_scope`, `out_source`, `out_source_routed`, `out_too_big`, `out_local`, `out_no_path`, `out_no_route`, `out_queue_full` |
| Hop carrier at a station | `transit_refused_malformed`, `transit_refused_loop`, `transit_refused_hops`, `transit_refused_origin`, `transit_refused_sheet`, `transit_refused_duplicate`, `transit_refused_double_use`, `transit_refused_no_path`, `transit_refused_unfunded`, `transit_refused_slow`, `transit_refused_unmetered`, `transit_refused_network`, `transit_queue_full` |

Batch body types: 1 packets, 2 key offer, 3 handover, 4 probe, 5 hop
carrier. Suites: 0 not sealed, 1 one-time keys (links), 2 a key for one
period (the topic). Hop carrier frame kinds (link frame kinds, document T section 2): 1 a
sheet, 2 a carrier, 3 "send me this sheet".

## B.10 Channel refusals and states

Taught in [Chapter 11](11-payment-channel.md). Defined by document D.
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

## B.11 Record refusals

Taught in [Chapter 12](12-virtual-network-records.md). Defined by
document F.

| Family | Names |
|---|---|
| A record from an overlay host | `form`, `unknown_kind`, `signer_mismatch`, `bad_signature`, `invalid_field`, `other_network`, `wrong_signer`, `not_owner`, `lower_sequence`, `different_record`, `no_authority`, `evidence_rsc`, `no_peering`, `not_exported`, `wrong_site` |
| Evidence by signed checklist | `form`, `key_differs`, `as_differs`, `prefix_not_bound`, `digest_not_listed`, `as_outside`, `prefix_outside`, `not_yet_valid`, `expired`, `no_validator`, `rsc_invalid`, `validator_down` |
| A packet crossing between two networks | `in_not_ours`, `cross_no_peering`, `cross_clash`, `cross_source`, `cross_hop_limit`, `cross_too_big`, `cross_transit`, `cross_not_exported`, `cross_no_path` |

Envelope kinds: 1 the static table, 2 grant, 3 route record, 4 network
record, 5 peering record, 6 transit record.
