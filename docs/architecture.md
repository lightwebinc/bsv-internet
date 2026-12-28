# Architecture of BEEF over IP

> **Status:** informational, draft, unpublished. This is not a specification. It
> explains how the six specifications fit together. Where it and a
> specification differ, the specification is right. The short overview is
> [DESIGN.md](../DESIGN.md).

## Contents

1. The layers
2. The transactions and what each roots
3. What a station verifies from headers alone
4. Addresses
5. Tenancy
6. Unicast and one-to-many
7. Routing
8. More than one path
9. The virtual network
10. The channel
11. Security
12. Where it runs
13. Registries and authorities
14. The seams fixed in the formats
15. Beyond the last gateway

## 1. The layers

![The layers](guide/figures/fig-02-layers.svg)

| Layer | What it does | Document |
|---|---|---|
| Chain | mined transactions and the block headers that prove them | BSV |
| Accountability | a stamp from a mined sheet, used by a signed carrier | A |
| Transport | carriers between two stations over a unicast link, or on a multicast topic | T |
| Identity | a certified address, and the prefix that follows from a network's name | C |
| Packets | IP packets in a sealed batch inside a carrier, checked in a fixed order | E |
| Payment | carrying metered and paid over a channel | D |
| Networks | grants, routes, peering, transit and Internet borders | F |

Interest (who asks for a topic) is BRC-223. The multicast fabric that moves
numbered, loss-free objects to many receivers is the bsv-multicast set
(BRC-129 to 135, 139, 142 to 144, 148, 149).

Each layer uses only the ones below it. A station that does not carry IP can
still use A and T to show it answers for any object it sends.

## 2. The transactions and what each roots

![A sheet](guide/figures/fig-02-sheet.svg)

Mined transactions root a station, and nothing else does.

| Transaction | Mined | What it roots | Document |
|---|---|---|---|
| Sheet | yes | its stamps, and the names of the topics (networks) named from it | A, F |
| Registration | yes, as an output of any mined transaction; the first implementation mines it in a transaction of its own | a certified address under a key, at a /64 prefix | C |
| Funding transaction | yes, the payer's own | the deposit of a prepaid channel; a channel settled both ways (`net-settle`) holds no deposit | D |
| Settlement | yes | a spendable PushDrop token (BRC-48) in output 0, holding the 104-byte settlement record; the next settlement spends it | D |
| Carrier | no, by default | nothing: it spends a stamp and is checked against the sheet. Lock time exactly 4102444800, sequence 0, so no miner will take it | A |

A stamp is by default paid to oneself and can be taken back. The carrier
shows the stamp was spent on this object by the key that answers for it;
the value stays the sender's (document A).

## 3. What a station verifies from headers alone

![The life of a packet](guide/figures/fig-02-life-of-a-packet.svg)

A station keeps block headers from a local header service and asks no
server. From headers and the objects it receives it can check:

| Check | From | Document |
|---|---|---|
| the sheet is mined | the sheet's merkle path, carried with it | A, T |
| the carrier spends a stamp of that sheet and is signed by its key | the carrier itself | A |
| the stamp was not used before in this scope | its own record of stamps used | T section 5 |
| the source address is the sender's | the certificate, the registration's merkle path | C |
| the sender was granted that source | the owner's signed grant, the network's sheet | F |
| the batch opens and its packets pass in order | the batch record | E |

What headers cannot show: whether a stamp was swept after use (a door that
needs that checks for unspent stamps, document A), and anything about a
station's honesty past what it signed.

## 4. Addresses

![A certified address](guide/figures/fig-03-certified-address.svg)

There are two kinds of inner space.

| Space | Where it comes from | Who may use a /64 of it |
|---|---|---|
| Derived | version 1: `fd00::/8`, then the first 40 bits of the network's TopicID, giving a /48 in RFC 4193's unique local layout. Nothing is configured: the prefix follows from the name | the owner's signed grant (F) |
| Assigned | space a registry or upstream assigned to the owner, declared in the network record | the owner's signed grant, backed by evidence of the assignment (F 4.1) |

A certified address proves the interface identifier under a key (C). It
never proves the right to a prefix; a grant or an assignment does that.
Hosts behind a gateway use ordinary addresses in the gateway's granted /64;
a host's own certified address is used when it is itself a station or when
the network's policy asks for per-host proof.

Sites carry IPv6. An IPv4 prefix may appear in a record but carries nothing
(E); nothing certifies IPv4.

