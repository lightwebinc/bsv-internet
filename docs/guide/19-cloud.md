# Chapter 19: Cloud

**In this chapter** you will learn to:

- say what a cloud virtual network gives this traffic and what it
  withholds
- choose among three ways to put a cloud site on the system: an island
  behind a tunnel, a unicast stream from an edge, or a gateway
- work out the packet size left inside a cluster overlay, alone and
  with a tunnel inside it
- put an ingress behind a load balancer or a shared address without
  breaking flows
- land multicast on a Kubernetes node and hand it to ordinary pods
- lay a cloud deployment across zones and regions so that each failure
  stays where it happened

Chapter 17, *The Internet at large*, joined islands of multicast across
a unicast Internet. A cloud is the same problem met inside one
provider: the network between your instances forwards unicast, and
whatever else you need you bring yourself. Chapter 18, *Tiers*, placed
the roles at providers and customers; this chapter places them on
rented infrastructure.

## 19.1 What a cloud network gives and withholds

A **virtual private cloud** is a network the provider builds for one
tenant out of software: subnets, a routing table, filters. It looks
like a LAN and is not one. Instances do not share a wire. The provider
forwards each packet by looking up its destination address in a table
it controls.

Every statement in this chapter about how cloud networks, filters, load
balancers and cluster network plugins behave is a general pattern. None
was tested on a provider for this guide. Treat each as a thing to check
against your provider's own documentation, and against a packet capture,
before a design depends on it.

| Property of the virtual network | Effect on this system |
|---|---|
| Forwards unicast between known addresses | gateways, edges, repair exchanges, tunnels and delivery streams all work unchanged |
| Usually forwards no multicast and no broadcast | a group address sent by an instance goes nowhere; a join report is not acted on |
| Usually accepts a packet only from the address, and the link-layer address, it assigned to that interface | an instance cannot send from a shared address, or bridge other machines, unless the provider is told (a "source and destination check" setting, or an extra address on the interface) |
| Filters are tenant rules, not switches | there is no snooping to configure, and no multicast queue to size (Chapter 13, *Physical design*) |
| Path size is set by the provider | often 1500 bytes toward the Internet and larger inside one network: read it, do not assume it |
| Traffic that leaves a zone or a region is usually billed | where a tree branches is a cost decision as well as a design one |

Three things carry multicast in some clouds. Treat each as something to
verify, not something to rely on.

| Mechanism | What it is | Does it carry IPv6 source-specific joins? |
|---|---|---|
| A provider's multicast domain | a managed router product (often the same one that joins virtual networks together) that keeps a list of group members and copies packets to them | **Check your provider.** Offerings differ in address family, in whether membership is learned from host reports or entered by hand, and in which report versions they read. One that reads only IPv4 membership reports, or only any-source joins, cannot serve `FF05::B:idx` joined for a source (Chapter 3, *Addressing scopes*) |
| An overlay you run yourself | VXLAN (RFC 7348) or Geneve (RFC 8926) between your own instances, so that a group packet is flooded to every tunnel end as unicast copies | the overlay carries any inner packet, so MLDv2 reports and group traffic pass. It floods: every member of the overlay segment gets every group unless something on it snoops |
| A router instance you run yourself | a virtual router or a Linux instance with PIM and MLD on interfaces you create (tunnels, overlay segments) | yes, exactly as on hardware (Chapter 15, *Configuration*). This is the pattern of Section 19.2 |

The honest summary: **plan as if the cloud carries no multicast.**
Where a provider's product does carry it, test a source-specific join
for an IPv6 group end to end before the design depends on it.

> **Privacy and provenance.** A cloud provider sees every packet its
> network forwards. Nothing in this chapter hides traffic from it except
> sealing: a tunnel you key yourself, or the sealed batches of Chapter
> 10, *IP over BEEF*. What the provider cannot do in either case is
> forge an object: frames carry content that proves itself, and batches
> carry a signature and a stamp.

