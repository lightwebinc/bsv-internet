# Chapter 3: Addressing scopes

**In this chapter** you will learn to:

- read any multicast group address in the system and say which scope,
  plane and shard it names
- compute the group for a transaction or a topic by hand
- explain why source-specific joins use the same addresses as any-source
  joins here
- read a certified address and a derived network prefix
- say what a grant may and may not cover
- tell, for any address or identifier you meet, who can prove it and how
  far it travels

## 3.1 Two families of scope

![Addressing scopes](figures/fig-03-scopes.svg)

*Figure 3-1. Underlay scopes are enforced by routers. Overlay scopes are
enforced by keys and signed records.*

Every identifier in the system answers two questions: *what does it
name?* and *how far does it reach?* There are two families.

**Underlay scopes** are the IPv6 multicast scopes you know. A router
decides how far a group reaches by the scope nibble in the address and by
where its scope boundaries are configured.

**Overlay scopes** are sets of keys. Who is inside is decided by a
signature: a member holds a grant, two gateways of a link hold each
other's one-time keys, a topic reaches whoever asked for it. No router
configuration defines them and none can widen them.

The rest of the chapter takes the identifiers one at a time, underlay
first.

## 3.2 The multicast group address

![Anatomy of a multicast group address](figures/fig-03-group-address.svg)

*Figure 3-2. Sixteen bytes: scope in byte 1, the group ID in bytes 12 and
13, the index in bytes 14 and 15.*

Every group in the system has the form `FF0X::B:idx`.

| Bytes | Field | Value |
|---|---|---|
| 0 | multicast | `FF` |
| 1, high nibble | flags | `0`, always |
| 1, low nibble | scope | `2` link, `5` site, `8` organization, `E` global |
| 2 to 11 | | zero |
| 12 to 13 | group ID | `0x000B`, the group ID registered with IANA for Bitcoin |
| 14 to 15 | index | 16 bits: which group within the block |

The flags nibble is `0` because the group ID is an IANA assignment, and
RFC 3307 requires such addresses to be permanent (T = 0) and not
prefix-based (P = 0). This has one consequence that surprises engineers
who know the `FF3x::/32` source-specific range: **this system does not
use it.** Section 3.5 explains what it does instead.

### Scope

| Scope | Prefix | Reach | Use |
|---|---|---|---|
| Link | `FF02` | one segment; no router forwards it | bench and lab work |
| Site | `FF05` | one site, bounded where the operator sets the site boundary | the usual scope inside one deployment |
| Organization | `FF08` | the sites of one operator | discovery and announcement groups across an operator's sites |
| Global | `FF0E` | across domains | delivery between operators, with source-specific joins only |

Any-source multicast is not carried between domains (RFC 8815), so a
global-scope group is always joined for a named source.

A deployment may run a different group ID for a private or test fabric.
Two fabrics with different group IDs share no group address at all.

## 3.3 The index: planes, shards and services

![The 16-bit index space](figures/fig-03-index-space.svg)

*Figure 3-3. The first hex digit of the index names the plane.*

The 16-bit index is split by its high nibble.

| Index range | What lives there | Shard key |
|---|---|---|
| `0x0000` to `0x0FFF` | plane 0, **transactions** | the transaction ID |
| `0x1000` upward | plane 1, **BEEF objects**; may widen as far as `0x8FFF` | the TopicID |
| up to `0xEFFF` | reserved for later planes, allocated from `0xE000` downward | |
| `0xF000` to `0xF7FF` | reserved; never joined, never sent to | |
| `0xF800` to `0xFFFF` | **network service groups** | fixed indices |

### How an object picks its group

One rule serves every plane: take the first four bytes of the object's
32-byte shard key as a big-endian number, keep the top `shard_bits` bits,
and add the plane's base.

```text
shard index = uint32(key[0:4]) >> (32 - shard_bits)
index       = plane base + shard index        (plane base = plane << 12)
```

