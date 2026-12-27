# Glossary terms defined in Part III

Working list for the glossary appendix. One line per term, with the
chapter that defines it.

| Term | Meaning | Chapter |
|---|---|---|
| any-source join, `(*,G)` | a join that asks for a group from whoever sends to it | 14 |
| bonding (link aggregation) | several links used as one; each flow rides one member | 13 |
| egress group | a group a listener re-sends into, for a domain behind it | 14 |
| egress queue | where a switch holds a frame copy waiting to leave a port | 13 |
| fabric VLAN | the VLAN that carries the multicast frames and repair, and nothing else | 13 |
| failure domain | the set of things that stop together when one thing fails | 13, 14 |
| first-hop router | the router attached to a source's segment | 14 |
| hop limit | the IPv6 field a router decrements; a frame sent with 1 never crosses a router | 15 |
| last-hop router | the router attached to a receiver's segment; it speaks MLD to hosts | 14 |
| MLD | Multicast Listener Discovery: how an IPv6 host tells its segment which groups it wants; version 2 can name sources | 13 |
| MLD querier | the device that periodically asks hosts to report their groups | 13 |
| MLD snooping | a switch reading MLD reports to send each group only to ports that asked | 13 |
| multicast table | a switch's or router's list of groups (and sources) with their member ports | 13 |
| numbering plan | the written allocation of prefixes, source addresses, scope, group ID, shard bits and group ranges for a site | 14 |
| PIM | Protocol Independent Multicast: how routers build multicast trees between segments | 14 |
| receive-side scaling | a NIC spreading packets across receive queues by a hash of addresses and ports | 13 |
| rendezvous point | the meeting router any-source multicast needs; not used with source-specific joins | 14 |
| reverse path rule | a router accepts a source's frames only on the interface its unicast route to that source uses | 14 |
| saturation | work waiting or dropped for lack of room | 13 |
| scope boundary | where an operator stops groups of a scope from leaving | 14 |
| shared (anycast) address | one unicast address held by several proxies, for the submit side only | 14 |
| source list | the source addresses a receiver joins a group for | 14 |
| source-specific join, `(S,G)` | a join that asks for a group from one named source | 14 |
| source-specific range | the group range a router treats as source-specific; here `FF0X::B` must be added to it | 14, 15 |
| tier | a retry endpoint's rank; listeners try the lowest number first | 14 |
| utilization | how busy a resource is | 13 |
| verification ladder | the bottom-up order of checks: link, host join, switch, router tree, frames, daemon | 15 |
