# Appendix C: Glossary

> **Status:** draft, unpublished.

One definition for each term the guide uses, with the chapter that
defines it. Where a chapter and a specification differ, the
specification's meaning is given. A word with two meanings has two
entries, told apart in parentheses.

The terms of the multicast network (frames, groups, shards, repair,
listeners, proxies, topic interest) are in the glossary of the
multicast guide,
[Appendix C](https://github.com/lightwebinc/bsv-multicast/blob/main/docs/guide/appendix-c-glossary.md).
A few are kept here in one line because this guide leans on them.


## A

| Term | Meaning | Defined in |
|---|---|---|
| **Acceptance** | the registration key's signature over the outpoint of its registration | 5 |
| **Access network** | a network that connects homes and offices and buys transit | 10 |
| **Accountability** | a key with committed coin answers for every unit of traffic | 1 |
| **Assertion file** | a file of prefix and AS number pairs in the format of RFC 8416, built from grants, that a validator cache serves to a site's routers | 12 |
| **Associated data** | the fields fed to the cipher beside a sealed body, so the body opens only in the record it was sealed for: magic, publisher, network, payload type, suite, key reference | 6 |
| **Atomic BEEF** | a BEEF object that names one transaction as its subject | 4 |
| **Attachment (hand-off)** | the device or 802.1Q sub-interface where a gateway meets one virtual network's plain IPv6 | 9 |
| **Attack surface** | every place where someone outside a party's control can send it something or observe it | 14 |
| **Authority** | why a gateway may publish a route: kind 1 its grant, kind 4 a peering | 8 |
| **Autonomous system (AS)** | a network under one operator with its own routing policy | 10 |

## B

| Term | Meaning | Defined in |
|---|---|---|
| **Batch** | one signed record holding 1 to 256 inner IPv6 packets, or one control body | 2, 6 |
| **Batch record** | the ten-key CBOR map, magic `gwr` `0x02`, that a carrier holds | 6 |
| **BEEF** | a transaction packaged with the Merkle paths that prove its ancestors were mined | 2 |
| **Binding** | the owner's statement that a gateway key may use an AS number and prefixes until a time, for the holder of registry resources to sign over with an RSC | 8, 12 |
| **Block header** | the 80-byte summary of a block; the footing of every proof | 1 |
| **Border** | a gateway granted to join two networks, or a network and the Internet | 2 |
| **Border gateway** | a gateway that is a hop between networks in a role the owner granted: between two peered networks, or to the Internet | 6, 8 |
| **Border grant** | a grant with the border role, given to one gateway by each of two peered networks | 12 |
| **Border policy** | what a network accepts and announces at its edges, for unicast routes and gateways | 10 |
| **Bounded** | of an attack: it works only up to a limit the defender sets, or one that costs the attacker coin | 14 |

## C

| Term | Meaning | Defined in |
|---|---|---|
| **Canonical JSON** | the one byte form of a document that is hashed or signed: sorted keys, no whitespace, integers only | 7 |
| **Canonical signature** | one push of a strict DER signature with a low S and the byte `0x41`, nothing after it | 4 |
| **Capture** | a recording of packets taken from an interface | 15 |
| **Carrier** | a small transaction that spends one stamp, is never mined by default, and holds one signed record; a gateway's carrier holds a batch record | 1, 4, 6 |
| **Certificate** | what a registrant hands a checker to prove one certified address | 5 |
| **Certified address** | an IPv6 address whose interface identifier is a hash over its owner's mined registration | 1, 3 |
| **Chain view** | a service a component asks whether an output is still unspent | 9 |
| **Channel** | one contract between one payer and one payee, named by a random 32-byte id | 7 |
| **Checker** | whoever verifies a certified address: a router, a gateway, a host | 5 |
| **Close** | the commitment at seq `0xFFFFFFFF` that ends a channel | 7 |
| **Collision count** | 0 to 2; raised when duplicate address detection finds a certified address in use | 3 |
| **Commitment** | the payer's signature on a spend of the current leg that pays the payee a cumulative amount | 7 |
| **Commitment payload** | the 104-byte record, tag `MCH`, carried in every settlement | 7 |
| **Content network** | a network that holds services and peers widely, buying little or no transit | 10 |
| **Contract** | the canonical JSON document both parties hold before anything is metered; its SHA-256 is in every settlement | 7 |
| **Control topic** | the one topic that carries a virtual network's records (`tm_bvpc_<id>`), named in the network record | 8, 9 |
| **Counterparty** | the other key in a key derivation: a named key, or the public one called anyone | 4 |
| **Credit refund** | the payee's transaction that returns credit taken above the settled floor | 7 |

## D

| Term | Meaning | Defined in |
|---|---|---|
| **Data topic** | the network's own topic; its TopicID names the network | 8 |
| **Decision tree** | a figure that leads from a symptom through yes or no questions to one resource | 15 |
| **Declared space** | the address space the network record declares; the line between inside and outside | 8, 12 |
| **Default route record** | a route record holding `::/0`, which only a marked Internet border may publish | 8 |
| **Derived key** | a child of an identity key under a protocol, a key ID and a counterparty, which anyone with the same inputs recomputes | 4 |
| **Derived prefix** | a /48 in `fd00::/8` computed from a network's TopicID | 3 |
| **Derived space** | a /48 of unique local addresses computed from a network's name | 12 |
| **Discipline** | how a channel settles: `prepay` or `net-settle` | 7 |
| **Door** | whoever checks a stamp before acting on a request | 2 |
| **Double use** | another carrier on a stamp already used at this gateway; the publisher signed two | 6 |
| **Duplicate (batch)** | the same carrier again on a stamp used at this gateway; normal with more than one path | 6 |

## E

| Term | Meaning | Defined in |
|---|---|---|
| **Egress cost** | what a cloud bills for bytes that leave a zone, a region or the provider | 11 |
| **ERROR** | no verdict: a source the check needs did not answer; never a refusal, never a pass | 4 |
| **Errors** | the third check of the method: a resource reported a fault | 15 |
| **ESP** | the IPsec Encapsulating Security Payload (RFC 4303); in tunnel mode, an encrypted tunnel | 10 |
| **Evidence (host)** | a host carrier passed upward to show that a host with coin committed wants a topic | 4 |
| **Evidence kind** | what a grant rests on: 1 the owner's word, 2 a binding and its RSC, 3 origin validation | 8 |
| **Exchange point** | a shared switch fabric where many networks meet to peer | 10 |
| **Export list** | prefixes of its own that a network opens to a peer; closed by default | 8, 12 |

## F

| Term | Meaning | Defined in |
|---|---|---|
| **Face value** | the amount of a stamp's output | 4 |
| **Flag** | a mark on a period in which the two meters disagree beyond the tolerance. Evidence only | 7 |
| **Floor (channel)** | the rated amount of a usage summary | 7 |
| **Floor (postage)** | the least face value a door takes | 4 |
| **Forward secrecy** | a key or disk taken later opens nothing sent earlier, because one-time private keys are held in memory only and destroyed on a schedule | 6, 13, 14 |

## G

| Term | Meaning | Defined in |
|---|---|---|
| **Gate** | a station's view of whether a payer is paid ahead: funded, lapsed, delinquent or closed | 7 |
| **Gateway** | a station that carries a site's IPv6 packets in signed, sealed batches and checks the batches of others. Not an AMT gateway, which is a tunnel end for multicast (the multicast guide, Chapter 11) | 2, 6 |
| **Generated address (CGA)** | an address whose interface identifier is a hash of a public key (RFC 3972) | 5 |
| **Geneve** | Generic Network Virtualization Encapsulation (RFC 8926): an overlay that wraps Ethernet frames in UDP, with options | 11 |
| **Grant (member grant)** | the owner's signed word that a key may use given prefixes | 1, 3 |

## H

| Term | Meaning | Defined in |
|---|---|---|
| **Half-channel** | one direction of a link: a channel whose payer receives the carriage it pays for | 7 |
| **Handover** | the 57-byte body, payload type 3, that gives a member one period's topic secret over a sealed link | 6 |
| **Hash1** | the leftmost 64 bits of the hash a certified address is made from | 5 |
| **Header daemon** | the local program that checks block headers from several sources and serves block roots on loopback | 9 |
| **Header source** | anything that proposes block headers to a station; it is checked, never trusted. A station's own checked view of the chain's headers, by height, is what every proof is tested against | 2, 4, 5, 9 |
| **Header tip** | the newest block header a station holds. Its age says whether the header sources are alive | 15 |
| **Headroom** | what a commitment pays above its floor, at most the contract's cap | 7 |
| **Hop carrier** | payload type 5: one frame of an end-to-end link, behind a 110-byte header, crossing a transit station | 6 |
| **Hop link** | a link between a gateway and a transit station, or between two stations, sealed with keys of its own | 6 |
| **Host stamp** | an open stamp shown as evidence that a host wants a topic; it buys nothing | 4 |

## I

| Term | Meaning | Defined in |
|---|---|---|
| **Identity (identity key)** | a party's long-lived public key, 33 bytes compressed | 4, 5 |
| **Import list** | prefixes of the peer that a network accepts | 8, 12 |
| **In the clear** | readable by anyone on the path | 13 |
| **Inner packet** | the packet a tunnel carries, as the island's routers see it | 6 |
| **Inner size limit** | the largest inner packet a network carries, 1280 by default, set in the network record | 6, 8 |
| **Inner, outer** | the packet's own addresses; the addresses gateways reach each other at | 6 |
| **Interest stamp** | a stamp made out to one door that buys one topic there for one period | 4 |
| **Internet border** | a gateway the owner marks to carry traffic between members and addresses outside the network | 8 |
| **Internet mark** | the field of a grant (key 11) by which the owner makes a member's gateway an Internet border | 3, 8, 12 |
| **Inventory** | the written list of every resource on a path, filled in for utilization, saturation and errors | 15 |
| **Island** | a set of routers under one operator that forward this system's groups natively | 10 |

## K

| Term | Meaning | Defined in |
|---|---|---|
| **Key map** | a figure of a keyed record: key, name, type and bound, in place of byte offsets | 8 |
| **Key offer** | the 87-byte body, payload type 2, in which a gateway publishes a one-time public key made out to one named peer | 6 |
| **Key reference** | key 7 of the batch record: which key opens the body. 49 bytes under suite 1, 20 under suite 2 | 6 |

## L

| Term | Meaning | Defined in |
|---|---|---|
| **Lag (revocation)** | the time between an owner withdrawing a grant and every station acting on it | 14 |
| **Leaf** | one canonical JSON usage record of the schema the contract names | 7 |
| **Leg** | one funded 2-of-2 output of a channel | 7 |
| **Link** | a TCP stream of frames between two gateways of one network, sealed to one-time keys; the stream itself is trusted for nothing | 2, 6 |
| **Link frame** | a 4-byte length, a kind byte and an object: a sheet, a carrier, a request for a sheet, or a certificate | 6 |
| **Linkable** | two things an observer can tell came from the same party, such as batches on stamps of one sheet | 13 |
| **Locator** | the underlay address, port, priority, weight and transport at which a gateway accepts links, carried in its route record | 3, 6, 8, 9 |

## M

| Term | Meaning | Defined in |
|---|---|---|
| **Made out** | derived with one door as counterparty, so only that door can check it | 4 |
| **Maximum length** | the longest prefix a gateway may publish inside a granted prefix | 8 |
| **Member** | a key with a live grant that is in the network's group | 8 |
| **Member grant** | the owner's word that a key may use given prefixes, at a site, in a role, until a time | 8 |
| **Merkle path** | the sibling hashes from a transaction ID up to the Merkle root in a block header: the short proof that a transaction was mined | 1, 4 |
| **Minter** | the party that made a sheet | 4 |
| **Modifier** | 16 random bytes; each gives one address under a registration | 3, 5 |
| **Multi-homing** | reaching one site through more than one provider or gateway | 12 |

## N

| Term | Meaning | Defined in |
|---|---|---|
| **Net period document** | the canonical JSON document, schema `channel-net-v1`, that a net settlement commits to | 7 |
| **Net settlement** | one transaction per period that pays the change in the position between two stations, with no deposit | 7 |
| **Network access list** | a stateless cloud filter: each direction needs its own rule | 11 |
| **Network record** | the owner's record of what every gateway of a network agrees on | 8 |

## O

| Term | Meaning | Defined in |
|---|---|---|
| **Observer** | a party that sees traffic or records: a station on the path, a host, a member, the chain's readers | 13 |
| **Open** | of a threat: nothing built prevents it, or the specification lists the question as open | 14 |
| **Open stamp** | a stamp derived with counterparty anyone, which every station can check | 4 |
| **Overlay (encapsulation)** | a network built by wrapping packets in other packets between tunnel ends | 11 |
| **Overlay (this system)** | what stations build on the underlay: topics, virtual networks, links | 2 |
| **Overlay host** | a machine that runs the overlay engine, usually with a bridge and a header daemon: it stores records and answers lookup questions, and can withhold but never forge | 8, 9 |
| **Owner (network)** | the identity the data topic's ownership proof names | 8 |
| **Ownership proof** | a stamp proof showing that a provable topic belongs to a key | 4 |

## P

| Term | Meaning | Defined in |
|---|---|---|
| **Packets body** | payload type 1: a CBOR array of packets followed by zero padding | 6 |
| **Page** | an alarm that wakes a person, sent only when someone must act now and can | 15 |
| **Payer, payee** | the party that funds and commits; the party that serves and settles | 7 |
| **Payload type** | key 5 of the batch record: what the body is | 6 |
| **Peering** | two networks exchanging traffic for each other's customers only | 10 |
| **Peering record** | an owner's record naming another network, an import list, an export list and border gateways | 8 |
| **Period (channel)** | the contract's interval, counted from its start | 7 |
| **Period (network)** | the interval, one hour by default, at which offers and topic secrets are renewed | 6, 8 |
| **Period (stamp)** | how long one stamp holds a topic at a door | 4 |
| **Pod network** | the unicast network a Kubernetes cluster gives its pods | 11 |
| **Position** | the cumulative floor of the half in which side `a` pays, less that of the half in which `b` pays | 7 |
| **Prefix floor** | a grant never holds a default route, nor a prefix shorter than /16 (IPv6) or /8 (IPv4) | 8 |
| **Privacy** | stations in between cannot read the packets | 1 |
| **Private-use AS number** | an AS number from 64512 to 65534, used between a gateway and its site router | 12 |
| **Probe** | a sealed batch of payload type 4 that keeps a quiet link alive, or its answer | 6 |
| **Profile** | what makes a stamp an application's: derivations, tag, payload layout | 4 |
| **PROOF** | the BRC-223 wire version 1 message that carries one piece of a proof object | 4 |
| **Provable** | checkable by anyone from block headers alone, with no server asked | 13 |
| **Provable topic** | a topic named `tm_pt_<txid>_<n>` from a mined sheet, whose owner anyone can prove | 3 |
| **Proven link** | a link on which the peer has answered an offer made on this stream; only then does it carry traffic | 6 |
| **Provenance** | the sender's key, the source address and the network are provable | 1 |
| **Pseudonym** | a key that answers for an action without naming a person | 13 |

## R

| Term | Meaning | Defined in |
|---|---|---|
| **Re-anchor** | a settlement whose change output is the next leg's 2-of-2 | 7 |
| **Reconciliation** | the rule that joins two meters: the lower cumulative settles, per key, and never falls | 7 |
| **Record** | a carrier's one output: a key, a payload, a signature over the payload | 4 |
| **Record of stamps used** | a checker's durable list of the stamps it has taken, so that one stamp is not taken twice: a door's, or a gateway's, one per network | 2, 4, 6 |
| **Refund (channel)** | the timelocked, counter-signed transaction that returns a deposit to the payer | 7 |
| **Refused** | of an attack: a check fails, and the traffic is dropped and counted | 14 |
| **Region** | a group of cloud zones close together | 11 |
| **Regional provider** | a network that peers where it can and buys transit for the rest | 10 |
| **Registration** | one mined output that commits a key to a /64 and a set of modifiers | 5 |
| **Registration key** | the child of an identity key that locks and signs a registration | 5 |
| **Replay (attack)** | showing something valid a second time | 14 |
| **Rollback** | showing an older file or record in place of a newer one | 14 |
| **Route origin validation** | checking that an AS is allowed to originate a prefix (RFC 6811) | 10 |
| **Route record** | a gateway's signed statement of the prefixes that live behind it and its locators | 2, 3, 8 |
| **RPKI Signed Checklist (RSC)** | a signed list of file digests from the holder of registry resources (RFC 9323) | 12 |
| **RSC** | RPKI Signed Checklist (RFC 9323): the resource holder's signature over a file, here the binding | 8 |

## S

| Term | Meaning | Defined in |
|---|---|---|
| **Saturation** | work waiting or dropped for lack of room | 15 |
| **Scope (overlay)** | a set of keys bounded by signatures: a link, a site, a network, a topic | 3 |
| **Sealed** | readable only by the holders of a key | 13 |
| **Sealing suite** | key 6 of the batch record: 0 not sealed, 1 one-time keys, 2 a period key | 6 |
| **sec** | three bits of a certified address stating how much work its block carried | 3, 5 |
| **Security group** | a stateful cloud filter attached to an interface: answers to allowed flows pass | 11 |
| **Settlement leg** | the path by which a component gets a transaction mined | 9 |
| **Settlement-free peering** | peering in which neither side pays the other | 10 |
| **Sheet** | a mined transaction whose outputs include stamps | 1, 4 |
| **Sheet object** | a sheet alone with its own Merkle path, handed to a door once | 4 |
| **Signal** | one of the few counters per plane that say whether it works or is failing | 15 |
| **Site** | gateways whose grants name the same site value | 8 |
| **Source and destination check** | a cloud setting that drops packets an instance forwards for other addresses | 11 |
| **Source filtering** | dropping packets whose source address does not belong to the port they came from (BCP 38, BCP 84) | 10 |
| **Spoofing** | sending with a source address that is not one's own | 14 |
| **SPV** | checking that a transaction was mined from headers and a Merkle path | 1 |
| **Stamp** | one output of a sheet, locked to a key its minter derives | 1, 4 |
| **Stamp proof** | the carrier, its sheet and the sheet's Merkle path, as one Atomic BEEF | 4 |
| **Static file** | the owner's signed table of member grants and route records, read at start | 6 |
| **Station** | any host that takes part above the underlay and checks proofs | 2 |

## T

| Term | Meaning | Defined in |
|---|---|---|
| **Take-back** | a minter spending its own stamp after a door accepted it | 14 |
| **Terms** | a door's 59-byte statement of what it accepts and asks | 4 |
| **Ticket** | an alarm read in working hours | 15 |
| **Tier (Internet)** | a network's place in the Internet's business relationships: who it pays for transit, and who pays it | 10 |
| **Token (commitment)** | the 142-byte lock of output 0 of a settlement, which pays the recipient and carries the payload | 7 |
| **Topic** | a named stream of objects, hashed to a TopicID; a virtual network is named by one. Taught in the multicast guide | 2, 3 |
| **Topic interest** | the messages by which a consumer tells its edge which topics it wants (BRC-223); postage rides in them. Taught in the multicast guide | 2 |
| **TopicID** | SHA-256 of a topic's name, 32 bytes; it names a virtual network | 3 |
| **Traffic analysis** | learning from the sizes and timing of traffic one cannot read | 13, 14 |
| **Transit** | one network carrying another's traffic to and from the whole Internet, for pay | 10 |
| **Transit record** | a station's signed record of where it is, whom it carries for and on what terms | 8 |
| **Transit station** | a host that carries batches of other networks between its neighbors in hop carriers, for payment; it holds no network's tables and no key of the links it carries | 2, 6, 8, 12 |
| **Transit topic** | a transit operator's own topic, on which its stations' transit records travel | 8 |
| **Transit-free backbone** | a network that reaches the whole Internet by peering alone | 10 |
| **Tunnel** | a link made of unicast: each packet is wrapped in an outer header addressed to the far end | 10 |

## U

| Term | Meaning | Defined in |
|---|---|---|
| **Underlay** | the network that carries an overlay's or a tunnel's outer packets | 2, 11 |
| **Usage root** | the hash that joins the trees of a period's leaves, one tree per metered direction | 7 |
| **Usage summary** | the reconciled totals and tree roots of a period | 7 |
| **USE method** | for every resource on a path, check utilization, saturation and errors; saturation and errors first | 15 |
| **Utilization** | how busy a resource is | 15 |

## V

| Term | Meaning | Defined in |
|---|---|---|
| **Validator cache** | a stock server that hands a virtual network's grants to routers as origin assertions (RFC 8210) | 9 |
| **Via locator** | a locator of a route record that names a transit station the gateway is reached through | 8, 12 |
| **View of spends** | a source that says whether an output has been spent | 4, 5, 13, 14 |
| **Virtual network** | a set of gateways carrying packets for one owner, named by a topic whose owner is proven on chain and defined by signed records | 2, 8 |
| **Virtual private cloud** | a tenant's software-built network inside a cloud provider | 11 |
| **VXLAN** | Virtual Extensible LAN (RFC 7348): an overlay that wraps Ethernet frames in UDP | 11 |

## W

| Term | Meaning | Defined in |
|---|---|---|
| **Wholesale carrier** | a network whose customers are networks | 10 |
| **Withdrawal** | a record at a higher sequence that has already expired; nothing is in force after it | 8, 12 |
| **Withdrawn** | a registration whose output has been spent | 5 |
| **Work rule** | how many leading zero bits a header's hash must have for the sec an address claims | 5 |

## Z

| Term | Meaning | Defined in |
|---|---|---|
| **Zone** | one or more cloud data centers with their own power and network | 11 |