`shard_bits` is a setting of the plane. The transaction plane is limited
to 12 (up to 4,096 groups), so its index never leaves the low 12 bits. An
object plane may be given up to 15 (up to 32,768 groups), and then takes
more than one `0x1000` block (BRC-148, wide planes). With `shard_bits` 0 a
plane is a single group. Raising it by one splits every group in two, and
each object lands in a predictable half.

The reference daemons accept a narrower range than the specification
allows: 1 to 12 on the transaction plane and 0 to 12 on the BEEF plane.

**Worked example: a topic.** A network's data topic is named
`tm_example_network`.

```text
TopicID      = SHA-256("tm_example_network")
             = a9f13453 3e6539e6 e34f24f4 f84dd4a5 1d1f9099 b7887884 f2f6c328 c2a9d577
first 4 bytes = 0xA9F13453
shard_bits 12: 0xA9F13453 >> 20 = 0xA9F
index        = 0x1000 + 0xA9F = 0x1A9F
site group   = FF05::B:1A9F
```

This example uses 12 shard bits to show a full index. The site that the
later chapters build runs 4 shard bits, where the same topic lands on
`FF05::B:100A` (`0xA9F13453 >> 28 = 0xA`).

**Worked example: a transaction** whose ID begins `3C5A 91E0`, on a
transaction plane with `shard_bits` 8:

```text
0x3C5A91E0 >> 24 = 0x3C
index      = 0x0000 + 0x3C = 0x003C
site group = FF05::B:3C
```

A receiver that wants half of all transactions joins the groups whose
index has a given top bit; one that wants one topic joins one group.

> **Privacy and provenance.** Joining a group tells the network which
> shard a host wants, not which topic. Many topics hash into one group,
> and only the edge that serves a consumer learns the exact topics, from
> its interest messages (Chapter 7, *Topic interest*).

### Network service groups

| Index | Group (site scope) | Carries |
|---|---|---|
| `0xFFFA` | `FF05::<gid>:FFFA` | block headers re-sent by a listener for local consumers; off by default, and its scope and group ID may be set apart from the fabric's |
| `0xFFFB` | `FF05::B:FFFB` | subtree data |
| `0xFFFC` | `FF05::B:FFFC` | subtree group announcements |
| `0xFFFD` | `FF05::B:FFFD` | the beacon: retry endpoints announce themselves; shard manifests |
| `0xFFFE` | `FF0E::B:FFFE` when global | block broadcast: block announcements and other data every participant wants |
| `0xFFFF` | | reserved |

The same indices exist at organization (`FF08`) and global (`FF0E`)
scope. Chapter 5, *Block, subtree, header, manifest and bundle frames*,
describes what travels on each.

Two more index values, `0xFFF8` and `0xFFF9`, appear in code and traces
but **never in an address**. They are inputs to a flow key, so that frame
kinds that share the block broadcast group still get separate sequence
numbers.

## 3.4 Ports as a scope

A group address says which shard; a UDP or TCP port says which class of
object and which side of the fabric. Ports are part of the addressing
plan.

| Port | Transport | What |
|---|---|---|
| 9001 | UDP | multicast frames on every group (default) |
| 9300 | UDP | NACKs to a retry endpoint (default; each endpoint announces its own) |
| 8725 | UDP, TCP | submit transactions to a proxy; also a consumer's transaction lane |
| 8726 | TCP | submit subtrees (privileged) |
| 8727 | TCP | submit blocks (privileged) |
| 8728 | TCP | submit BEEF objects (optional lane of its own; 8725 also takes them) |
| 8729 | UDP | topic interest, the same at every hop |
| 9143, 9144 | TCP | a consumer's subtree and block lanes: the edge dials in |
| 9171, 9172 | TCP | a consumer's BEEF delivery lane and header lane |
| (none) | TCP | a gateway link: no port is claimed; each route record's locator carries its own |

A **lane** is one TCP stream that carries one class of object in one
grammar. The rule to remember: numbers in the 872x block face the fabric
(you submit to them); numbers in the 9xxx decades exist only at a
consumer (the edge dials them). Chapter 16, *Joining the b-stack*, lists
each component's ports.

## 3.5 Source-specific groups on `FF0X::B`

