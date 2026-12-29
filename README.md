# The Accountable Internet: IP over BEEF

Design overview, specifications and a network engineering guide for carrying IP traffic in
objects that prove themselves: each packet batch says who answers for it,
whether its source address is true, which network it belongs to, and who
pays to carry it, and any station can check that from block headers alone.

![Hosts at a site send plain IP to bgateway, which carries it in signed, sealed batches across a transit station to a bgateway at an Internet border, which hands plain IP to traditional networks; every batch proves from block headers who answers, whose address, which network and who pays](docs/figures/system.svg)

> **Status:** the six specifications are proposed as BRC-283 to BRC-288
> in a [pull request](https://github.com/bsv-blockchain/BRCs/pull/419) to the BRC repository. Formats are not frozen
> until their first publish.

## Documentation

- [DESIGN.md](DESIGN.md): the overview, in reading order
- [docs/README.md](docs/README.md): the full document index
- [docs/guide/README.md](docs/guide/README.md): the network engineering
  guide to the Accountable Internet, chapter by chapter
- [bsv-multicast](https://github.com/lightwebinc/bsv-multicast): the
  multicast network these documents build on, with its own
  specifications and its own guide

## License

See [LICENSE](LICENSE) and [NOTICE](NOTICE).
