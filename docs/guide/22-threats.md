# Chapter 22: Threats

## In this chapter

After this chapter you will be able to:

- name each attack on the system, say who can mount it and where they
  must stand to do so
- say for each one whether it is refused by a check, bounded in cost or
  reach, or open today
- point to the chapter, the specification section and, where there is
  one, the counter that shows it happening
- tell what the system protects from what your own switches, routers
  and hosts must protect
- list the open items without softening them

This chapter collects the security considerations of the five
specifications and of the multicast set into one catalog. It invents no
mitigation. Where a defense is your equipment's and not this system's,
it says so. Where a question is open, it says "open".

## How to read the catalog

![Where each attack lands on the architecture](figures/fig-22-attack-surface.svg)

*Figure 22-1. The numbered marks are the sections of this chapter.*

Every entry answers the same four questions.

| Question | Meaning |
|---|---|
| **Who** | where an attacker must stand: on the path, on the LAN, a member, a neighbor, anyone |
| **Refused or bounded by** | the check that stops it, or the limit on what it gains |
| **Where** | chapter and section; specification section; the counter, where the specification names one |
| **Open** | what is not prevented today |

Three words are used exactly.

- **Refused**: a check fails and the traffic is dropped and counted.
- **Bounded**: the attack works up to a limit that the defender sets or
  that costs the attacker coin.
- **Open**: nothing built prevents it, or the specification lists the
  question as open.

![Every attack sorted into refused, bounded and open](figures/fig-22-refused-bounded-open.svg)

*Figure 22-2. The catalog at a glance. An attack can appear twice: one
part refused, another open.*

## 22.1 Source spoofing

A sender puts a source address in a packet that is not its own.