## 19.2 Pattern: a cloud site as an island

![A cloud site joined as an island by a tunnel](figures/fig-19-cloud-island.svg)

*Figure 19-1. The cloud's network carries two unicast tunnels. Multicast
exists only on interfaces the tenant made.*

Use this pattern when workloads in the cloud must take the trees
natively: they run listeners, they need every frame of some shard
groups, or they are themselves a repair tier.

| Part | What to build | Rule |
|---|---|---|
| Tunnel ends | two router instances, in different zones, each with a tunnel to a router of the home site | Chapter 17, Section 17.4: the tunnel is a link, PIM runs across it |
| The inside segment | an interface on each router that listeners can reach and that passes MLDv2 reports: an overlay segment, or a second interface per listener that ends on the router | reports must reach the router; the provider's subnet will not carry them |
| Listeners and a repair tier | on the inside segment | repair by unicast works on the provider's subnet; only group traffic needs the inside segment |
| Source addresses | each multicast source keeps its own fixed address, also across the tunnel | reverse path checks (Chapter 14, *Logical design*, Section 14.4) apply on a tunnel as on a cable |
| Packet size | set for the whole island from the smallest link | Section 19.4 |
| The provider's settings | allow the tunnel protocol between the two ends; turn off the source and destination check on router instances | otherwise the provider drops what the router forwards for others |

Two router instances give two tunnels and so two copies at the branch
point, one per tunnel. Listeners behind both see each frame once per
router they joined through; a listener joins through one. Losing a
zone leaves the other router, its tunnel and its listeners working.

What this pattern costs: you now operate routers. If the only reason
is "our consumers are in the cloud", prefer the next pattern.

## 19.3 Patterns with no multicast in the cloud

![Two cloud patterns that need no multicast at all](figures/fig-19-unicast-consumer.svg)

*Figure 19-2. Above, the trees end at an edge and the cloud takes a
unicast stream. Below, the cloud site is a member of a virtual network
and takes sealed batches.*

### A. Unicast delivery from an edge

Chapter 17, Section 17.6, described it: an edge joins the groups its
consumers asked for, repairs, reassembles and writes each consumer a
stream. A cloud consumer is the plainest case.

| Step | Who | What |
|---|---|---|
| 1 | the consumer | sends topic interest (Chapter 7, *Topic interest*) naming a unicast delivery address in the cloud |
| 2 | the edge | joins what was asked for, and opens a stream toward that address |
| 3 | the provider | forwards one more TCP flow |
| 4 | the consumer | checks each object against its own identifier on arrival |

A cluster that fans frames out to many pods can run the receiving half
as a **delivery listener**: a listener in the mode that joins no group
and takes frames over unicast from a receiving listener elsewhere
(Section 19.9 shows its settings).

The cloud network needs one rule: let the stream in. Nothing else in
this book applies inside that virtual network.

### B. A gateway onto a virtual network

A gateway (Chapter 10, *IP over BEEF*) needs only unicast to other
gateways' locators. That makes it the natural way to put cloud
workloads on a **virtual network** (Chapter 12, *Virtual network
records*) when what they need is ordinary IPv6 reachability to other
sites, with proof of who sent what.

| Part | In a cloud |
|---|---|
| The gateway | one instance, or two in different zones, each with its own key and grant, or sharing a site (Chapter 20, Section 20.4) |
| Its locator | a public address and port the provider maps to the instance; that address goes in the gateway's route record |
| The inside | the provider's routing table sends the network's prefix to the gateway instance; the source and destination check is off on that instance |
| The inner packet size | the network record's inner size limit, 1280 by default (document E, section 6.4). A link is a TCP stream, so the underlay's packet size shapes TCP segments and not the inner limit |
| Filters | inbound to the locator from anywhere the network's gateways are; nothing else on that address |

Compared with pattern A this carries any IPv6 traffic between member
sites, not objects from the fabric. Compared with the island it needs
no router, no PIM and no tunnel. Chapter 20, *Virtual networks across
providers*, builds a whole network this way.

