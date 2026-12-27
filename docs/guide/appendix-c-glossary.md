# Appendix C: Glossary

> **Status:** draft, unpublished.

One definition for each term the guide uses, with the chapter or section
that defines it. Where a chapter and a specification differ, the
specification's meaning is given. A word with two meanings has two
entries, told apart in parentheses.


## A

| Term | Meaning | Defined in |
|---|---|---|
| **Acceptance** | the registration key's signature over the outpoint of its registration | 9 |
| **Access network** | a network that connects homes and offices and buys transit | 18 |
| **Accountability** | a key with committed coin answers for every unit of traffic | 1 |
| **ACK (interest)** | message `0x52`, the answer to an ANNOUNCE or DIGEST | 7.4 |
| **ACK (repair)** | the 16-byte answer `0x12` that says a repair copy was sent. Not the interest ACK | 6.7 |
| **ADVERT** | the 56-byte beacon `0x20` by which a retry endpoint announces itself | 6.7 |
| **AMT** | Automatic Multicast Tunneling (RFC 7450): a receiver with no multicast path asks a relay at the edge of a multicast network for groups, and takes them inside UDP | 17 |
| **AMT gateway** | the receiving end of an AMT tunnel, on a host or a site router. Not the gateway of Chapter 10 | 17 |
| **AMT relay** | the sending end of an AMT tunnel, at the edge of an island | 17 |
| **Anchor transaction frame** | a frame (`0x06`) for the first transaction of a chain that others build on; sent to every receiver on the block group and never fragmented | 5 |
| **ANNOUNCE** | message `0x50`; records that add, refresh or withdraw topics | 7.4 |
| **Announcer** | a program that wants topics and sends interest upward | 7.2 |
| **Any-source join, `(*,G)`** | a join that asks for a group from whoever sends to it | 14 |
| **Any-source multicast** | multicast in which a receiver joins a group and takes traffic from every sender to it. Not used between domains | 17 |
| **Anycast** | one unicast address announced from several places; routing delivers each packet to the nearest | 17 |
| **Assertion file** | a file of prefix and AS number pairs in the format of RFC 8416, built from grants, that a validator cache serves to a site's routers | 20 |
| **Associated data** | the fields fed to the cipher beside a sealed body, so the body opens only in the record it was sealed for: magic, publisher, network, payload type, suite, key reference | 10.6 |
| **Atomic BEEF** | a BEEF object that names one transaction as its subject | 8 |
| **Attachment (hand-off)** | the device or 802.1Q sub-interface where a gateway meets one virtual network's plain IPv6 | 16 |
| **Attack surface** | every place where someone outside a party's control can send it something or observe it | 22 |
| **Authority** | why a gateway may publish a route: kind 1 its grant, kind 4 a peering | 12.5 |
| **Autonomous system (AS)** | a network under one operator with its own routing policy | 17 |

## B

| Term | Meaning | Defined in |
|---|---|---|
| **Batch** | one signed record holding 1 to 256 inner IPv6 packets, or one control body | 2, 10.1, 10.4 |
| **Batch record** | the ten-key CBOR map, magic `gwr` `0x02`, that a carrier holds | 10.4 |
| **BEEF** | a transaction packaged with the Merkle paths that prove its ancestors were mined | 2 |
| **BEEF object** | a transaction packaged with the proof data needed to check it against block headers | 6.1 |
| **Binding** | the owner's statement that a gateway key may use an AS number and prefixes until a time, for the holder of registry resources to sign over with an RSC | 12.4, 20 |
| **Blob topic** | the topic that carries a bucket's stored pieces, `tm_bstoreblob_<bucket>` | 16 |
| **Block frame** | a frame (`0x04`) that carries a block's header, counts, subtree roots and coinbase to every receiver, on group index `0xFFFE` | 5 |
| **Block header** | the 80-byte summary of a block; the footing of every proof | 1 |
| **Block header frame** | a frame (`0x07`) holding one 80-byte block header, for consumers that need nothing more | 5 |
| **Bonding (link aggregation)** | several links used as one; each flow rides one member | 13 |
| **Border** | a gateway granted to join two networks, or a network and the Internet | 2 |
| **Border gateway** | a gateway that is a hop between networks in a role the owner granted: between two peered networks, or to the Internet | 10.11, 12.8, 12.10 |
| **Border grant** | a grant with the border role, given to one gateway by each of two peered networks | 20 |
| **Border policy** | what a network accepts and announces at its edges, for unicast routes, multicast and gateways | 18 |
| **Bounded** | of an attack: it works only up to a limit the defender sets, or one that costs the attacker coin | 22 |
| **Bundle** | one datagram (`0x08`, 66-byte header) that packs many small transactions of one shard group; unpacked at the edge and never fragmented | 5 |

