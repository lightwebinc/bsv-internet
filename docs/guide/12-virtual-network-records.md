# Chapter 12: Virtual network records

## In this chapter

After this chapter you will be able to:

- say what names a virtual network and who its owner is
- read a network record, a member grant, a route record, a peering
  record and a transit record key by key
- explain how a gateway turns signed records into a forwarding table
  and a source filter, with no routing protocol
- run the ordered checks every holder of a record makes
- say what evidence kinds 2 and 3 add, and what an RPKI Signed Checklist
  is doing in a grant
- explain peering between two networks, its import and export lists,
  and the Internet border
- say how long a revocation takes to bite, and why

Every record in this chapter is a CBOR map with integer keys. A CBOR map
has no byte offsets, so the figures are key maps: key number, name, type
and bound.

## 12.1 A network named by a topic

Chapter 10 showed gateways forwarding packets on the strength of two
facts: this key may send from these prefixes, and this prefix lives
behind that gateway. This chapter is about where those facts come from.

A **virtual network** is named by a topic. Chapter 3 showed that a
provable topic has an owner anyone can prove on chain. The topic's TopicID, the SHA-256 of
its name, is the 32-byte network field in every batch and every record.
The identity that the topic's ownership proof names is the network's
**owner**.

That is the whole root of trust. There is no registry of networks, no
resolver and no coordinator. To check that a record belongs to a network
you need block headers, the record, and the ownership proof of one
topic.

![The records of a network and who signs each](figures/ch12-records.svg)

*Figure 12.1. The records of a virtual network and who signs them.*

| Record | Signed by | Says |
|---|---|---|
| Network record | the owner | what every gateway of the network agrees on |
| Member grant | the owner | this key may use these prefixes, at this site, in this role, until then |
| Route record | its gateway | these prefixes live here; reach me at these locators |
| Peering record | the owner | this other network may be reached, through these borders, for these prefixes |
| Transit record | its station | where a transit station is and whom it carries for |

A network uses two topics. Its **data topic** is the one that names it
and carries its sealed batches. Its **control topic**, named in the
network record, is the one its records travel on.

If you know BGP-based VPNs, keep this map in mind as you read. It is
an aid, and section 12.6 says where it breaks.

| You know | Here |
|---|---|
| A VRF | one network's table on a gateway |
| A route distinguisher or VPN id | the TopicID |
| A route target import policy | the owner's grants: which keys are members |
| A VPN route in a BGP update | a route record |
| An IRR route object, or a ROA | a member grant |
| An interconnect between two VPNs | a pair of peering records and a border gateway |

## 12.2 Encoding rules shared by every record

| Rule | Effect |
|---|---|
| One encoding | deterministic CBOR (RFC 8949 section 4.2.1); anything else is refused |
| Bounds first | a record's size is checked before it is decoded |
| Unknown keys | a key above the last defined and below 64 is kept, ignored and written back; 64 or above refuses the record |
| Lists | in ascending order of each element's encoding, with no element twice |
| Magic | every record body carries its magic at key 0 |
| Maps and nesting | at most 64 pairs in any map; at most 16 levels |
| Numbered fields | one byte: 0 and 255 refused, 1 to 127 assigned, 128 to 191 first come, 192 to 254 private |
| Sizes | a body at most 65,536 bytes; an envelope at most 65,792 |

The list rule deserves a second look, because it is where two
implementations most easily disagree. Each element is encoded on its
own, and the encodings are compared as byte strings, byte by byte, with
a string that is a prefix of another sorting first. This is not the
older "shorter first" order. A list in the wrong order refuses the
record, so two writers always produce the same bytes for the same
content, and a record has exactly one hash.

Every record travels in the same envelope you met around the static
file in chapter 10:

| Key | Field | Form |
|---|---|---|
| 0 | magic | `gwf` `0x01` |
| 1 | kind | 1 the static table, 2 grant, 3 route record, 4 network record, 5 peering record, 6 transit record |
| 2 | body | 1 to 65,536 bytes |
| 3 | signer | 33-byte key |
| 4 | signature | DER, low S |

The signature is over SHA-256 of the magic, the kind as two bytes and
the body, by the signer's derived key for key id `grants`. Anyone can
compute that key from the signer's identity key.

A record alone is a signed statement. To travel, it rides a carrier on a
stamp of its signer, exactly as a batch does (chapter 10): record output
key id `record`, stamp key id `stamp`, stamp tag `gw` `0x05`. So every
record costs its signer a stamp, and any holder checks it from block
headers.

## 12.3 The network record

![Key map of the network record](figures/f-network.svg)

