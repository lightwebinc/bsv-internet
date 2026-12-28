# Chapter 12: Virtual networks across providers

**In this chapter** you will learn to:

- design one network across sites and providers in five steps
- read every record of a worked network of three sites, two providers,
  one peer network and one Internet border
- give a site two providers, or two gateways, and say how traffic moves
  when one fails
- peer two organizations' networks and predict what crosses
- say what a withdrawal stops, and how soon
- say what each provider in the middle can see, what it cannot, and
  what each party can prove afterwards
- compare the result with MPLS L3VPN, SD-WAN overlays and IPsec meshes

Chapter 8, *Virtual network records*, gave the five records. Chapter
6, *IP over BEEF*, gave the gateway that obeys them. This chapter
builds a network with them. Every provider in it does one thing:
forward unicast.

## 12.1 The worked network

![The worked network: three sites, two providers, a peer and a border](figures/fig-12-worked-network.svg)

*Figure 12-1. Three sites of network X on two providers, a peer network
Y met at a border gateway P, and the Internet reached through
gateway B.*

| Part | In the example |
|---|---|
| Network X | named `tm_example_network`, space `fda9:f134:533e::/48` (Chapter 3, *Addressing scopes*) |
| Site A, an office | `fda9:f134:533e:a::/64`, gateway A, on both providers |
| Site B, in a first cloud | `fda9:f134:533e:b::/64`, gateway B, on both providers, marked as the Internet border |
| Site C, in a second cloud | `fda9:f134:533e:c::/64`, gateway C, on the second provider only |
| Provider 1 | AS 64496, the regional provider of Chapter 10, *The Internet and its tiers*; customer addresses `2001:db8:1001::/48` and `2001:db8:1002::/48` |
| Provider 2 | AS 64497; shown here with `2001:db8:2001::/48` to `2001:db8:2003::/48` |
| Peer network Y | another organization's, space `fdc3:b8ac:e39f::/48` |
| Gateway P | a border gateway at a meeting site, `2001:db8:fe::50`, granted in both networks |

Two notes on the addresses. The documentation range for IPv6 is one
prefix, `2001:db8::/32`, so both providers' addresses are drawn from
it here; in life the second provider's would come from its own
allocation. And the AS numbers in the grants (64512 to 64514) are
private-use numbers, as document F, section 10, asks for: they are
used only between a gateway and its own site router.

### How the example was produced

A record is spent on a stamp from a mined sheet (Chapter 4,
*Postage*), so the command cannot write one with no chain at all. The
transcript in this chapter is the output of bvpc's public command line
run inside bvpc's own test harness: a test chain, a header source and
two overlay hosts, all in one process. The test is
`tools/examples-ch12/network_test.go`; its full output is
`ch12-transcript.txt` beside it.

| In the transcript | Stands for |
|---|---|
| `$X`, `$Y` | each network's flags: its topic, the topic's ownership proof, the header source and the two hosts |
| `<owner-x>`, `<gateway-a>` and the like | 33-byte identity keys |
| `https://overlay-1.example`, `https://overlay-2.example` | the two overlay hosts of the harness |
| `homes/owner-x` and the like | throwaway application homes |

On the test chain a network's topic is a sheet output
(`tm_pt_<sheet txid>_<n>`), not the text `tm_example_network`. The run
therefore declares the example's derived prefix as the network's space
by hand (`-space`). Nothing else was changed. Lines of output that
repeat for every record (the two hosts answering `taken`) are printed
once below and then left out, and long hexadecimal values (stamp
transaction ids, group fields, topic names) are shortened with `...`.
The transcript file has them whole.

## 12.2 Design steps

| Step | Decide | Record | Signed by |
|---|---|---|---|
| 1 | The network's name, its control topic, its member group, its inner size limit and its address space | network | the owner |
| 2 | The prefix: derived from the name, or brought from a registry (Section 12.7) | network (space) | the owner |
| 3 | Each site: its gateway's key, its prefixes, its site name, and whether it is a border | grant | the owner |
| 4 | Where each gateway is reached | route | that gateway |
| 5 | How batches travel: direct links, the network's topic, a transit station; and where the network meets others | route locators, peering, transit | gateways, owners, stations |

### Step 1 and 2: the network

```console
$ bvpc network create -home homes/owner-x -group-hall example_network_hall -group-origin abab...ab -group-id cdcd...cd -space fda9:f134:533e::/48 $X
network record: signed by <owner-x>, sequence 1, until 2026-12-28T20:18:35Z, on stamp 0845...adc3.0 (15 stamps left)
  https://overlay-1.example: taken
  https://overlay-2.example: taken
```

