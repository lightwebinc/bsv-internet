# Documentation Index

Every document here is a draft, unpublished. No BRC number is assigned.

## Documents

- **[DESIGN.md](../DESIGN.md)**: the overview of the set, in reading order
- [Architecture](architecture.md): the layers, transactions, addresses,
  routing and security in depth (informational)
- [A: Internet Postage](brc-tbd-internet-postage.md): who answers for the
  traffic. The sheet, the stamp, the carrier, a door's check in order, and
  the topic interest profiles (bought topics, host stamps, provable topics)
- [T: BEEF over IP](brc-tbd-beef-over-ip.md): carriers across an IP
  network: link frames, the unicast link, the carrier on a topic, the same
  carrier twice
- [C: Certified Addresses on BSV](brc-tbd-certified-addresses.md): an
  IPv6 address only one key can claim, proven by a mined registration;
  network prefixes derived from a network's name
- [E: IP over BEEF](brc-tbd-ip-over-beef.md): IP packets in signed,
  sealed batches between gateways, carried by document T;
  checks in order; forwarding; transit and border roles
- [D: Payment Channel for Metered Service](brc-tbd-payment-channel.md):
  carriage paid as it is metered, prepaid or net-settled each period, the
  lower of two meters settling
- [F: Virtual Networks](brc-tbd-virtual-networks.md): grants, routes,
  network and peering records, transit stations, grants checked by stock
  routers, and borders to the Internet

- [The network engineering guide](guide/README.md): the formats and
  designs of this repository taught chapter by chapter, with figures, a
  field reference, a register of ports and codes, and a glossary. The
  multicast network has a guide of its own, beside its specifications

- [Vectors from a second generator](vectors.md): an independent reader
  and generator for the formats of A, C, D, E and F, what it checks both
  ways, and where the text was not enough

- [Filing the drafts as BRCs](filing.md): the form upstream uses, how
  the numbers are chosen, the one command that writes the files to file,
  and what must be true first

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
