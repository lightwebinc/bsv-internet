# Chapter 3: Addressing scopes

**In this chapter** you will learn to:

- tell an underlay scope, enforced by routers, from an overlay scope,
  enforced by keys and signed records
- say how a topic names a virtual network, and what makes a topic's
  name provable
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

**Underlay scopes** belong to the IP network. A unicast address reaches
as far as its prefix is routed. On the multicast network a router
decides how far a group reaches by the scope nibble in the address and
by where its scope boundaries are configured.

**Overlay scopes** are sets of keys. Who is inside is decided by a
signature: a member holds a grant, two gateways of a link hold each
other's one-time keys, a topic reaches whoever asked for it. No router
configuration defines them and none can widen them.

This chapter is about the overlay scopes. Section 3.2 recalls the little
of the underlay that the rest of the guide uses.

## 3.2 The underlay, in one table

The multicast network's addressing is taught in the multicast guide,
[Chapter 2, *Addressing scopes*](https://github.com/lightwebinc/bsv-multicast/blob/main/docs/guide/02-addressing-scopes.md). Three
facts from it are enough here.

| Fact | Detail |
|---|---|
| A group | has the form `FF0X::B:idx`: a scope nibble `X` (link, site, organization or global), the group ID `0x000B`, and a 16-bit index |
| A topic picks its group | by arithmetic on its TopicID: many topics share one group, and only an edge sorts them apart |
| A join names a shard | joining a group tells the network which shard a host wants, not which topic |

The example network of this guide is named `tm_example_network`. Its
TopicID begins `a9f13453`. At the example site, which runs 4 shard bits,
its batches travel on the group `FF05::B:100A`.

A gateway link uses none of this. It is a TCP stream to a **locator**
(Section 3.5).

## 3.3 Topic identifiers and names

A virtual network is named by a **topic**.

| Identifier | Form | Names |
|---|---|---|
| Topic name | UTF-8 text, for example `tm_example_network` | what people and configuration use |
| TopicID | SHA-256 of the name, 32 bytes | what interest messages and batch records carry |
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

## 3.4 Certified addresses and derived prefixes

![Anatomy of a certified address](figures/fig-03-certified-address.svg)

*Figure 3-2. The prefix says where and is proven by a grant. The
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
headers, recomputes the hash. Chapter 5, *Certified addresses*, walks the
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

## 3.5 Grants, routes and the Internet mark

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

## 3.6 Documentation ranges used in this guide

Every example in this guide uses addresses reserved for documentation.

| Kind | Range |
|---|---|
| IPv6 unicast | `2001:db8::/32` |
| IPv4 unicast | `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24` |
| AS numbers | 64496 to 64511 |
| Inner prefixes | `fd00::/8` values derived from example names |

## 3.7 "I see this address: what is it?"

| You see | It is | Who can prove it | How far it travels |
|---|---|---|---|
| a 32-byte TopicID | a topic, or a virtual network | for a provable topic, its owner, from a mined sheet | everywhere the topic is carried |
| `tm_pt_<txid>_<n>` | a provable topic's name | its owner, by an ownership proof | it is a name, not a route |
| `fdxx:xxxx:xxxx::/48` | perhaps a network's derived prefix | anyone, by hashing the network's name and comparing | inside the virtual network only; it is unique local space |
| a /64 inside a network | a member's granted prefix | the owner's signed grant | wherever the network's gateways are |
| an address whose owner hands you a certificate | a certified address | you, from the certificate, the key and your headers | as far as its prefix is routed |
| `::/0` in a route record | an Internet border | the owner's Internet mark in that gateway's grant | members use it only for destinations outside the network |
| a locator (address, port, priority, weight) | where to open a link to a gateway | the gateway signed the route record that holds it | the underlay |
| a 33-byte key | a station's identity | whoever holds the private key, by signing | everywhere; it is the one identifier that never changes with location |

A multicast group address, or a datagram of topic interest, is read with
the same table in the multicast guide.

## Summary

| Identifier | Size | Names | Scope set by |
|---|---|---|---|
| TopicID | 32 bytes | a virtual network | who holds a grant; who asked for the topic |
| Provable topic name | text | a topic with a provable owner | a mined sheet |
| Certified address | 16 bytes | an interface of one key | its prefix |
| Derived prefix | /48 | a network, from its name | the network's members |
| Grant prefix | /16 or longer (IPv6) | what a member may use | the owner's signature |
| Identity key | 33 bytes | a station | none: it is location independent |
| Locator | address, port, priority, weight | where a gateway is reached | the underlay's routing |

## Review questions

1. What decides who is inside an overlay scope, and what cannot widen
   it?
2. Why does a plain topic name prove nothing about its owner, and what
   does a provable topic add?
3. Where does the identifier of a virtual network appear?
4. What is the derived prefix of a network whose TopicID begins
   `0x0123456789AB`?
5. An owner wants to grant a member `2001:db8::/15`. What happens? What
   about `::/0`?
6. Which bits of a certified address does the certificate prove, and
   which does a grant prove?
7. A network's inner prefix is unique local space. Can its gateways'
   locators be global unicast addresses?
8. Which identifier of a station stays the same when it moves to another
   provider?

### Answers

1. A signature: a grant, the one-time keys of a link, or having asked
   for a topic. No router configuration defines or widens it.
2. Any name hashes to a TopicID, with no registration. A provable topic
   is named from a mined sheet, `tm_pt_<txid>_<n>`, and its owner is
   whoever can show an ownership proof on a stamp of that sheet.
3. In the network field of every batch record, in every grant and route
   record, and, for a derived prefix, in the network's own /48.
4. `fd01:2345:6789::/48`.
5. Both are refused, by the writer and by every reader: an IPv6 grant is
   never shorter than /16 and never a default route. The owner grants the
   two /16s instead. A default route lives only in the route record of a
   gateway whose grant carries the Internet mark.
6. The certificate proves the interface identifier, the last 64 bits. A
   grant (or an ordinary assignment) proves the right to the /64 prefix.
7. Yes. Inner addresses and locators never mix: the packets' addresses
   are inside the batch, the locators are underlay addresses.
8. Its identity key. Locators and prefixes can change.

## Specifications

- [Internet Postage](../brc-tbd-internet-postage.md), section 7.3:
  provable topics
- [Certified Addresses on BSV](../brc-tbd-certified-addresses.md),
  sections 3.5 and 3.6
- [Virtual Networks](../brc-tbd-virtual-networks.md), sections 3.2, 3.3,
  3.6 and 11
- [IP over BEEF](../brc-tbd-ip-over-beef.md), section 6.5
- BRC-129 (group addressing) and BRC-149 (TopicID), in
  [bsv-multicast](https://github.com/lightwebinc/bsv-multicast/tree/main/docs),
  for Section 3.2 only
- RFC 3972, RFC 4193, RFC 4291
