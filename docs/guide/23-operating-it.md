# Chapter 23: Operating it

## In this chapter

After this chapter you will be able to:

- apply one method, utilization, saturation and errors per resource, to
  every question about capacity or a fault
- name the counters each role exposes and say what each is for
- pick a few signals per plane that tell you the plane is healthy
- decide what should wake a person and what should open a ticket
- walk a decision tree from a symptom to a cause for five common
  symptoms
- capture frames on a wire and filter them by magic, frame version and
  group
- change one thing at a time and keep the evidence
- say what bounds each part of the system, so you know what to add
  when it fills

This chapter gives no rates, sizes or thresholds. Those belong to your
plant and your measurements. It gives the method and the names.

## 23.1 One method: utilization, saturation, errors

Chapter 13 introduced the method for a LAN (Section 13.2). It is the
method for everything else too. For **every resource on the path**, ask
three questions.

| Check | Question |
|---|---|
| **Utilization** | how busy is it, against what it can do? |
| **Saturation** | is work waiting, or being dropped for lack of room? |
| **Errors** | did it report a fault? |

Three rules make it work.

1. **Saturation and errors first.** A resource can drop while its
   average utilization looks low, because this traffic arrives in
   bursts: a block or a large object leaves the sender as many
   fragments back to back.
2. **Every resource, not the one you suspect.** Write the list down and
   fill every row, before, during and after. The row you did not expect
   is the finding.
3. **When nothing is saturated and nothing reports errors, the limit is
   waiting, not work.** Something is serial or slow: one core, one
   lock, one connection, a round trip. Look at where time is spent
   waiting, not at what is busy.

### The inventory

Section 13.2 lists the eight resources a frame crosses in a LAN. A
whole deployment adds more. This is the full list to fill in.

| Resource | Saturates when | Where to read it |
|---|---|---|
| Proxy worker and send buffer | submissions arrive faster than workers stamp and send | `bsp_packets_dropped_total`, `bsp_egress_errors_total` |
| Sender NIC transmit queue | the host offers more than the link carries | transmit queue drops on the host |
| Switch ingress buffer | rarely first | ingress discards |
| Switch multicast table | more groups, or source and group pairs, than it holds | table occupancy; groups that flood |
| Switch egress queue | a burst to one port exceeds its multicast queue | egress queue drops **on that port** |
| Receiver NIC queue | one flow outruns the one core that serves its queue | `ethtool -S` per-queue drops |
| Kernel backlog | a core cannot drain its queue | `/proc/net/softnet_stat`, second column |
| Socket receive buffer | the worker reads slower than frames arrive | `Udp6RcvbufErrors`, `Udp6InErrors` |
| Listener worker and reassembly | too many open reassemblies, or downstream delivery is slow | `bsl_frames_dropped_total`, `bsl_reassembly_abandoned_total`, `bsl_lane_drops_total` |
| Retry endpoint | requests exceed its limits, or the object has aged out | `bre_rate_limit_drops_total`, `bre_cache_misses_total`, `bre_cache_size` |
| Interest relay | senders or topics beyond what it holds; a slow upstream | `bir_topics_unserved`, `bir_upstream_in_flight`, `bir_publish_up_queue_depth`, `bir_publish_up_shed_total` |
| Delivery lane to a consumer | the consumer reads slower than its topics deliver | `bir_distributor_host_queued_bytes`, `bsl_lane_drops_total` |
| Tunnel or link between sites | the unicast path is slower than the fabric feeding it | the tunnel interface's drops; the gateway's link counters |
| Gateway | batches wait for keys or links | `park_full`, `park_aged` (Section 10.14) |
| Payment channel | commitments stop covering what was delivered | the gate state (Section 11.10) |
| Header source | the tip stops advancing, or sources disagree | the header service's tip height and its age |
| Record host | records beyond its bounds | `bvpc_records`, `bvpc_dropped_total` |

The last four are not network resources in the usual sense. They
belong on the list because they fail the same way: quietly, and with
everything else looking healthy.

## 23.2 Counters by role

Each public daemon exposes its counters in the Prometheus text format
on its metrics address (Section 15.5). The prefix names the role. These
are the names as the daemons print them.

### Ingress proxy (`bsp_`)

