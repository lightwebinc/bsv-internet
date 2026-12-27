# Glossary terms defined in Part I

A working list for the glossary appendix. Each term is defined where the
chapter number says.

| Term | Chapter | Short meaning |
|---|---|---|
| Accountability | 1 | a key with committed coin answers for every unit of traffic |
| Batch | 2 | one signed record holding 1 to 256 IP packets, or one control body |
| BEEF | 2 | a transaction packaged with the Merkle paths that prove its ancestors were mined |
| Block header | 1 | the 80-byte summary of a block; the footing of every proof |
| Border | 2 | a gateway granted to join two networks, or a network and the Internet |
| Carrier | 1 | a small transaction that spends a stamp, is never mined by default, and holds one signed record |
| Certified address | 1, 3 | an IPv6 address whose interface identifier is a hash over its owner's mined registration |
| Collision count | 3 | 0 to 2; raised when duplicate address detection finds a certified address in use |
| Derived prefix | 3 | a /48 in `fd00::/8` computed from a network's TopicID |
| Door | 2 | whoever checks a stamp before acting on a request |
| Edge | 2 | a listener that delivers to consumers the topics each asked for |
| Gateway | 2 | a station that carries a site's IPv6 packets in signed, sealed batches |
| Grant (member grant) | 1, 3 | the owner's signed word that a key may use given prefixes |
| Group ID | 3 | bytes 12 and 13 of a group address; `0x000B` |
| Header source | 2 | a station's own view of the chain's headers by height |
| Index | 3 | bytes 14 and 15 of a group address: plane and shard |
| Internet mark | 3 | the field of a grant that makes its gateway an Internet border |
| Lane | 3 | one TCP stream carrying one class of object in one grammar |
| Link | 2 | a stream between two gateways of one network, sealed to one-time keys |
| Listener | 2 | a host that joins groups, checks sequence numbers and asks for what is missing |
| Locator | 3 | the underlay address, port, priority and weight at which a gateway is reached |
| Merkle path | 1 | the short proof that ties a transaction to a block header |
| Modifier | 3 | 16 random bytes; each gives one certified address under a registration |
| NACK | 2 | a request to send a missing frame again |
| Object | 2 | one unit the system moves whole |
| Overlay | 2 | what stations build on the underlay: topics, virtual networks, links |
| Plane | 3 | a block of the index space with its own shard key and width |
| Privacy | 1 | stations in between cannot read the packets |
| Provable topic | 3 | a topic named `tm_pt_<txid>_<n>` from a mined sheet, whose owner anyone can prove |
| Provenance | 1 | the sender's key, the source address and the network are provable |
| Proxy | 2 | the ingress that numbers each frame and sends it to its group |
| Record of stamps used | 2 | a checker's durable list of stamps it has taken |
| Retry endpoint | 2 | a host that keeps recent frames and answers NACKs |
| Route record | 2, 3 | a gateway's signed statement of the prefixes it holds and its locators |
| Scope (underlay) | 3 | how far a multicast group reaches: link, site, organization, global |
| Scope (overlay) | 3 | a set of keys bounded by signatures: a link, a site, a network, a topic |
| sec | 3 | three bits of a certified address stating how much work its block carried |
| Sender | 2 | whoever submits an object to a proxy |
| Shard | 2, 3 | one multicast group of a plane |
| `shard_bits` | 3 | how many top bits of the shard key pick the group |
| Sheet | 1 | a mined transaction whose outputs include stamps |
| Source-specific join, `(S,G)` | 3 | a join of a group for one named source |
| SPV | 1 | checking that a transaction was mined from headers and a Merkle path |
| Stamp | 1 | one output of a sheet, locked to a key derived from its minter's identity |
| Station | 2 | any host that takes part above the underlay and checks proofs |
| Topic | 2, 3 | a named stream of objects; hashed to a TopicID |
| TopicID | 3 | SHA-256 of a topic's name, 32 bytes |
| Topic interest | 2 | the messages by which a consumer tells its edge which topics it wants |
| Transit station | 2 | a host that carries other networks' batches between neighbors, for payment, and reads none |
| Underlay | 2 | the IP network that carries frames and streams between stations |
| Virtual network | 2 | a set of gateways carrying packets for one owner, defined by signed records |