Between domains, and by default in deployments, receivers join a group
for a **named source**: an `(S,G)` join with MLDv2, which builds a
source tree with no rendezvous point.

Most texts tie source-specific multicast to the range `FF3x::/32`. That
range cannot be used here: an IANA-assigned group ID must sit in an
address with flags `0`. RFC 4604 allows the other way round: routers may
apply source-specific semantics to any range they are configured to. So:

| Point | Rule |
|---|---|
| The address | the same `FF0X::B:idx` in both modes |
| The receiver | joins `(S,G)` with `MCAST_JOIN_SOURCE_GROUP` (RFC 3678), one join per source and group |
| The routers | add each `FF0X::B` range in use to their SSM range, for example `FF05::B:0/112` and `FF0E::B:0/112` |
| The sender | emits from one stable unicast source address; a shared or anycast source would fail the reverse-path check |

Receivers must learn the sources before they can join. For shard groups
the sources are listed in the **shard manifest**, announced on the beacon
group. For the service groups themselves, a short bootstrap list of
sources is configured, as addresses or as DNS names.

In a single site an operator may instead run any-source joins `(*,G)` on
the same addresses. Chapter 14, *Logical design*, compares the two.

> **Privacy and provenance.** A source-specific join is the underlay's
> own small piece of provenance: a router delivers a group only from the
> source the receiver named, and drops the same group from anyone else.
> It does not prove the sender's identity, only its address, and it is
> only as good as the routers on the path. The proofs in the frames and
> objects do not depend on it.

## 3.6 Topic identifiers and names

Above the groups, the unit of addressing is the **topic**.

| Identifier | Form | Names |
|---|---|---|
| Topic name | UTF-8 text, for example `tm_example_network` | what people and configuration use |
| TopicID | SHA-256 of the name, 32 bytes | what frames, interest messages and batch records carry |
| Provable topic name | `tm_pt_<txid>_<n>` | a topic whose owner anyone can prove |

A topic needs no registration: any name hashes to a TopicID and so to a
group. That also means a plain name proves nothing about who owns it.

A **provable topic** is named from a mined sheet: the sheet's transaction
ID as 64 lowercase hex digits, an underscore, and a decimal number `n`
with no leading zero. Its owner is whoever can show an ownership proof on
a stamp of that sheet. One sheet names as many topics as its minter
wants. A reader refuses any other spelling, so every reader computes the
same TopicID.

Provable topics matter to addressing because **a virtual network is named
by one**. The TopicID of a network's data topic is the network's
identifier everywhere: in the network field of every batch record, in
every grant and route record, and, as the next section shows, in the
network's own prefix.

## 3.7 Certified addresses and derived prefixes

![Anatomy of a certified address](figures/fig-03-certified-address.svg)

*Figure 3-4. The prefix says where and is proven by a grant. The
interface identifier says who and is proven by a certificate.*

### The interface identifier

A certified address keeps the layout of Cryptographically Generated
Addresses (RFC 3972). Its last 64 bits are a hash:

```text
Hash1        = first 64 bits of
               SHA-256(modifier | block header | prefix | collision count | transaction)
interface id = Hash1, with its first three bits set to sec
               and the u and g bits (0x02 and 0x01 of the first byte) cleared
address      = prefix | interface id
```

| Input | What it is |
|---|---|
| Modifier | 16 random bytes; one registration commits to 1 to 32 of them, so one registration gives up to 32 addresses per collision count |
| Block header | the 80-byte header of the block that mined the registration |
| Prefix | the /64 the address sits in |
| Collision count | 0, 1 or 2; raised when duplicate address detection finds the address in use |
| Transaction | the registering transaction itself |
| sec | 0 to 7: how much proof of work the block carried; a checker reads it from the address and demands that much work of the header |

A checker that is handed the certificate and the key, and that holds
headers, recomputes the hash. Chapter 9, *Certified addresses*, walks the
checks in order.

### The derived prefix

A network's inner prefix may be computed from its name:

```text
prefix = fd | first 40 bits of the network's TopicID        -> a /48
```