## C

| Term | Meaning | Defined in |
|---|---|---|
| **Canonical JSON** | the one byte form of a document that is hashed or signed: sorted keys, no whitespace, integers only | 11.3 |
| **Canonical signature** | one push of a strict DER signature with a low S and the byte `0x41`, nothing after it | 8 |
| **Capture** | a recording of packets taken from an interface | 23 |
| **Carrier** | a small transaction that spends one stamp, is never mined by default, and holds one signed record; a gateway's carrier holds a batch record | 1, 8, 10.3 |
| **Catch-up** | how an overlay host fills what it missed, from a peer host over HTTP, never from the plane | 16 |
| **Certificate** | what a registrant hands a checker to prove one certified address | 9 |
| **Certified address** | an IPv6 address whose interface identifier is a hash over its owner's mined registration | 1, 3 |
| **Chain view** | a service a component asks whether an output is still unspent | 16 |
| **Channel** | one contract between one payer and one payee, named by a random 32-byte id | 11.1 |
| **Checker** | whoever verifies a certified address: a router, a gateway, a host | 9 |
| **Close** | the commitment at seq `0xFFFFFFFF` that ends a channel | 11.8 |
| **Closure** | an object as stored: its blobs, each named by its hash, under one root hash | 16 |
| **CNI** | Container Network Interface: the plugin that builds a Kubernetes cluster's pod network | 19 |
| **Collision count** | 0 to 2; raised when duplicate address detection finds a certified address in use | 3 |
| **Commitment** | the payer's signature on a spend of the current leg that pays the payee a cumulative amount | 11.5 |
| **Commitment payload** | the 104-byte record, tag `MCH`, carried in every settlement | 11.7 |
| **Content network** | a network that holds services and peers widely, buying little or no transit | 18 |
| **ContentID** | SHA-256 applied twice to a frame's payload; the object's identity on the plane | 6.2 |
| **Contract** | the canonical JSON document both parties hold before anything is metered; its SHA-256 is in every settlement | 11.3 |
| **Control topic** | the one topic that carries a virtual network's records (`tm_bvpc_<id>`), named in the network record | 12.1, 16 |
| **Counterparty** | the other key in a key derivation: a named key, or the public one called anyone | 8 |
| **Credit refund** | the payee's transaction that returns credit taken above the settled floor | 11.8 |
| **Critical bit** | bit 7 of an extension type; an unknown critical extension refuses its records | 7.8 |
| **Crossing** | a way to get traffic from one island to another, or to a consumer, over the unicast Internet | 17 |

## D

| Term | Meaning | Defined in |
|---|---|---|
| **DaemonSet** | a Kubernetes workload that runs one pod on every selected node | 19 |
| **Data topic** | the network's own topic; its TopicID names the network | 12.1 |
| **Decision tree** | a figure that leads from a symptom through yes or no questions to one resource | 23 |
| **Declared space** | the address space the network record declares; the line between inside and outside | 12.3, 12.10, 20 |
| **Default route record** | a route record holding `::/0`, which only a marked Internet border may publish | 12.10 |
| **DeliverCount** | how many of a record's leading topics an edge may match on | 6.2, 6.3 |
| **Delivered scope** | the groups of a plane that one path delivers | 7.8 |
| **Delivery address** | where the objects of a topic should arrive; meaningful to the next hop only | 7.8 |
| **Delivery edge** | a listener that joins a plane's groups for subscribers and applies their elections | 6.5 |
| **Delivery listener** | a listener that joins no group and takes frames over unicast from a receiving listener | 19 |
| **Delivery record** | matched TopicID, length and payload, written by an edge to a subscriber's stream | 6.3 |
| **Derived key** | a child of an identity key under a protocol, a key ID and a counterparty, which anyone with the same inputs recomputes | 8 |
| **Derived prefix** | a /48 in `fd00::/8` computed from a network's TopicID | 3 |
| **Derived space** | a /48 of unique local addresses computed from a network's name | 20 |
| **DIGEST** | message `0x51`; a count and XOR digest of a set of topics | 7.4 |
| **Discipline** | how a channel settles: `prepay` or `net-settle` | 11.1 |
| **Distributing relay** | an interest relay that also hands objects on to hosts behind it | 16 |
| **Domain** | the top four bits of the group index; names the plane | 6.1 |
| **Door** | whoever checks a stamp before acting on a request | 2 |
| **Double use** | another carrier on a stamp already used at this gateway; the publisher signed two | 10.10 |
| **Duplicate (batch)** | the same carrier again on a stamp used at this gateway; normal with more than one path | 10.10 |

