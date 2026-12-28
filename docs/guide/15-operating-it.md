# Chapter 15: Operating it

> **Status:** draft, unpublished.

## In this chapter

After this chapter you will be able to:

- apply one method, utilization, saturation and errors per resource, to
  a gateway, a payment channel, a header source and a record host
- name the counters a gateway and a record host expose and say what
  each family is for
- pick a few signals per plane that tell you the plane is healthy
- decide what should wake a person and what should open a ticket
- walk a decision tree from a symptom to a cause for three common
  symptoms
- change one thing at a time and keep the evidence
- say what bounds each part of the system, so you know what to add
  when it fills

This chapter gives no rates, sizes or thresholds. Those belong to your
plant and your measurements. It gives the method and the names.

The network underneath (proxies, listeners, repair, interest relays,
switches and hosts) is operated by the same method. Its inventory, its
counters, its decision trees and its capture recipes are in the
multicast guide,
[Chapter 15, *Operating it*](https://github.com/lightwebinc/bsv-multicast/blob/main/docs/guide/15-operating-it.md).
This chapter adds what the stations of this guide bring.

## 15.1 One method: utilization, saturation, errors

For **every resource on the path**, ask three questions.

| Check | Question |
|---|---|
| **Utilization** | how busy is it, against what it can do? |
| **Saturation** | is work waiting, or being dropped for lack of room? |
| **Errors** | did it report a fault? |

Three rules make it work.

1. **Saturation and errors first.** A resource can drop while its
   average utilization looks low, because traffic arrives in bursts.
2. **Every resource, not the one you suspect.** Write the list down and
   fill every row, before, during and after. The row you did not expect
   is the finding.
3. **When nothing is saturated and nothing reports errors, the limit is
   waiting, not work.** Something is serial or slow: one core, one
   lock, one connection, a round trip. Look at where time is spent
   waiting, not at what is busy.

### The inventory

Start with the rows of the network underneath, from the multicast
guide: hosts, NICs, switches, sockets, and the daemons if a fabric is
in the path. Then add these.

| Resource | Saturates when | Where to read it |
|---|---|---|
| Link between gateways | the unicast path is slower than the site feeding it | the gateway's link counters; the interface's drops |
| Gateway | carriers wait for their sheet | `park_full`, `park_aged` (Chapter 6, *IP over BEEF*) |
| Payment channel | commitments stop covering what was delivered | the gate state (Chapter 7, *The payment channel*) |
| Header source | the tip stops advancing, or sources disagree | the header service's tip height and its age |
| Record host | records beyond its bounds | `bvpc_records`, `bvpc_dropped_total` |

The last four are not network resources in the usual sense. They
belong on the list because they fail the same way: quietly, and with
everything else looking healthy.

## 15.2 Counters by role

### Record host (`bvpc_`)

The record host exposes its counters in the Prometheus text format on
its metrics address. These are the names as the daemon prints them.

| Counter | Meaning |
|---|---|
| `bvpc_admitted_total`, `bvpc_refused_total`, `bvpc_dropped_total` | records taken, refused by a check, dropped by a bound |
| `bvpc_records`, `bvpc_names`, `bvpc_networks`, `bvpc_stored` | what it holds |
| `bvpc_journal_lines_total` | its journal is being written |

### Gateway

The specification names a gateway's refusals, and a gateway counts each
per network. Chapter 6 gives the families:

| Family | Counts |
|---|---|
| `out_*` | packets from the site refused before sending: `out_source`, `out_no_path` |
| `in_*` | packets refused after a batch opened: `in_source` |
| link batch checks | `wrong_network`, `bad_offer`, `clear_refused`, `unopened`, `park_full`, `park_aged` and the others of Chapter 6 |
| topic batch checks | `no_key`, `sheet_miss`, `bad_sheet` and the others of Chapter 6 |
| the stamp and carrier | `duplicates`, `double_use`, `stale`, `refused` |
| `transit_refused_*` | hop carriers at a station |

Appendix B lists every name.

### The payment channel

The payment channel has no public counter names. The specification
defines the states (funded, lapsed, delinquent, closed), the flag and
the dispute; what an implementation calls them is its own.

## 15.3 A few signals per plane

A dashboard with every counter is a dashboard nobody reads. For each
plane, watch one signal that says it is working and the few that say it
is saturated or failing.

![The signals to watch on each plane](figures/fig-15-signals.svg)

*Figure 15-1. Saturation and errors in the third column come first.*

One signal deserves a rule.

**The header tip.** Every check in Part II rests on block headers.
A header source that stands still fails nothing at first; proofs of
new sheets and records simply stop verifying, and a payee's deadlines
stop moving (Chapter 14, *Threats*). Watch the age of the tip and
whether your sources agree.

## 15.4 Page or ticket

A page wakes a person. Send one only when someone must act now and can.
Everything else is a ticket, read in working hours.

| Signal | Page or ticket | Why |
|---|---|---|
| Header tip not advancing, or sources disagree | page | every proof is about to fail the same way |
| A channel gate lapsed on a link you pay for or sell | page | carriage stops by contract |
| `double_use` above zero | page | one key signed two batches on one stamp (Chapter 14) |
| A period flagged | ticket | evidence; the lower count settled (Chapter 7) |
| A record or grant near its expiry | ticket | renew in working hours, before it becomes a page |
| `in_source` rising for one peer | ticket | talk to that peer about its grant |
| `duplicates` | neither | normal with more than one path |
| `unopened` or `no_key` briefly after a restart | neither | clears by itself; a ticket if it stays |

Alarm on the cause, not on its symptom: a stalled header tip shows as
refusals of many kinds at once, and the alarm belongs on the tip.

## 15.5 From a symptom to a cause

Each tree starts from what you see and ends at one resource. Take the
first "yes".

### A batch is refused

![A decision tree over a gateway's refusal counters](figures/fig-15-tree-batch-refused.svg)

*Figure 15-2. The counter's family names the question: headers, grants,
keys or the channel.*

The specifications name three refusals at a paying station's gate,
`transit_refused_unfunded`, `transit_refused_slow` and
`transit_refused_unmetered`, and give them together (Chapter 7). Read
the gate's state to learn which condition holds.

### A period was flagged

![A decision tree for a flagged period](figures/fig-15-tree-flagged.svg)

*Figure 15-3. A flag gates nothing. If traffic stopped, read the gate,
not the flag.*

### A site lost its routes

![A decision tree for lost routes](figures/fig-15-tree-routes.svg)

*Figure 15-4. Headers first, then expiry, then lookup, then evidence,
then links.*

One more symptom starts underneath and can end here. When a topic goes
quiet and the multicast guide's tree for it reaches "the interest
lapsed or was refused", ask one more question where the topic was
bought with a stamp: has the stamp's period at the door ended (Chapter
4, *Postage*)?

## 15.6 Capturing a link

A capture answers what a counter cannot: is the batch on this wire. The
multicast guide gives the recipes for frames on a fabric. Of a sealed
batch, on a link or on a topic, a capture shows the carrier, the
publisher's key and the size, never the packets inside (Chapter 6). A
capture file is as sensitive as the traffic: keep it as you would keep
the data.

## 15.7 Changing things

| Rule | Why |
|---|---|
| **No change without evidence.** Fill the inventory of 15.1 first | otherwise you tune what is not the limit |
| **One change at a time** | two changes and one result tell you nothing about either |
| **Before and after, the same table** | keep both; the pair is the result |
| **Watch during, not only after** | a burst saturates for moments; an average hides it |
| **Leave the plant quiet before and after a test** | a test's leftovers are the next person's fault |
| **Know how to go back** before you start | |

A change record needs only this:

```text
change:     second locator added to the route record of gateway-a
evidence:   out_no_path rising at two peers while the first locator's
            link was down; park_full 0; header tip advancing
before:     table of 15.1, every row
after:      same table, same load
result:     out_no_path 0 at both peers; nothing else moved
```

If "nothing else moved" is false, the limit moved to the next
resource. That is progress, and the table shows where it went.

Some changes are not tuning and need the other parties:

| Change | Who must change together |
|---|---|
| A link's period | both ends (IP over BEEF section 12) |
| Clear topic traffic | every gateway of the network |
| A grant's prefixes or site | the owner publishes; members follow by lookup (Chapter 8, *Virtual network records*) |
| Contract terms | both parties sign a new contract (Chapter 7) |

## 15.8 What bounds each thing

Capacity planning here is knowing, for each part, what fills first.
The answer says what to add.

| Part | Bounded by | Add |
|---|---|---|
| A door | the checks per request, and its record of stamps used | the door's period and sheet age bound the record |
| A gateway | one use per stamp kept on disk; links and keys held; carriers parked for their sheet | per-network bounds are separate, so one network does not starve another |
| A sheet | stamps per sheet; one stamp per batch | mint sooner; batching packets spreads a stamp over many |
| A channel | the lookahead, the prepay cap, the keys a summary carries (Chapter 14) | terms of the contract |
| A record host | records, names and networks held | another host; a gateway asks every one named |
| A grant | 1 to 64 prefixes, none shorter than the floor | grant a wider allocation as its parts |

## Privacy and provenance notes

- A gateway's per-network counters say which networks a site belongs
  to and how much each carries. Serve metrics on a management network,
  never to strangers.
- Labels can leak. A counter labeled by sender key or topic is a list
  of keys and topics.
- A capture of a link contains sizes and timing (Chapter 13, *Privacy
  and provenance, end to end*).
- Channel flags and disputes are business records between two parties.
  The chain shows neither.

## Summary

| Question | Answer |
|---|---|
| Where do I start | the inventory of 15.1: saturation and errors, every row |
| What do I watch | Figure 15-1: one working signal and a few failing ones per plane |
| What wakes someone | a stalled header tip, a lapsed gate, `double_use` |
| What is normal | `duplicates`; brief `unopened` or `no_key` after a restart |
| Refusals at a gateway | the counter's family: headers, grants, keys, channel |
| A flagged period | evidence; the lower count settled |
| Lost routes | headers, expiry, lookup, evidence, links |
| How do I change things | one at a time, with the same table before and after |

## Review questions

1. Why check saturation and errors before utilization?
2. Which four rows of the inventory are not network resources, and why
   are they on the list?
3. `duplicates` and `double_use` both rise at a gateway. Which matters?
4. A channel's period is flagged and traffic through the station has
   stopped. Are the two related?
5. Every sheet from every peer is suddenly refused as `stale`. What do
   you check first?
6. A site lost its routes. In what order do you look?
7. What does a capture of a link between two gateways show?
8. You added a locator and raised a park bound in one change. The
   refusals went to zero. What do you know?

### Answers

1. Because traffic arrives in bursts. A queue can overflow for a moment
   and drop while its average utilization is low (15.1).
2. The gateway, the payment channel, the header source and the record
   host. They fail quietly, with everything else looking healthy
   (15.1).
3. `double_use`. `duplicates` is the same carrier arriving twice, normal
   with more than one path. `double_use` is two different batches signed
   on one stamp (15.4).
4. Not as cause and effect. A flag gates nothing. Traffic stops when
   the gate lapses, which is about commitments against the payee's own
   meter. Read the gate (15.5).
5. Your own header sources. If they stand still or disagree, every
   check that ends at a header fails the same way (15.3, 15.5).
6. Headers, then expiry, then lookup, then evidence, then links
   (15.5).
7. The carrier, the publisher's key, sizes and timing. Never the
   packets inside (15.6).
8. That the two together removed the refusals. You do not know which
   one did, or whether one was needed (15.7).

## Specifications

- [IP over BEEF](../brc-tbd-ip-over-beef.md): sections 6 to 8 for the
  refusal names
- [Payment Channel](../brc-tbd-payment-channel.md): section 6 for the
  gate
- [Virtual Networks](../brc-tbd-virtual-networks.md): section 12
- [Internet Postage](../brc-tbd-internet-postage.md): section 5 for the
  refusal codes
- The public record host (bvpc) for the counter names
- The multicast guide,
  [Chapter 15](https://github.com/lightwebinc/bsv-multicast/blob/main/docs/guide/15-operating-it.md):
  the method on a LAN, the daemons' counters and the capture recipes