The group names an organization record on chain: the list of members
(Chapter 8). The space is what the owner declares the network's
addresses to be. Every grant route must lie inside it, and "outside
the network" is measured against it (Section 12.6).

### Step 3: grants

```console
$ bvpc grant -home homes/owner-x -member <gateway-a> -prefix fda9:f134:533e:a::/64,64 -as 64512 -site site-a $X
grant to <gateway-a>: signed by <owner-x>, sequence 1, until 2026-12-28T20:18:35Z, on stamp 0845...adc3.1 (14 stamps left)

$ bvpc grant -home homes/owner-x -member <gateway-b> -prefix fda9:f134:533e:b::/64,64 -as 64513 -site site-b -internet $X
grant to <gateway-b>: signed by <owner-x>, sequence 1, until 2026-12-28T20:18:35Z, on stamp 0845...adc3.2 (13 stamps left)

$ bvpc grant -home homes/owner-x -member <gateway-c> -prefix fda9:f134:533e:c::/64,64 -as 64514 -site site-c $X
grant to <gateway-c>: signed by <owner-x>, sequence 1, until 2026-12-28T20:18:35Z, on stamp 0845...adc3.3 (12 stamps left)
```

`/64,64` is a prefix and the longest route the member may publish
inside it. Two things a grant cannot be:

```console
$ bvpc grant -home homes/gateway-a -member <gateway-a> -prefix fda9:f134:533e:d::/64,64 $X
bvpc grant: a holder would refuse this record (wrong_signer): vrec: wrong signer for this kind of record: signed by 03fc41aea6e07ea0, not the network's owner
(exit 1)

$ bvpc grant -home homes/owner-x -member <gateway-c> -prefix 8000::/1 $X
bvpc grant: vrec: invalid field: a grant of 8000::/1: shorter than /16
(exit 1)
```

A gateway cannot grant itself anything. And no grant is wide enough to
act as a default: the floor is /16 for IPv6.

### Step 4: routes

```console
$ bvpc route publish -home homes/gateway-a -prefix fda9:f134:533e:a::/64 -locator [2001:db8:1001::a]:8750,1,10 -locator [2001:db8:2001::a]:8750,2,10 $X
route of <gateway-a>: signed by <gateway-a>, sequence 1, until 2026-12-27T21:18:35Z, on stamp c2e7...39ac.0 (15 stamps left)

$ bvpc route publish -home homes/gateway-b -prefix fda9:f134:533e:b::/64 -prefix ::/0 -locator [2001:db8:1002::b]:8750,1,10 -locator [2001:db8:2002::b]:8750,2,10 $X
route of <gateway-b>: signed by <gateway-b>, sequence 1, until 2026-12-27T21:18:35Z, on stamp 15c6...68cd.0 (15 stamps left)

$ bvpc route publish -home homes/gateway-c -prefix fda9:f134:533e:c::/64 -locator [2001:db8:2003::c]:8750 $X
route of <gateway-c>: signed by <gateway-c>, sequence 1, until 2026-12-27T21:18:35Z, on stamp f626...8d4e.0 (15 stamps left)
```

A locator is an outer address and port, then a priority (lower first)
and a weight. Gateway A lists one address at each provider. A route
lives an hour by default and a grant a day, so a gateway that stops
republishing drops out by itself.

A gateway cannot publish what it was not granted:

```console
$ bvpc route publish -home homes/gateway-c -prefix fda9:f134:533e:a::/64 -locator [2001:db8:2003::c]:8750 $X
bvpc route publish: a holder would refuse this route: vrec: a route without prefix authority: no live grant gives 03e2f4e9cccf9d52 the prefix fda9:f134:533e:a::/64
(exit 1)

$ bvpc route publish -home homes/gateway-c -prefix fda9:f134:533e:c::/64 -prefix ::/0 -locator [2001:db8:2003::c]:8750 $X
bvpc route publish: a holder would refuse this route: vrec: a route without prefix authority: no live grant makes 03e2f4e9cccf9d52 the network's Internet border
(exit 1)
```

The command refuses before it spends a stamp, with the answer every
holder would give. This is the control plane's whole security model in
two lines: there is no session to hijack and no neighbor to trust,
only records that pass the twelve checks of document F, section 4, or
do not.

### Step 5: how batches travel