## E

| Term | Meaning | Defined in |
|---|---|---|
| **Edge** | a listener that delivers to consumers the topics each asked for | 2 |
| **Egress cost** | what a cloud bills for bytes that leave a zone, a region or the provider | 19 |
| **Egress group** | a group a listener re-sends into, for a domain behind it | 14 |
| **Egress queue** | where a switch holds a frame copy waiting to leave a port | 13 |
| **Election** | a subscriber's standing choice of topics and encodings | 6.5 |
| **ERROR** | no verdict: a source the check needs did not answer; never a refusal, never a pass | 8 |
| **Errors** | the third check of the method: a resource reported a fault | 23 |
| **ESP** | the IPsec Encapsulating Security Payload (RFC 4303); in tunnel mode, an encrypted tunnel | 17 |
| **Evidence (host)** | a host carrier passed upward to show that a host with coin committed wants a topic | 8 |
| **Evidence kind** | what a grant rests on: 1 the owner's word, 2 a binding and its RSC, 3 origin validation | 12.4 |
| **Exchange point** | a shared switch fabric where many networks meet to peer | 17 |
| **Export list** | prefixes of its own that a network opens to a peer; closed by default | 12.8, 20 |
| **Extended Format** | a transaction payload that carries, for each input, the output it spends; marked by `00 00 00 00 00 EF` at payload bytes 4 to 9 | 4 |

## F

| Term | Meaning | Defined in |
|---|---|---|
| **Fabric VLAN** | the VLAN that carries the multicast frames and repair, and nothing else | 13 |
| **Face value** | the amount of a stamp's output | 8 |
| **Failure domain** | the set of things that stop together when one thing fails | 13, 14 |
| **First-hop router** | the router attached to a source's segment | 14 |
| **Flag** | a mark on a period in which the two meters disagree beyond the tolerance. Evidence only | 11.4 |
| **Floor (channel)** | the rated amount of a usage summary | 11.5 |
| **Floor (postage)** | the least face value a door takes | 8 |
| **Flow** | every frame from one sender, to one group, in one subtree; named by a HashKey and numbered by SeqNum | 4 |
| **Forward secrecy** | a key or disk taken later opens nothing sent earlier, because one-time private keys are held in memory only and destroyed on a schedule | 10.7, 21, 22 |
| **Fragment** | a frame (`0x03`, 104-byte header) holding one piece of a payload too large for one packet | 4 |
| **Frame** | a fixed header and a payload, sent as one UDP datagram to an IPv6 multicast group | 4 |
| **Frame version** | byte 6 of every frame; it selects the layout of everything after it | 4 |
| **Front server** | the stock web server that ends TLS before a web node; the only part that faces the Internet | 16 |

## G

| Term | Meaning | Defined in |
|---|---|---|
| **Gap** | a missing sequence number in a flow | 6.7 |
| **Gate** | a station's view of whether a payer is paid ahead: funded, lapsed, delinquent or closed | 11.10 |
| **Gateway** | a station that carries a site's IPv6 packets in signed, sealed batches and checks the batches of others | 2, 10.1 |
| **Generated address (CGA)** | an address whose interface identifier is a hash of a public key (RFC 3972) | 9 |
| **Geneve** | Generic Network Virtualization Encapsulation (RFC 8926): an overlay that wraps Ethernet frames in UDP, with options | 19 |
| **Grant (member grant)** | the owner's signed word that a key may use given prefixes | 1, 3 |
| **GRE** | Generic Routing Encapsulation (RFC 2784, RFC 7676): a plain tunnel | 17 |
| **Group ID** | bytes 12 and 13 of a group address; `0x000B` | 3 |

## H

| Term | Meaning | Defined in |
|---|---|---|
| **Half-channel** | one direction of a link: a channel whose payer receives the carriage it pays for | 11.1 |
| **Handover** | the 57-byte body, payload type 3, that gives a member one period's topic secret over a sealed link | 10.8 |
| **Hash1** | the leftmost 64 bits of the hash a certified address is made from | 9 |
| **HashKey** | the 64-bit name of a flow: a hash over the sender's address, the group index and the subtree ID, written by the ingress proxy | 4 |
| **Header daemon** | the local program that checks block headers from several sources and serves block roots on loopback | 16 |
| **Header lane** | a stream of bare 80-byte block headers from an edge to a host | 16 |
| **Header source** | anything that proposes block headers to a station; it is checked, never trusted. A station's own checked view of the chain's headers, by height, is what every proof is tested against | 2, 8, 9, 16 |
| **Header tip** | the newest block header a station holds. Its age says whether the header sources are alive | 23 |
| **Headroom** | what a commitment pays above its floor, at most the contract's cap | 11.5 |
| **Held** | a receiver keeps soft state for a topic for one sender | 7.7 |
| **Hop carrier** | payload type 5: one frame of an end-to-end link, behind a 110-byte header, crossing a transit station | 10.12 |
| **Hop limit** | the IPv6 field a router decrements; a frame sent with 1 never crosses a router | 15 |
| **Hop link** | a link between a gateway and a transit station, or between two stations, sealed with keys of its own | 10.12 |
| **Host networking** | a pod using its node's network stack and interfaces instead of the pod network | 19 |
| **Host stamp** | an open stamp shown as evidence that a host wants a topic; it buys nothing | 8 |