> **Privacy and provenance.** In pattern B the provider sees the
> gateway's address, the far locators, sizes and timing, and can read
> which key signed each batch. It cannot read the packets inside. In
> pattern A the provider sees the stream; put it in a tunnel you key if
> that matters.

## 19.4 Packet size inside overlays

![A frame inside a tunnel inside a cluster overlay](figures/fig-19-encap.svg)

*Figure 19-3. Each wrapper takes its header from the same underlay
packet.*

Chapter 17, Section 17.4, took tunnel headers out of a 1500-byte path.
A cloud adds a second kind of wrapper: the **overlay** a cluster's pod
network or a self-run segment uses. VXLAN and Geneve both wrap a whole
inner Ethernet frame in UDP.

| Overlay | Outer headers | Total over IPv6 | Total over IPv4 |
|---|---|---|---|
| VXLAN | IP, UDP 8, VXLAN 8, inner Ethernet 14 | 70 | 50 |
| Geneve, no options | IP, UDP 8, Geneve 8, inner Ethernet 14 | 70 | 50 |

Geneve options add to that in multiples of 4 bytes. The table below is
the output of `tools/examples-ch19-20/overlay_mtu.py`, which continues
the script of Chapter 17:

```console
$ python3 tools/examples-ch19-20/overlay_mtu.py
underlay MTU 1500
what the workload sees                         MTU  frame payload  fragment data
the instance's own interface                  1500           1360           1348
pod on a VXLAN overlay, IPv4 underlay         1450           1310           1298
pod on a VXLAN overlay, IPv6 underlay         1430           1290           1278
pod on a Geneve overlay, IPv6, no options     1430           1290           1278
GRE over IPv6 from the instance               1456           1316           1304
WireGuard over IPv6 from the instance         1420           1280           1268
WireGuard over IPv6 from a VXLAN/IPv6 pod     1350           1210           1198
GRE over IPv6 from a VXLAN/IPv6 pod           1386           1246           1234
```

Rules for a cloud:

1. **Read the underlay size.** Run the script with the number your
   provider documents for the path in question (`overlay_mtu.py 9001`,
   for example). Inside one virtual network it may be well above 1500;
   toward the Internet, or across a provider's gateway products, it is
   usually 1500 or less.
2. **End tunnels on the instance, not in a pod, when you can.** A
   tunnel that starts inside an overlay pays for both wrappers: the
   last rows above.
3. **The island's size is still one number.** A frame is built once at
   the ingress (Chapter 4, *Transaction frames and fragmentation*). If
   one branch of a tree ends in a pod behind a tunnel, every frame on
   that tree must fit that branch.
4. **Stay above 1280.** An IPv6 link must carry 1280-byte packets (RFC
   8200). The script flags a combination that falls below it.

Gateways are the exception to all four: their links are TCP streams,
and the inner size is set by the network record.

## 19.5 Filters: security groups and stateless lists

Clouds offer two kinds of filter. A **security group** is stateful: it
remembers a flow it allowed out and lets the answer back in. A
**network access list** is stateless: each direction needs its own
rule, including the answer's ephemeral ports.

The flows are those of Chapter 15, *Configuration*, which owns the port
numbers, and Chapter 16, *Joining the b-stack*. In a cloud they sort as
follows.

| Flow | Direction, seen from the cloud site | Stateful rule | Stateless list also needs |
|---|---|---|---|
| Tunnel to the home site (pattern 19.2) | both ways between two fixed addresses | allow the tunnel protocol from the far end | the same, both directions |
| Group traffic inside your overlay | inside the overlay | not seen by the provider's filter as multicast: it sees the overlay's UDP between your instances | allow the overlay's UDP between the instances |
| Repair request and answer | listener to retry endpoint, answer back | allow outbound from listeners; allow inbound on endpoints from listeners | the answer's direction |
| Unicast delivery stream (pattern A) | inbound to the consumer, or outbound from it, as the edge's service defines | one rule for the stream | return traffic |
| Topic interest | consumer or relay to the edge | allow outbound | return traffic |
| Submission to an ingress | senders to the proxies or their balancer | allow inbound from the senders' prefixes | return traffic for the TCP lanes |
| Gateway link (pattern B) | TCP between locators; the gateway with the lower key opens (document T, section 3; document E, section 4.1) | allow inbound to the locator, and outbound to the others | both directions |
| Block header source, overlay hosts | outbound from gateways and tools | allow outbound | return traffic |
| Probes and metrics | inside the virtual network | from the monitoring subnet only | return traffic |

