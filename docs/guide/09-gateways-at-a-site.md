# Chapter 9: Gateways at a site

**In this chapter** you will learn to:

- name what a site gateway attaches to, on the site side and on the
  network side
- say where a gateway's records, headers and meter come from, and what
  each needs from the site's network
- write a firewall rule for a gateway from its own signed record
- place a gateway on a site that already runs the multicast network
- predict how a gateway behaves when the network piece under it fails
- read one carrier crossing one TCP connection with `beefcat`

Chapters 4 to 8 gave the formats. This chapter attaches the programs
that speak them to a site. It stays on the network side: what each one
needs from the network, and what the network sees of it.

This chapter prints port numbers. With Appendix B it is one of the two
places in this guide that do. Every number below is a default in public
code, named with the setting that changes it.

## 9.1 The parts, and what each touches

| Component | Settlement (the chain) | The multicast network | IP over BEEF | How it reaches the rest |
|---|---|---|---|---|
| bgateway | mines its sheet and registration; reads roots | the network's topic, through an edge, with topic interest for that topic | yes: it is the plane | itself |
| bvpc | records' stamps are mined | one control topic per network, through its host's bridge | no | an overlay host |
| bflow | funding, commitments, settlement | no | meters it | a link between two stations |
| beefcat | mines postage; reads roots | no: one TCP stream | no | none: a socket |

"Mined" in the first column means outbound HTTPS to a *settlement leg*
(a miner's transaction service) and to a *chain view* (a service or node
that answers "is this mined, and where"). Both are named by the operator.
They are ordinary Internet egress.

Two things in this table belong to the multicast network and are taught
in its guide,
[Chapter 10, *Joining overlay services*](https://github.com/lightwebinc/bsv-multicast/blob/main/docs/guide/10-overlay-services.md):
the **overlay host**, which keeps and serves signed records and is
reached over HTTP, and the **edge**, which delivers a topic to whoever
asked for it. A gateway uses both as a client. It never joins a
multicast group itself.

Three facts hold for every part here.

1. **A gateway link is unicast.** A site with no multicast network at
   all can run a gateway: links, records over HTTP and headers are
   enough. The network's topic carries what links do not: packets to
   groups and to destinations no route names, where the multicast
   network reaches.
2. **Nothing is believed because of where it came from.** Every record
   and every batch is checked against block headers the checker obtained
   itself. That is why each part needs a *header source*.
3. **One topic per network.** A virtual network has its own topic for
   packets and its own control topic for records, never one shared by
   many networks, so a host that asks for one network's topic receives
   that network and nothing else.

## 9.2 bgateway

![A site gateway between a site and its links, with records, headers, meter and an optional validator cache](figures/fig-09-bgateway.svg)

*Figure 9-1. A site gateway on the network side.*

A **gateway** carries a site's IPv6 packets in sealed batches (Chapter
6, *IP over BEEF*). On the network side it has five attachments.

| Attachment | Toward | Transport | What it carries |
|---|---|---|---|
| The hand-off | the site | a data device of its own, or an 802.1Q sub-interface, bound to exactly one virtual network | plain IPv6; nothing else is forwarded |
| A link | another gateway, a transit station or a border | a stream of length-prefixed frames to the address and port (the *locator*) in that gateway's route record; the specification claims no port | sealed batches, both ways |
| The network's topic | every member | through an edge, as any topic | batches sealed to a key for one period |
| Records | two or more overlay hosts | HTTP lookup (`ls_bvpc`), and the control topic | grants and routes |
| Headers | a header service | HTTP, usually loopback | block roots |

The specification claims **no port** for a gateway link: each gateway
publishes its locator, address and port, in its route record, and a peer
dials what the record says. A firewall rule for a gateway is therefore
written from its own record.

Each virtual network on a gateway has its own routing table, its own
device and its own identity, so two networks may use the same inner
prefix on one gateway and a packet never leaves the table it arrived in.
To a site router this looks like a VRF with one attachment.