## I

| Term | Meaning | Defined in |
|---|---|---|
| **Identity (identity key)** | a party's long-lived public key, 33 bytes compressed | 8, 9 |
| **Import list** | prefixes of the peer that a network accepts | 12.8, 20 |
| **In the clear** | readable by anyone on the path | 21 |
| **Index** | bytes 14 and 15 of a group address: plane and shard | 3 |
| **Inner packet** | the packet a tunnel carries, as the island's routers see it | 17 |
| **Inner size limit** | the largest inner packet a network carries, 1280 by default, set in the network record | 10.13, 12.3 |
| **Inner, outer** | the packet's own addresses; the addresses gateways reach each other at | 10.2 |
| **Inside segment** | an interface or overlay a tenant makes in a cloud so that group traffic and MLD reports can pass | 19 |
| **Interest** | a TopicID with a lifetime, held as soft state by the next hop up | 7.1 |
| **Interest key** | the key a sender signs with in signed mode | 7.10 |
| **Interest stamp** | a stamp made out to one door that buys one topic there for one period | 8 |
| **Internet border** | a gateway the owner marks to carry traffic between members and addresses outside the network | 12.10 |
| **Internet mark** | the field of a grant (key 11) by which the owner makes a member's gateway an Internet border | 3, 12.4, 12.10, 20 |
| **Inventory** | the written list of every resource on a path, filled in for utilization, saturation and errors | 23 |
| **Island** | a set of routers under one operator that forward this system's groups natively | 17 |

## K

| Term | Meaning | Defined in |
|---|---|---|
| **Key map** | a figure of a keyed record: key, name, type and bound, in place of byte offsets. (chapter 12 opening) |  |
| **Key offer** | the 87-byte body, payload type 2, in which a gateway publishes a one-time public key made out to one named peer | 10.7 |
| **Key reference** | key 7 of the batch record: which key opens the body. 49 bytes under suite 1, 20 under suite 2 | 10.4, 10.7 |

## L

| Term | Meaning | Defined in |
|---|---|---|
| **Label** | a topic name in a record beyond the deliverable ones; seen by receivers, never matched | 6.3 |
| **Lag (revocation)** | the time between an owner withdrawing a grant and every station acting on it | 22 |
| **Landing pattern** | one listener per node takes the trees and hands frames to ordinary pods by unicast | 19 |
| **Lane** | one TCP stream carrying one class of object in one grammar | 3 |
| **Lapse** | the end of an interest that was not refreshed within its lifetime | 7.5 |
| **Last-hop router** | the router attached to a receiver's segment; it speaks MLD to hosts | 14 |
| **Leaf** | one canonical JSON usage record of the schema the contract names | 11.6 |
| **Leg** | one funded 2-of-2 output of a channel | 11.2 |
| **Legacy frame** | the older transaction frame (version `0x01`, 44-byte header) with no flow fields | 4 |
| **Lifetime** | the seconds for which a receiver holds a topic without a refresh | 7.5 |
| **Link** | a TCP stream of frames between two gateways of one network, sealed to one-time keys; the stream itself is trusted for nothing | 2, 10.8 |
| **Link frame** | a 4-byte length, a kind byte and an object: a sheet, a carrier, a request for a sheet, or a certificate | 10.8 |
| **Linkable** | two things an observer can tell came from the same party, such as batches on stamps of one sheet | 21 |
| **Listener** | a host that joins groups, checks sequence numbers and asks for what is missing | 2 |
| **Load balancer (layer 4)** | a service that spreads flows over several servers by addresses and ports | 19 |
| **Locator** | the underlay address, port, priority, weight and transport at which a gateway accepts links, carried in its route record | 3, 10.2, 12.5, 16 |
| **Lookup service** | a named question an overlay host answers with proofs, `ls_<name>` | 16 |

## M