Two cautions specific to clouds:

- **A stateful filter keeps a UDP "flow" only for a while.** A
  one-way UDP stream has no answer to refresh it from the other side.
  Allow such flows by rule in the direction they travel; do not count
  on state made by an earlier packet.
- **Filter on your own tunnel and overlay interfaces too.** The
  provider's filter sees the wrapper. The rules of Chapter 15 for the
  group range and the source list belong on the inside interfaces.

## 19.6 Ingress behind a load balancer or a shared address

Chapter 14, Section 14.7, gave the two designs for "one address, many
proxies". Both exist in clouds.

| Cloud form | What it does to a UDP submission | What it does to the source address |
|---|---|---|
| A layer 4 (network) load balancer | hashes each datagram's addresses and ports to one healthy proxy; a flow stays on one proxy while it is healthy and the balancer remembers the flow | **depends on its mode**: some pass the sender's address through, some replace it with their own. Check, and choose pass-through |
| A shared address announced from several places | routing picks the nearest proxy (Chapter 17, Section 17.7) | untouched. In a cloud this needs the provider's support for announcing your own prefix, or an address the provider itself anycasts |
| A name with several addresses | the sender picks | untouched, but failover is as slow as the sender's resolver |

Why a stamped ingress tolerates being balanced:

- **Any proxy can take any submission.** A proxy keeps no state about
  other proxies. It stamps what it receives with its own flow and
  sequence and sends from its own source (Chapter 4, Section 4.3).
- **A move is a new flow, not a gap.** If the balancer sends a
  sender's next datagram to another proxy, receivers see a new flow
  from another source starting at its own sequence. Nothing is asked
  for again.
- **Duplicates are harmless.** A sender that resubmits after a move
  delivers an object twice at most; consumers discard by identity.

What it does not tolerate is a hidden source. The proxy computes each
flow's key from the sender address it observes. If the balancer
replaces that address with its own, every sender behind it becomes one
sender: flows merge, and any rule the proxy applies by sender address
applies to the balancer instead. Use a mode that preserves the address.

Health checks: point the balancer at the proxy's readiness endpoint,
not at the submit port, and take a proxy out of rotation at the start
of a drain (Chapter 14, Section 14.7).

> **Provenance.** A balancer's address proves nothing about who
> answered. The stamped frame names the proxy that took the submission,
> and the object inside proves itself.

## 19.7 Regions and zones as failure domains

![Regions and zones as failure domains](figures/fig-19-regions.svg)

*Figure 19-4. Each zone can stand alone inside its region; each region
can stand alone.*

A **zone** is one or more data centers with their own power and
network. A **region** is a group of zones a few milliseconds apart.
They map onto the nested failure domains of Chapter 14, Section 14.10.

| Domain | Put in each one | So that losing it means |
|---|---|---|
| Instance | one role | the other instances of that role carry on |
| Zone | a tunnel end, a listener or delivery tier, a repair tier, one locator of each gateway | the region still has every role |
| Region | an ingress, a full receive side, its own repair tiers | senders reach another region's ingress; receivers elsewhere do not notice |

Guidance:

- **Keep repair inside the region.** A listener asks its nearest tier
  first (Chapter 6, *The object plane, gaps and repair*). A tier in
  another region answers later and its answer may be billed.