A gateway checks a packet from the site before it sends it: IPv6 only,
the source inside a grant this gateway holds, no source routing, within
the inner size limit. Each refusal has its own counter (Chapter 6), and
those counter names are the vocabulary for diagnosing a gateway.

## 9.3 bvpc

**bvpc** is the control plane as records: a network's owner signs which
keys are members and which prefixes each may use, and each gateway signs
where its prefixes live (Chapter 8, *Virtual network records*). On the
network side bvpc is an overlay module and a command.

- One **control topic** per network, `tm_bvpc_<id>`: the first 56 hex
  digits of the network's TopicID. Overlay hosts carry it like any
  application topic.
- One **lookup service**, `ls_bvpc`, asked over the engine's HTTP port.
  A gateway asks every host it is given, also hears the control topic, takes
  the highest sequence any gives, and uses no record past its expiry.
  A host that lies can only withhold.
- For **stock routers**: grants can be exported as origin assertions
  and served by a validator cache over the RPKI-to-router protocol (RFC
  8210). A site router then speaks ordinary external BGP with each
  gateway and permits only prefixes whose origin validates. Neither the
  gateway nor the records speak BGP; a stock daemon does.

## 9.4 bflow

**bflow** meters what a station carries for a neighbor and settles it
(Chapter 7, *The payment channel*). It adds no plane. Between two
stations its messages travel inside a signed, authenticated session
(BRC-103) between the two stations; on a gateway, a meter beside the
forwarding path counts carriage per channel, and the channel's state is
published to the gateway as a feed that says, per payer, whether to
forward, slow or drop. When the feed goes stale the gateway holds the
last state for a set number of windows, then slows a funded subject;
staleness alone never drops.