This is exactly the unique local address layout of RFC 4193, with the
TopicID's leading bits as the Global ID. For the example network above:

```text
TopicID = a9f13453 3e...
prefix  = fda9:f134:533e::/48
```

The owner then grants /64s out of that /48 to its members. Nothing is
configured and nothing can collide with another network unless two
network names collide in 40 bits of SHA-256. And because the network's
name is a provable topic, **a rule on the /48 is a rule on the key that
owns the network**.

A network may also use assigned space: an operator's own allocation.
Certified addresses work in either, since they prove only the last 64
bits.

> **Privacy and provenance.** All addresses of one registration share a
> transaction and a key, so they can be linked to each other. A station
> that wants unlinked addresses registers again under another identity.
> A new modifier gives a new address, which helps against casual
> tracking but not against a checker who has seen the certificates.

## 3.8 Grants, routes and the Internet mark

Inside a virtual network, the right to an address is a **member grant**
from the owner, and the location of an address is a **route record** from
a gateway.

| Record | Holds prefixes that | Limits |
|---|---|---|
| Member grant | a member key may send from and receive for | 1 to 64 prefixes, each with a maximum length. Never a default route. Never shorter than **/16 for IPv6** or **/8 for IPv4**. A wider allocation is granted as its parts |
| Route record | live at this gateway, with its locators | each must sit inside a live grant of that gateway |
| Network record | the owner declares as the network's space | never `::/0`; routes held by grant must lie inside it |
| Peering record | are accepted from the peer (import) and opened to it (export) | each with a maximum length |

The floor on grants closes a hole a network engineer will recognize: two
halves, `::/1` and `8000::/1`, would otherwise cover everything without
being a default route.

A **default route** exists in exactly one place. The owner may set the
**Internet mark** in a member's grant. Only a gateway whose live grant
carries the mark may publish `::/0` in its route record, and members use
it only for destinations outside the network's declared space. A default
is never accepted through peering.