*Figure 12.2. The network record, kind 4, signed by the owner.*

| Key | Field | Form |
|---|---|---|
| 0 | magic | `gwn` `0x01` |
| 1 | network | 32 bytes, the TopicID |
| 2 | control topic | text: the name of a topic whose owner is proven on chain |
| 3 | group | the organization record on chain that lists the members |
| 4 | inner size limit | 1280 to 9000 |
| 5 | period | seconds, 1 to 86,400; a gateway runs by 120 to 86,400 |
| 6 | clear topic | 0 never, 1 allowed |
| 7 | prefix derivation | 0 none, or a version (chapter 9) |
| 8 | expiry | Unix seconds |
| 9 | sequence | 1 or more |
| 10 | space | optional, 1 to 64 prefixes: the address space the owner declares. Never `::/0` |

This is the record that makes two gateways of one network agree without
talking. Key 4 is the MTU answer of chapter 10. Key 5 is the period of
key offers and topic secrets. Key 6 says whether unsealed topic traffic
is ever allowed. Key 10 draws the line between inside and outside that
the Internet border needs (section 12.10).

**Worked example.** The network record of the bvpc vectors:

```text
 0  magic             67776e01
 1  network           115b8aad...acd2d35e
 2  control topic     tm_pt_385f9bcb...edbf7c66_2
 3  group             hall, origin (36 bytes), group id (16 bytes)
 4  inner size limit  1280
 5  period            3600
 6  clear topic       0
 7  prefix derivation 0
 8  expiry            1900000000
 9  sequence          2
10  space             fd00:a::/32, 2001:db8:a::/48
```

The control topic's name has the form of a provable topic from chapter
3. Topic traffic is never clear, the period is an hour, and members'
packets are at most 1,280 bytes.

## 12.4 The member grant

![Key map of the member grant](figures/f-grant.svg)

*Figure 12.3. The member grant, kind 2, signed by the owner.*

| Key | Field | Form |
|---|---|---|
| 0 | magic | `gwg` `0x01` |
| 1 | network | 32 bytes |
| 2 | member | 33-byte key |
| 3 | prefixes | 1 to 64, each with a maximum length |
| 4 | role | 1 gateway, 2 border gateway |
| 5 | evidence kind | 1 the owner's grant; 2 a binding and its RSC; 3 origin validation |
| 6 | evidence | 0 to 4,096 bytes; empty for kind 1 |
| 7 | AS number | optional, 32 bits |
| 8 | expiry | Unix seconds |
| 9 | sequence | 1 or more |
| 10 | site | optional, 1 to 32 bytes |
| 11 | Internet mark | optional, 1: the member's gateway is an Internet border |

A grant is the owner's word that a key may use prefixes. It is the
source filter of chapter 10: a packet's source must lie inside a live
grant of the key that signed its batch.

Each prefix carries a **maximum length**, as a ROA does. A grant of
`2001:db8:a::/48` with maximum length 64 lets its gateway publish routes
for any prefix inside the /48 from /48 down to /64, and nothing more
specific.

![Key maps of the prefix, locator, authority and terms maps](figures/f-prefix-locator.svg)

*Figure 12.4. The small maps nested in records: a prefix, a locator, an
authority and terms.*

A prefix is a nested map of family (1 IPv4, 2 IPv6), address, length and,
in grants and peering lists, maximum length. The address holds only the
bytes the length needs, and no bit may be set past the length. So
`2001:db8:a::/48` is six address bytes, and there is one way to write
it.

**Worked example.** The grant of the bvpc vectors is a 255-byte
envelope:

```text
envelope: kind 2 (grant), signed by the owner 034f355b..., signature verifies
 0  magic          67776701
 1  network        115b8aad...acd2d35e
 2  member         028d7500...132ec7f7
 3  prefixes       fd00:a::/32 max 48, 2001:db8:a::/48 max 64
 4  role           1
 5  evidence kind  1
 6  evidence       (empty)
 7  AS number      64512
 8  expiry         1900000000
 9  sequence       3
10  site           a
```

The vectors use AS 64512, a private AS number, because section 12.9
has gateways speak BGP to a site router in a private AS.

### The prefix floor

A grant never holds a default route, and never a prefix shorter than
/16 for IPv6 or /8 for IPv4. A writer must not sign such a grant and a
reader must refuse it. The vectors carry three bodies a decoder
refuses:

```text
::/0 max 64          a default route
2000::/15 max 64     shorter than /16
10.0.0.0/7 max 24    shorter than /8
```

The floor bounds the damage of one mistake or one stolen owner key
operation: no single grant can claim the whole address space. An owner
with a wider allocation grants it as its parts.