| | |
|---|---|
| Who | a host in a member site; a member gateway that is faulty or hostile |
| Refused by | the source must be inside a live grant of the gateway that signed the batch. The sending gateway checks before it seals; every receiving gateway checks again after it opens |
| Where | Section 10.10; IP over BEEF sections 7 and 11. Counters `out_source` (at the sender) and `in_source` (at the receiver, against the sender's key) |
| Open | nothing inside a virtual network. Outside it, see 22.13: a packet from the Internet has no proven sender |

![A spoofed source refused at the sender and again at the receiver](figures/fig-22-spoof-ladder.svg)

*Figure 22-3. The receiving gateway does not depend on anyone upstream
having filtered.*

On the multicast object plane there is no such check, and none is
claimed. A frame's source address is as good as the fabric's boundaries
(22.8).

## 22.2 Replay

An attacker copies something valid and shows it again.

| What is shown again | What happens | Where |
|---|---|---|
| A batch in its carrier | one use of a stamp per gateway and network, kept on disk. The same carrier again is dropped quietly (`duplicates`); a different carrier on the same stamp is counted (`double_use`) | Section 10.10; IP over BEEF section 8 |
| A key offer | an offer names its receiver and its end; the first on a stream must be fresh; a link carries traffic only once an offer made on this stream is answered | Section 10.7 |
| A handover or a probe | each is a batch on its own stamp, sealed under the link's key: a copy is a duplicate, and on another stream it does not open | IP over BEEF section 11 |
| A sealed body under another record | the associated data binds publisher, network, payload type, suite and key reference | Section 10.6 |
| A stamp proof at a door | the same carrier again is `REFUSED-REPLAY`; another carrier on a used stamp is `REFUSED-FORK` | Section 8.8 |
| A static file or a record | a sequence floor and a hash kept on disk: a lower sequence is refused, so is the same sequence with another body | Sections 10.9, 12.7 |
| A channel message | session nonces, a rising sequence, and the contract hash and sequence in every payload | Payment Channel section 10 |
| A transaction or object frame | nothing to refuse: a second copy of the same object is the same object, and receivers drop duplicates by ID | Chapters 4, 6 |

![A batch shown again is dropped; a second batch on one stamp is counted](figures/fig-22-replay-ladder.svg)

*Figure 22-4. One stamp, one use. `duplicates` is normal with more than
one path. `double_use` never is.*

One replay is aimed at the defense itself: showing a sealed batch
before its key arrives, to use up its stamp. It is refused as `no_key`
before the stamp is looked at.

## 22.3 A stamp reused

| | |
|---|---|
| Who | the minter of the stamp |
| Refused by | at one door, the record of stamps used (22.2). A stamp made out to one door is worth nothing at another: `REFUSED-UNBOUND` |
| Bounded by | an open stamp (the host profile) is not made out to a door and may be shown at several. Each door counts it once |
| Where | Sections 8.8, 8.9, 8.14; Internet Postage section 5 and its security considerations |
| Open | **a stamp taken back right after use.** A minter may spend its stamp the moment after a door accepts it. Block headers alone cannot show that. A door bounds the exposure with a maximum sheet age and its period, or it gets a view of spends. A gateway has no view of spends either: a stamp swept after use is not noticed, and the age limit bounds the exposure |

The consequence for a value floor is stated in Section 8.14 and
repeated here because designs get it wrong: **a floor on a stamp's face
value binds only at a door that checks stamps are unspent.** Without a
view of spends, the same coin can be minted, taken back and minted
again. At such a door a stamp is a count, a key to hold responsible,
and the fee of a mined transaction.

## 22.4 Flooding a door

| | |
|---|---|
| Who | anyone who can reach the door |
| Bounded by | each request needs a stamp, so it needs a mined transaction and a key. The check is ordered cheapest first and done without asking anyone. The door rate-limits or refuses the key. Its own policy sets the floor, the sheet age and the period |
| Where | Sections 8.1, 8.8, 8.10; Internet Postage sections 5 and 6 |
| For certificates | the work a stranger can ask of a checker is bounded per certificate, and everything before the header lookup is done without the header source (Certified Addresses section 7) |
| For records | each record costs a stamp, and a host keeps nothing for a key the owner never granted (Virtual Networks section 12) |
| Open | the cost to the attacker is real only as far as 22.3 allows |

On the submit side of an ingress proxy, strangers arrive by unicast.
That is where rate limits and admission live (Section 13.7). They are
the proxy's and the firewall's, not a proof.

## 22.5 Flooding a transit station on a funded channel

A neighbor with a funded channel sends far more than it has paid for,
or aims a flood through the station at someone else.

| | |
|---|---|
| Who | a neighbor of the station |
| Bounded by | the gate. "Funded" means the best commitment covers what is owed plus a lookahead, and "owed" is rated from the station's **own** meter. Payment leads service. When commitments stop covering delivery the gate lapses and the station throttles or drops, as the contract says. A frame that cannot be metered is not carried |
| Where | Sections 10.12, 11.10; Payment Channel sections 6 and 10. Counters `transit_refused_unfunded`, `transit_refused_slow`, `transit_refused_unmetered` |
| Also | an unknown origin is refused before the gate: the origin's stamp and signature are checked from headers (`transit_refused_origin`, `transit_refused_sheet`) |
| Open | a funded neighbor that pays for its flood is carried. The station sells carriage; it does not judge whether the destination wants it. The destination's own checks and policy do that |

![A flood through a funded channel meets the gate](figures/fig-22-flood-ladder.svg)

*Figure 22-5. The gate reads the station's own meter, never the
neighbor's report.*

## 22.6 Forged repair

| | |
|---|---|
| Who | anyone who can send to a listener or to a cache on the repair path |
| Refused by | a repair copy is the original frame. Whatever a receiver could check about the first copy it checks about the repair: the payload must hash to the ID the frame names. A forged copy cannot change what a receiver accepts as that object |
| Bounded by | a cache limits request rates per source, per flow, per gap and per group; an operator limits which addresses may send requests at all |
| Where | Section 6.7; Chapter 15 for the firewall |
| Open | **repair messages are unsigned.** A forged answer can waste a listener's round or make it wait; forged requests can load a cache up to its limits. A forged beacon can advertise a cache that does not exist. Receivers accept beacons only from configured sources in source-specific mode (Section 14.3) |

## 22.7 A forged manifest or announcement

The shard manifest tells receivers the layout: shard bits and sources.
A subtree group announcement steers what subtree filters let through.

| | |
|---|---|
| Who | anyone who can send to the control groups |
| Bounded by | source-specific joins: a receiver is configured with the source addresses it accepts on the beacon group, and the network delivers manifests only from those. Receivers that adopt settings automatically wait for more than one announcer to agree. A listener limits whose announcements it takes by source address |
| Where | Sections 5.9, 5.10, 14.3, 15.5 |
| Open | **both are unsigned.** The checksum in a manifest detects damage, not forgery, and its Authoritative flag is a claim, not a proof. The defense is the underlay: who can send from a listed source address on your fabric |

A design consequence: do not let receivers learn their *data* sources
from a manifest unless the manifest group itself is joined for a
configured list of sources. Otherwise whoever can send a manifest can
add itself as a source.

## 22.8 A rogue source on a group

| | |
|---|---|
| Who | a host on the fabric VLAN, or beyond a router |
| Refused by | with source-specific joins, routers and snooping switches drop a frame from a source nobody joined for: it has no join |
| Bounded by | plane separation: only proxies can put frames on the fabric VLAN (Section 13.7); an access list on host ports (Section 15.4) |
| Where | Sections 13.7, 14.3, 15.4 |
| Open | a host that can send **from a listed source address** on the fabric is a proxy as far as the network can tell. In any-source mode every member receives a stranger's frames. What the stranger cannot do is make a receiver accept wrong content under a real ID (22.6) |

## 22.9 MLD and PIM attacks on the LAN

These are attacks on your multicast underlay, and the defenses are your
equipment's. This system adds none and needs none of its own.

| Attack | Effect | Standard defense |
|---|---|---|
| A rogue querier | a host wins the querier election and stops querying: membership ages out and groups fall silent or flood | set which ports may be queriers; alarm on querier change or absence (Section 14.10) |
| A join flood | a host joins many groups or names many sources: the switch's multicast table fills, and groups flood or new joins are ignored (Section 13.2) | limit groups and sources per port |
| Forged leaves | a host sends reports that drop another host's membership on a shared port | MLDv2, one host per access port |
| A rogue PIM neighbor | a host forms an adjacency and attracts or blackholes trees | run PIM only on router links; accept neighbors only from known addresses |
| Blocking ICMPv6 | MLD stops working and the symptom appears minutes later (Section 15.8) | keep neighbor discovery and MLD first in every access list |

None of these lets an attacker forge an object or read a sealed batch.
They are attacks on delivery.

## 22.10 Queue exhaustion

| | |
|---|---|
| Who | a sender of bursts, hostile or not; any heavy flow sharing an egress port with the fabric |
| Effect | a full egress queue drops the same frames for every listener behind that port (Section 13.2) |
| Bounded by | repair fills the gaps while the cause is found (Section 6.7). Design limits it: queue room for multicast, pacing, link speed, retry endpoints upstream of anything that can drop (Chapter 13) |
| Where | Sections 13.2, 13.3, 13.8, 14.10. Counters: the port's egress queue drops; `bsl_gaps_detected_total` on several listeners at once |
| Open | repair itself has a capacity. If every cache sits behind the queue that drops, there is nothing to repair from |

## 22.11 Grant abuse and the prefix floor

| | |
|---|---|
| Who | a network's owner (by mistake or under pressure); a member trying to claim more than it was given |
| Refused by | a grant prefix is never a default route and never shorter than /16 for IPv6 or /8 for IPv4: the writer must not sign such a grant and every reader refuses it. Without the floor, two halves of the address space could be granted and stand in for a default route. A route record outside its grant, or at another site, is refused (`no_authority`, `wrong_site`) |
| Where | Sections 3.8, 12.4, 12.5; Virtual Networks sections 3.2 and 12 |
| For registry space | a grant with evidence is accepted only while the evidence verifies: the registry certified the holder and the holder signed a binding for that gateway key (Section 12.4) |
| Open | inside the floor, an owner can still grant any prefix of derived or private space to anyone. The owner is the authority of its own network; nothing checks its judgment |

## 22.12 A revoked member during the lag

| | |
|---|---|
| Who | a member whose grant the owner has withdrawn |
| Bounded by | the stages of Section 12.7: a gateway stops accepting the key's sources and routes at once when it takes the withdrawal; it takes it as fast as one object on the control topic, or at its next lookup; an evidence checker's acceptance is cached for a short time; a removed member reads the topic only to the end of the last period it was handed a secret for |
| Worst case | the old grant's own expiry, if hosts withhold the withdrawal. A gateway asks every named host and also hears the control topic, and takes the highest sequence any gives |
| Where | Section 12.7; Virtual Networks section 12 |
| Open | **withdrawing a certified address.** A key that should stop spends its registration output; only a checker with a view of spends notices (Certified Addresses section 7). How a checker without one learns of a withdrawal is left open (section 9) |

Choose grant expiry as you would a certificate's lifetime: a short
expiry with regular renewal costs stamps and buys a short worst case.

## 22.13 A border that leaks

| Leak | Answer | Where |
|---|---|---|
| A border passes more than agreed between peered networks | a packet crosses only inside both owners' import and export lists | Section 12.8 |
| A third network rides a peering | peering is not transitive: a border never passes a destination the far network imports from a third | Section 12.8 |
| A stranger announces a default route | `::/0` is taken only from a route record of a gateway whose live grant carries the owner's Internet mark, never by peering | Section 12.10 |
| A derived prefix leaks to the Internet | never in the export; `fc00::/7` is refused both ways | Virtual Networks section 12 |
| A border announces space it was not given | only grants whose evidence every validator accepts, for the border's own AS number | Section 12.9 |
| Outside sources come in | taken only on a link, only from a gateway with the mark, only for a unicast destination inside the declared space; on the topic always refused | IP over BEEF section 11 |

What a border cannot give: proof of who first sent a packet that came
from the Internet. The border's stamp and signature answer for it
(Section 21.7).

## 22.14 Meter fraud

Either side of a channel may misreport.

| Fraud | Answer |
|---|---|
| The payee bills carriage it did not deliver | both sides meter; the lower cumulative settles |
| The payer reports low use | each key settles at the lower count, so the payee is underpaid by the gap, and the period is flagged until the counts meet. The payee's gate reads its own meter, so a low report does not keep the gate open |
| The payer pads one key to hide a shortfall on another | the shortfall test gives no credit for an excess on another key |
| The payee keeps prepaid credit | credit above the settled floor is returned in a refund the payer checks on chain, or recorded as owed; what is never returned is at most the prepay cap, and is the payer's evidence |
| Either side floods forged commitments | checked cheapest first; counted against the channel only under the payer's proven identity |

A **flag is evidence, not a gate** (Section 11.4). The lower count
settles in a flagged period. Several flagged periods in a row are
recorded as a dispute with proofs from both meters, and nothing stops
by itself. If a flag were a gate, either side could stop the other's
service by reporting a wrong number.

Open, from Payment Channel sections 10 and 12:

| Open case | State |
|---|---|
| A re-anchor signed twice by the payee | the remainder up to the cap can be held |
| A net transaction that is held and never mined | the payer cannot finish that period with another coin; the gate stays lapsed |
| A payee whose headers lag | deadlines are counted on its own headers, so nothing becomes late and nothing paid |
| A close notice that is lost | whether a close needs an acknowledged notice is not settled |
| More than 1,024 keys in a period | use on a key past the bound is not metered on that side |

## 22.15 Key compromise, and forward secrecy

| Key taken | What the attacker gets | What it does not get |
|---|---|---|
| A gateway's identity key, later, with recorded traffic | the power to sign as that gateway from now on, until its grant is withdrawn | any recorded link traffic. An identity key signs; it never decrypts (Section 10.7) |
| A gateway's disk, later | its records of stamps used and its files | link keys: one-time keys live in memory and are destroyed |
| A running gateway's memory | at most the offers that have not ended | earlier streams |
| A topic's period key | that period's topic traffic, and a removed member reads on only to the end of the last period it was handed | periods it was handed no secret for |
| A minter's identity key | the power to use its remaining stamps and take its coin | past uses are unchanged; they were signed and are still valid |
| A channel party's key | its side of the channel from now on | past settlements; every output paid a fresh key, and identity keys never appear on chain |

The response is the same in every row: withdraw the grant (22.12),
stop using the sheets, and re-register under a new identity.

## 22.16 Reorganizations

A block that held a sheet, a registration or a settlement is replaced.

| Affected | What a station does | Where |
|---|---|---|
| A sheet behind stamps, ownership proofs or host evidence | a door rechecks the roots it holds and drops those no longer on the chain; topics already bought stay held to the end of their period | Section 8.14 |
| A certified address | the address depends on the header. If the registration is mined again in another block the old certificate fails and the registrant issues new ones. A checker may ask for confirmations first | Section 9.11 |
| A channel settlement | settled only at the contract's confirmation depth, by SPV, on both sides | Section 11.8 |
| A net payment | rechecked until buried; the period returns to awaiting | Section 11.9 |
| A sheet too new or too old | a door's policy on the sheet's age below the tip and its confirmations: `REFUSED-STALE` | Section 8.8 |

This is why "from block headers alone" always means "from the chain
with the most work, at some depth the checker chose".

## 22.17 A header source that lies

Every proof in this guide ends at a block header, so every station is
exactly as sound as its headers.

| | |
|---|---|
| Who | whoever feeds a station its headers |
| What a lie does | a header source is trusted for one thing: which roots are on the best chain. A source that withholds or forges that can make good proofs fail, or hold a station on a stale chain |
| Bounded by | proof of work: a forged header must carry real work, checked by hashing. Each station uses its own local header source and should follow several independent sources, never one |
| Where | Sections 2.2, 8.14; Internet Postage security considerations; Virtual Networks section 12 |
| Open | a station whose every source lags does not know it from headers alone. A payee with lagging headers is one named case (22.14). Watch the age of the tip (Chapter 23) |

## 22.18 Traffic analysis

| | |
|---|---|
| Who | anyone who can observe sizes and timing: at every crossing in Figure 21-1 |
| What it gives | that two gateways are in contact, how much a site sends, when it is busy, and with two observation points, which flows belong together even under different keys |
| Bounded by | nothing built. Padding after the packet array is the seam left for hiding sizes |
| Where | Sections 10.6, 21.11; IP over BEEF section 13 |
| Open | **how much to pad is not specified**, and there is no measurement of what sizes leak. Anonymity is not offered: batches on stamps of one sheet are linkable |

## 22.19 A station in the middle that drops or delays

| | |
|---|---|
| Who | a transit station, a transit network, an overlay host that serves records |
| What it can do | drop or delay batches; withhold a record |
| What it cannot do | forge (it cannot sign as the origin), replay (the origin's stamp is used once at the destination), or read (sealed) |
| Bounded by | a route record may list more than one locator, so there is another way in. A gateway asks every named host for records, also hears the control topic, and uses no record past its expiry |
| Where | Sections 10.12, 12.7 |
| Open | not prevented, and not provable: nothing shows a third party that a station dropped a batch |

## 22.20 What is yours to protect

The system's checks begin where a proof begins. Around them is ordinary
plant, and its security is ordinary work.

| Yours | Why |
|---|---|
| The fabric VLAN's boundary | a source address on the fabric is only as good as who can send from it (22.8) |
| Switch and router control planes | MLD and PIM are not protected by anything here (22.9) |
| The hosts that hold keys | a proof ends at a key; whoever holds the key is the party (22.15) |
| The header sources | every check rests on them (22.17) |
| The clocks | offers must be fresh, periods and expiries are times |
| The firewall around repair and metrics | repair is unsigned; counters describe your receivers (Section 15.7) |

## Privacy and provenance notes

- Most refusals in this chapter are provable to a third party: a batch
  with a source outside its signer's grant, or two carriers on one
  stamp, is evidence anyone can check against block headers. A drop or
  a delay is not (22.19).
- A refusal counter kept per peer key is a record of that peer's
  behavior. Treat it as you treat a log.
- Nothing here names a person. Every answer ends at a key (Section
  21.10).
- Chapter 21 says what each observer sees; 22.18 is the same matter
  viewed as an attack.

## Summary

| # | Attack | Outcome | Counter or code |
|---|---|---|---|
| 1 | Source spoofing | refused at sender and receiver | `out_source`, `in_source` |
| 2 | Replay | refused: one use per stamp; sequence floors | `duplicates`, `double_use`, `REFUSED-REPLAY`, `REFUSED-FORK` |
| 3 | A stamp reused | refused at one door; open after a take-back without a view of spends | `REFUSED-UNBOUND` |
| 4 | Flooding a door | bounded by stamps and bounded work | the door's own |
| 5 | Flooding a funded channel | bounded by the gate | `transit_refused_unfunded`, `_slow`, `_unmetered` |
| 6 | Forged repair | content refused; messages unsigned | - |
| 7 | Forged manifest | bounded by source lists and a quorum; unsigned | - |
| 8 | Rogue source | refused by source-specific joins | - |
| 9 | MLD and PIM attacks | your equipment's defenses | - |
| 10 | Queue exhaustion | bounded by repair and design | port queue drops |
| 11 | Grant abuse | refused below the floor and outside a grant | `no_authority`, `wrong_site` |
| 12 | Revoked member | bounded by the lag | - |
| 13 | Leaking border | refused by lists and the mark | - |
| 14 | Meter fraud | the lower count settles; five cases open | flags, disputes |
| 15 | Key compromise | forward secrecy on links | - |
| 16 | Reorganization | recheck; depth | `REFUSED-STALE` |
| 17 | Lying header source | bounded by work and several sources | tip age |
| 18 | Traffic analysis | open | - |
| 19 | Drop or delay | open; other locators | - |

## Review questions

1. A member gateway signs a batch that holds a packet with a source
   outside its grant. Where is it refused, and which counter moves?
2. What is the difference between `duplicates` and `double_use`, and
   which one should wake someone?
3. A door sets a floor of some value per stamp and has no view of
   spends. What does the floor protect against?
4. Why is a flag on a payment channel not allowed to stop service?
5. A manifest carries a checksum and an Authoritative flag. What does
   each prove?
6. A rogue host on the fabric VLAN sends frames to a shard group from
   its own address. What happens in a source-specific fabric, and what
   happens if it can send from a proxy's address?
7. An attacker records a year of sealed link traffic and then steals
   the gateway's identity key. What can it read?
8. The owner withdraws a grant. Name three stages of the lag and the
   worst case.
9. What can a transit station do to traffic it carries, and what can it
   not do?
10. List four things this chapter marks as open.

### Answers

1. At the receiving gateway, after it opens the batch and checks each
   source against the sender's live grant: `in_source`, against the
   sender's key. A correct sender would have refused it first as
   `out_source` (22.1).
2. `duplicates` is the same carrier seen again, which is normal with
   more than one path. `double_use` is a different carrier on a stamp
   already used: the publisher signed two batches on one stamp. That
   one needs a person (22.2).
3. Very little. Without a view of spends the same coin can be minted,
   taken back and minted again, so the floor does not tie up a flood's
   coin. The stamp is still a count, a key to hold responsible, and a
   mined transaction's fee (22.3).
4. Because either side could then stop the other's service by reporting
   a wrong number. A flag is evidence; the lower count settles and the
   gate reads the payee's own meter (22.14).
5. The checksum shows the manifest was not damaged. The flag is a
   claim. Neither proves who sent it (22.7).
6. Its frames have no join and are dropped by routers and snooping
   switches. If it can send from a listed source address, the network
   treats it as that proxy; it still cannot make a receiver accept
   wrong content under a real ID (22.8).
7. Nothing of the recorded traffic. An identity key signs and never
   decrypts; link keys were one-time and are gone. It can sign as the
   gateway from now on, until the grant is withdrawn (22.15).
8. Delivery of the withdrawal on the control topic or at the next
   lookup; a cached evidence verdict; the end of the last period a
   removed member holds a secret for. The worst case is the old grant's
   own expiry (22.12).
9. It can drop or delay. It cannot forge, replay or read (22.19).
10. Any four of: a stamp taken back after use at a door with no view of
    spends; unsigned repair, manifests and announcements; withdrawing a
    certified address without a view of spends; the five channel cases
    of 22.14; traffic analysis; a station that drops or delays.

## Specifications

- [Internet Postage](../brc-tbd-internet-postage.md): sections 5 and 6,
  security considerations
- [Certified Addresses](../brc-tbd-certified-addresses.md): sections 7
  and 9
- [IP over BEEF](../brc-tbd-ip-over-beef.md): sections 7, 8, 11 and 13
- [Payment Channel](../brc-tbd-payment-channel.md): sections 6, 10 and
  12
- [Virtual Networks](../brc-tbd-virtual-networks.md): section 12
- BRC-126, BRC-139: repair and the shard manifest