| Term | Meaning | Defined in |
|---|---|---|
| **Made out** | derived with one door as counterparty, so only that door can check it | 8 |
| **Maximum length** | the longest prefix a gateway may publish inside a granted prefix | 12.4 |
| **MBone** | the experimental multicast network of the 1990s, built from tunnels between research sites | 17 |
| **Member** | a key with a live grant that is in the network's group | 12.6 |
| **Member grant** | the owner's word that a key may use given prefixes, at a site, in a role, until a time | 12.4 |
| **Merkle path** | the sibling hashes from a transaction ID up to the Merkle root in a block header: the short proof that a transaction was mined | 1, 8 |
| **Minter** | the party that made a sheet | 8 |
| **MISS** | the 16-byte answer `0x11` that says the frame is not in this cache | 6.7 |
| **MLD** | Multicast Listener Discovery: how an IPv6 host tells its segment which groups it wants; version 2 can name sources | 13 |
| **MLD querier** | the device that periodically asks hosts to report their groups | 13 |
| **MLD snooping** | a switch reading MLD reports to send each group only to ports that asked | 13 |
| **Modifier** | 16 random bytes; each gives one address under a registration | 3, 9 |
| **Module** | an application's rules loaded into the overlay engine: what it admits to a topic and what it answers | 16 |
| **Multicast peering segment** | a segment of an exchange point that forwards IPv6 multicast between members | 18 |
| **Multicast table** | a switch's or router's list of groups (and sources) with their member ports | 13 |
| **Multi-homing** | reaching one site through more than one provider or gateway | 20 |

## N

| Term | Meaning | Defined in |
|---|---|---|
| **NACK** | the 64-byte repair request `0x10`, naming a flow and a sequence number: a request to send a missing frame again | 2, 6.7 |
| **Net period document** | the canonical JSON document, schema `channel-net-v1`, that a net settlement commits to | 11.9 |
| **Net settlement** | one transaction per period that pays the change in the position between two stations, with no deposit | 11.9 |
| **Network access list** | a stateless cloud filter: each direction needs its own rule | 19 |
| **Network magic** | `0xE3E1F3E8`, the first four bytes of every frame and control message | 4 |
| **Network record** | the owner's record of what every gateway of a network agrees on | 12.3 |
| **Network service group** | a group index taken from the top of the 16-bit index space for traffic every receiver needs: blocks, headers, subtrees, manifests, beacons | 5 |
| **Numbering plan** | the written allocation of prefixes, source addresses, scope, group ID, shard bits and group ranges for a site | 14 |

## O

| Term | Meaning | Defined in |
|---|---|---|
| **Object** | one unit the system moves whole | 2 |
| **Object lane** | a stream of delivery records from an edge to a host | 16 |
| **Object plane** | the plane, domain `0x1`, that carries BEEF objects sorted by topic | 6.1 |
| **Observer** | a party that sees traffic or records: a station on the path, a host, a member, the chain's readers | 21 |
| **Open** | of a threat: nothing built prevents it, or the specification lists the question as open | 22 |
| **Open stamp** | a stamp derived with counterparty anyone, which every station can check | 8 |
| **Outer header** | the unicast header a tunnel puts in front of the inner packet | 17 |
| **Overlay (encapsulation)** | a network built by wrapping packets in other packets between tunnel ends | 19 |
| **Overlay (this system)** | what stations build on the underlay: topics, virtual networks, links | 2 |
| **Overlay bridge** | the program that connects an overlay host to the plane: lanes in, publishing and interest out | 16 |
| **Overlay engine** | the program that verifies, stores and answers for application topics | 16 |
| **Overlay host** | a machine that runs the overlay engine, usually with a bridge and a header daemon: it stores records and answers lookup questions, and can withhold but never forge | 12.7, 16 |
| **Owner (network)** | the identity the data topic's ownership proof names | 12.1 |
| **Ownership proof** | a stamp proof showing that a provable topic belongs to a key | 8 |

## P

