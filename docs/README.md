# Documentation Index

The six specifications are proposed as BRC-283 to BRC-288 in a
[pull request](https://github.com/bsv-blockchain/BRCs/pull/419) to the BRC repository; the numbers are final when
it merges.

## Documents

- **[DESIGN.md](../DESIGN.md)**: the overview of the set, in reading order
- [Architecture](architecture.md): the layers, transactions, addresses,
  routing and security in depth (informational)
- [A: Internet Postage](brc-283-internet-postage.md): who answers for the
  traffic. The sheet, the stamp, the carrier, a door's check in order, and
  the topic interest profiles (bought topics, host stamps, provable topics)
- [T: BEEF over IP](brc-284-beef-over-ip.md): carriers across an IP
  network: link frames, the unicast link, the carrier on a topic, the same
  carrier twice
- [C: Certified Addresses on BSV](brc-285-certified-addresses.md): an
  IPv6 address only one key can claim, proven by a mined registration;
  network prefixes derived from a network's name
- [E: IP over BEEF](brc-286-ip-over-beef.md): IP packets in signed,
  sealed batches between gateways, carried by document T;
  checks in order; forwarding; transit and border roles
- [D: Payment Channel for Metered Service](brc-287-payment-channel.md):
  carriage paid as it is metered, prepaid or net-settled each period, the
  lower of two meters settling
- [F: Virtual Networks](brc-288-virtual-networks.md): grants, routes,
  network and peering records, transit stations, grants checked by stock
  routers, and borders to the Internet

- [The network engineering guide](guide/README.md): the formats and
  designs of this repository taught chapter by chapter, with figures, a
  field reference, a register of ports and codes, and a glossary. The
  multicast network has a guide of its own, beside its specifications

- [Vectors from a second generator](vectors.md): an independent reader
  and generator for the formats of A, T, C, D, E and F, what it checks both
  ways, and what is still open

## Related specifications

In [bsv-multicast](https://github.com/lightwebinc/bsv-multicast/tree/main/docs):

- BRC-129 to BRC-149: the multicast network and its object frames
- BRC-223: topic interest
- Block header service interface (draft)
- [The multicast guide](https://github.com/lightwebinc/bsv-multicast/blob/main/docs/guide/README.md):
  frames, groups, the object plane, repair, topic interest, the LAN and
  the multicast WAN

## Implementations

| Implementation | Covers |
|---|---|
| [bcommon](https://github.com/lightwebinc/bcommon) | Internet Postage (packages `postage`, `door`, `carrier`, `mint`), certified addresses (package `bca`) and shared encodings |
| [bvpc](https://github.com/lightwebinc/bvpc) | virtual network records, checks, lookup service and command line |
| [bgateway](https://github.com/lightwebinc/bgateway) | BEEF over IP and IP over BEEF: the link, the topic, the site gateway and the transit station |
| [bflow](https://github.com/lightwebinc/bflow) | the payment channel for metered service |