A **locator** is the underlay address at which a gateway is reached: a
family, an address, a port, a priority (lower first) and a weight, in the
manner of a DNS SRV record. Inner addresses (the packets') and outer
addresses (the locators') never mix: the inner prefix can be unique local
space while the locators are global unicast.

## 3.9 Documentation ranges used in this guide

Every example in this guide uses addresses reserved for documentation.

| Kind | Range |
|---|---|
| IPv6 unicast | `2001:db8::/32` |
| IPv4 unicast | `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24` |
| AS numbers | 64496 to 64511 |
| Inner prefixes | `fd00::/8` values derived from example names |
| Multicast | the real `FF0X::B` block, since the scheme is the subject |

## 3.10 "I see this address: what is it?"

| You see | It is | Who can prove it | How far it travels |
|---|---|---|---|
| `FF05::B:0` to `FF05::B:FFF` | a transaction shard group | no one: it is arithmetic on a transaction ID | one site |
| `FF05::B:1000` upward (to `8FFF` when widened) | a BEEF object shard group | no one: arithmetic on a TopicID | one site |
| `FF0E::B:idx` with a source | the same groups between domains, joined `(S,G)` | the routers enforce the source address, nothing more | across domains |
| `FF0X::B:FFFA` to `FFFE` | a network service group | as above | per its scope nibble |
| a UDP datagram to port 8729 | a topic interest message | in signed mode, the sender's key signs it | one hop, toward the edge |
| a 32-byte TopicID | a topic, or a virtual network | for a provable topic, its owner, from a mined sheet | everywhere the topic is carried |
| `tm_pt_<txid>_<n>` | a provable topic's name | its owner, by an ownership proof | it is a name, not a route |
| `fdxx:xxxx:xxxx::/48` | perhaps a network's derived prefix | anyone, by hashing the network's name and comparing | inside the virtual network only; it is unique local space |
| a /64 inside a network | a member's granted prefix | the owner's signed grant | wherever the network's gateways are |
| an address whose owner hands you a certificate | a certified address | you, from the certificate, the key and your headers | as far as its prefix is routed |
| `::/0` in a route record | an Internet border | the owner's Internet mark in that gateway's grant | members use it only for destinations outside the network |
| a locator (address, port, priority, weight) | where to open a link to a gateway | the gateway signed the route record that holds it | the underlay |
| a 33-byte key | a station's identity | whoever holds the private key, by signing | everywhere; it is the one identifier that never changes with location |

## Summary

| Identifier | Size | Names | Scope set by |
|---|---|---|---|
| Group address `FF0X::B:idx` | 16 bytes | one shard, or one service | routers, by the scope nibble |
| Index | 16 bits | plane (4 bits) and shard | `shard_bits` of the plane |
| `(S,G)` | two addresses | one group from one source | the receiver's join; routers' SSM range |
| Port | 16 bits | class of object and side of the fabric | convention; locators carry their own |
| TopicID | 32 bytes | a topic or a network | who asked for it; who holds a grant |
| Certified address | 16 bytes | an interface of one key | its prefix |
| Derived prefix | /48 | a network, from its name | the network's members |
| Grant prefix | /16 or longer (IPv6) | what a member may use | the owner's signature |
| Identity key | 33 bytes | a station | none: it is location independent |

## Review questions

1. Decode `FF0E::B:FFFD`.
2. A BEEF plane runs `shard_bits` 10. A TopicID begins `0x5C3F0A11`.
   What is the index, and the site-scope group?
3. Why are source-specific groups not in `FF3x::/32` here, and what must
   routers be configured to do instead?
4. A host joins `FF05::B:1A9F`. Which topics has it revealed to the
   network?
5. What is the derived prefix of a network whose TopicID begins
   `0x0123456789AB`?
6. An owner wants to grant a member `2001:db8::/15`. What happens? What
   about `::/0`?
7. Which bits of a certified address does the certificate prove, and
   which does a grant prove?
8. You capture TCP traffic to port 9143 on a consumer's host. Which side
   opened the connection, and what does it carry?
9. Which identifier of a station stays the same when it moves to another
   provider?

### Answers

1. Multicast, flags 0, global scope, group ID `0x000B`, index `0xFFFD`:
   the beacon group at global scope.
2. `0x5C3F0A11 >> 22 = 0x170`. Index `0x1000 + 0x170 = 0x1170`; group
   `FF05::B:1170`.
3. The group ID is an IANA assignment, which RFC 3307 requires to use
   flags 0, so the address stays `FF0X::B`. Routers add each `FF0X::B`
   range in use to their SSM range (RFC 4604) and receivers join `(S,G)`.
4. None exactly: only that it wants shard `0xA9F` of the BEEF plane,
   which many topics share.
5. `fd01:2345:6789::/48`.
6. Both are refused, by the writer and by every reader: an IPv6 grant is
   never shorter than /16 and never a default route. The owner grants the
   two /16s instead. A default route lives only in the route record of a
   gateway whose grant carries the Internet mark.
7. The certificate proves the interface identifier, the last 64 bits. A
   grant (or an ordinary assignment) proves the right to the /64 prefix.
8. The edge dialed in; the consumer listens. It is the consumer's subtree
   lane.
9. Its identity key. Locators, prefixes and group memberships can all
   change.

## Specifications

- BRC-129 (group addressing), BRC-148 (planes), BRC-149 (TopicID),
  BRC-223 (topic interest), BRC-126 (NACK port, beacon), BRC-139 (shard
  manifest), and `lane-numbering.md`, in
  [bsv-multicast](https://github.com/lightwebinc/bsv-multicast/tree/main/docs)
- [Internet Postage](../brc-tbd-internet-postage.md), section 7.3:
  provable topics
- [Certified Addresses on BSV](../brc-tbd-certified-addresses.md),
  sections 3.5 and 3.6
- [Virtual Networks](../brc-tbd-virtual-networks.md), sections 3.2, 3.3,
  3.6 and 11
- [IP over BEEF](../brc-tbd-ip-over-beef.md), section 6.5
- RFC 3307, RFC 3678, RFC 3972, RFC 4193, RFC 4291, RFC 4604, RFC 4607,
  RFC 7346, RFC 8815