| Term | Meaning | Defined in |
|---|---|---|
| **Packets body** | payload type 1: a CBOR array of packets followed by zero padding | 10.5 |
| **Page** | an alarm that wakes a person, sent only when someone must act now and can | 23 |
| **Payer, payee** | the party that funds and commits; the party that serves and settles | 11.1 |
| **Payload type** | key 5 of the batch record: what the body is | 10.4 |
| **Peering** | two networks exchanging traffic for each other's customers only | 17 |
| **Peering record** | an owner's record naming another network, an import list, an export list and border gateways | 12.8 |
| **Period (channel)** | the contract's interval, counted from its start | 11.1 |
| **Period (network)** | the interval, one hour by default, at which offers and topic secrets are renewed | 10.7, 12.3 |
| **Period (stamp)** | how long one stamp holds a topic at a door | 8 |
| **PIM** | Protocol Independent Multicast: how routers build multicast trees between segments | 14 |
| **Plane** | a range of group indexes with its own shard key and width | 3, 6.1 |
| **Pod network** | the unicast network a Kubernetes cluster gives its pods | 19 |
| **Position** | the cumulative floor of the half in which side `a` pays, less that of the half in which `b` pays | 11.9 |
| **Prefix floor** | a grant never holds a default route, nor a prefix shorter than /16 (IPv6) or /8 (IPv4) | 12.4 |
| **Principal** | whoever a limit belongs to at a receiver | 7.2 |
| **Privacy** | stations in between cannot read the packets | 1 |
| **Private-use AS number** | an AS number from 64512 to 65534, used between a gateway and its site router | 20 |
| **Probe** | a sealed batch of payload type 4 that keeps a quiet link alive, or its answer | 10.8 |
| **Profile** | what makes a stamp an application's: derivations, tag, payload layout | 8 |
| **PROOF** | the BRC-223 wire version 1 message that carries one piece of a proof object | 8 |
| **Provable** | checkable by anyone from block headers alone, with no server asked | 21 |
| **Provable topic** | a topic named `tm_pt_<txid>_<n>` from a mined sheet, whose owner anyone can prove | 3 |
| **Proven link** | a link on which the peer has answered an offer made on this stream; only then does it carry traffic | 10.8 |
| **Provenance** | the sender's key, the source address and the network are provable | 1 |
| **Provider** | a bstore station that keeps blobs, advertises them on chain and serves them over HTTPS | 16 |
| **Proxied (NACK flag)** | marks a request a cache sends upstream on behalf of receivers below it | 6.7 |
| **Proxy** | the ingress that numbers each frame and sends it to its group | 2 |
| **Pseudonym** | a key that answers for an action without naming a person | 21 |
| **Publish point** | where a relay accepts objects to send upward to the plane | 16 |

## R

| Term | Meaning | Defined in |
|---|---|---|
| **Re-anchor** | a settlement whose change output is the next leg's 2-of-2 | 11.8 |
| **Reassembly** | putting the fragments of one payload back together, keyed by the ID at offset 8 | 4 |
| **Receive-side scaling** | a NIC spreading packets across receive queues by a hash of addresses and ports | 13 |
| **Reconciliation** | the rule that joins two meters: the lower cumulative settles, per key, and never falls | 11.4 |
| **Record** | a carrier's one output: a key, a payload, a signature over the payload | 8 |
| **Record of stamps used** | a checker's durable list of the stamps it has taken, so that one stamp is not taken twice: a door's, or a gateway's, one per network | 2, 8, 10.10 |
| **Records topic** | the topic that carries a bucket's entries, `tm_bstore_<bucket>` | 16 |
| **Refund (channel)** | the timelocked, counter-signed transaction that returns a deposit to the payer | 11.2 |
| **Refused** | of an attack: a check fails, and the traffic is dropped and counted | 22 |
| **Region** | a group of cloud zones close together | 19 |
| **Regional provider** | a network that peers where it can and buys transit for the rest | 18 |
| **Registration** | one mined output that commits a key to a /64 and a set of modifiers | 9 |
| **Registration key** | the child of an identity key that locks and signs a registration | 9 |
| **Relay** | a hop that holds the union of interest below it and announces it upward | 7.2, 7.9 |
| **Renderer** | the bdns command that reads proven records and writes zone files for a stock name server | 16 |
| **Rendezvous point** | the meeting router any-source multicast needs; not used with source-specific joins | 14 |
| **Replay (attack)** | showing something valid a second time | 22 |
| **Replay (interest)** | a sender says its whole wanted set again, then closes with a DIGEST | 7.5 |
| **Result** | the outcome of a whole message, in an ACK | 7.7 |
| **RESYNC** | message `0x53`; a poke that asks a sender to send a DIGEST now | 7.4 |
| **Retry endpoint** | a station that joins the groups like any receiver, keeps recent frames and answers NACKs (`retry-endpoint`); "the cache" for short | 2, 6.7, 14 |
| **Reverse path rule** | a router accepts a source's frames only on the interface its unicast route to that source uses | 14 |
| **Rogue source** | a host that sends to a group it has no business sending to | 22 |
| **Rollback** | showing an older file or record in place of a newer one | 22 |
| **Route origin validation** | checking that an AS is allowed to originate a prefix (RFC 6811) | 18 |
| **Route record** | a gateway's signed statement of the prefixes that live behind it and its locators | 2, 3, 12.5 |
| **RPKI Signed Checklist (RSC)** | a signed list of file digests from the holder of registry resources (RFC 9323) | 20 |
| **RSC** | RPKI Signed Checklist (RFC 9323): the resource holder's signature over a file, here the binding | 12.4 |