| Counter | Meaning |
|---|---|
| `bsp_packets_received_total`, `bsp_packets_forwarded_total` | frames in, frames sent to groups |
| `bsp_packets_dropped_total` | frames not sent |
| `bsp_ingress_errors_total`, `bsp_egress_errors_total` | faults reading and sending |
| `bsp_ingress_deduped_total` | copies of a frame already seen |
| `bsp_beef_submissions_total`, `bsp_beef_topics_total` | objects submitted, and their topics |
| `bsp_frames_fragmented_total`, `bsp_fragments_emitted_total` | large frames cut, and the pieces sent |
| `bsp_block_pow_rejected_total` | block frames refused for their proof of work (Section 5.3) |
| `bsp_privileged_frame_rejected_total` | block and subtree frames that arrived on an ingress other than the privileged one (Chapter 5) |
| `bsp_active_groups`, `bsp_workers_active`, `bsp_tcp_connections_total` | state |

### Listener (`bsl_`)

| Counter | Meaning |
|---|---|
| `bsl_frames_received_total`, `bsl_frames_forwarded_total` | frames in, frames delivered |
| `bsl_frames_dropped_total`, `bsl_frames_deduped_total`, `bsl_frames_invalid_payload_total` | not delivered, and why |
| `bsl_gaps_detected_total` | a sequence number was skipped |
| `bsl_gaps_late_filled_total`, `bsl_gaps_suppressed_total` | gaps that closed without a request, or needed none |
| `bsl_nacks_dispatched_total`, `bsl_nacks_throttled_total`, `bsl_nack_send_errors_total` | repair requests sent, held back, failed |
| `bsl_gaps_unrecovered_total`, `bsl_gaps_abandoned_total` | repair did not fill the gap |
| `bsl_beacon_adverts_received_total`, `bsl_beacon_registry_endpoints` | caches heard, caches known |
| `bsl_reassembly_started_total`, `_completed_total`, `_abandoned_total` | large frames put back together |
| `bsl_reassembly_hash_mismatch_total`, `bsl_reassembly_bad_fragment_total` | pieces that did not make the object they named |
| `bsl_seq_rebaselines_total` | a flow started over (a proxy restarted) |
| `bsl_lane_bytes_total`, `_objects_total`, `_drops_total`, `_reconnects_total` | delivery to consumers |
| `bsl_subtree_group_announces_rejected_total` | announcements refused (Section 5.9) |

### Retry endpoint (`bre_`)

| Counter | Meaning |
|---|---|
| `bre_frames_received_total`, `bre_frames_cached_total`, `bre_cache_size` | what it heard and holds |
| `bre_nack_requests_total` | requests received |
| `bre_cache_hits_total`, `bre_cache_misses_total` | could it answer |
| `bre_rate_limit_drops_total` | requests refused by a limit (Section 6.7) |
| `bre_retransmits_total`, `bre_responses_sent_total`, `bre_response_send_errors_total` | answers |
| `bre_beacon_adverts_sent_total` | it is announcing itself |

### Manifest sender (`bsm_`)

| Counter | Meaning |
|---|---|
| `bsm_announcements_sent_total`, `bsm_send_errors_total` | manifests sent, and failures |
| `bsm_last_send_unixtime` | when it last sent; its age is the signal |
| `bsm_publisher_count`, `bsm_shard_bits`, `bsm_joined_groups` | what it announces |

### Interest relay (`bir_`)

| Counter | Meaning |
|---|---|
| `bir_datagrams_total`, `bir_senders` | requests heard, and from how many |
| `bir_topics_wanted`, `bir_topics_held`, `bir_topics_live`, `bir_topics_unserved` | asked for, held upstream, delivering, not served |
| `bir_topics_refused_total` | refusals, labeled by reason |
| `bir_tokens_issued_total` | return-path tokens handed out |
| `bir_ready`, `bir_upstream_reachable`, `bir_upstream_synced` | 1 or 0 |
| `bir_upstream_topics_held`, `bir_upstream_in_flight` | state toward the next hop |
| `bir_distributor_lanes`, `bir_distributor_host_connected`, `bir_distributor_host_queued_bytes`, `bir_distributor_records_unrouted_total` | delivery to hosts |
| `bir_publish_up_queue_depth`, `bir_publish_up_shed_total`, `bir_publish_up_failed_total`, `bir_publish_up_unconfirmed_total` | publishing upstream |

### Record host (`bvpc_`)

