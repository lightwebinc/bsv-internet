# BRC draft: Payment Channel for Metered Service

Lightweb Inc.

> **Status:** draft, unpublished. Document D of the BEEF over IP set (see
> [DESIGN.md](../DESIGN.md)). No BRC number is assigned. Nothing here is
> frozen: every identifier is provisional until its first publish
> (section 9).

## Abstract

This BRC defines a way to pay for carriage as it is metered. A payer and a
payee open a channel under a signed contract. The payer locks a deposit in
a 2-of-2 output and signs off-chain commitments for the cumulative amount
it owes; the payee serves only while the best commitment covers what its
own meter counted, plus a margin. Both sides meter, sign their own period
summaries, and settle the lower of the two. A settlement is an ordinary
transaction whose payment output is a spendable token carrying a Merkle
root of the period's usage, so either party can prove one usage record to
a third party without showing the rest. Two stations that carry for each
other may instead settle once per period for the difference.

## Copyright

This BRC is licensed under the Apache License 2.0.

## Motivation

| Question | Answered by | Section |
|---|---|---|
| What was agreed? | the contract, by its SHA-256, in every settlement | 3.2 |
| Who said what? | every message is signed by its sender's identity, inside a BRC-103 session between stations | 3.4, 3.5 |
| How much is owed? | the reconciled usage summary, rated under the pinned rate schedule | 3.9, 4.4 |
| Is the payee paid ahead? | the best commitment against the payee's own meter, plus lookahead | 4.3, 6 |
| Can the payee take more than owed? | no: a commitment pays at most its floor plus `prepay_cap_sat` | 4.3 |
| Can the payer lose its deposit? | no: it holds a counter-signed refund, timelocked, before it funds | 4.2, 4.9 |
| What does the chain show? | a payment to a one-time key, carrying a 104-byte record: contract hash, seq, usage root, summary hash | 3.10, 3.11 |

| Discipline | Settles | Used by |
|---|---|---|
| `prepay` | the payee completes the payer's best commitment on the funded leg | a publisher paying a gateway; each half of a link |
| `net-settle` | once per period, the station whose debt grew more pays the difference from its own coins; no deposit | two stations on a link, both ways |

Prices, rates and terms between parties are outside this document: the
contract pins a rate schedule by hash only.

The key words MUST, MUST NOT, SHOULD and MAY are to be read as in RFC 2119.

## 1. Terms

| Term | Meaning |
|---|---|
| Payer, payee | the two parties of one channel: the payer funds and commits, the payee serves and settles |
| Identity key | a party's long-lived secp256k1 public key, 33 bytes compressed; never on chain |
| Channel | one contract between one payer and one payee, named by a 32-byte random id |
| Half-channel | one direction of a link: a channel whose payer receives the carriage it pays for |
| Leg | one funded 2-of-2 output of a channel. A settlement spends its leg |
| Commitment | the payer's signature on a spend of the current leg that pays the payee a cumulative amount |
| seq | a commitment's number: 1 to 0xFFFFFFFE, rising across the whole channel; 0xFFFFFFFF is the close |
| Settled base | what earlier settlements of the channel already paid |
| Period | `interval_sec` seconds from `effective_from` |
| Leaf | one canonical JSON usage record of a pinned schema |
| Usage summary | the reconciled totals and tree roots of a period |
| Floor | the rated amount of a usage summary |
| Headroom | what a commitment pays above its floor |
| Credit window | max(`lookahead_periods`, 1) periods |
| Gate | a party's view of whether a payer is paid ahead: funded, lapsed, delinquent, closed |
| Re-anchor | a settlement whose change output is the next leg's 2-of-2 |
| Net period | the document a net settlement commits to |

## 2. Canonical JSON

Every document that is hashed or signed is canonical JSON. A reader MUST
refuse any document that is not already in this form.