## S

| Term | Meaning | Defined in |
|---|---|---|
| **`shard_bits`** | how many top bits of the shard key pick the group | 3 |
| **Saturation** | work waiting or dropped for lack of room | 13, 23 |
| **Scope (overlay)** | a set of keys bounded by signatures: a link, a site, a network, a topic | 3 |
| **Scope (underlay)** | how far a multicast group reaches: link, site, organization, global | 3 |
| **Scope boundary** | a router interface setting that keeps groups of a scope from crossing it | 14, 18 |
| **ScopeGen** | a check value over the delivered scope; changes when the scope does | 7.8 |
| **Sealed** | readable only by the holders of a key | 21 |
| **Sealing suite** | key 6 of the batch record: 0 not sealed, 1 one-time keys, 2 a period key | 10.6 |
| **sec** | three bits of a certified address stating how much work its block carried | 3, 9 |
| **Second interface** | an extra pod interface attached directly to a node's network, beside the pod network | 19 |
| **Security group** | a stateful cloud filter attached to an interface: answers to allowed flows pass | 19 |
| **Sender** | whoever submits an object to a proxy | 2 |
| **SenderID** | a nonzero 64-bit value naming one sender at its source address | 7.3 |
| **SeqNum** | a frame's number within its flow, counting from 1; a jump is a gap | 4 |
| **Set digest** | the XOR of the TopicIDs of a set | 7.4 |
| **Settlement leg** | the path by which a component gets a transaction mined | 16 |
| **Settlement-free peering** | peering in which neither side pays the other | 18 |
| **Shard** | one multicast group of a plane | 2, 3 |
| **Shard manifest** | a control message (`0x40`) by which the network states its groups, sources and shard bits, and announces a change before it happens | 5 |
| **Shared (anycast) address** | one unicast address held by several proxies, for the submit side only | 14 |
| **Shared submit address** | the anycast address senders use to reach the nearest ingress proxy | 17 |
| **Sheet** | a mined transaction whose outputs include stamps | 1, 8 |
| **Sheet object** | a sheet alone with its own Merkle path, handed to a door once | 8 |
| **Signal** | one of the few counters per plane that say whether it works or is failing | 23 |
| **Signed mode** | wire version 1, in which every ANNOUNCE and DIGEST carries a signature | 7.10 |
| **Silence** | a group on which no frame arrives. No gap is counted, so it needs its own alarm | 23 |
| **Site** | gateways whose grants name the same site value | 12.6 |
| **Soft state** | state that ends by itself unless refreshed | 7.1 |
| **Source and destination check** | a cloud setting that drops packets an instance forwards for other addresses | 19 |
| **Source filtering** | dropping packets whose source address does not belong to the port they came from (BCP 38, BCP 84) | 18 |
| **Source list** | the source addresses a receiver joins a group for | 14 |
| **Source-specific join, `(S,G)`** | a join that asks for a group from one named source | 3, 14 |
| **Source-specific range** | the group range a router treats as source-specific; here `FF0X::B` must be added to it | 14, 15 |
| **Spoofing** | sending with a source address that is not one's own | 22 |
| **SPV** | checking that a transaction was mined from headers and a Merkle path | 1 |
| **Stamp** | one output of a sheet, locked to a key its minter derives | 1, 8 |
| **Stamp proof** | the carrier, its sheet and the sheet's Merkle path, as one Atomic BEEF | 8 |
| **Stamping** | the ingress proxy writing HashKey and SeqNum into a frame; a sender leaves both at zero | 4 |
| **Static file** | the owner's signed table of member grants and route records, read at start | 10.9 |
| **Station** | any host that takes part above the underlay and checks proofs | 2 |
| **Status** | the outcome of one record | 7.7 |
| **Storage gateway** | the bstore part that speaks S3 to clients and proves what it reads | 16 |
| **Submission record** | the envelope a publisher sends: tag, topic names, object length, object | 6.3 |
| **Submit facade** | the bridge's HTTP door: one submit that reaches the plane and the local engine | 16 |
| **Subtree** | a Merkle tree over an ordered list of transaction IDs; a block names its transactions through subtrees | 5 |
| **Subtree data frame** | a frame (`0x05`) carrying a subtree's list of transaction IDs; always fragmented | 5 |
| **Subtree group announcement** | a control message (`0x30`) stating which subtrees belong to which group of interest | 5 |
| **Subtree ID** | the 32-byte batch name a sender puts in a transaction frame; zeros when unset | 4 |
| **Successor** | the section of a shard manifest that announces the layout to come and when it takes effect | 5 |