- **Give a gateway a locator per zone.** A route record lists up to 16
  locators with a priority and a weight; the far end moves to another
  when one stops answering (Chapter 20, Section 20.4).
- **Do not stretch one inside segment across regions.** Two islands,
  each behind its own tunnels, fail separately.
- **Sources keep their own addresses per zone.** Two proxies never
  share a fabric source address, in a cloud as anywhere.

## 19.8 Egress cost as a design input

Clouds commonly bill for bytes that leave a zone, a region or the
provider. This book gives no prices. It can say which design choices
decide the bytes.

| Choice | Effect on bytes that cross a billed boundary |
|---|---|
| Island by tunnel | every group the cloud joined crosses once per tunnel, whether or not a workload used each frame |
| Unicast delivery by interest | only the topics asked for cross, once per consumer stream |
| Where the edge sits | an edge inside the cloud turns many consumer streams into in-cloud traffic and one feed in; an edge outside sends one stream per consumer across the boundary |
| Shard bits | more shard groups let a listener join a smaller share of the transaction plane (Chapter 14, Section 14.2) |
| Repair tier in the region | repairs stay local |
| Gateways | carry only what member hosts send each other |

Decide by measuring your own joined groups and topics; the structure
above tells you which knob moves which number.

## 19.9 Kubernetes

![Landing multicast on a Kubernetes node](figures/fig-19-k8s-landing.svg)

*Figure 19-5. The listener joins on the node's fabric interface and
hands frames to ordinary pods over the pod network.*

A cluster has two networks to keep apart.

| Network | Carries | Multicast? |
|---|---|---|
| The **pod network**, built by the cluster's network plugin (CNI) | pod to pod and pod to Service unicast, probes, metrics | assume not. Many plugins route or tunnel unicast only, and do not pass group traffic or MLD reports between nodes. **Check the plugin** before expecting otherwise |
| The **fabric**, a node interface on a network that does carry the groups | frames, repair exchanges | yes: it is the LAN of Part III, or the inside segment of Section 19.2 |

A receiver reaches the fabric in one of two ways.

| Way | How | Trade |
|---|---|---|
| **Host networking** | the pod uses the node's network stack, and joins on the node's fabric interface | simplest. The pod's identity on the fabric is the node's; one such listener per node |
| **A second interface** | an extra plugin gives the pod a second interface directly on the fabric, with its own address, beside its pod-network interface | the pod has its own fabric address, which a multicast *source* needs. It requires a fabric that accepts several link-layer addresses on one port: a physical switch does; most cloud virtual networks do not, so on cloud instances prefer host networking over an overlay or tunnel interface you made |

### The landing pattern

Do not teach every workload to join groups. **Land** the trees once
per node and hand off.

1. One listener per fabric node, as a DaemonSet, on host networking or
   with a second interface. It joins the groups for the configured
   sources, detects gaps and repairs them.
2. The listener sends what it received to a Service name.
3. The Service keeps traffic on the node (`internalTrafficPolicy:
   Local`), so each node's listener feeds that node's consumer pods.
4. Consumers are ordinary pods on the pod network.

Run exactly one listener worker per node interface. The kernel gives
every socket bound to a group its own copy of each datagram, so a
second worker would deliver everything twice. The public chart fixes
this at one.

### Settings

The values below are for the public `shard-listener` chart
(`oci://ghcr.io/lightwebinc/charts/shard-listener`, chart 0.9.0). They
use the site plan of Chapter 14, Section 14.9. The files are in
`tools/examples-ch19-20/`.

Host networking (`listener-host.yaml`):

```yaml
workloadType: DaemonSet
nodeSelector:
  bsv-mcast/role: listener
networking:
  mode: host
config:
  multicastIf: "eth1"
  shardBits: 4
  mcScope: "site"
  sourceMode: "ssm"
  ssmPublishersStatic:
    - "2001:db8:0:1::10"
    - "2001:db8:0:1::11"
  retryEndpoints: "[2001:db8:0:2::30]:9300,[2001:db8:0:2::31]:9300"
  egressAddr: "consumer.apps.svc.cluster.local:9100"
  egressProto: "udp"
```