| Way | What it is | Choose it when | Its cost |
|---|---|---|---|
| **Direct links** | a TCP stream between each pair of gateways at different sites, sealed with one-time keys (documents T section 3, E section 4.1) | always: it is the default and needs only unicast | a full mesh of streams; every gateway needs a locator others can reach |
| **The network's topic** | batches published as objects to the network's own topic on the multicast fabric (the multicast guide, [Chapter 5, *The object plane, gaps and repair*](https://github.com/lightwebinc/bsv-multicast/blob/main/docs/guide/05-object-plane-and-repair.md)), sealed to a key of the period (documents T section 4, E section 4.2) | members sit at edges of the fabric and one send should reach every site | a site with several gateways delivers topic traffic more than once; topic traffic does not cross a border |
| **A transit station** | a third party that carries the two gateways' link in hop carriers; a route's locator names it with `via` (document E, section 3.10) | a gateway has no address the others can reach, or the path between two providers is poor | the station checks stamps and signatures and may ask for a funded channel (Chapter 11, *The payment channel*). It holds no key of the link and reads no packet. It can drop or delay |
| **A border** | a gateway granted in two networks (Section 12.5), or marked for the Internet (Section 12.6) | traffic must leave the network | the first sender's proof ends at the border |

No routing protocol runs between gateways. Each reads the records,
checks them and builds its table.

### The view

Anyone holding the network's flags can read it:

```console
$ bvpc show $X
network <network x>
  id <topic id of x>, owner <owner-x>, carried as tm_bvpc_4d96...7ce1
in force (9):
  grant to <gateway-b>: member, AS 64513, site "site-b", sequence 1, until 2026-12-28T20:18:35Z
    fda9:f134:533e:b::/64 (to /64)
  grant to <gateway-p>: border, no AS number, site "meet", sequence 1, until 2026-12-28T20:18:35Z
    fda9:f134:533e:f::/64 (to /64)
  grant to <gateway-c>: member, AS 64514, site "site-c", sequence 1, until 2026-12-28T20:18:35Z
    fda9:f134:533e:c::/64 (to /64)
  grant to <gateway-a>: member, AS 64512, site "site-a", sequence 1, until 2026-12-28T20:18:35Z
    fda9:f134:533e:a::/64 (to /64)
  route of <gateway-b> by its grant: site "site-b", preference 100, sequence 1, until 2026-12-27T21:18:35Z
    ::/0, fda9:f134:533e:b::/64 at [2001:db8:1002::b]:8750 (priority 1, weight 10), [2001:db8:2002::b]:8750 (priority 2, weight 10)
  route of <gateway-c> by its grant: site "site-c", preference 100, sequence 1, until 2026-12-27T21:18:35Z
    fda9:f134:533e:c::/64 at [2001:db8:2003::c]:8750 (priority 1, weight 1)
  route of <gateway-a> by its grant: site "site-a", preference 100, sequence 1, until 2026-12-27T21:18:35Z
    fda9:f134:533e:a::/64 at [2001:db8:1001::a]:8750 (priority 1, weight 10), [2001:db8:2001::a]:8750 (priority 2, weight 10)
  network record: sequence 1, until 2026-12-28T20:18:35Z
    control topic tm_pt_84a6...47dd_2
    group example_network_hall abab...ab cdcd...cd
    inner size limit 1280, period 3600s, sealed topic only, prefix derivation 0
    space fda9:f134:533e::/48
  peering with <topic id of y>: sequence 1, until 2026-12-28T20:18:35Z
    imports fdc3:b8ac:e39f:1::/64 (to /64)
    exports fda9:f134:533e:a::/64 (to /64)
    borders <gateway-p>
routes waiting for their authority (1):
  route of <gateway-p> for peer <topic id of y>: site "meet", preference 100, sequence 1, until 2026-12-27T21:18:35Z
    fdc3:b8ac:e39f:1::/64 at [2001:db8:fe::50]:8750 (priority 1, weight 1)
withdrawn (0):
expired (0):
hosts (2):
  https://overlay-1.example: 10 records
  https://overlay-2.example: 10 records
conflicts (0):
differences between hosts (0):

$ bvpc verify $X
good https://overlay-1.example: 10 records, each checked against headers and the owner <owner-x>
good https://overlay-2.example: 10 records, each checked against headers and the owner <owner-x>
```

This view was taken after the peering of Section 12.5. `show` and
`verify` look at one network. The route gateway P publishes by peering
depends on network Y's peering record, which this view does not hold,
so it is listed as waiting; a border gateway, which holds both
networks, judges it in full.

> **Privacy and provenance.** Every line above is public to anyone who
> reads the control topic: member keys, prefixes, site names, locators.
> The records are evidence, not secrets. What they prove is who
> granted what to which key, in which order, each on a stamp mined
> before it was used.

## 12.3 Stock routers at a site

A site's own routers need not understand records. A gateway hands them
its network's routes by ordinary BGP, and the records become the
routers' origin-validation data (document F, section 10):

```console
$ bvpc export assertions $X
```

```json
{
  "slurmVersion": 1,
  "validationOutputFilters": {
    "prefixFilters": [],
    "bgpsecFilters": []
  },
  "locallyAddedAssertions": {
    "prefixAssertions": [
      {
        "asn": 64512,
        "prefix": "fda9:f134:533e:a::/64",
        "maxPrefixLength": 64,
        "comment": "bvpc network 4d963912ab8eb03b, grant to 03fc41aea6e07ea0, sequence 1"
      },
      {
        "asn": 64513,
        "prefix": "fda9:f134:533e:b::/64",
        "maxPrefixLength": 64,
        "comment": "bvpc network 4d963912ab8eb03b, grant to 038bcefb68fdf6ba, sequence 1"
      },
      {
        "asn": 64514,
        "prefix": "fda9:f134:533e:c::/64",
        "maxPrefixLength": 64,
        "comment": "bvpc network 4d963912ab8eb03b, grant to 03e2f4e9cccf9d52, sequence 1"
      }
    ],
    "bgpsecAssertions": []
  }
}
```

```text
bvpc: not exported: grant to <gateway-p> (sequence 1) has no AS number
```

The file is in the format of RFC 8416. A validator cache serves it to
the site router (RFC 8210), and the router permits only routes that
validate (RFC 6811) in the network's routing instance. A gateway that
announced a prefix it was not granted would be refused by a router
that has never heard of a grant.

## 12.4 Multi-homing a site

![A site with two providers and a site with two gateways](figures/fig-12-multihomed.svg)

*Figure 12-2. Left: one gateway, a locator at each provider. Right: two
gateways sharing one site name.*

There are two ways, and they compose.

| | One gateway, several locators | Several gateways, one site |
|---|---|---|
| Records | one grant, one route with up to 16 locators | a grant per gateway, each naming the same site; a route per gateway |
| Survives | a provider, or a path | a provider, a path, a gateway, a zone |
| Who chooses the path in | the far end: the lowest priority that is not in a wait, then at random by weight | the far end: the highest route preference with a link up, then a hash of the flow, so one flow stays on one gateway |
| Inside the site | nothing to do | the site's routers see two BGP neighbors |
| Limit | one process, one key | the gateways of one site do not link to each other, and topic traffic arrives once per gateway |

How a far gateway notices a failure (document E, section 4.1):

| Event | Rule |
|---|---|
| Quiet link | an end that has sent nothing for an interval sends a probe; the default interval is 30 seconds, and both ends use the longer of the two they state |
| Dead | no sign of life for two intervals at the end that opened the stream, three at the end that answered |
| A write not taken | a write the peer does not take within 5 seconds ends the stream |
| Next | the dead locator is left at once for another and tried again after a wait that doubles, up to 5 minutes |
| Flows | with several gateways at the site, only the flows of the gateway that went down move |

In the worked network gateway A is reached at provider 1 first
(priority 1) and at provider 2 if that fails. Gateway C has one
locator: if provider 2 fails, site C is unreachable until it returns
or the route is republished with another locator. Republishing is one
command and one stamp.

The underlay does not need to know any of this. Neither provider
carries a route for the other's addresses on the site's behalf, and
the site announces nothing by BGP to either.

> **Provenance.** Multi-homing changes the path, not the proof. A
> batch is signed by the gateway and checked against its grant
> whichever locator it arrived through.

## 12.5 Peering two networks

![Two networks peering through a border gateway](figures/fig-12-peering.svg)

*Figure 12-3. Each owner signs what it imports and exports. One gateway,
granted in both, carries what both lists allow.*

Peering takes three things from each owner: a border grant to the
shared gateway, and a peering record.

```console
$ bvpc grant -home homes/owner-x -member <gateway-p> -prefix fda9:f134:533e:f::/64,64 -role border -site meet $X
grant to <gateway-p>: signed by <owner-x>, sequence 1, until 2026-12-28T20:18:35Z, on stamp 0845...adc3.4 (11 stamps left)

$ bvpc grant -home homes/owner-y -member <gateway-p> -prefix fdc3:b8ac:e39f:f::/64,64 -role border -site meet $Y
grant to <gateway-p>: signed by <owner-y>, sequence 1, until 2026-12-28T20:18:35Z, on stamp 7661...cda1.1 (14 stamps left)

$ bvpc peer -home homes/owner-x -peer <network y> -import fdc3:b8ac:e39f:1::/64,64 -export fda9:f134:533e:a::/64,64 -border <gateway-p> $X
peering with <topic id of y>: signed by <owner-x>, sequence 1, until 2026-12-28T20:18:35Z, on stamp 0845...adc3.5 (10 stamps left)

$ bvpc peer -home homes/owner-y -peer <network x> -import fda9:f134:533e:a::/64,64 -export fdc3:b8ac:e39f:1::/64,64 -border <gateway-p> $Y
peering with <topic id of x>: signed by <owner-y>, sequence 1, until 2026-12-28T20:18:35Z, on stamp 7661...cda1.2 (13 stamps left)
bvpc: note: the exported prefix fdc3:b8ac:e39f:1::/64 lies inside no grant in force; nothing answers there until a member is granted it
```

X exports site A only. Sites B and C are not in the list, so network Y
cannot reach them: the export list is closed by default. The note on
the last command is the tool pointing out that Y has not yet granted
the prefix it exports to any member.

The border then publishes, in each network, a route for the other's
prefixes:

```console
$ bvpc route publish -home homes/gateway-p -prefix fdc3:b8ac:e39f:1::/64 -locator [2001:db8:fe::50]:8750 -peer <network y> -peer-topic-proof y.proof $X
route of <gateway-p> for peer <topic id of y>: signed by <gateway-p>, sequence 1, until 2026-12-27T21:18:35Z, on stamp 8d1e...ae6d.0 (15 stamps left)

$ bvpc route publish -home homes/gateway-p -prefix fda9:f134:533e:a::/64 -locator [2001:db8:fe::50]:8750 -peer <network x> -peer-topic-proof x.proof $Y
route of <gateway-p> for peer <topic id of x>: signed by <gateway-p>, sequence 1, until 2026-12-27T21:18:35Z, on stamp 8d1e...ae6d.1 (14 stamps left)

$ bvpc route publish -home homes/gateway-p -prefix fdc3:b8ac:e39f:2::/64 -locator [2001:db8:fe::50]:8750 -peer <network y> -peer-topic-proof y.proof $X
bvpc route publish: a holder would refuse this route: vrec: a route without peering: fdc3:b8ac:e39f:2::/64 is not in the import list
(exit 1)
```

What the border does with a packet from X for Y (document F, section
9): it checks the batch and opens it, checks that source and
destination are inside both owners' lists, lowers the hop limit, and
sends the packet on in a **new batch signed by the border on its own
stamp in Y**.

| Rule | Consequence |
|---|---|
| Both records must be in force and name a common border | either owner ends the peering alone, by withdrawing its record |
| Export lists are closed by default | nothing crosses that was not listed by both |
| Not transitive | a border never passes a destination the far network itself imports from a third. Two peerings do not make a path between the outer two |
| Clashing prefixes are not acted on | an import that overlaps a granted prefix, or another import, does nothing. Nothing is translated. Derived prefixes (Chapter 3) make a clash unlikely; brought space makes it a matter of registry |
| Only unicast crosses | the networks' topics stay inside each |

> **Privacy and provenance.** The first sender's proof ends at the
> border. A receiver in Y can prove that border P sent the packet under
> its grant in Y; only P can show which gateway of X it came from. The
> border answers for what it passes. Choose who runs it accordingly.

## 12.6 The Internet through a border

![The Internet border](figures/fig-12-border.svg)

*Figure 12-4. Only the gateway whose grant carries the owner's mark may
publish the default route.*

In the worked network the owner gave gateway B's grant the Internet
mark (`-internet`), and B's route carries `::/0` beside its own
prefix. Gateway C tried the same and was refused (Section 12.2).

What the mark means (document F, section 11):

| Rule | Detail |
|---|---|
| Who sets it | only the owner, in the grant |
| What it permits | that gateway, and no other, may publish `::/0` |
| Never by peering | a peer network cannot become your way out |
| What "outside" means | an address outside the space the network record declares, held by no grant and imported by no peering. A network that declares no space has no Internet border |
| An unused address inside the space | has no path. It is never sent to the default route, so a typing error does not leak inside traffic to the Internet |
| Inbound | a member accepts a packet with an outside source only on a link, only from a marked border, and only for a unicast destination inside the declared space |
| Several borders | allowed; members choose by preference, then by flow |

What the mark does not do: it does not make inside addresses reachable
from the Internet. In this example the network's space is derived
private space, which no upstream routes, so the border's site must
translate or proxy what leaves. With registry space the border can
announce it (Section 12.7).

> **Provenance.** For a packet from outside, the border's signature and
> stamp answer for it. Nothing proves its original sender: the Internet
> offers no such proof to carry.

## 12.7 Derived space or registry space

| | Derived private space | Registry space |
|---|---|---|
| Where the prefix comes from | computed from the network's name (Chapter 3): a /48 inside `fc00::/7` | assigned to the organization by a registry |
| Authority for a grant | the owner's word (evidence kind 1) | a binding the owner writes, naming the gateway's key, an AS number and prefixes, and an RPKI Signed Checklist (RFC 9323) over it from the holder of the resources (evidence kind 2) |
| Who checks | every holder: signature and owner | every holder with an evidence checker also asks its RPKI validators. All must accept |
| Reachable from the Internet | never: derived space is refused in a border's export, both ways | yes: a border whose host also speaks BGP may announce it, from a prefix list built from grants by kind 2 that check now, for the border's own AS number |
| Clash with a peer | unlikely by construction | cannot happen between honest holders |
| A weaker form | none | evidence kind 3: the prefix is Valid by origin validation for the grant's AS number. Taken only where a network's policy lists it, and never exported |

Neither the gateway nor the records speak BGP. A stock routing daemon
does, from a list that is rebuilt whole from the records and ends by
denying everything; nothing learned from BGP becomes a record.

Not run here: a grant by evidence kind 2 needs a resource certificate
to sign the checklist, and none exists for documentation space outside
a test rig. Document F, section 10.1, reports such a rig
(`2001:db8:100::/40`, AS 64500); bvpc's `evidence bind`, `evidence
frame` and `evidence check` commands build and check the evidence.

### IPv6 only on the inside

A grant may hold an IPv4 prefix. It is a valid record and it reaches
nothing: gateways forward IPv6 only (document E, section 13, lists
IPv4 as an open question). Give inside hosts IPv6 addresses. The
*outer* side is not limited this way: a locator may be an IPv4 or an
IPv6 address.

## 12.8 Revocation and how fast it takes effect

```console
$ bvpc grant withdraw -home homes/owner-x -member <gateway-c> $X
grant to <gateway-c>: withdrawn by <owner-x>, sequence 2, until 1970-01-01T00:00:01Z, on stamp 0845...adc3.6 (9 stamps left)
  https://overlay-1.example: taken
  https://overlay-2.example: taken
```

A withdrawal is the same record at a higher sequence, already expired.
`show` now lists seven records in force, gateway C's route among those
waiting for an authority it no longer has, and one withdrawal; the
assertion file for site routers holds sites A and B only.

| What stops | When |
|---|---|
| Hosts handing out the old grant | at once: a host keeps the highest sequence, and a lower one is refused everywhere after |
| Gateways accepting C's batches and routes | when each gateway next learns of the withdrawal from a host or the control topic. A gateway asks every host it is configured with and takes the highest sequence any gives, so one host cannot hide a withdrawal by itself |
| C reading the network's topic | the owner also changes the member group's epoch. C is handed no further period key, and reads on only to the end of the last period it was handed (3600 seconds in this network record) |
| A stale grant nobody withdrew | at its expiry: a day by default, an hour for a route |
| Site routers | at the next export of the assertion file and the cache's notification. A router that does not re-run its policy by itself needs a soft clear |
| A border's announcement upstream | at the border's next export |
| A grant by registry evidence whose certificate was revoked | an acceptance is cached, 5 minutes by default, so the grant can outlive its certificate by that long |

The honest reading: revocation is prompt at the hosts and bounded
everywhere else, and each bound is a setting or a lifetime you chose.
Short lifetimes cost stamps; long ones lengthen the worst case.

## 12.9 Without trusting the providers

![Who sees what across two providers](figures/fig-12-who-sees.svg)

*Figure 12-5. Providers carry sealed batches. They learn the outside of
a conversation, not its inside.*

| Party | Can see | Cannot see | Can do |
|---|---|---|---|
| A provider on the path | the gateways' outer addresses; each batch's signing key and network id; sizes and timing | inner packets: addresses, ports, content | drop, delay, or cut the link. It cannot forge a batch, replay one to effect, or alter one unnoticed |
| An overlay host | every record | nothing more than a reader of the control topic | withhold. It cannot show an old record as current to a gateway that asks another host too |
| A transit station | offers and carriers, the origin and destination keys | inner packets; it holds no key of the link | drop or delay; it cannot sign as the origin |
| A border gateway | inner packets it carries across | traffic that does not cross it | pass only what both lists allow; it answers for what it passes |
| Another member's gateway | inner packets sent to its site; on the topic, what the period key opens | a link between two other gateways | send only from inside its own grant |
| Anyone | the records: keys, prefixes, sites, locators | any traffic | read |

Two limits to state plainly. Sealing hides content, not traffic
patterns: who sends how much and when is visible, and batches spent
from one sheet can be linked to each other. And protection ends at the
last gateway: packets leave it as plain IPv6 into the site.

### What each party can prove afterwards

| Party | Holding | Can show to a third party |
|---|---|---|
| The owner | its records | what it granted, to which key, in which order |
| Anyone | the records and block headers | that a key held a grant for a prefix, and that a route or a peering was or was not within what the owners signed |
| A receiving gateway | a batch it kept | that the named gateway's key signed that batch for that network, on a stamp from a sheet mined in a known block |
| A sending gateway | its own batches | what it signed. Not that a batch arrived |
| A provider | copies of sealed batches | that a key signed something of that size. Not what |
| A site behind a border | a batch from the border | that the border sent it. Not who sent it to the border |

Whether a gateway keeps batches, and for how long, is the operator's
choice; the proof exists only for what was kept. Chapter 13, *Privacy
and provenance, end to end*, takes this further.

## 12.10 Compared with familiar designs

| | MPLS L3VPN | SD-WAN overlay | IPsec mesh | Virtual network of this book |
|---|---|---|---|---|
| Who runs it | the provider | a vendor's controller, your edges | you | you; hosts and providers are replaceable |
| Separation of customers | route targets in the provider's routers | controller policy | none needed: your tunnels | a network id in every signed batch; a table per network |
| Where routes come from | BGP between you and the provider | the controller | static, or a routing protocol in the tunnels | signed route records, each checked against a signed grant |
| Who can inject a route | the provider, or a misconfiguration | whoever controls the controller | any tunnel end | only a key the owner granted, only inside its grant |
| Content hidden from the carrier | no | yes | yes | yes |
| Spans providers | by agreement between providers | yes | yes | yes; providers need not know |
| Path choice | the provider's | measured, per application | by routing | priority and weight per locator, preference per gateway, liveness by probe. No measurement of path quality |
| Per-packet proof of sender | none | none toward third parties | to the tunnel peer only (a shared key proves nothing to others) | a signature and a mined stamp per batch, checkable by anyone with block headers |
| History of who was allowed what | provider's configuration | controller's logs | your configuration | the records themselves |
| Joining two organizations | an inter-provider or extranet arrangement | vendor feature | more tunnels and filters | two peering records with closed export lists |
| Cost to send | the contract | license and underlay | underlay | underlay, and one stamp per batch |
| Works with stock routers | yes | at the edge | yes | yes, at each site, by BGP and origin validation |

What is the same: an inner address plan, an outer unicast path, a
table per network, and edges that do the work. What records and proofs
add: a control plane no single party can rewrite, and evidence that
outlives the session. What a mature product has that this does not is
listed next.

### Not built, or limited, today

| Item | Source |
|---|---|
| A site with several gateways delivers topic traffic more than once | document F, section 15 |
| Topic traffic does not cross a border; nothing is translated between clashing prefixes | document F, section 15 |
| A shared gateway's per-network bounds have not been measured against a tenant that exceeds them | document F, section 15 |
| Routers that do not re-run policy need a soft clear after each export | document F, section 15 |
| A revocation reaches a border only at its next export, and an evidence acceptance is cached for minutes | document F, section 15 |
| IPv4 inside: valid in a record, carried nowhere | document E, section 13 |
| Datagrams for the link: not built; a link is a TCP stream | document E, section 13 |
| Padding of sealed bodies: sizes are visible, and how much to pad is not settled | document E, section 13 |
| Secrecy of the records | document F, section 12: not offered |
| Path-quality measurement and application-aware steering | not in any specification |

## Summary

| Question | Answer |
|---|---|
| What must a provider offer? | Unicast between gateways' locators |
| Who decides who is in the network? | The owner, by grants; nobody else can sign one |
| Who decides where a site is reached? | Its gateway, by a route inside its grant |
| How does a site use two providers? | Several locators in one route, or several gateways with one site name |
| What crosses a peering? | Unicast inside both owners' import and export lists, re-signed by the border |
| Who may be the way to the Internet? | A gateway the owner marked; never a peer |
| How fast is a revocation? | At once at hosts; elsewhere bounded by the next read, the period, the next export and a cache of minutes |
| What does a provider see? | Outer addresses, signing keys, sizes, timing |
| What can be proven later? | Who was granted what, and which gateway signed each kept batch |

## Review questions

1. Which records does an owner sign, and which does a gateway sign?
2. Gateway C publishes a route for site A's prefix. Where is it
   refused, and by which check?
3. Why can no grant serve as a default route?
4. Site A's first provider fails. What does gateway B do, and after
   how long, with default settings and B as the end that opened?
5. A site has two gateways. Name one thing that improves and one
   known limit.
6. Network X peers with Y, and Y peers with Z. Can a host in X reach
   Z through Y? Why?
7. A member sends a packet to an address inside the network's
   declared space that no grant holds. Where does it go?
8. Why is derived space never announced to the Internet, and what is
   needed to announce registry space?
9. The owner withdraws a grant. Name three places where the old state
   can persist, and what bounds each.
10. A provider keeps a copy of every batch that crosses it. What can
    it later prove?

### Answers

1. The owner signs the network record, grants and peering records. A
   gateway signs its own route records. (A transit station signs its
   transit record.)
2. Everywhere a record is held: the overlay host, any client and every
   gateway run the same checks. Step 9 refuses it (`no_authority`): no
   live grant gives gateway C that prefix. The command line refuses
   before spending a stamp.
3. A grant may not hold `::/0`, and may not be shorter than /16 for
   IPv6 or /8 for IPv4. A default comes only from a route record of a
   gateway whose grant carries the owner's Internet mark.
4. B's link to A's first locator shows no sign of life. As the end
   that opened, B judges it dead after two probe intervals (60 seconds
   at the default of 30), or sooner if a write is not taken within 5
   seconds. It leaves that locator at once for A's second, at provider
   2, and retries the first after a wait that doubles up to 5 minutes.
5. Improves: the site survives the loss of a gateway or a zone, and
   only that gateway's flows move. Limits: topic traffic arrives once
   per gateway; the site's gateways do not link to each other.
6. No. Peering is not transitive: a border never passes a destination
   the far network imports from a third.
7. Nowhere: it has no path. It is never sent to the default route,
   because it is not outside the network.
8. Derived space lies in `fc00::/7`, which is refused in a border's
   export. Registry space needs a grant by evidence kind 2 (a binding
   and an RPKI Signed Checklist every validator accepts) for the
   border's own AS number, and a host that speaks BGP to an upstream.
9. Any three of: a gateway that has not yet read the withdrawal (its
   next read of hosts or the control topic); a removed member's period
   key (the end of the period); a site router's table (the next
   export, and a soft clear where needed); a border's upstream
   announcement (its next export); a cached evidence acceptance
   (minutes).
10. That given keys signed batches of given sizes at given times for a
    given network. Not the contents, and not the inner addresses.

## Specifications

- [Virtual Networks](../brc-tbd-virtual-networks.md) (document F):
  records (section 3), checks (4), members (5), a site's gateways (8),
  peering (9), stock routers (10), assigned space (10.1), the Internet
  border (11), known limits (16)
- [IP over BEEF](../brc-tbd-ip-over-beef.md) (document E): the hop
  carrier (3.10), the link (4.1), the topic (4.2), forwarding (6),
  security considerations (11), open questions (13)
- [Internet Postage](../brc-tbd-internet-postage.md) (document A): the
  stamp each record and batch is spent on
- RFC 4193 (unique local addresses), RFC 4364 (BGP/MPLS IP VPNs), RFC
  6811 (origin validation), RFC 8210 (the RPKI to router protocol),
  RFC 8416 (local assertions), RFC 9323 (RPKI Signed Checklists)
- The public command line [bvpc](https://github.com/lightwebinc/bvpc)
  and its `docs/command.md`