| Rule | Value |
|---|---|
| Encoding | UTF-8, no byte order mark |
| Objects | keys sorted by byte order at every level; no duplicate keys |
| Whitespace | none outside strings |
| Numbers | base-10 integers in [-2^63, 2^64 - 1]; no fraction, exponent, leading zero or negative zero |
| Strings | escape only `"`, `\` and the controls below 0x20, as `\u00xx` in lowercase hex |
| Binary | lowercase hex, no `0x` |
| Time | RFC 3339 UTC, whole seconds, `Z` |
| Txids | display order (reversed) |
| Unknown keys | refused, in every document |
| Bounds | a byte bound checked before parsing; depth and member bounds while parsing |

A "domain hash" is SHA-256 of an ASCII domain string followed by the
document bytes.

## 3. Formats

### 3.1 Overview

```text
contract (hash pinned) -> CHANNEL_OPEN, refund both signed -> funding mined
  -> per period: METER_SUMMARY both ways -> reconcile (lower settles)
  -> COMMITMENT (cumulative, floor <= c <= floor + cap)
  -> settlement: token output 0 with MCH payload, change or next leg output 1
```

### 3.2 The contract

Both parties hold the same canonical bytes before anything is metered.
`contract_hash` is SHA-256 of those bytes. Bound: 32 KiB.

| Key | Type | Rule |
|---|---|---|
| `version` | integer | 3 or 4 |
| `channel_id` | hex, 32 bytes | random; never reused with the same counterparty |
| `arrangement.mode` | string | `bound` (one paying side) or `sovereign` (two stations) |
| `arrangement.discipline` | string | `prepay`; or `net-settle` in version 4 with mode `sovereign` only |
| `arrangement.metered_directions` | array | 1 or 2 of `egress`, `ingress`, strictly ascending, relative to the payee |
| `arrangement.billed_directions` | array | a non-empty, strictly ascending subset of the metered directions |
| `arrangement.leaf_schema` | string | `flow5-v1` or `gateway-v1` (section 3.7) |
| `arrangement.subjects` | array | 1 to 64, strictly ascending; each 1 to 128 bytes of 0x21 to 0x7E. Under `gateway-v1` each is a compressed public key in hex |
| `parties.payer.identity_key`, `parties.payee.identity_key` | hex, 33 bytes | each passes the key check; the two differ |
| `parties.payer.role`, `parties.payee.role` | string | 1 to 32 bytes of `a-z0-9_-`, starting with a letter |
| `pricing.rate_schedule_ref` | hex, 32 bytes | SHA-256 of the rate schedule's canonical bytes; normative |
| `pricing.rate_schedule_summary` | object, optional | informative; at most 8 KiB, depth 4 |
| `pricing.minimum_settlement_sat` | integer | 0 to 2,100,000,000,000,000 |
| `pricing.rounding` | string | `ceil` |
| `settlement.interval_sec` | integer | 1 to 31,622,400 |
| `settlement.interval_jitter_pct` | integer | 0 to 99 |
| `settlement.lookahead_periods` | integer | 0 to 10,000 |
| `settlement.max_unsettled_periods` | integer | 1 to 10,000 |
| `settlement.confirmation_depth` | integer | 1 to 1,000 |
| `settlement.reconciliation_tolerance_bp` | integer | 0 to 10,000 |
| `settlement.amount_threshold_sat` | integer | 0 turns the trigger off |
| `settlement.units_threshold` | integer | 0 turns the trigger off |
| `settlement.prepay_cap_sat` | integer | 1 or more: the most a commitment pays above its floor |
| `enforcement.lapse_action` | string | `throttle` or `drop` |
| `enforcement.delinquency_action` | string | `notify`, `suspend` or `close` |
| `enforcement.dispute_window_sec` | integer | 0 to 31,622,400 |
| `enforcement.stale_windows` | integer | version 4 only, required there: 1 to 4. Version 3 counts as 1 |
| `enforcement.settle_blocks` | integer | version 4 only, optional: 1 to 144; 6 when absent |
| `segments` | array | 0 to 64 entries `{effective_from, rate_schedule_ref}`, each later than the one before and on a period boundary |
| `effective_from`, `expires_at` | time | `effective_from` before `expires_at` |

| Rule | Why |
|---|---|
| A version 3 contract that carries `stale_windows`, `settle_blocks` or `net-settle` is refused | a reader of version 3 would pass over a term it does not know |
| `net-settle` with mode `bound` is refused | net settlement needs two stations that each meter and each pay |
| The two half-channels of a link share their period, lookahead, staleness, confirmation and minimum terms | both stations number, net and close the periods of both halves together |
| A station refuses a `sovereign` contract without a BRC-103 session | the session binds each lane to the peer's identity |
| The contract carries no rates, units or classes, only the schedule's hash | the settlement layer is unit-blind |

### 3.3 Keys

Every key is a BRC-42 child under BRC-43 protocol `[2, "metered channel"]`.
In a key id, `<channel_id>` is 64 lowercase hex characters and integers are
decimal without leading zeros.

| Key id | Owner | Counterparty | Use |
|---|---|---|---|
| `<channel_id> <seq>` | payee | payer | output 0 of the settlement of commitment `seq` |
| `<channel_id> close` | payee | payer | output 0 of the close |
| `<channel_id> net <period>` | net payee | net payer | output 0 of the net settlement of `period` |
| `<channel_id> fund <leg>` | each party | the other | the two keys of leg `leg`'s 2-of-2 |
| `<channel_id> change <leg>` | payer | payee | output 1 of a commitment on leg `leg` |
| `<channel_id> refund <leg>` | payer | payee | the refund of leg `leg` |
| `<channel_id> lane` | each sender | anyone | envelope signatures |

| Rule | Why |
|---|---|
| No key id is used for two outputs of any channel transaction | addresses are never reused |
| Every public key from the wire passes the key check: 33 bytes, prefix `0x02` or `0x03`, x below the field prime, on the curve, written back as the same bytes | one encoding per point |
| Signatures are strict DER with low S, at most 72 bytes | one encoding per signature |

### 3.4 The envelope

Every message travels in a signed canonical JSON envelope. Bound: 1 MiB.

| Key | Rule |
|---|---|
| `body` | the message's canonical body |
| `channel_id` | the channel |
| `lane_seq` | 1 to 2^53 - 1, strictly increasing per (channel, sender), by at most 2^20 per envelope |
| `nonce` | 16 random bytes, hex |
| `sender` | the sender's identity key; MUST be the session's proven peer |
| `sig` | strict DER |
| `ts` | the sender's clock; within the receiver's freshness window |
| `type` | a message name; an unknown type is refused |
| `v` | 1 |

The sender's lane key signs the domain hash `"channel-lane-v1"` over the
canonical envelope without its `sig` member. Signed envelopes are evidence:
a `METER_SUMMARY` or contract acceptance verifies from the identity key
alone, long after the session ends.

### 3.5 The session

A 4-byte big-endian length, then that many bytes. Between stations the
session is BRC-103 mutual authentication; each envelope is the payload of
a `general` message. The payer dials and MUST accept only the contract's
payee identity key; the listener MUST treat the dialer's key as a claim
until its first general message verifies, and send nothing before.

### 3.6 Messages

| Message | From | Body |
|---|---|---|
| `CONTRACT_PROPOSE` | payer | `contract` |
| `CONTRACT_ACCEPT` | payee | `contract_hash` |
| `CONTRACT_REJECT` | payee | `contract_hash`, `reason`, optional `counter` |
| `CHANNEL_OPEN` | payer | `contract_hash`, `leg`, `funding_txid`, `funding_vout`, `deposit_sat`, `settle_fee_sat`, `refund_locktime`, `refund_tx`, `payer_refund_sig`, `reanchor_of` |
| `CHANNEL_OPEN_ACK` | payee | `leg`, `payee_refund_sig` |
| `CHANNEL_FUNDED` | payer | `leg`, `atomic_beef` (BRC-95), at most 512 KiB |
| `METER_SUMMARY` | both | the sender's own view of one period |
| `COMMITMENT` | payer | `channel_id`, `leg`, `seq`, `cumulative_sat`, `usage_summary_hash`, `payer_sig` |
| `COMMITMENT_RESULT` | payee | `seq`, `reason` |
| `SETTLE_INTENT` | payee | `leg` |
| `LEG_SETTLED` | payee | `leg`, `seq`, `txid` |
| `CLOSE` | either | `reason`, optional `final_period` (net-settle) |
| `REANCHOR_PROPOSE` | payer | `leg`, `seq` |
| `REANCHOR_SIGNED` | payee | `leg`, `seq`, `payee_sig` |
| `REANCHOR_COMPLETE` | payer | `leg`, `payer_sig` |
| `NET_SETTLEMENT` | net payer | `period`, `beef`: the mined net transaction as Atomic BEEF with its proof, at most 64 KiB |
| `NET_ACK` | net payee | `period`, `txid` |
| `NET_REFUSED` | net payee | `period`, `txid`, `reason` |

Transaction signatures use SIGHASH_ALL with FORKID (`0x41`). The small
control messages are each at most 2,048 bytes of canonical JSON, depth 2,
16 members.

### 3.7 Leaves

A leaf is a flat canonical JSON object of at most 2,048 bytes. Its
`schema` member MUST be the contract's. Every unit field `f` carries the
period's delta and `f_cumulative`. A new field is a new schema id.

| Schema | Key fields | Units | Subject |
|---|---|---|---|
| `flow5-v1` | `dport`, `dst`, `link`, `proto`, `sport`, `src` | `bytes_ab`, `bytes_ba`, `packets_ab`, `packets_ba` | `link` |
| `gateway-v1` | `dst_class`, `policy`, `publisher`, `topic` | `batches`, `bytes`, `packets` | `publisher` |

Both schemas meter direction `egress`.

### 3.8 Trees and the usage root

| Step | Rule |
|---|---|
| Order | leaves sorted by SHA-256 of the leaf key's canonical JSON; two leaves with one key are refused |
| Leaf node | SHA-256(`0x00` then SHA-256 of the leaf's canonical bytes) |
| Interior node | SHA-256(`0x01` then left then right), RFC 6962 split |
| Empty tree | SHA-256 of the empty string |
| Usage root | SHA-256(`0x02` then each metered direction's root, `egress` before `ingress`) |
| Bound | 65,536 leaves per tree |

A disclosure proof is the leaf, its index, its direction's leaf count, its
audit path and the other direction's root, checked as RFC 9162 section
2.1.3.2 against the payload of a settlement mined to depth.

### 3.9 Usage summaries

The usage summary (bound 64 KiB) carries `channel_id`, `seq`, the period's
bounds, `leaf_schema`, `rate_schedule_ref`, `segment_base` and, per metered
direction, `units_cumulative`, `units_delta`, `leaf_count`, `leaf_root` and
`dims`. `METER_SUMMARY` is one party's own view of period n with up to
1,024 leaves.

### 3.10 The payload and the commitment token

| Offset | Bytes | Field |
|---|---|---|
| 0 | 3 | `MCH` |
| 3 | 1 | payload version `0x03` |
| 4 | 32 | `contract_hash` |
| 36 | 4 | `seq`, big-endian; the period for a net settlement |
| 40 | 32 | usage root |
| 72 | 32 | summary hash |

It rides in output 0 of every settlement, a PushDrop lock (BRC-48) of
exactly 142 bytes: push of the recipient's derived key (1 + 33),
`OP_CHECKSIG`, `OP_PUSHDATA1 0x68` and the payload (2 + 104), `OP_DROP`.
The token's value is the payment; the recipient spends it alone when it
collects. No settlement has a data output.

### 3.11 Transactions

A funding output is a bare 2-of-2: `OP_2 <payer fund key> <payee fund key>
OP_2 OP_CHECKMULTISIG`.

| Transaction | Shape |
|---|---|
| Commitment on leg k | input: leg k's outpoint; output 0: the token for the cumulative less the settled base; output 1: change to the payer's `change <k>` key |
| Re-anchor | as a commitment, with output 1 the 2-of-2 of leg k+1 |
| Refund of leg k | nSequence 0xFFFFFFFE, nLockTime `refund_locktime` (a height); output 0: the deposit less fee to the payer's `refund <k>` key |
| Net settlement of period n | one coin of the net payer per period; output 0: the token for the net amount to the net payee's `net <n>` key; output 1: change |

## 4. The channel, step by step

### 4.1 Opening a leg

The payer builds the funding transaction and the refund, sends
`CHANNEL_OPEN`; the payee checks the refund byte for byte, signs, answers
`CHANNEL_OPEN_ACK`; only then does the payer broadcast the funding and send
`CHANNEL_FUNDED`. The payee counts nothing before the funding is checked by
SPV to `confirmation_depth`. A payee MUST counter-sign at most one refund
per funding outpoint, ever.

### 4.2 Commitments

```text
floor = rate(usage summary)
floor <= cumulative_sat <= floor + prepay_cap_sat
```

The payee checks, cheapest first: the sender is the payer; the leg is
active and funded; the refund window is not reached; seq and cumulative
rise; output 0 fits the deposit; the signature encoding; the summary is
held; floor and cap; the signature over the rebuilt commitment. Only the
best commitment is ever completed, so no revocation is needed.

### 4.3 Metering and reconciliation

```text
settled_cum(n)   = max(settled_cum(n-1), min(payer_cum(n), payee_cum(n)))
settled_delta(n) = settled_cum(n) - settled_cum(n-1)
```

The lower settles, never the average, on cumulatives so a lost report
heals at the next. A period is flagged when the two sides differ by more
than `reconciliation_tolerance_bp`; the lower still settles.

```text
rate(summary) = segment_base.sat
              + sum over priced dimensions d of
                ceil((units_cum[d] - segment_base.units[d]) x sat[d] / per[d])