Example addresses use `2001:db8::/32` and `192.0.2.0/24`.

## 5. Tenancy

A network is a topic named from a sheet; its owner is the key that holds
the sheet. One gateway may serve several networks, each with its own table,
its own grants and its own record of stamps used. A rule on the /48 is a
rule on the key that owns the network. Members never see each other's
networks unless their owners peer them (F section 9).

## 6. Unicast and one-to-many

| Path | How a carrier crosses | Document |
|---|---|---|
| Unicast | a link between two stations: length-prefixed frames over TCP, the sheet before the first carrier that needs it | T sections 2 and 3 |
| One-to-many | a BRC-149 object on the network's topic, received by every station whose interest (BRC-223) asks for it | T section 4 |

Both paths share one verifier and one record of stamps used per scope, so a
carrier shown twice, on either path, is caught once (T section 5).

## 7. Routing

![Records to table](guide/figures/fig-08-records-to-table.svg)

| Piece | What it does | Document |
|---|---|---|
| Route record | a gateway signs the prefixes it serves and the locators it is reached at | F 3.3 |
| Interior | inside a network, route records of members with live grants fill each gateway's table | F |
| Exterior | peering records import and export prefixes between networks, by the owners' word | F 3.5, 9 |
| Prefix authority | a grant is the owner's; a prefix outside derived space needs evidence of assignment | F 4.1 |
| Internet border | a marked gateway may publish `::/0`; members send outside addresses to it | F 11 |

What stands in for the Internet's machinery: a signed record replaces an
announcement that anyone could make; the owner's grant replaces a filter
list; the record of stamps used replaces rate limits on strangers. A grant
never holds a default route, and grants have a floor on prefix length
(F).

How routes are learned at very large scale is left open on purpose.

## 8. More than one path

A route record may list several locators with priority and weight, and a
via locator through a paid transit station (F 3.6, 3.10). A dead link moves
its flows to the next path (E 6.3); liveness comes from the profile's probe
(T 3, E 3.9). Several marked borders are allowed for failover.

## 9. The virtual network

A virtual network is the network record, the grants, the route records and
the peering and transit records, all signed and all checkable from headers
(F). It spans providers: a member's gateway can sit in any cloud or site,
since nothing depends on the provider's addressing. Stock routers on a site
see only ordinary IPv6 (F 10).

## 10. The channel

Carrying is paid as it is metered (D). Two stations each meter; a contract,
by its SHA-256, is in every settlement; messages are signed inside a
BRC-103 session.

| Discipline | Deposit | Use |
|---|---|---|
| `prepay` | the payer's own funding transaction | a customer and a provider |
| `net-settle` | none; once a period the station whose debt grew more pays the difference | two stations on a link, both ways |

## 11. Security

![Provenance chain](guide/figures/fig-13-provenance-chain.svg)

| Threat | Answer | Document |
|---|---|---|
| traffic nobody answers for | refused before any work past the stamp | A, T |
| a carrier shown again | one record of stamps used per scope | T 5 |
| a forged source | refused and counted when outside its sender's grant | C, E, F |
| reading packets in transit | sealed batches; clear traffic only if owner and operator allow | E |
| unpaid carrying | metering against the contract; the payee is paid ahead | D |

Not offered: hiding traffic volume. Each document carries its own security
considerations, which govern.

## 12. Where it runs

A gateway sits at a site edge, in front of stock routers, or in a cloud
network as a member's gateway. A shared gateway may serve several sites
(F 8). Hosts need no change. A transit station carries other networks'
carriers for pay (D, E).

## 13. Registries and authorities

| Thing | Who decides |
|---|---|
| a network's name and derived /48 | the sheet's owner |
| who may use a /64 | the owner, by grant |
| assigned space | the registry that assigned it, shown as evidence |
| a certified address | the registration's key |
| frame kinds, payload types, record kinds | the specifications' assigned-number sections |

There is no central registry of networks. The lookup service (F 3.11) finds
records; it does not vouch for them.

## 14. The seams fixed in the formats

| Seam | Where |
|---|---|
| frame kind byte | T section 7 |
| payload type and seal suite numbers | E |
| record kinds, numbered CBOR keys | F 2, 13 |
| prefix derivation version | C 3.6 |
| contract version and discipline | D |

A format is frozen only with test vectors from a second, independent
generator (`vectors/`).

## 15. Beyond the last gateway

Not specified. A packet that leaves the last gateway is ordinary IP.