A second interface (`listener-multus.yaml`) differs in its networking
block and interface name:

```yaml
networking:
  mode: multus
  multus:
    networkName: mcast-fabric
    namespace: bsv-mcast
    interface: net1
    fabricIPv6: "2001:db8:0:2::20/64"
config:
  multicastIf: "net1"
```

The chart turns that into the pod annotation that asks for the second
interface. The attachment it names is defined once per cluster; the
public reference composition
([multicast-kube-infra](https://github.com/lightwebinc/multicast-kube-infra))
uses a macvlan attachment over the node's fabric interface with static
addressing.

A cluster with no fabric at all (pattern A of Section 19.3) runs the
listener in delivery mode (`listener-delivery.yaml`):

```yaml
workloadType: Deployment
replicaCount: 2
networking:
  mode: unicast
config:
  mode: "delivery"
  shardBits: 4
  beaconEnabled: false
  egressAddr: "consumer.apps.svc.cluster.local:9100"
  egressProto: "udp"
```

The consumer's Service (`consumer-service.yaml`):

```yaml
apiVersion: v1
kind: Service
metadata:
  name: consumer
  namespace: apps
spec:
  selector:
    app: consumer
  internalTrafficPolicy: Local
  ports:
    - name: frames
      protocol: UDP
      port: 9100
      targetPort: 9100
```

How these were checked: each values file renders with `helm template`
against the published chart, and the rendered objects and the Service
parse with `kubectl apply --dry-run=client --validate=false`. **None
was applied to a cluster here**, so scheduling, the second interface
and the handoff were not exercised on this host.

```console
$ helm template listener oci://ghcr.io/lightwebinc/charts/shard-listener --version 0.9.0 \
    -n bsv-mcast -f tools/examples-ch19-20/listener-host.yaml | grep -c '^kind:'
4
```

### What the node needs

| Need | Why |
|---|---|
| MLD version 2 on the fabric interface | source-specific joins (Chapter 15) |
| Room for the source list | Linux limits the sources one socket may name for a group (`net.ipv6.mld_max_msf`). Raise it above the number of sources the listener joins |
| The capability to manage network settings in the listener's container | joining groups on a chosen interface; the chart grants it and still runs as a non-root user |
| A label on fabric nodes | so the DaemonSet runs only where the fabric interface exists |

### Services and probes

| Object | Use it for | Do not use it for |
|---|---|---|
| A Service | the unicast handoff, metrics, the submit lanes of a proxy | a multicast source or receiver. A Service address is a virtual unicast address, not an interface address; a group cannot be joined through it and a source cannot send from it |
| Readiness and liveness probes | the listener's `/readyz` and `/healthz` on its metrics port, over the pod network | proving that frames arrive. A listener can be ready and receive nothing if the fabric join failed: watch its receive counters (Chapter 23, *Operating it*) |
| A load-balancer Service | the ingress of Section 19.6 | preserving the sender's address by default: set the policy that keeps traffic on the receiving node if your balancer passes the address through |

Multicast *sources* in a cluster (proxies, retry endpoints, a manifest
sender) each need a fixed fabric address of their own, which host
networking ties to a node and a second interface ties to a release.
Many deployments keep sources on plain instances and run only the
receive side in the cluster.

## Summary

| Question | Answer |
|---|---|
| Does a cloud network carry the groups? | Assume not. Verify any provider product with an IPv6 source-specific join before relying on it |
| How does a cloud site take the trees natively? | Router instances you run, tunnels to a native site, an inside segment you make |
| What if workloads only consume? | A unicast stream from an edge, chosen by topic interest |
| What if workloads need IPv6 reachability to other sites, with proof? | A gateway and a grant on a virtual network: unicast only |
| What packet size is left in a pod? | Underlay minus 70 for VXLAN or Geneve over IPv6, minus the tunnel if one starts in the pod |
| What must a balancer not do? | Hide the sender's address from the proxy |
| How does Kubernetes take multicast? | One listener per fabric node, on host networking or a second interface, handing off to pods through a node-local Service |
| What are the failure domains? | Instance, zone, region; repair and inside segments stay within a region |

## Review questions

1. An instance sends a datagram to `FF05::B:3` on a typical cloud
   subnet. What happens to it?
2. A provider offers a managed multicast domain. Name two things to
   test before using it for this system.
3. Why does the island pattern need the source and destination check
   turned off on router instances?
4. A pod sits on a VXLAN overlay over an IPv6 underlay of 1500 bytes,
   and a WireGuard tunnel starts in that pod. How many bytes of frame
   payload fit, and where should the tunnel end instead?
5. Why is a gateway's link unaffected by the frame arithmetic of
   Section 19.4?
6. A load balancer replaces every sender's address with its own. What
   does the proxy behind it now believe?
7. A balancer moves a sender to another proxy in the middle of a
   stream of submissions. What do receivers see?
8. Why must a Kubernetes listener run one worker per node interface?
9. A listener pod reports ready, and consumers receive nothing. Name
   the first thing to check.
10. Which design sends fewer bytes across a billed boundary for ten
    consumers of three topics: an island by tunnel, or unicast
    delivery? What would change the answer?

### Answers

1. It is not delivered to other instances. The provider forwards by a
   table of unicast addresses and has no member list for the group.
2. Any two of: whether it handles IPv6 groups; whether it learns
   membership from MLDv2 reports; whether it honors a source-specific
   join; whether the scope and group range `FF05::B:0/112` are
   accepted; what path size it gives.
3. A router forwards packets whose source and destination are not its
   own addresses. With the check on, the provider drops them.
4. 1210 bytes (1500, minus 70 for the overlay, minus 80 for the
   tunnel, minus 140 for IPv6, UDP and the frame header). End the
   tunnel on the instance: 1280 bytes fit.
5. A link is a TCP stream; TCP cuts it into segments that fit the
   path. The inner packet size is the network record's limit.
6. That there is one sender. All submissions fall into flows keyed by
   the balancer's address, and rules by sender address apply to the
   balancer.
7. A new flow from another proxy's source, starting at its own
   sequence. It is not a gap in the old flow. A resubmitted object may
   arrive twice and is discarded by identity.
8. The kernel copies each group datagram to every socket bound to the
   group. Two workers deliver every frame twice.
9. The listener's receive counters and its joins on the fabric
   interface: readiness says the process is up, not that the group
   traffic reaches it.
10. Unicast delivery, usually: only three topics cross, once per
    consumer. An island carries every joined group once per tunnel. It
    reverses when many consumers in the cloud take most of what the
    fabric carries: then one feed in and in-cloud fan-out is fewer
    bytes across the boundary.

## Specifications

- [IP over BEEF](../brc-tbd-ip-over-beef.md) (document E): the link
  (section 4.1), the size limit (section 6.4)
- [BEEF over IP](../brc-tbd-beef-over-ip.md) (document T): link frames and
  the link (sections 2 and 3)
- [Virtual Networks](../brc-tbd-virtual-networks.md) (document F):
  locators, a site's gateways
- BRC-129 (group addressing), BRC-124 and BRC-130 (frames and
  fragments), BRC-126 (repair), BRC-223 (topic interest) in
  [bsv-multicast](https://github.com/lightwebinc/bsv-multicast/tree/main/docs)
- RFC 7348 (VXLAN), RFC 8926 (Geneve), RFC 8200 (IPv6), RFC 9777
  (MLDv2), RFC 4607 (source-specific multicast), RFC 4786 (anycast
  services)
- The public charts at
  [lightwebinc/charts](https://github.com/lightwebinc/charts) and the
  reference composition
  [multicast-kube-infra](https://github.com/lightwebinc/multicast-kube-infra)
