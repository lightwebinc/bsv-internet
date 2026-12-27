# Glossary terms defined in Chapter 16

Working list for the glossary appendix. One line per term, with the
chapter that defines it.

| Term | Meaning | Chapter |
|---|---|---|
| attachment (hand-off) | the device or 802.1Q sub-interface where a gateway meets one virtual network's plain IPv6 | 16 |
| blob topic | the topic that carries a bucket's stored pieces, `tm_bstoreblob_<bucket>` | 16 |
| catch-up | how an overlay host fills what it missed, from a peer host over HTTP, never from the plane | 16 |
| chain view | a service a component asks whether an output is still unspent | 16 |
| closure | an object as stored: its blobs, each named by its hash, under one root hash | 16 |
| control topic | the one topic that carries a virtual network's records, `tm_bvpc_<id>` | 16 |
| distributing relay | an interest relay that also hands objects on to hosts behind it | 16 |
| front server | the stock web server that ends TLS before a web node; the only part that faces the Internet | 16 |
| header daemon | the local program that checks block headers from several sources and serves block roots on loopback | 16 |
| header lane | a stream of bare 80-byte block headers from an edge to a host | 16 |
| header source | anything that proposes block headers to the header daemon; it is checked, not trusted | 16 |
| locator | the address, port and priority at which a gateway takes a link, carried in its route record | 16 |
| lookup service | a named question an overlay host answers with proofs, `ls_<name>` | 16 |
| module | an application's rules loaded into the overlay engine: what it admits to a topic and what it answers | 16 |
| object lane | a stream of delivery records from an edge to a host | 16 |
| overlay bridge | the program that connects an overlay host to the plane: lanes in, publishing and interest out | 16 |
| overlay engine | the program that verifies, stores and answers for application topics | 16 |
| overlay host | a machine that runs the engine, usually with a bridge and a header daemon | 16 |
| provider | a bstore station that keeps blobs, advertises them on chain and serves them over HTTPS | 16 |
| publish point | where a relay accepts objects to send upward to the plane | 16 |
| records topic | the topic that carries a bucket's entries, `tm_bstore_<bucket>` | 16 |
| renderer | the bdns command that reads proven records and writes zone files for a stock name server | 16 |
| settlement leg | the path by which a component gets a transaction mined | 16 |
| storage gateway | the bstore part that speaks S3 to clients and proves what it reads | 16 |
| submit facade | the bridge's HTTP door: one submit that reaches the plane and the local engine | 16 |
| topic on demand (ask) | a topic a host starts to carry because a local application asked, for a lifetime | 16 |
| unit topic | a topic for one bucket, site, zone, network or stream; never one for a whole application | 16 |
| validator cache | a stock server that hands a virtual network's grants to routers as origin assertions (RFC 8210) | 16 |
| web node | a machine that serves a site from proven records behind a front server | 16 |
