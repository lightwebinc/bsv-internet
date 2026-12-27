# Glossary terms from chapters 17 and 18

A working list for the glossary appendix. Each term is defined where the
chapter first uses it.

| Term | Meaning | Chapter |
|---|---|---|
| Access network | a network that connects homes and offices and buys transit | 18 |
| AMT | Automatic Multicast Tunneling (RFC 7450): a receiver with no multicast path asks a relay at the edge of a multicast network for groups, and takes them inside UDP | 17 |
| AMT gateway | the receiving end of an AMT tunnel, on a host or a site router. Not the gateway of Chapter 10 | 17 |
| AMT relay | the sending end of an AMT tunnel, at the edge of an island | 17 |
| Anycast | one unicast address announced from several places; routing delivers each packet to the nearest | 17 |
| Any-source multicast | multicast in which a receiver joins a group and takes traffic from every sender to it. Not used between domains | 17 |
| Autonomous system (AS) | a network under one operator with its own routing policy | 17 |
| Border policy | what a network accepts and announces at its edges, for unicast routes, multicast and gateways | 18 |
| Content network | a network that holds services and peers widely, buying little or no transit | 18 |
| Crossing | a way to get traffic from one island to another, or to a consumer, over the unicast Internet | 17 |
| ESP | the IPsec Encapsulating Security Payload (RFC 4303); in tunnel mode, an encrypted tunnel | 17 |
| Exchange point | a shared switch fabric where many networks meet to peer | 17 |
| GRE | Generic Routing Encapsulation (RFC 2784, RFC 7676): a plain tunnel | 17 |
| Inner packet | the packet a tunnel carries, as the island's routers see it | 17 |
| Island | a set of routers under one operator that forward this system's groups natively | 17 |
| MBone | the experimental multicast network of the 1990s, built from tunnels between research sites | 17 |
| Multicast peering segment | a segment of an exchange point that forwards IPv6 multicast between members | 18 |
| Outer header | the unicast header a tunnel puts in front of the inner packet | 17 |
| Peering | two networks exchanging traffic for each other's customers only | 17 |
| Regional provider | a network that peers where it can and buys transit for the rest | 18 |
| Route origin validation | checking that an AS is allowed to originate a prefix (RFC 6811) | 18 |
| Scope boundary | a router interface setting that keeps groups of a scope from crossing it | 18 |
| Settlement-free peering | peering in which neither side pays the other | 18 |
| Shared submit address | the anycast address senders use to reach the nearest ingress proxy | 17 |
| Source filtering | dropping packets whose source address does not belong to the port they came from (BCP 38, BCP 84) | 18 |
| Tier | a network's place in the Internet's business relationships: who it pays for transit, and who pays it | 18 |
| Transit | one network carrying another's traffic to and from the whole Internet, for pay | 17 |
| Transit-free backbone | a network that reaches the whole Internet by peering alone | 18 |
| Tunnel | a link made of unicast: each packet is wrapped in an outer header addressed to the far end | 17 |
| Wholesale carrier | a network whose customers are networks | 18 |