[bgateway](https://github.com/lightwebinc/bgateway) and
[bflow](https://github.com/lightwebinc/bflow) are published as source.
Their defaults are not listed here; the behavior above is what the
specifications fix.

> **Privacy and provenance.** On a link, a station in the middle sees
> two gateway addresses, sizes and timing, and a signed record around a
> sealed body. It can prove which key sent each batch and that the key
> committed coin; it cannot read a packet. Inner addresses are inside
> the seal. Records are public by design: who is a member of a network,
> and which prefixes it holds, can be read by anyone who knows the
> network's name.

## 9.5 Headers

Every check in this guide ends at a block header. A gateway therefore
needs headers it can trust without trusting whoever handed them over. It
reads block roots by height from a **header service**, over HTTP and
usually on loopback. The header daemon, `bheaderd`, serves them on
`127.0.0.1:8090` by default (`-listen`). It takes headers from the
sources its operator names, checks every one, and keeps the chain with
the most work.

Give it several sources, of different kinds. A source that lies is
caught: its header fails the work or the chain rules, and is refused and
counted. A source that goes silent can only delay the daemon. One source
is a single point of failure for every proof on the gateway. The
multicast guide's Chapter 10 describes the daemon, its sources and its
figure in full.

> **Privacy and provenance.** A header source learns that someone at
> your address follows the chain. It does not learn which transactions
> you care about, because headers are fetched whole and proofs are
> checked locally.

## 9.6 beefcat: an object crossing a socket

**beefcat** is netcat for a BEEF carrier. It is not a member of the
stack; it is the smallest thing that shows the stack's idea on one TCP
connection, and it is a useful probe.

```console
receiver$ beefcat -l 9000 -k <sender's key> > received.txt
sender$   beefcat receiver.example.com 9000 < message.txt
```

These two lines follow the tool's published quickstart; they were not
run on the writing host.

The far end proves three things before it writes a byte: the bytes are
the ones sent, a named key signed them, and that key had postage mined
on the chain (Chapter 4, *Postage*). It needs only block headers, from
the sources it chooses.

What a capture of one short message shows, from the capture published
with the tool:

| Step | Direction | Payload |
|---|---|---|
| TCP opens | sender to listener | none |
| The listener speaks first | listener to sender | a signed greeting of 184 bytes: a fresh challenge and a one-time key for this connection |
| The stream | sender to listener | one write of 2,783 bytes for a 98-byte message |
| The verdict | listener to sender | one line of 72 bytes |


Of the 2,783 bytes, most are not the message. They are the mined sheet
and its Merkle path: the proof travels with the data. That ratio is the
cost of a first packet that proves itself, and it is why Chapter 6
batches many IP packets under one carrier.

Because the listener's challenge is signed into the stream, a recording
sent again is refused. Because the stream is sealed to the one-time key
in the greeting, a recording opens for no one later, the receiver
included. Wireshark has no dissector for it and shows TCP data.

There is no default port: the listener is told one.

## 9.7 One site with a gateway

![A site LAN behind a gateway, the services the gateway asks, its links to peer gateways, and the optional multicast network](figures/fig-09-site.svg)

*Figure 9-2. A site with a gateway. The dashed box on the right is
optional: only a site that also uses the network's topic has it.*

The gateway has two attachments: the site LAN whose packets it carries,
and a service segment where it reaches what it depends on. Everything
it speaks is unicast. Where the site also runs the multicast network
(the worked site of the multicast guide), the gateway sits on that
site's delivery segment like any other consumer, and nothing new goes
on the fabric.

| Host | Address | Runs |
|---|---|---|
| Gateway | `2001:db8:0:3::90`, and the site LAN | the site gateway, its meter, a header daemon |
| Overlay hosts | `2001:db8:0:3::50`, `::51` | the engine with the bvpc module: the network's records |
| Interest relay (only with the topic) | `2001:db8:0:3::2` | relays topic interest from this segment toward the edge |

Two overlay hosts are the minimum: a gateway that asks two hosts cannot
be fooled by one that withholds.

### The network's topics

The two topics of the example network. The table is the output of the
chapter's generator (`tools/examples-ch09/`), which calls the public
repositories' own naming functions.

| Unit | Topic | TopicID starts |
|---|---|---|
| bvpc control topic | `tm_bvpc_a9f13453…f2f6c328` | `61f92f0f` |
| The virtual network's packets | `tm_example_network` | `a9f13453` |

The control topic is named from the network's own TopicID, so whoever
knows the network's name can derive where its records are. On a multicast network each topic falls in a group that other
topics may share; which group, and how a receiver sorts topics apart,
is in the multicast guide, Chapter 2.

### Ports and flows

This is the matrix a firewall is written from. Each row is unicast.

| From | To | Transport, port | Why |
|---|---|---|---|
| a gateway | a peer gateway | TCP, the port in the peer's route record | sealed batches |
| a gateway | two or more overlay hosts | TCP 8280 | records (`ls_bvpc`) |
| a gateway | the interest relay or edge | UDP, the topic interest port | topic interest for the network's topic |
| an edge | a gateway | TCP, an object lane, as to any consumer | the network's topic in: batches sealed for one period |
| a gateway | an ingress of the multicast network | TCP, as any sender | the network's topic out |
| a gateway | the header daemon | TCP 8090, loopback | block roots |
| a site router | a validator cache | TCP, the cache's port | origin assertions (RFC 8210) |
| a gateway | a settlement leg, a chain view | HTTPS | its sheet and registration out; "is it mined" in |

The first row is the one that differs from every other service on the
site: there is no fixed number to write. The rule comes from the route
record.

The rows that touch the edge and the ingress are the gateway acting as
a consumer and a sender of the multicast network. Their ports are that
network's defaults, listed in the multicast guide's Chapter 10.

## 9.8 What breaks, and who notices

| The piece that fails | Who notices first | What users see | What heals it |
|---|---|---|---|
| A gateway link | both gateways | packets to that site take another path or stop | the link reopens; forwarding follows the records |
| The overlay hosts a gateway asks | the gateway: lookups fail | nothing at first: it keeps the records it holds and uses none past its expiry | another host; the control topic |
| The header source | every verifier on the gateway | proofs for new blocks cannot be checked; "not found" is treated as "not yet", never as "false" | a second source of another kind |
| The meter's feed | the gateway: the feed goes stale | the last state holds for a set number of windows, then a funded subject is slowed; staleness alone never drops | the feed returns |
| The edge or the interest relay | the gateway: no answer to interest | after the lifetime, the network's topic stops arriving; links are not affected | interest is announced again at every refresh |
| A settlement leg | the gateway's operator | a new sheet or registration cannot be mined; traffic on stamps already mined goes on until the sheet runs out of stamps or passes the receivers' age limit (144 blocks by default) | another leg |

Chapter 15, *Operating it*, builds the diagnosis ladder from the second
column.

## Summary

| Idea | What to remember |
|---|---|
| A gateway's attachments | the hand-off to the site, links, the network's topic, records, headers |
| Ports | a gateway link claims none; its address and port are in a signed route record |
| Tenancy | one table, one device and one identity per network: to a site router, a VRF with one attachment |
| Records | `ls_bvpc` on two or more overlay hosts, and the control topic; the highest sequence wins; a host that lies can only withhold |
| Stock routers | grants exported as origin assertions over RFC 8210; a stock daemon speaks BGP, the gateway does not |
| Meter | counts carriage per channel; a stale feed slows, never drops |
| Headers | several sources of different kinds, never one |
| Placement | off the fabric, on a unicast segment; a gateway never joins a group |

## Review questions

1. You are writing a firewall rule for a gateway's link. Where do you
   find the port?
2. Two virtual networks on one gateway use the same inner prefix. Why do
   their packets never mix?
3. A gateway is given three overlay hosts. One of them serves an old
   grant. What does the gateway use, and what can a lying host achieve?
4. A site router speaks BGP with a gateway. Which program on the gateway
   side speaks it, and what makes the router accept a prefix?
5. The meter's feed to a gateway stops. What happens to a funded
   payer's traffic, in order?
6. What does a station between two gateways learn from a sealed batch,
   and what can it prove?
7. Can a site with no multicast network run a gateway? What does it
   lose?
8. In the `beefcat` capture, a 98-byte message crossed as 2,783 bytes.
   What are the other bytes, and what does Chapter 6 do about that
   ratio?

### Answers

1. In the peer gateway's route record: it carries the locator, address
   and port. The specification claims no fixed port.
2. Each network has its own routing table, its own device and its own
   identity on the gateway, and a packet never leaves the table it
   arrived in.
3. It asks every host, also hears the control topic, and takes the
   highest sequence any gives; it uses no record past its expiry. A host
   that lies can only withhold.
4. A stock routing daemon, not the gateway. The router permits only
   prefixes whose origin validates against assertions exported from the
   grants and served by a validator cache (RFC 8210).
5. The gateway holds the last state for a set number of windows, then
   slows the subject. Staleness alone never drops.
6. It learns the two gateway addresses, the sizes and the timing. It
   can prove which key sent each batch and that the key committed coin.
   It cannot read the packets or see the inner addresses.
7. Yes. Links, records over HTTP and headers are all unicast. It loses
   what the topic carries: packets to groups and to destinations no
   route names (counted `out_no_route`), and hearing the control topic.
8. The mined sheet and its Merkle path: the proof travels with the
   data. Chapter 6 batches many IP packets under one carrier.

## Specifications

- [C: Certified addresses](../brc-285-certified-addresses.md),
  [D: Payment channel](../brc-287-payment-channel.md),
  [E: IP over BEEF](../brc-286-ip-over-beef.md) (sections 5 and 6: the
  gateway's tenancy and forwarding; "Ports: none claimed"),
  [F: Virtual networks](../brc-288-virtual-networks.md) (section 10:
  stock routers)
- [A: Internet Postage](../brc-283-internet-postage.md): the carrier
  that `beefcat` sends
- BRC-148, BRC-149 and BRC-223, and the block header service draft, in
  [bsv-multicast](https://github.com/lightwebinc/bsv-multicast/tree/main/docs)
- BRC-24 (lookup on an overlay host), BRC-103 (the authenticated
  session)
- Each component's own documentation:
  [bvpc](https://github.com/lightwebinc/bvpc),
  [bheader](https://github.com/lightwebinc/bheader),
  [beefcat](https://github.com/lightwebinc/beefcat)
- RFC 8210 (RPKI to router), RFC 6811 (origin validation)