```

### 4.4 Settlement, re-anchor and close

Triggers, in order: refund safety, deposit, elapsed periods, amount,
units (the last three jittered). A settlement either rolls to a newly
funded leg or re-anchors, in which the payer broadcasts first and carries
at most a cap of the deposit (10% by default) into the next leg. A close is
a commitment at seq 0xFFFFFFFF paying the payee's `close` key.

## 5. Net settlement

Two stations on a link, each paying for the carriage it receives, pay one
transaction per period for the difference (contract version 4,
`net-settle`, `sovereign`). A period is paid only when the net payee holds
the net payer's transaction with a Merkle proof that checks against the
payee's own block headers; the messages are hints.

| Rule | Value |
|---|---|
| Deposits | none |
| Sides | side `a` is the station whose identity key sorts first; `b` the other |
| Payment | the change in the net position since the last payment; positive `a` pays, negative `b` pays |
| Minimum | a change below `minimum_settlement_sat` is carried forward |
| Deadlines | counted in blocks of the payee's own headers, never by the clock |
| Final | a mined period is final once buried 6 blocks |
| One coin per period | every version of a period's transaction spends that same coin, so at most one mines |

The net period document (`channel-net-v1`) holds `period`, `a`, `b`, each
half's `channel_id`, `owed_sat`, `summary_hash` and `usage_root`, `payer`
and `net_sat`; its SHA-256 is the payload's summary hash.

The payee's gate throttles `settle_blocks` blocks after an unpaid period's
end and lapses at `settle_blocks` x (1 + `stale_windows`) blocks. It also
checks the billed use against its own meter within the tolerance.

A station with many neighbors keeps one channel and gate per neighbor;
the relation to the neighbor (`customer`, `provider`, `peer`, as in RFC
9234) chooses the discipline.

## 6. Gates

```text
funded  <=>  best commitment's cumulative >= owed + lookahead
```

| Gate state | When | Action |
|---|---|---|
| `funded` | the predicate holds | forward |
| `lapsed` | it does not | `throttled` or `dropped`, by `lapse_action` |
| `delinquent` | lapsed for `max_unsettled_periods` periods | `notify` keeps the lapse; `suspend` and `close` drop |
| `closed` | the channel closed | dropped |

A stale control input holds the last state for `stale_windows` credit
windows, then throttles a funded subject; staleness alone never drops. The
gate's state is published as a canonical JSON feed (version 1) that a
gateway or transit station reads: per channel, per payer and per subject,
the most restrictive across payers.

## 7. Meters that feed a channel

The meter is outside the channel.

| Source | Schema | Subject | What is counted |
|---|---|---|---|
| A gateway's usage tap | `gateway-v1` | the publisher's checked key | inner packets forwarded; refused traffic never counted |
| A site gateway's link meter | `flow5-v1` | a directed link id | inner packets on a sealed link |

```text
link = "gw-" + hex(first 16 bytes of SHA-256("ip gateway site link v1" || TopicID || sender key || receiver key))
```

## 8. Assigned numbers

All provisional until first publish.

| Kind | Value |
|---|---|
| Protocol | `[2, "metered channel"]` |
| Key ids | `<channel_id> <seq>`, `close`, `net <period>`, `fund <leg>`, `change <leg>`, `refund <leg>`, `lane` |
| Domains | `channel-lane-v1`, `ip gateway site link v1` |
| Payload | tag `MCH`, version `0x03`, 104 bytes |
| Contract versions | 3, 4 |
| Disciplines | `prepay`, `net-settle` |
| Leaf schemas | `flow5-v1`, `gateway-v1` |
| Net document | `channel-net-v1` |
| Envelope and feed versions | 1 |

## 9. What is frozen, and the seams

Nothing is frozen. At first publish the protocol id and key ids, the
signature domains, the payload layout, the tree construction, the funding
and refund scripts and the leaf schemas freeze at once, because a change
after would orphan settlements on chain.

| Seam | Leaves room for |
|---|---|
| The rate schedule, by hash only | any price document |
| `leaf_schema` | new billing bases as new schema ids |
| `segments` | price changes without a new channel |
| `discipline` | further disciplines in a later version |
| BRC-103 certificates | counterparty vetting between operators |

## 10. Security considerations

| Threat | Answer |
|---|---|
| Non-payment | payment leads service: seq 1 is pure headroom, and the gate lapses when commitments stop covering delivery |
| Billing undelivered carriage | both sides meter; the lower cumulative settles |
| Overpayment taken by the payee | a commitment pays at most its floor plus `prepay_cap_sat` |
| Payee disappears | the counter-signed refund returns the deposit |
| Payer disappears | the refund-safety trigger settles before the refund matures |
| Replay | BRC-103 nonces; `lane_seq` and `ts`; seq rising; `contract_hash` and seq in every payload |
| A double spend of a settlement | settled only at `confirmation_depth`, by SPV, on both sides |
| Non-payment under `net-settle` | no deposit; a period counts paid only on a Merkle proof; the gate throttles, then lapses, by blocks |
| A reorganization that drops a net payment | rechecked until buried 6 blocks; the period returns to awaiting |
| A re-anchor signed twice by the payee | not closed: the remainder up to the cap can be held |
| Address reuse and linking | every output pays a fresh BRC-42 key; identity keys never appear on chain |
| What the chain shows | a contract hash, a seq, two roots, amounts and one-time keys; no units, rates or flows |

## 11. Vectors and evidence

This format is not frozen. Vectors from an independent generator exist for
the version 4 contract, the net key, the net period, the payload, the token
and the net transaction ([vectors.md](vectors.md)). Not yet in place:
whole commitment, re-anchor and refund transaction vectors, leaves, trees
and usage summaries.

## 12. Open questions

| Question | Why open |
|---|---|
| Twice-signed re-anchors | needs a txid-fixed signature scheme or a refund both can sign again |
| A net transaction its chain holds but never mines | a way for the payer to finish such a period |
| More flows than a summary carries (1,024) | retiring idle flows needs a new leaf form |
| Final periods after lost close notices | whether the close needs an acknowledged notice |
| A payee with lagging headers | a floor on header freshness before a lapse |
| Which local parameters become contract terms | spend window, safety blocks, grace, waits |

## References

- RFC 2119, RFC 3339, RFC 6962, RFC 9162, RFC 9234
- BRC-42, BRC-43, BRC-48, BRC-95, BRC-103
- Document E of this repository