IPv4 prefixes are valid in a grant. A site gateway carries IPv6 only
(chapter 10), so today an IPv4 prefix in a grant carries nothing.

### Evidence kinds and the RSC

A grant of evidence kind 1 rests on the owner's signature alone. Inside
a private network that is enough: the owner says who may use which part
of its own plan.

It is not enough when a prefix is globally assigned space and the
network's routes will be believed outside it. Then the question is not
only "did the owner grant this" but "does the holder of this address
space agree". Kinds 2 and 3 bring in the registry system you already
use.

| Kind | Rests on | Strength |
|---|---|---|
| 1 | the owner's signature | the owner's word |
| 2 | a binding, and an RPKI Signed Checklist over it | the resource holder signed for this exact gateway key |
| 3 | origin validation against ROAs | a ROA exists for the prefix and AS number; says nothing about the key |

**Kind 2.** The owner writes a **binding**: a small CBOR map (magic
`gwb` `0x01`) that names a gateway key, an AS number, prefixes and a
not-after time. The holder of those resources then signs an **RPKI
Signed Checklist** (RSC, RFC 9323) that lists the SHA-256 of the
binding. An RSC is the RPKI's general tool for "the holder of these
resources signed this file". The grant's evidence is the binding and the
RSC together.

A holder with an evidence checker runs eight checks:

| # | Check | Reason on failure |
|---|---|---|
| 1 | framing, binding and RSC parse | `form` |
| 2 | the binding's key is the grant's member | `key_differs` |
| 3 | the grant's AS number is the binding's | `as_differs` |
| 4 | each prefix of the grant lies inside one of the binding's | `prefix_not_bound` |
| 5 | the RSC lists the binding's SHA-256 once | `digest_not_listed` |
| 6 | the binding's resources lie inside the RSC's | `as_outside`, `prefix_outside` |
| 7 | now is within the certificate's validity and before the binding's not-after | `not_yet_valid`, `expired` |
| 8 | every configured RPKI validator accepts the RSC with the binding as its document | `no_validator`, `rsc_invalid`, `validator_down` |

**Kind 3.** Every prefix of the grant, up to its maximum length, is
Valid (RFC 6811) for the grant's AS number against the local
validator's ROA payloads. This is weaker: a ROA authorizes an AS, not a
key. It is taken only where the network's policy lists it.

A grant by kind 2 or 3 gives authority only to a holder that has an
evidence checker. With none, or on any refusal, the grant's routes are
refused.

> **Privacy and provenance.** With kind 2 the chain of proof for one
> packet runs from the registry to the wire: the registry certified the
> resource holder, the holder signed the binding for one gateway key,
> the owner granted that key the prefix, the key signed the batch, and
> the batch rode a stamp of a mined sheet. Each link is a signature
> anyone can check. Ordinary BGP origin validation stops at "this AS may
> originate this prefix" and proves nothing about a packet.

## 12.5 The route record

![Key map of the route record](figures/f-route.svg)

*Figure 12.5. The route record, kind 3, signed by its gateway.*