## T

| Term | Meaning | Defined in |
|---|---|---|
| **Take-back** | a minter spending its own stamp after a door accepted it | 22 |
| **Terminus** | the delivery edge at which interest ends | 7.2 |
| **Terms** | a door's 59-byte statement of what it accepts and asks | 8 |
| **THROTTLED** | the 16-byte answer `0x13` that asks the listener to wait and ask the same endpoint again | 6.7 |
| **Ticket** | an alarm read in working hours | 23 |
| **Tier (Internet)** | a network's place in the Internet's business relationships: who it pays for transit, and who pays it | 18 |
| **Tier (repair)** | a retry endpoint's rank; a listener tries the lowest number first | 6.7, 14 |
| **Token (commitment)** | the 142-byte lock of output 0 of a settlement, which pays the recipient and carries the payload | 11.7 |
| **Token (interest)** | a value a receiver issues and a sender echoes, showing the sender can receive at its address | 7.5 |
| **Topic** | a named stream of objects that an application community publishes to; hashed to a TopicID | 2, 3, 6.1 |
| **Topic interest** | the messages by which a consumer tells its edge which topics it wants | 2 |
| **Topic on demand (ask)** | a topic a host starts to carry because a local application asked, for a lifetime | 16 |
| **TopicID** | SHA-256 of a topic's name, 32 bytes; the object plane's shard key | 3, 6.1 |
| **Traffic analysis** | learning from the sizes and timing of traffic one cannot read | 21, 22 |
| **Transaction frame** | the frame (`0x02`, 92-byte header) that carries one transaction to its shard group | 4 |
| **Transit** | one network carrying another's traffic to and from the whole Internet, for pay | 17 |
| **Transit record** | a station's signed record of where it is, whom it carries for and on what terms | 12.5 |
| **Transit station** | a host that carries batches of other networks between its neighbors in hop carriers, for payment; it holds no network's tables and no key of the links it carries | 2, 10.12, 12.5, 20 |
| **Transit topic** | a transit operator's own topic, on which its stations' transit records travel | 12.5 |
| **Transit-free backbone** | a network that reaches the whole Internet by peering alone | 18 |
| **Tunnel** | a link made of unicast: each packet is wrapped in an outer header addressed to the far end | 17 |

## U

| Term | Meaning | Defined in |
|---|---|---|
| **Underlay** | the network that carries an overlay's or a tunnel's outer packets | 2, 19 |
| **Unit topic** | a topic for one bucket, site, zone, network or stream; never one for a whole application | 16 |
| **Unrecovered** | the final state of a gap that no reachable cache could fill; counted and reported | 6.7 |
| **Upstream** | the next hop toward the terminus | 7.2 |
| **Usage root** | the hash that joins the trees of a period's leaves, one tree per metered direction | 11.6 |
| **Usage summary** | the reconciled totals and tree roots of a period | 11.5 |
| **USE method** | for every resource on a path, check utilization, saturation and errors; saturation and errors first | 23 |
| **Utilization** | how busy a resource is | 13, 23 |

## V

| Term | Meaning | Defined in |
|---|---|---|
| **Validator cache** | a stock server that hands a virtual network's grants to routers as origin assertions (RFC 8210) | 16 |
| **Verification ladder** | the bottom-up order of checks: link, host join, switch, router tree, frames, daemon | 15 |
| **Via locator** | a locator of a route record that names a transit station the gateway is reached through | 12.5, 20 |
| **View of spends** | a source that says whether an output has been spent | 8, 9, 21, 22 |
| **Virtual network** | a set of gateways carrying packets for one owner, named by a topic whose owner is proven on chain and defined by signed records | 2, 12.1 |
| **Virtual private cloud** | a tenant's software-built network inside a cloud provider | 19 |
| **VXLAN** | Virtual Extensible LAN (RFC 7348): an overlay that wraps Ethernet frames in UDP | 19 |

## W

| Term | Meaning | Defined in |
|---|---|---|
| **Web node** | a machine that serves a site from proven records behind a front server | 16 |
| **Wholesale carrier** | a network whose customers are networks | 18 |
| **Withdrawal** | a record at a higher sequence that has already expired; nothing is in force after it | 12.7, 20 |
| **Withdrawn** | a registration whose output has been spent | 9 |
| **Work rule** | how many leading zero bits a header's hash must have for the sec an address claims | 9 |

## Z

| Term | Meaning | Defined in |
|---|---|---|
| **Zone** | one or more cloud data centers with their own power and network | 19 |