| Counter | Meaning |
|---|---|
| `bvpc_admitted_total`, `bvpc_refused_total`, `bvpc_dropped_total` | records taken, refused by a check, dropped by a bound |
| `bvpc_records`, `bvpc_names`, `bvpc_networks`, `bvpc_stored` | what it holds |
| `bvpc_journal_lines_total` | its journal is being written |

### Gateway

The specification names a gateway's refusals, and a gateway counts each
per network. Section 10.14 gives the families:

| Family | Counts |
|---|---|
| `out_*` | packets from the site refused before sending: `out_source`, `out_no_path` |
| `in_*` | packets refused after a batch opened: `in_source` |
| link batch checks | `wrong_network`, `bad_offer`, `clear_refused`, `unopened`, `park_full`, `park_aged` and the others of Section 10.10 |
| topic batch checks | `no_key`, `sheet_miss`, `bad_sheet` and the others of Section 10.10 |
| the stamp and carrier | `duplicates`, `double_use`, `stale`, `refused` |
| `transit_refused_*` | hop carriers at a station (Section 10.12) |

### The host and the switch

| Where | Read |
|---|---|
| Host UDP | `nstat -az Udp6InErrors Udp6RcvbufErrors` |
| Host NIC | `ethtool -S` per-queue drops |
| Host kernel | `/proc/net/softnet_stat`, second column, one line per core |
| Switch | per-port egress queue drops, multicast table occupancy, the querier's address and age |

The payment channel has no public counter names. The specification
defines the states (funded, lapsed, delinquent, closed), the flag and
the dispute; what an implementation calls them is its own.

## 23.3 A few signals per plane

A dashboard with every counter is a dashboard nobody reads. For each
plane, watch one signal that says it is working and the few that say it
is saturated or failing.

![The signals to watch on each plane](figures/fig-23-signals.svg)

*Figure 23-1. Saturation and errors in the third column come first.*

Two signals deserve a rule each.

**Silence.** On the multicast planes a gap is detected by the frame
after it. If a group falls silent, no frame comes and no gap is
counted (Section 14.10). Alarm on the absence of frames where frames
are expected: `bsl_frames_received_total` not rising, the age of
`bsm_last_send_unixtime`, a beacon no longer heard.

**The header tip.** Every check in Part II rests on block headers.
A header source that stands still fails nothing at first; proofs of
new sheets and records simply stop verifying, and a payee's deadlines
stop moving (Section 22.17). Watch the age of the tip and whether
your sources agree.

## 23.4 Page or ticket

A page wakes a person. Send one only when someone must act now and can.
Everything else is a ticket, read in working hours.

| Signal | Page or ticket | Why |
|---|---|---|
| Frames expected and none arriving | page | delivery stopped, and nothing else will tell you |
| `bsl_gaps_unrecovered_total` rising on several listeners | page | loss that repair is not covering |
| Header tip not advancing, or sources disagree | page | every proof is about to fail the same way |
| A channel gate lapsed on a link you pay for or sell | page | carriage stops by contract |
| No querier on a fabric VLAN | page | membership ages out in minutes |
| `double_use` above zero | page | one key signed two batches on one stamp (Section 22.2) |
| `bsl_gaps_detected_total` rising, all recovered | ticket | repair is working; find the queue that drops |
| One listener's host counters rising | ticket | one host needs tuning (Section 13.6) |
| A period flagged | ticket | evidence; the lower count settled (Section 11.4) |
| A record or grant near its expiry | ticket | renew in working hours, before it becomes a page |
| `in_source` rising for one peer | ticket | talk to that peer about its grant |
| `duplicates` | neither | normal with more than one path |
| `unopened` or `no_key` briefly after a restart | neither | clears by itself; a ticket if it stays |

Alarm on the cause's absence, not on its symptom. A missing querier
shows as groups that flood or fall silent minutes later; the alarm
belongs on the querier (Section 14.10).

## 23.5 From a symptom to a cause

Each tree starts from what you see and ends at one resource. Take the
first "yes".

### Receivers see gaps

![A decision tree for gaps](figures/fig-23-tree-gaps.svg)

*Figure 23-2. The first question, one listener or several, removes
half the plant.*

The reasoning behind the first question: a switch egress queue drops
the same frames for every listener behind that port, and a host drops
only its own (Section 13.2). Compare listeners before you log in to
anything.

### A topic went quiet

