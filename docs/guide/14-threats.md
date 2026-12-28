# Chapter 14: Threats

> **Status:** draft, unpublished.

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

This chapter collects the security considerations of the
specifications in this repository into one catalog. The attacks on the
multicast network underneath (forged repair, forged manifests, rogue
sources, attacks on MLD and PIM, full queues) are cataloged in the
multicast guide,
[Chapter 14, *Threats*](https://github.com/lightwebinc/bsv-multicast/blob/main/docs/guide/14-threats.md);
Section 14.15 says what they mean for a gateway. This chapter invents no
mitigation. Where a defense is your equipment's and not this system's,
it says so. Where a question is open, it says "open".

## How to read the catalog

![Where each attack lands on the architecture](figures/fig-14-attack-surface.svg)

*Figure 14-1. The numbered marks are the sections of this chapter.*

Every entry answers the same four questions.

| Question | Meaning |
|---|---|
| **Who** | where an attacker must stand: on the path, a member, a neighbor, anyone |
| **Refused or bounded by** | the check that stops it, or the limit on what it gains |
| **Where** | chapter; specification section; the counter, where the specification names one |
| **Open** | what is not prevented today |

Three words are used exactly.

- **Refused**: a check fails and the traffic is dropped and counted.
- **Bounded**: the attack works up to a limit that the defender sets or
  that costs the attacker coin.
- **Open**: nothing built prevents it, or the specification lists the
  question as open.

![Every attack sorted into refused, bounded and open](figures/fig-14-refused-bounded-open.svg)

*Figure 14-2. The catalog at a glance. An attack can appear twice: one
part refused, another open.*

## 14.1 Source spoofing

A sender puts a source address in a packet that is not its own.

| | |
|---|---|
| Who | a host in a member site; a member gateway that is faulty or hostile |
| Refused by | the source must be inside a live grant of the gateway that signed the batch. The sending gateway checks before it seals; every receiving gateway checks again after it opens |
| Where | Chapter 6, *IP over BEEF*; IP over BEEF sections 7 and 11. Counters `out_source` (at the sender) and `in_source` (at the receiver, against the sender's key) |
| Open | nothing inside a virtual network. Outside it, see 14.8: a packet from the Internet has no proven sender |

![A spoofed source refused at the sender and again at the receiver](figures/fig-14-spoof-ladder.svg)

*Figure 14-3. The receiving gateway does not depend on anyone upstream
having filtered.*

On a multicast fabric underneath there is no such check, and none is
claimed. A frame's source address is as good as the fabric's boundaries
(14.15).

## 14.2 Replay

An attacker copies something valid and shows it again.

| What is shown again | What happens | Where |
|---|---|---|
| A batch in its carrier | one use of a stamp per gateway and network, kept on disk. The same carrier again is dropped quietly (`duplicates`); a different carrier on the same stamp is counted (`double_use`) | Chapter 6; BEEF over IP section 5 |
| A key offer | an offer names its receiver and its end; the first on a stream must be fresh; a link carries traffic only once an offer made on this stream is answered | Chapter 6 |
| A handover or a probe | each is a batch on its own stamp, sealed under the link's key: a copy is a duplicate, and on another stream it does not open | IP over BEEF section 11 |
| A sealed body under another record | the associated data binds publisher, network, payload type, suite and key reference | Chapter 6 |
| A stamp proof at a door | the same carrier again is `REFUSED-REPLAY`; another carrier on a used stamp is `REFUSED-FORK` | Chapter 4, *Postage* |
| A static file or a record | a sequence floor and a hash kept on disk: a lower sequence is refused, so is the same sequence with another body | Chapter 6; Chapter 8, *Virtual network records* |
| A channel message | session nonces, a rising sequence, and the contract hash and sequence in every payload | Payment Channel section 10 |

![A batch shown again is dropped; a second batch on one stamp is counted](figures/fig-14-replay-ladder.svg)

*Figure 14-4. One stamp, one use. `duplicates` is normal with more than
one path. `double_use` never is.*

One replay is aimed at the defense itself: showing a sealed batch
before its key arrives, to use up its stamp. It is refused as `no_key`
before the stamp is looked at.

## 14.3 A stamp reused

| | |
|---|---|
| Who | the minter of the stamp |
| Refused by | at one door, the record of stamps used (14.2). A stamp made out to one door is worth nothing at another: `REFUSED-UNBOUND` |
| Bounded by | an open stamp (the host profile) is not made out to a door and may be shown at several. Each door counts it once |
| Where | Chapter 4; Internet Postage section 5 and its security considerations |
| Open | **a stamp taken back right after use.** A minter may spend its stamp the moment after a door accepts it. Block headers alone cannot show that. A door bounds the exposure with a maximum sheet age and its period, or it gets a view of spends. A gateway has no view of spends either: a stamp swept after use is not noticed, and the age limit bounds the exposure |

The consequence for a value floor is stated in Chapter 4 and
repeated here because designs get it wrong: **a floor on a stamp's face
value binds only at a door that checks stamps are unspent.** Without a
view of spends, the same coin can be minted, taken back and minted
again. At such a door a stamp is a count, a key to hold responsible,
and the fee of a mined transaction.

## 14.4 Flooding a door

| | |
|---|---|
| Who | anyone who can reach the door |
| Bounded by | each request needs a stamp, so it needs a mined transaction and a key. The check is ordered cheapest first and done without asking anyone. The door rate-limits or refuses the key. Its own policy sets the floor, the sheet age and the period |
| Where | Chapter 4; Internet Postage sections 5 and 6 |
| For certificates | the work a stranger can ask of a checker is bounded per certificate, and everything before the header lookup is done without the header source (Certified Addresses section 7) |
| For records | each record costs a stamp, and a host keeps nothing for a key the owner never granted (Virtual Networks section 12) |
| Open | the cost to the attacker is real only as far as 14.3 allows |

## 14.5 Flooding a transit station on a funded channel

A neighbor with a funded channel sends far more than it has paid for,
or aims a flood through the station at someone else.

| | |
|---|---|
| Who | a neighbor of the station |
| Bounded by | the gate. "Funded" means the best commitment covers what is owed plus a lookahead, and "owed" is rated from the station's **own** meter. Payment leads service. When commitments stop covering delivery the gate lapses and the station throttles or drops, as the contract says. A frame that cannot be metered is not carried |
| Where | Chapter 6; Chapter 7, *The payment channel*; Payment Channel sections 6 and 10. Counters `transit_refused_unfunded`, `transit_refused_slow`, `transit_refused_unmetered` |
| Also | an unknown origin is refused before the gate: the origin's stamp and signature are checked from headers (`transit_refused_origin`, `transit_refused_sheet`) |
| Open | a funded neighbor that pays for its flood is carried. The station sells carriage; it does not judge whether the destination wants it. The destination's own checks and policy do that |

![A flood through a funded channel meets the gate](figures/fig-14-flood-ladder.svg)

*Figure 14-5. The gate reads the station's own meter, never the
neighbor's report.*

## 14.6 Grant abuse and the prefix floor

| | |
|---|---|
| Who | a network's owner (by mistake or under pressure); a member trying to claim more than it was given |
| Refused by | a grant prefix is never a default route and never shorter than /16 for IPv6 or /8 for IPv4: the writer must not sign such a grant and every reader refuses it. Without the floor, two halves of the address space could be granted and stand in for a default route. A route record outside its grant, or at another site, is refused (`no_authority`, `wrong_site`) |
| Where | Chapter 3, *Addressing scopes*; Chapter 8; Virtual Networks sections 3.2 and 12 |
| For registry space | a grant with evidence is accepted only while the evidence verifies: the registry certified the holder and the holder signed a binding for that gateway key (Chapter 8) |
| Open | inside the floor, an owner can still grant any prefix of derived or private space to anyone. The owner is the authority of its own network; nothing checks its judgment |

## 14.7 A revoked member during the lag

| | |
|---|---|
| Who | a member whose grant the owner has withdrawn |
| Bounded by | the stages Chapter 8 sets out: a gateway stops accepting the key's sources and routes at once when it takes the withdrawal; it takes it as fast as one object on the control topic, or at its next lookup; an evidence checker's acceptance is cached for a short time; a removed member reads the topic only to the end of the last period it was handed a secret for |
| Worst case | the old grant's own expiry, if hosts withhold the withdrawal. A gateway asks every named host and also hears the control topic, and takes the highest sequence any gives |
| Where | Chapter 8; Virtual Networks section 12 |
| Open | **withdrawing a certified address.** A key that should stop spends its registration output; only a checker with a view of spends notices (Certified Addresses section 7). How a checker without one learns of a withdrawal is left open (section 9) |

Choose grant expiry as you would a certificate's lifetime: a short
expiry with regular renewal costs stamps and buys a short worst case.

## 14.8 A border that leaks

| Leak | Answer | Where |
|---|---|---|
| A border passes more than agreed between peered networks | a packet crosses only inside both owners' import and export lists | Chapter 8 |
| A third network rides a peering | peering is not transitive: a border never passes a destination the far network imports from a third | Chapter 8 |
| A stranger announces a default route | `::/0` is taken only from a route record of a gateway whose live grant carries the owner's Internet mark, never by peering | Chapter 8 |
| A derived prefix leaks to the Internet | never in the export; `fc00::/7` is refused both ways | Virtual Networks section 12 |
| A border announces space it was not given | only grants whose evidence every validator accepts, for the border's own AS number | Chapter 8 |
| Outside sources come in | taken only on a link, only from a gateway with the mark, only for a unicast destination inside the declared space; on the topic always refused | IP over BEEF section 11 |

What a border cannot give: proof of who first sent a packet that came
from the Internet. The border's stamp and signature answer for it
(Chapter 13, *Privacy and provenance, end to end*).

## 14.9 Meter fraud

Either side of a channel may misreport.

| Fraud | Answer |
|---|---|
| The payee bills carriage it did not deliver | both sides meter; the lower cumulative settles |
| The payer reports low use | each key settles at the lower count, so the payee is underpaid by the gap, and the period is flagged until the counts meet. The payee's gate reads its own meter, so a low report does not keep the gate open |
| The payer pads one key to hide a shortfall on another | the shortfall test gives no credit for an excess on another key |
| The payee keeps prepaid credit | credit above the settled floor is returned in a refund the payer checks on chain, or recorded as owed; what is never returned is at most the prepay cap, and is the payer's evidence |
| Either side floods forged commitments | checked cheapest first; counted against the channel only under the payer's proven identity |

A **flag is evidence, not a gate** (Chapter 7). The lower count
settles in a flagged period. Several flagged periods in a row are
recorded as a dispute with proofs from both meters, and nothing stops
by itself. If a flag were a gate, either side could stop the other's
service by reporting a wrong number.

Open, from Payment Channel sections 10 and 11:

| Open case | State |
|---|---|
| A re-anchor signed twice by the payee | the remainder up to the cap can be held |
| A net transaction that is held and never mined | the payer cannot finish that period with another coin; the gate stays lapsed |
| A payee whose headers lag | deadlines are counted on its own headers, so nothing becomes late and nothing paid |
| A close notice that is lost | whether a close needs an acknowledged notice is not settled |
| More than 1,024 keys in a period | use on a key past the bound is not metered on that side |

## 14.10 Key compromise, and forward secrecy

| Key taken | What the attacker gets | What it does not get |
|---|---|---|
| A gateway's identity key, later, with recorded traffic | the power to sign as that gateway from now on, until its grant is withdrawn | any recorded link traffic. An identity key signs; it never decrypts (Chapter 6) |
| A gateway's disk, later | its records of stamps used and its files | link keys: one-time keys live in memory and are destroyed |
| A running gateway's memory | at most the offers that have not ended | earlier streams |
| A topic's period key | that period's topic traffic, and a removed member reads on only to the end of the last period it was handed | periods it was handed no secret for |
| A minter's identity key | the power to use its remaining stamps and take its coin | past uses are unchanged; they were signed and are still valid |
| A channel party's key | its side of the channel from now on | past settlements; every output paid a fresh key, and identity keys never appear on chain |

The response is the same in every row: withdraw the grant (14.7),
stop using the sheets, and re-register under a new identity.

## 14.11 Reorganizations

A block that held a sheet, a registration or a settlement is replaced.

| Affected | What a station does | Where |
|---|---|---|
| A sheet behind stamps, ownership proofs or host evidence | a door rechecks the roots it holds and drops those no longer on the chain; topics already bought stay held to the end of their period | Chapter 4 |
| A certified address | the address depends on the header. If the registration is mined again in another block the old certificate fails and the registrant issues new ones. A checker may ask for confirmations first | Chapter 5, *Certified addresses* |
| A channel settlement | settled only at the contract's confirmation depth, by SPV, on both sides | Chapter 7 |
| A net payment | rechecked until buried; the period returns to awaiting | Chapter 7 |
| A sheet too new or too old | a door's policy on the sheet's age below the tip and its confirmations: `REFUSED-STALE` | Chapter 4 |

This is why "from block headers alone" always means "from the chain
with the most work, at some depth the checker chose".

## 14.12 A header source that lies

Every proof in this guide ends at a block header, so every station is
exactly as sound as its headers.

| | |
|---|---|
| Who | whoever feeds a station its headers |
| What a lie does | a header source is trusted for one thing: which roots are on the best chain. A source that withholds or forges that can make good proofs fail, or hold a station on a stale chain |
| Bounded by | proof of work: a forged header must carry real work, checked by hashing. Each station uses its own local header source and should follow several independent sources, never one |
| Where | Chapter 2, *Architecture from top to bottom*; Chapter 4; Internet Postage security considerations; Virtual Networks section 12 |
| Open | a station whose every source lags does not know it from headers alone. A payee with lagging headers is one named case (14.9). Watch the age of the tip (Chapter 15, *Operating it*) |

## 14.13 Traffic analysis

| | |
|---|---|
| Who | anyone who can observe sizes and timing: at every crossing in Figure 13-1 of Chapter 13 |
| What it gives | that two gateways are in contact, how much a site sends, when it is busy, and with two observation points, which flows belong together even under different keys |
| Bounded by | nothing built. Padding after the packet array is the seam left for hiding sizes |
| Where | Chapters 6 and 13; IP over BEEF section 13 |
| Open | **how much to pad is not specified**, and there is no measurement of what sizes leak. Anonymity is not offered: batches on stamps of one sheet are linkable |

## 14.14 A station in the middle that drops or delays

| | |
|---|---|
| Who | a transit station, a transit network, an overlay host that serves records |
| What it can do | drop or delay batches; withhold a record |
| What it cannot do | forge (it cannot sign as the origin), replay (the origin's stamp is used once at the destination), or read (sealed) |
| Bounded by | a route record may list more than one locator, so there is another way in. A gateway asks every named host for records, also hears the control topic, and uses no record past its expiry |
| Where | Chapters 6 and 8 |
| Open | not prevented, and not provable: nothing shows a third party that a station dropped a batch |

## 14.15 The network underneath

Batches cross networks that carry them without checking them: a LAN, a
tunnel, and a multicast fabric when a batch rides a network's topic.
The multicast guide's Chapter 14 catalogs the attacks on that network.
For a gateway they come to three things.

| Underneath | What it means for a gateway |
|---|---|
| Repair messages, manifests and announcements are unsigned; a host that can send from a listed source address is a sender as far as the fabric can tell | a batch on the topic may be late, missing or sent by a stranger. A stranger's carrier fails a receiving gateway's checks like any other (Chapter 6); a forged repair copy cannot change what a batch is |
| MLD and PIM can be attacked, and a full queue drops frames for every receiver behind it | delivery on the topic can stop. Links between gateways are unicast and do not depend on it |
| Topic interest is readable on the path | which key asks for a network's topic is visible to every hop that carries the request (Chapter 13) |

None of these lets an attacker forge a batch or read a sealed one. They
are attacks on delivery, and the defenses are your equipment's.

## 14.16 What is yours to protect

The system's checks begin where a proof begins. Around them is ordinary
plant, and its security is ordinary work.

| Yours | Why |
|---|---|
| The hosts that hold keys | a proof ends at a key; whoever holds the key is the party (14.10) |
| The header sources | every check rests on them (14.12) |
| The clocks | offers must be fresh, periods and expiries are times |
| The network underneath | its boundaries, its switch and router control planes and its firewalls are not protected by anything here (14.15) |

## Privacy and provenance notes

- Most refusals in this chapter are provable to a third party: a batch
  with a source outside its signer's grant, or two carriers on one
  stamp, is evidence anyone can check against block headers. A drop or
  a delay is not (14.14).
- A refusal counter kept per peer key is a record of that peer's
  behavior. Treat it as you treat a log.
- Nothing here names a person. Every answer ends at a key (Chapter
  13).
- Chapter 13 says what each observer sees; 14.13 is the same matter
  viewed as an attack.

## Summary

| # | Attack | Outcome | Counter or code |
|---|---|---|---|
| 1 | Source spoofing | refused at sender and receiver | `out_source`, `in_source` |
| 2 | Replay | refused: one use per stamp; sequence floors | `duplicates`, `double_use`, `REFUSED-REPLAY`, `REFUSED-FORK` |
| 3 | A stamp reused | refused at one door; open after a take-back without a view of spends | `REFUSED-UNBOUND` |
| 4 | Flooding a door | bounded by stamps and bounded work | the door's own |
| 5 | Flooding a funded channel | bounded by the gate | `transit_refused_unfunded`, `_slow`, `_unmetered` |
| 6 | Grant abuse | refused below the floor and outside a grant | `no_authority`, `wrong_site` |
| 7 | Revoked member | bounded by the lag | - |
| 8 | Leaking border | refused by lists and the mark | - |
| 9 | Meter fraud | the lower count settles; five cases open | flags, disputes |
| 10 | Key compromise | forward secrecy on links | - |
| 11 | Reorganization | recheck; depth | `REFUSED-STALE` |
| 12 | Lying header source | bounded by work and several sources | tip age |
| 13 | Traffic analysis | open | - |
| 14 | Drop or delay | open; other locators | - |
| 15 | Attacks on the network underneath | delivery only; never forge or open a batch | the multicast guide |

## Review questions

1. A member gateway signs a batch that holds a packet with a source
   outside its grant. Where is it refused, and which counter moves?
2. What is the difference between `duplicates` and `double_use`, and
   which one should wake someone?
3. A door sets a floor of some value per stamp and has no view of
   spends. What does the floor protect against?
4. Why is a flag on a payment channel not allowed to stop service?
5. A batch rides a network's topic across a fabric where a rogue host
   can send from a listed source address. What can that host do to the
   network's traffic, and what can it not do?
6. An attacker records a year of sealed link traffic and then steals
   the gateway's identity key. What can it read?
7. The owner withdraws a grant. Name three stages of the lag and the
   worst case.
8. What can a transit station do to traffic it carries, and what can it
   not do?
9. List four things this chapter marks as open.

### Answers

1. At the receiving gateway, after it opens the batch and checks each
   source against the sender's live grant: `in_source`, against the
   sender's key. A correct sender would have refused it first as
   `out_source` (14.1).
2. `duplicates` is the same carrier seen again, which is normal with
   more than one path. `double_use` is a different carrier on a stamp
   already used: the publisher signed two batches on one stamp. That
   one needs a person (14.2).
3. Very little. Without a view of spends the same coin can be minted,
   taken back and minted again, so the floor does not tie up a flood's
   coin. The stamp is still a count, a key to hold responsible, and a
   mined transaction's fee (14.3).
4. Because either side could then stop the other's service by reporting
   a wrong number. A flag is evidence; the lower count settles and the
   gate reads the payee's own meter (14.9).
5. It can send frames of its own and disturb delivery. Its carriers
   fail the checks like any stranger's, and it can neither forge a
   batch nor read a sealed one (14.15).
6. Nothing of the recorded traffic. An identity key signs and never
   decrypts; link keys were one-time and are gone. It can sign as the
   gateway from now on, until the grant is withdrawn (14.10).
7. Delivery of the withdrawal on the control topic or at the next
   lookup; a cached evidence verdict; the end of the last period a
   removed member holds a secret for. The worst case is the old grant's
   own expiry (14.7).
8. It can drop or delay. It cannot forge, replay or read (14.14).
9. Any four of: a stamp taken back after use at a door with no view of
   spends; withdrawing a certified address without a view of spends;
   the five channel cases of 14.9; traffic analysis; a station that
   drops or delays.

## Specifications

- [Internet Postage](../brc-tbd-internet-postage.md): sections 5 and 6,
  security considerations
- [Certified Addresses](../brc-tbd-certified-addresses.md): sections 7
  and 9
- [IP over BEEF](../brc-tbd-ip-over-beef.md): sections 7, 8, 11 and 13
- [Payment Channel](../brc-tbd-payment-channel.md): sections 6, 10 and
  12
- [Virtual Networks](../brc-tbd-virtual-networks.md): section 12
- The multicast guide, [Chapter 14](https://github.com/lightwebinc/bsv-multicast/blob/main/docs/guide/14-threats.md): the
  threats to the network underneath