| Key | Field | Form |
|---|---|---|
| 0 | magic | `gwo` `0x01` |
| 1 | network | 32 bytes |
| 2 | gateway | 33-byte key |
| 3 | prefixes | 1 to 64, with no maximum length |
| 4 | locators | 1 to 16 |
| 5 | origin AS | optional, 32 bits |
| 6 | site | optional; must equal the grant's site |
| 7 | preference | 32 bits, higher wins; 100 by default |
| 8 | tags | 0 to 32, each 1 to 32 bytes |
| 9 | authority | why this gateway may announce: kind 1 (its grant) or kind 4 (a peering, with the peer's TopicID) |
| 10 | terms | optional: admission terms and a channel endpoint |
| 11 | expiry | Unix seconds |
| 12 | sequence | 1 or more |

The grant says what a key may use. The route record says what it does
use, and where to find it. The gateway signs its own route record,
because only the gateway knows its locators and whether it is up.

A **locator** is an outer address at which the gateway accepts links:
family, address, port, a priority (lower first), a weight, and a
transport (1 is the link over TCP). If you have configured SRV records,
priority and weight work the same way: the lowest priority that has a
usable locator is chosen, and among several, one is drawn at random in
proportion to weight.

**Worked example.** Two route records of the same gateway from the bvpc
vectors:

```text
route.hex: 358 bytes, kind 3, signed by its gateway
 3  prefixes    2001:db8:a:1::/64
 4  locator     2001:db8:ffff::a   priority 1 weight 3 transport 1
 4  locator     2001:db8:ffff::1a  priority 1 weight 1 transport 1
 5  origin AS   64512
 6  site        a
 7  preference  100
 8  tags        blue, edge
 9  authority   kind 1, evidence (empty)
10  terms       a channel endpoint
12  sequence    5

route-via.hex: 341 bytes, sequence 6
 4  locator     2001:db8:ffff::a   priority 1 weight 1 transport 1
 4  locator     2001:db8:fffe::1   priority 2 weight 1 transport 1
                via 036930f4...cafceb82
```

The route `2001:db8:a:1::/64` lies inside the grant's `2001:db8:a::/48`
and is no longer than its maximum length of 64. The site, `a`, is the
grant's. In the first record, three of every four new streams go to the
first locator on average.

The second record adds a **via locator**: locator key 7 holds the key of
a transit station. It says "you may also reach me through this station".
Its priority is 2, so it is the fallback. The destination chooses its
own providers here, as a multihomed site does when it picks its
upstreams. A gateway uses a via locator only when its own configuration
names that station and its transit topic.

Key 10, terms, is how a gateway says that carriage to it is paid: it
names the endpoint at which a payment channel (chapter 11) is opened.

### The transit record

![Key map of the transit record](figures/f-transit.svg)

*Figure 12.6. The transit record, kind 6, signed by its station.*

A transit station belongs to no network it carries for. It has a topic
of its own, the **transit topic**, and publishes a transit record on it:
its key, its locators, the relations it offers (1 customer: it carries a
neighbor's traffic onward, for pay; 2 peer), its terms, and optionally
an AS number with evidence of kind 2 or 3.

```text
 2  station       036930f4...cafceb82
 3  locators      192.0.2.31 priority 2, 2001:db8:fffe::1 priority 1
 4  relations     1, 2
 5  terms         a channel endpoint
 6  AS number     64500
 7  evidence kind 2
10  sequence      1
```

The station key here is the key the via locator above names. That is
the whole binding between a route and a transit provider: the gateway
names the station's key, and the station's own signed record says where
it is.

## 12.6 From records to a forwarding table

![Signed records become a forwarding table and a source filter](figures/ch12-records-to-table.svg)

*Figure 12.7. From records to forwarding state at one gateway. No
routing protocol runs between gateways.*

One check serves every holder of a record: the overlay host before it
stores it, a client on every answer, and the gateway.

| Step | Check | Refused as |
|---|---|---|
| 1 | the stamp proof parses within bounds and passes on its sheet | `stamp_<reason>`; `unavailable` when headers cannot answer |
| 2 | the envelope parses and its kind is known | `form`, `unknown_kind` |
| 3 | the signer is the identity the record output and the stamp derive from | `signer_mismatch` |
| 4 | the signature is the signer's | `bad_signature` |
| 5 | the record parses and names this network | `invalid_field`, `other_network` |
| 6 | the signer may sign this kind: the owner for a grant, network or peering record; the named gateway for a route; the station for a transit record | `wrong_signer` |
| 7 | the owner is the identity the data topic's ownership proof names | `not_owner` |
| 8 | the sequence is not below the one held; the same body at the same sequence | `lower_sequence`, `different_record` |
| 9 | a route by grant lies inside its gateway's live grant, within maximum lengths; a grant by evidence kind 2 or 3 passes the evidence checker | `no_authority`, `evidence_rsc` |
| 10 | a route by peering: a live border grant, both peering records held and naming this gateway, inside this network's import list | `no_peering` |
| 11 | a route by peering lies inside the peer's export list | `not_exported` |
| 12 | the route names its grant's site, or neither names one | `wrong_site` |

What comes out is forwarding state:

| From | The gateway builds |
|---|---|
| its own grant | the source filter for packets from its site (`out_source`) |
| each other member's grant | the source filter for batches that key signs (`in_source`) |
| each route record that passed | a route in the network's table: prefix, the gateway's key, its locators, site and preference |
| the network record | the size limit, the period, the declared space |
| nothing else | an unreachable default at the end of the table |

A route lives no longer than its own expiry or the grant that covers
it. When a grant is withdrawn or expires, two things happen at every
gateway that holds the records: routes into the grant stop reaching
anything, and sources from it stop being accepted. Both come from one
record, so they cannot disagree.

### The comparison, honestly

| Property | BGP VPN with RPKI and IRR filters | Virtual network records |
|---|---|---|
| Separation | a VRF per VPN | a table per network |
| Who may join | route target policy, configured on each PE by the provider | the owner's grants, checked by every gateway |
| Who may announce a prefix | a prefix filter from the IRR; ROA origin validation | the grant: this key, this prefix, this maximum length |
| What an announcement proves | the AS path is whatever the neighbors said | the gateway's signature, inside the owner's grant |
| Source address validation | uRPF, where deployed | every packet, against the grant of the key that signed its batch |
| How routes spread | a routing protocol, hop by hop, with best-path selection | records on a topic and from lookup hosts; each gateway decides alone |
| Convergence | protocol timers and withdrawals | record delivery, expiry, and the link's own liveness |
| Path attributes, traffic engineering | rich | a preference, tags, priority and weight |
| Scale | proven at Internet size | bounded lists: 64 prefixes a record, 16 locators |
| Underlay | a provider's MPLS or IP core | any IP path, or the multicast network, or a transit station |

The left column is richer in three ways, and you should not design as
if it were not. There is no best-path computation across several hops:
a gateway reaches another directly, or through a station it names.
There is no transit through a member: a gateway is never a hop for
another site. And nothing here aggregates or summarizes routes.

The right column offers something BGP does not. A route cannot be
believed further than its grant, a source address cannot be used by a
key that was not granted it, and both checks are made by every receiver
and not only at the first provider edge.

### Members

A grant alone does not make a member. A **member** is a key with a live
grant that is also in the network's group, an organization record on
chain named at key 3 of the network record. A gateway reads the group
from the chain against its own headers, and uses a proven state for one
period. Only members are handed the topic's period secrets (chapter
10), so membership decides who can read topic traffic. A network
without a group treats every key with a live grant as a member.

### Sites

The owner names a site in the grant. Gateways whose grants name the
same site do not link to each other and do not send each other their
site's traffic. A route must name its grant's site (`wrong_site`), so a
gateway cannot move itself into another site.

## 12.7 Lookup, replacement and revocation

![A gateway learning records from several hosts and the control topic](figures/ch12-lookup.svg)

*Figure 12.8. Learning records from hosts that are not trusted.*

Records are published on the network's control topic and stored by
**overlay hosts**, which answer six lookup questions:

| Question | Returns |
|---|---|
| `network` | the network record of a network |
| `records` | every record in force for a network |
| `gateway` | the records in force for one gateway key: its grant and its route records |
| `changes` | the records that changed after a mark the host gave earlier, withdrawals included |
| `peering` | the one peering record a network's owner signed about one other network. A gateway asks the peer network's hosts for the far side |
| `transit` | the one transit record of a station, under the transit operator's topic |

A host is not trusted. Every answer is a carrier with its proof, and
the client runs the twelve checks on each. So a host can do exactly one
harmful thing: withhold. The defenses against that are in the figure. A
gateway asks every host it is configured with, also listens to the
control topic directly, takes the highest sequence any source gives,
and uses no record past its expiry.

Each record has a name, and a newer record replaces an older one of the
same name:

| Record | Named by |
|---|---|
| Network record | the network |
| Grant | network, member |
| Route record | network, gateway, authority kind, and the peer for kind 4 |
| Peering record | network, peer |
| Transit record | topic, station |

| Incoming, against what is held | Decision |
|---|---|
| lower sequence | refused |
| same sequence, another body | refused |
| same sequence, same body | nothing changes |
| higher sequence, not expired | in force |
| higher sequence, already expired | a withdrawal: the sequence and hash are kept, nothing is in force |

The last row is how an owner revokes: it signs the same grant again
with a higher sequence and an expiry in the past. Every holder keeps
the sequence and the hash on disk, so an old copy of the grant can
never come back, even after a restart.

### How long a revocation takes

Be precise about this, because it is the number an incident responder
needs.

| Stage | Lag |
|---|---|
| The owner signs the withdrawal | none |
| It reaches a gateway | the delivery of one object on the control topic, if the gateway is listening; otherwise its next lookup |
| A host withholds it | until another host or the topic delivers it; at worst, the old grant's own expiry |
| The gateway stops accepting the key's sources and routes | at once, when the record is taken |
| A removed member stops reading the topic | at the end of the last period it was handed a secret for |
| An evidence checker's acceptance of a kind 2 or 3 grant | cached, 5 minutes by default (a refusal for 1 minute) |
| A stock router fed by assertions (section 12.9) | the next export and cache notification |
| A border announcing to an upstream | its next export |

The worst case is bounded by the expiry the owner chose when it signed
the grant. A short expiry with regular renewal costs stamps and buys a
short worst case. This is the same trade as a certificate's lifetime.

> **Privacy and provenance.** The records are not secret. Member keys,
> prefixes, site names and locators are readable by anyone who reads the
> control topic. What is public is the network's structure: who is in
> it and where its gateways are. What stays sealed is its traffic. An
> owner that needs the structure hidden must not publish it on a topic
> others can ask for.

## 12.8 Peering between two networks

Two networks stay apart unless both owners say otherwise.

![Key map of the peering record](figures/f-peering.svg)

*Figure 12.9. The peering record, kind 5, signed by the owner.*

| Key | Field | Form |
|---|---|---|
| 0 | magic | `gwp` `0x01` |
| 1 | network | the signer's network |
| 2 | peer | the other network |
| 3 | import | 1 to 64 prefixes of the peer, each with a maximum length |
| 4 | borders | 1 to 16 gateway keys |
| 5 | expiry | Unix seconds |
| 6 | sequence | 1 or more |
| 7 | export | optional, 1 to 64 prefixes of this network. Absent opens nothing |

Peering holds only while both owners' records are in force and name a
common border gateway. The **import list** is what a network accepts
from the peer as sources and as routes. The **export list** is what it
opens of its own. Export is closed by default: a peering record with no
export list lets the peer reach nothing.

![A packet crossing a border gateway between two networks](figures/ch12-peering.svg)

*Figure 12.10. Peering between networks X and Y through one border
gateway.*

**Worked example.** The pair of the bvpc vectors:

```text
peering.hex, signed by X's owner
 1  network  115b8aad...        (X)
 2  peer     d67f7af0...        (Y)
 3  import   2001:db8:b::/48 max 64
 4  borders  02466d7f...
 7  export   2001:db8:a::/48 max 64

peering-far.hex, signed by Y's owner
 1  network  d67f7af0...        (Y)
 2  peer     115b8aad...        (X)
 3  import   2001:db8:a::/48 max 64
 4  borders  02466d7f...
 7  export   2001:db8:b::/48 max 56
```

Both name border `02466d7f...`. X imports Y's `2001:db8:b::/48` and
opens its own `2001:db8:a::/48`; Y does the mirror. The vectors also
carry `peering-closed.hex`, Y's record at sequence 2 with no export
list: once it is in force, members of X can reach nothing in Y.

The border gateway holds a border grant (role 2) in each network and
runs a block for each. In each network it publishes a route record for
the peer's prefixes with authority kind 4, whose evidence is the peer's
TopicID. In the vectors, `route-peering.hex` is the border's route in X
for `2001:db8:b::/48`.

A packet crossing from X to Y, after its batch was checked and opened
in X:

| Step | Check | Counted as |
|---|---|---|
| 1 | the destination is inside an import list X holds | `in_not_ours` |
| 2 | both records are held and live, and name this gateway; border grants are live in both | `cross_no_peering` |
| 3 | the imports clash with no granted prefix and no other import | `cross_clash` |
| 4 | the source is inside X's grant to the batch's signer, and inside what Y imports from X | `cross_source` |
| 5 | the hop limit is above 1 | `cross_hop_limit` |
| 6 | the packet is within Y's size limit | `cross_too_big` |
| 7 | the destination is not something Y itself imports from any peer | `cross_transit` |
| 8 | the destination is inside the export list of Y's record about X | `cross_not_exported` |
| 9 | a gateway of Y for the destination is up | `cross_no_path` |

Then the border signs again. The packet leaves in a new batch on the
border's own stamp in Y.

Four properties make this unlike a BGP interconnect:

- **Not transitive.** Step 7 means a border never passes a destination
  that the far network itself imports from a third. Networks X and Z
  that both peer with Y do not thereby reach each other. There is no
  equivalent of a transit AS between virtual networks.
- **No translation.** A peering whose imports overlap a granted prefix
  or another import is simply not acted on. Plan addresses so that
  peers do not clash.
- **Unicast only.** Topic traffic never crosses.
- **The proof changes hands.** A member of Y sees the border's
  signature, not the original sender's. The border answers for what it
  passes.

> **Privacy and provenance.** At a border the first sender's proof ends.
> Y's members can prove that Y's border, which their owner granted,
> passed a packet, and the border's operator can prove from its own
> records which member of X signed the batch it came in. End-to-end
> provenance across a peering is therefore two signed hops joined by
> the border's records, not one signature.

## 12.9 Stock routers

A site rarely consists of a gateway alone. Behind it are ordinary
routers, and they can enforce the owner's grants with tools they
already have.

![Grants exported as assertions to a validator cache and a site router](figures/ch12-stock-routers.svg)

*Figure 12.11. Grants enforced by an ordinary router.*

| Part | What it does |
|---|---|
| Assertion export | writes one RFC 8416 assertion for each prefix of each grant in force that carries an AS number |
| A validator cache | one per network, serves the file to routers over the RPKI to Router protocol (RFC 8210) |
| The site router | speaks external BGP with each gateway, each in its own private AS; applies origin validation (RFC 6811) in the network's VRF; permits only `valid` |

RFC 8416 is the local exceptions file of RPKI validators (often called
SLURM): a way to tell a validator "treat this prefix and AS as valid
here". The export turns each grant into one such assertion. The site
router then needs no new feature. It runs origin validation as it would
against the global RPKI, in one VRF, against a cache that holds only
this network's grants.

The AS numbers are private ones, chosen by the site, one per gateway,
and entered in the grant by the owner. A withdrawn grant leaves the
router's table at the next export and cache notification. Some routers
do not re-run policy when validation state changes and need a soft
clear after each export.

### Assigned space toward an upstream

A gateway whose host also speaks BGP to an ordinary upstream may
announce globally assigned space. Neither the gateway nor the records
speak BGP: a stock routing daemon does, from a prefix list built from
the records. A prefix is exported only when all of these hold:

| Rule |
|---|
| a grant of the network in force gives the prefix |
| the grant is by evidence kind 2; kinds 1 and 3 are never exported |
| the grant's AS number is the border's |
| the evidence checks now, with every validator |
| the prefix lies outside `fc00::/7`, `fe80::/10` and `ff00::/8` |
| the prefix is IPv6 |

The prefix list is rebuilt whole each time and ends by denying
everything. The view of records must be whole, from at least two hosts,
before anything is exported. Nothing learned from BGP ever becomes a
record. So the direction is strictly one way: signed records constrain
BGP, and BGP cannot inject anything into the network.

## 12.10 The Internet mark and borders

Members reach addresses outside the network through a **default route
record**, and only a gateway the owner has marked may publish one.

![A marked border between members and the Internet](figures/ch12-internet-border.svg)

*Figure 12.12. A border to the Internet.*

| Rule | Effect |
|---|---|
| Grant key 11 marks the member's gateway; only the owner sets it | the right to carry Internet traffic is granted, not claimed |
| Only a marked gateway may publish `::/0`, beside its own prefixes | a stranger cannot announce a default route |
| A default by peering is refused | a peer cannot become your Internet exit |
| "Outside" is read against the space the network record declares | see below |
| A network that declares no space has no Internet border | the owner must draw the line first |
| Several marked borders are allowed | failover; members choose by preference, then by flow |
| A member accepts a source outside the network only on a link, only from a marked border | never from the topic |
| A marked border signs for outside sources only toward a unicast address inside the declared space | it is not a relay for anything else |

**What "outside" means.** An address is outside the network when it is
outside the space the network record declares (key 10), held by no
grant in force, and imported by no peering. The middle case matters: an
address inside the declared space with no live grant has no path, and
is never sent to `::/0`. Without this rule, a member whose grant lapsed
would have its traffic silently leave through the Internet border. With
it, a lapsed grant is a black hole that is easy to see (`out_no_path`
or no route at all) and not a leak.

The grant vectors show the mark. `grant-internet.hex` is a grant with
the prefixes of section 12.4 and key 11 set to 1. `grant-border.hex` is a role 2
grant, for a border between peered networks, with no mark. The two
roles are separate, and one does not imply the other.

The mark is revoked like any grant: once the withdrawal reaches a
member's records, that member removes `::/0` toward the border. A
border whose grant is by evidence kind 2 or 3 also loses the mark when
its evidence fails.

> **Privacy and provenance.** For a packet that came from the Internet,
> the border's stamp and signature answer, and nothing proves who first
> sent it. Accountability stops at the border, in both directions: a
> member's packet leaves the border as plain IPv6. The gain inside is
> narrower and still real. Every member knows which gateway let an
> outside packet in, and that the owner allowed that gateway to do so.

## 12.11 A shared gateway

One gateway process may serve networks of different owners. Each owner
grants the operator's gateway key in its own network. Each network then
has its own table, device, records, verifier, record of stamps used and
counters, with bounds per network on queues, concurrent checks and
stamps per second. A tenant that fails stops alone.

This is the managed PE of a provider VPN, with one change in who holds
authority. The operator runs the box, and each owner decides what the
box may do in its network, by a grant it can withdraw without asking
the operator.

## Summary

| Idea | What to remember |
|---|---|
| The network | named by a topic; its TopicID is in every batch and record; the topic's proven owner is the root of trust |
| Five records | network, grant and peering signed by the owner; route by its gateway; transit by its station |
| Every record | deterministic CBOR in a signed envelope, on a carrier that spends a stamp; checked from block headers |
| The grant | key, prefixes with maximum lengths, role, site; never a default, never shorter than /16 (IPv6) or /8 (IPv4) |
| The route | prefixes inside the grant, with locators, preference and site |
| Forwarding state | routes and source filters both come from the records; no routing protocol between gateways |
| Evidence | kind 1 the owner's word; kind 2 a binding under an RPKI Signed Checklist; kind 3 origin validation |
| Lookup | hosts can withhold, never forge; ask several, hear the topic, take the highest sequence |
| Revocation | a higher sequence with a past expiry; worst case bounded by the old expiry |
| Peering | two records, import and export lists, a border that signs again; not transitive; export closed by default |
| Stock routers | grants exported as RFC 8416 assertions, served over RFC 8210, enforced by origin validation |
| Internet border | grant key 11; only a marked gateway may publish `::/0`; outside is read against the declared space |

## Review questions

1. What does a station need in order to check that a grant belongs to a
   network, and what does it not need?
2. A grant gives `2001:db8:a::/48` with maximum length 56. Its gateway
   publishes a route for `2001:db8:a:1::/64`. Which check refuses the
   route, and under what name?
3. Why is a grant of `::/0` refused even when the owner signs it?
4. An overlay host keeps answering with sequence 3 of a grant after the
   owner published a withdrawal at sequence 4. What can the host
   achieve, and what limits it?
5. A route record carries a locator with key 7 set. What does that key
   hold, and what must be true before a gateway uses the locator?
6. Networks X and Y peer, and Y and Z peer. A member of X sends to an
   address in Z. Where is the packet dropped, and under which counter?
7. Y's peering record about X has no export list. What can members of
   X reach in Y?
8. A member's grant lapses. Its addresses are inside the network's
   declared space. Do packets for them go to the Internet border?
9. What does evidence kind 2 prove that kind 3 does not?
10. A site router enforces grants through RFC 8416 assertions. When
    does a withdrawn grant leave the router's table?

### Answers

1. Block headers, the record on its carrier with the stamp proof, and
   the ownership proof of the network's data topic. It needs no
   registry, no resolver and no trust in the host that served the
   record.
2. Step 9 of the record checks, `no_authority`: the route lies inside
   the grant's prefix but is longer than the maximum length of 56.
3. The prefix floor: a grant never holds a default route or a prefix
   shorter than /16 for IPv6. A reader must refuse it whoever signed,
   so one mistaken or coerced signature cannot claim all address space.
4. It can withhold the withdrawal from clients that ask only it. A
   gateway also asks other hosts and hears the control topic, and takes
   the highest sequence. At worst the old grant stays in force at that
   gateway until its own expiry. The host cannot forge a newer record.
5. The 33-byte key of a transit station through which the gateway can
   be reached. The reading gateway's own configuration must name that
   station and its transit topic.
6. At the X to Y border, step 7, `cross_transit`: the destination is
   something Y itself imports from a peer. Peering is not transitive.
   (If X does not import Z's prefix from Y at all, it is dropped even
   earlier, in X.)
7. Nothing. Export is closed by default; absent opens nothing.
8. No. An address inside the declared space with no live grant has no
   path and is never sent to `::/0`.
9. That the holder of the address resources signed for this exact
   gateway key, through an RPKI Signed Checklist over the binding. Kind
   3 shows only that a ROA authorizes the AS number to originate the
   prefix.
10. At the next assertion export and cache notification. Routers that
    do not re-run policy on a validation change need a soft clear.

## Specifications

| Document | Used for |
|---|---|
| BRC draft, Virtual network records (document F of the set) | the whole chapter |
| BRC draft, IP over BEEF (document E) | the envelope, the static table, forwarding and the border roles (chapter 10) |
| BRC draft, Internet Postage (document A) | the carrier and the stamp of a record (chapter 8) |
| BRC draft, Certified addresses (document C) | prefix derivation (chapter 9) |
| BRC-42, BRC-43 | the signing key |
| BRC-223 | interest in the control topic (chapter 7) |
| RFC 8949 | deterministic CBOR |
| RFC 6811, RFC 8210, RFC 8416 | origin validation, the RPKI to Router protocol, local assertions |
| RFC 9323 | the RPKI Signed Checklist |
| RFC 9234 | the customer and peer relations of a transit record |

The draft is in the [docs directory](../) of this repository. The
records, their checks, the lookup service and a command line are
implemented in [bvpc](https://github.com/lightwebinc/bvpc), whose
`vrec/testdata` holds the record vectors quoted in this chapter; they
come from a generator that shares no code with the package.
`tools/examples-ch10-12` decodes them (`--bvpc`). The gateway that acts
on the records is bgateway.