![A decision tree for a quiet topic](figures/fig-23-tree-topic-quiet.svg)

*Figure 23-3. Rule out silence of the whole group first. Then follow
the interest, the publisher and the lane.*

### A batch is refused

![A decision tree over a gateway's refusal counters](figures/fig-23-tree-batch-refused.svg)

*Figure 23-4. The counter's family names the question: headers, grants,
keys or the channel.*

The specifications name three refusals at a paying station's gate,
`transit_refused_unfunded`, `transit_refused_slow` and
`transit_refused_unmetered`, and give them together (Section 11.10).
Read the gate's state to learn which condition holds.

### A period was flagged

![A decision tree for a flagged period](figures/fig-23-tree-flagged.svg)

*Figure 23-5. A flag gates nothing. If traffic stopped, read the gate,
not the flag.*

### A site lost its routes

![A decision tree for lost routes](figures/fig-23-tree-routes.svg)

*Figure 23-6. Headers first, then expiry, then lookup, then evidence,
then links.*

For a fault in a new deployment, before any of these trees, climb the
six rungs of Section 15.7 and read the fault table of Section 15.8.
The trees here assume the plant once worked.

## 23.6 Capturing frames

A capture answers what a counter cannot: is the frame on this wire, and
what is in it. Three facts make filtering simple.

- Every frame of the multicast set begins with the same four magic
  bytes, `E3 E1 F3 E8`, and the frame version is the seventh byte
  (Chapter 4).
- In an IPv6 packet with no extension header, the UDP payload begins at
  byte 48 of the IPv6 packet. So the magic is `ip6[48:4]` and the frame
  version is `ip6[54]`.
- The filter language does not index into UDP for IPv6 (`udp[...]`
  works for IPv4 only), which is why the offsets count from the IPv6
  header.

The script
[tools/examples-ch21-23/capture-demo.sh](tools/examples-ch21-23/capture-demo.sh)
builds a link in a private network namespace, runs a proxy and a
listener on it, sends frames and runs each recipe below. It needs no
privilege on the host:

```sh
unshare -rn sh capture-demo.sh /path/to/daemon/binaries
```

The output below is from that script. Inside such a namespace tcpdump
must be told to stay root (`-Z root`); on a real host leave that out.

### Recipe 1: every frame of the multicast set

```console
$ tcpdump -ni v1 -c 4 'ip6 and udp and ip6[48:4] = 0xe3e1f3e8'
IP6 2001:db8:0:1::10.42882 > ff05::b:0.9001: UDP, length 120
IP6 2001:db8:0:1::10.42882 > ff05::b:0.9001: UDP, length 120
IP6 2001:db8:0:1::10.42882 > ff05::b:0.9001: UDP, length 120
IP6 2001:db8:0:1::10.42882 > ff05::b:0.9001: UDP, length 120
```

Read the source (a proxy's fabric address), the group and the scope
digit of the group (Chapter 3).

### Recipe 2: one frame version

```console
$ tcpdump -ni v1 -c 4 'ip6 and udp and ip6[48:4] = 0xe3e1f3e8 and ip6[54] = 0x02'
```

In the run, this filter matched all four frames: they were version 2
frames.

### Recipe 3: one group, or a range of groups

```sh
tcpdump -ni v1 'ip6 dst net ff05::b:0/112 and udp'
```

A prefix on the destination selects a block of shard groups. Use one
address to select one group.

### Recipe 4: the bytes

```console
$ tcpdump -nr magic.pcap -c 1 -x
	0x0000:  6005 5815 0080 1101 2001 0db8 0000 0001
	0x0010:  0000 0000 0000 0010 ff05 0000 0000 0000
	0x0020:  0000 0000 000b 0000 a782 2329 0080 2d6c
	0x0030:  e3e1 f3e8 02bf 0200 0000 0000 10b7 fe75
	...
```

| Offset | Bytes | Meaning |
|---|---|---|
| `0x0000` | `6...` | IPv6 |
| `0x0004` | `0080` | payload length 128 |
| `0x0006` | `11` | next header: UDP, so no extension header and the offsets above hold |
| `0x0007` | `01` | hop limit 1: this frame does not cross a router (the hop limit is a daemon setting, Section 15.5) |
| `0x0008` | `2001 0db8 ...` | source |
| `0x0018` | `ff05 ...` | group |
| `0x0028` | `a782 2329 0080 2d6c` | UDP ports, length, checksum |
| `0x0030` | `e3e1 f3e8` | the magic |
| `0x0036` | `02` | frame version |

The hop limit is the first thing to read when a frame is seen on one
segment and not the next.

### Recipe 5: fields for a script

```console
$ tshark -r magic.pcap -c 2 -T fields -e ipv6.src -e ipv6.dst -e udp.length -e data.data
2001:db8:0:1::10	ff05::b:0	128	e3e1f3e802bf0200...
```

### Recipe 6: the counters at both ends

```console
$ curl -s http://[::1]:9200/metrics | grep -E "^bsl_(frames_received|gaps_detected|gaps_unrecovered)_total"
bsl_frames_received_total{network_interface_name="v1",version="brc124",worker="0"} 16
$ curl -s http://[::1]:9100/metrics | grep -E "^bsp_(packets_forwarded|packets_dropped|egress_errors)_total"
bsp_packets_forwarded_total{network_interface_name="v0",worker="0"} 16
```

Sixteen sent, sixteen received. A counter that has never counted prints
no line, which is why no gap or drop line appears. When the two differ, the capture says
which side of the wire the loss is on.

A capture shows what Chapter 21 says it shows. On the object plane you
see topics' frames in the clear. Of a sealed batch you see the
carrier, the publisher's key and the size, never the packets inside
(Section 10.6). A capture file is as sensitive as the traffic: keep it
as you would keep the data.

## 23.7 Changing things

| Rule | Why |
|---|---|
| **No change without evidence.** Fill the inventory of 23.1 first | otherwise you tune what is not the limit |
| **One change at a time** | two changes and one result tell you nothing about either |
| **Before and after, the same table** | keep both; the pair is the result |
| **Watch during, not only after** | a burst saturates for moments; an average hides it |
| **Leave the plant quiet before and after a test** | a test's leftovers are the next person's fault |
| **Know how to go back** before you start | |

A change record needs only this:

```text
change:     socket receive buffer on listener hosts, doubled
evidence:   Udp6RcvbufErrors rising on 3 of 3 listeners during bursts;
            switch egress drops 0; NIC queue drops 0
before:     table of 23.1, every row
after:      same table, same load
result:     Udp6RcvbufErrors 0; nothing else moved
```

If "nothing else moved" is false, the limit moved to the next
resource. That is progress, and the table shows where it went.

Some changes are not tuning and need the other parties:

| Change | Who must change together |
|---|---|
| Shard bits | every proxy, listener and manifest sender of the fabric (Section 14.2) |
| A link's period | both ends (IP over BEEF section 12) |
| Clear topic traffic | every gateway of the network |
| A grant's prefixes or site | the owner publishes; members follow by lookup (Section 12.7) |
| Contract terms | both parties sign a new contract (Chapter 11) |

## 23.8 What bounds each thing

Capacity planning here is knowing, for each part, what fills first.
The answer says what to add.

| Part | Bounded by | Add |
|---|---|---|
| Frames to one listener | the egress queue of its switch port, then one NIC queue and one core per flow | queue room, flows spread over queues, another listener |
| Groups | the switch's multicast table; with named sources, entries are per source and group (Section 13.4) | fewer bits, a larger table, fewer sources per group |
| A proxy | its workers and the sender link | another proxy behind the same ingress address (Section 14.7) |
| Large objects | the path MTU and open reassemblies | a larger MTU end to end; nothing else helps |
| Repair | the cache's window and its limits; where it sits relative to the queue that drops | a cache upstream of each place that can drop |
| Topics at a relay | senders, topics held, and the upstream's own bounds | another relay; interest ends at the edge (Section 14.8) |
| A consumer | how fast it reads its lane | a faster consumer; the network cannot help |
| A door | the checks per request, and its record of stamps used | the door's period and sheet age bound the record |
| A gateway | one use per stamp kept on disk; links and keys held; batches parked for a key | per-network bounds are separate, so one network does not starve another |
| A sheet | stamps per sheet; one stamp per batch | mint sooner; batching packets spreads a stamp over many |
| A channel | the lookahead, the prepay cap, the keys a summary carries (Section 22.14) | terms of the contract |
| A record host | records, names and networks held | another host; a gateway asks every one named |
| A grant | 1 to 64 prefixes, none shorter than the floor | grant a wider allocation as its parts |

What bounds nothing: the number of receivers of a group on a LAN. A
frame is sent once whatever the count; each new receiver adds a port
to a forwarding entry (Chapter 2).

## Privacy and provenance notes

- Counters describe your receivers, your topics and your peers. Serve
  metrics on a management network, never on the fabric or to strangers
  (Section 15.7).
- A gateway's per-network counters say which networks a site belongs
  to and how much each carries.
- Labels can leak. A counter labeled by sender key or topic is a list
  of keys and topics.
- A capture of the object plane contains the objects. A capture of a
  link contains sizes and timing (Section 21.11).
- Channel flags and disputes are business records between two parties.
  The chain shows neither.

## Summary

| Question | Answer |
|---|---|
| Where do I start | the inventory of 23.1: saturation and errors, every row |
| What do I watch | Figure 23-1: one working signal and a few failing ones per plane |
| What wakes someone | silence, unrecovered loss, a stalled header tip, a lapsed gate, a lost querier, `double_use` |
| What is normal | `duplicates`; brief `unopened` or `no_key` after a restart; gaps that repair fills |
| Gaps on several listeners | a shared queue upstream |
| Gaps on one listener | that host |
| A topic quiet, no gaps | silence, interest, publisher or lane, in that order |
| Refusals at a gateway | the counter's family: headers, grants, keys, channel |
| A flagged period | evidence; the lower count settled |
| Lost routes | headers, expiry, lookup, evidence, links |
| How do I change things | one at a time, with the same table before and after |

## Review questions

1. Why check saturation and errors before utilization?
2. Three listeners behind one switch port report the same gaps. A
   fourth on another port reports none. Where do you look?
3. A group falls silent. Which listener counter rises?
4. `bsl_gaps_detected_total` is rising and
   `bsl_gaps_unrecovered_total` is flat. Page or ticket?
5. Write a capture filter for version 2 frames of the multicast set on
   IPv6, and say why it does not use `udp[...]`.
6. In a hex dump, the byte at offset 7 of the IPv6 packet is `01`. What
   does that tell you about where this frame can go?
7. `duplicates` and `double_use` both rise at a gateway. Which matters?
8. A channel's period is flagged and traffic through the station has
   stopped. Are the two related?
9. Every sheet from every peer is suddenly refused as `stale`. What do
   you check first?
10. You doubled a socket buffer and added a NIC queue in one change.
    Drops went to zero. What do you know?

### Answers

1. Because traffic arrives in bursts. A queue can overflow for a moment
   and drop while its average utilization is low (23.1).
2. At what the three share and the fourth does not: the egress queue of
   that switch port (23.5, Section 13.2).
3. None. A gap is detected by the frame after it, and no frame comes.
   Alarm on frames not arriving (23.3).
4. Ticket. Repair is covering the loss. Find the queue that drops in
   working hours (23.4).
5. `ip6 and udp and ip6[48:4] = 0xe3e1f3e8 and ip6[54] = 0x02`. The
   filter language indexes into UDP only for IPv4, so the offsets count
   from the IPv6 header, where the UDP payload begins at byte 48 when
   there is no extension header (23.6).
6. Its hop limit is 1. It will not cross a router (23.6).
7. `double_use`. `duplicates` is the same carrier arriving twice, normal
   with more than one path. `double_use` is two different batches signed
   on one stamp (23.4, Section 22.2).
8. Not as cause and effect. A flag gates nothing. Traffic stops when
   the gate lapses, which is about commitments against the payee's own
   meter. Read the gate (23.5, Section 11.10).
9. Your own header sources. If they stand still or disagree, every
   check that ends at a header fails the same way (23.3, 23.5).
10. That the two together removed the drops. You do not know which one
    did, or whether one was needed (23.7).

## Specifications

- [IP over BEEF](../brc-tbd-ip-over-beef.md): sections 6 to 8 for the
  refusal names
- [Payment Channel](../brc-tbd-payment-channel.md): section 6 for the
  gate
- [Virtual Networks](../brc-tbd-virtual-networks.md): section 12
- [Internet Postage](../brc-tbd-internet-postage.md): section 5 for the
  refusal codes
- BRC-124, BRC-126: the frame header and repair
- The public daemons (shard-proxy, shard-listener, retry-endpoint,
  shard-manifest, interest-relay, bvpc) for the counter names
