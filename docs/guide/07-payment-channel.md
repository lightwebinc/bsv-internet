# Chapter 7: The payment channel

## In this chapter

After this chapter you will be able to:

- say what a metered channel is, and how it differs from a monthly
  invoice between two operators
- read a contract and tell a prepaid channel from a net-settled one
- explain why both sides meter, and why the lower count settles
- follow one period: two reports, one reconciliation, one commitment
- decode the 104-byte payload and the 142-byte token of a settlement
- work out a net settlement between two stations
- say what a station does with a neighbor that is unfunded or slow

This chapter contains no prices and no rates. The channel is built so
that it needs none: a contract names its rate schedule by hash only.
Amounts in the examples are the numbers of the published test vectors.

## 7.1 Carriage that is paid as it is used

Two operators that exchange traffic today settle in one of two ways.
Under settlement-free peering nobody pays, and the agreement holds while
both think it is fair. Under paid peering or transit, one side's routers
sample its ports every five minutes, a billing system takes the 95th
percentile at the end of the month, and an invoice follows. The payer
trusts the payee's counters, or disputes the invoice with its own.

A **payment channel** replaces the invoice. Two stations that carry for
each other agree on a contract, both meter the same traffic, and at the
end of every short period they agree on one number and the payer signs
for it. Payment leads service by a small, bounded amount, and the
station that carries can see at any moment whether its neighbor is paid
ahead.

| Question | Answered by |
|---|---|
| What was agreed? | the contract, named by its SHA-256 in every settlement |
| Who said what? | every message is signed by its sender's identity key |
| How much is owed? | the reconciled usage summary, rated under the pinned rate schedule |
| Is the payee paid ahead? | the best commitment, against the payee's own meter |
| Can the payee take more than is owed? | no: a commitment pays at most its floor plus a fixed cap |
| Can the payer lose its deposit? | no: it holds a counter-signed, timelocked refund before it funds |
| What does the chain show? | a payment to a one-time key, with a 104-byte record |

The terms, as the specification uses them:

| Term | Meaning |
|---|---|
| Payer, payee | the two parties of one channel. The payer funds and commits; the payee serves and settles |
| Channel | one contract between one payer and one payee, named by a random 32-byte id |
| Half-channel | one direction of a link: a channel whose payer receives the carriage it pays for |
| Period | a fixed number of seconds, counted from the contract's start |
| Leg | one funded 2-of-2 output of a channel. A settlement spends its leg |
| Commitment | the payer's signature on a spend of the current leg that pays the payee a cumulative amount |
| Floor | the rated amount of a period's usage summary |
| Headroom | what a commitment pays above its floor |
| Gate | a station's view of whether a payer is paid ahead |

There are two disciplines.

| Discipline | How it settles | Used by |
|---|---|---|
| `prepay` | the payer funds a deposit; the payee completes the payer's best commitment on it | a publisher paying a gateway; each half of a link |
| `net-settle` | no deposit; once per period the station whose debt grew more pays the difference | two stations on a link, both ways |

## 7.2 The life of a prepaid channel

![State machine of a prepaid channel](figures/fig-07-lifecycle.svg)

*Figure 7-1. The life of a prepaid channel, from the contract to the
close.*

Read the top row first. It is the order that makes the deposit safe.

1. **The contract.** The payer sends `CONTRACT_PROPOSE` and the payee
   answers `CONTRACT_ACCEPT` with the contract's hash. Both now hold the
   same bytes.
2. **The refund comes first.** The payer builds two transactions and
   broadcasts neither: the funding, which pays a deposit into an output
   that needs both parties' signatures, and a **refund**, which returns
   that deposit to the payer after a block height. It sends the refund
   in `CHANNEL_OPEN`. The payee checks it byte for byte, signs it, and
   answers `CHANNEL_OPEN_ACK`.
3. **Then the funding.** Only with the counter-signed refund in hand
   does the payer broadcast the funding and send `CHANNEL_FUNDED` with
   its proof. If the payee vanishes, the payer waits for the lock time
   and takes its deposit back alone.
4. **Open.** The payee counts nothing until it has checked the funding
   by SPV to the contract's confirmation depth. From then on, every
   period is one round of section 7.5.
5. **Settlement.** When a trigger fires, the payee completes the best
   commitment it holds and broadcasts it. The channel either continues
   on a new leg or closes.

A payee counter-signs at most one refund per funding outpoint, ever.

## 7.3 The contract

![Key map of the contract](figures/d-contract.svg)

*Figure 7-2. The contract. It is canonical JSON, so the figure lists
members by name with their rules.*

The contract is the one document both parties hold before anything is
metered. `contract_hash` is SHA-256 of its bytes, and that hash is in
every settlement on chain. Its bound is 32 KiB.

The form is **canonical JSON**, and a reader refuses a document that is
not already in it:

| Rule | Value |
|---|---|
| Encoding | UTF-8, no byte order mark |
| Objects | keys sorted by byte order at every level; no duplicate keys |
| Whitespace | none outside strings |
| Numbers | base-10 integers only |
| Binary | lowercase hex |
| Time | RFC 3339 UTC, whole seconds |
| Unknown keys | refused, in every document |

Two parties that build the same document from the same values get the
same bytes, and so the same hash. That is what lets a 32-byte hash on
chain stand for the whole agreement.

The members fall into seven groups.

| Group | Members | What they fix |
|---|---|---|
| Identity | `version`, `channel_id`, `parties` | 3 (prepaid), 4 or 5; a random id; the two identity keys and their roles |
| Arrangement | `mode`, `discipline`, `metered_directions`, `billed_directions`, `leaf_schema`, `subjects` | who pays, what is counted and in which direction, the form of a usage record |
| Pricing | `rate_schedule_ref`, `minimum_settlement_sat`, `rounding` | the hash of the rate schedule; no rate is in the contract |
| Settlement | `interval_sec`, `lookahead_periods`, `max_unsettled_periods`, `confirmation_depth`, `reconciliation_tolerance_bp`, `prepay_cap_sat`, the triggers, and in version 5 `safety_blocks`, `min_refund_blocks`, `reanchor_cap_bp` | the period, how far ahead the payer stays, how much disagreement is noted, the refund margins |
| Enforcement | `lapse_action`, `delinquency_action`, `dispute_window_sec`, in versions 4 and 5 `stale_windows`, `settle_blocks`, and in version 5 `refusal_budget`, `freshness_sec`, `dispute_after_flags`, `header_stale_sec` | what the gate does, and how disputes and evidence are handled |
| Lifetime | `effective_from`, `expires_at`, `segments` | when it runs; changes of rate schedule without a new channel |
| Agreement | `terms` (version 5) | the parties' own agreement documents, each by its SHA-256 |

**Worked example.** The version 4 contract of the vectors is 1,155 bytes
of canonical JSON. Some of its members:

```text
contract_hash  1d77441164b41d3ef34c71524da3aabc9cba52e18be8a08dc7b71e0f9c87eeb0
arrangement
  mode                "sovereign"
  discipline          "net-settle"
  leaf_schema         "gateway-v1"
  metered_directions  ["egress"]
  billed_directions   ["egress"]
settlement
  interval_sec                 600
  lookahead_periods            1
  max_unsettled_periods        3
  confirmation_depth           1
  reconciliation_tolerance_bp  100
enforcement
  lapse_action        "throttle"
  delinquency_action  "suspend"
  settle_blocks       6
  stale_windows       2
pricing.rate_schedule_ref  9f163ef5...  (a hash; no rate is in the contract)
```

A period here is 600 seconds. The two meters may differ by 100 basis
points, one percent, before a period is flagged.

The version number is a guard. A reader of version 3 does not know
`stale_windows`, `settle_blocks` or `net-settle`, so a version 3
contract that carries any of them is refused; it is never read with the
unknown term passed over. The vectors list eleven contracts a reader
must refuse:

```text
version    version 3 with stale_windows
version    version 3 with net-settle
field      net-settle with mode bound
field      version 4 without stale_windows
field      the two parties are one key
canonical  keys not sorted
canonical  a space after a colon
unknown key  an unknown key
```

> **Privacy and provenance.** The contract carries no rates, units or
> traffic classes. It pins the rate schedule by hash. Two operators can
> prove to a third party what they agreed by showing the contract, and
> the chain shows only that some contract with that hash was settled.

**Terms and party limits (version 5).** A version 5 contract adds two
things. The first is `terms`: the documents of the parties' agreement (a
master agreement, service levels, an order), each named by the SHA-256 of
its bytes. The channel never reads them. But every settlement carries the
contract hash, and the contract names each document, so every payment on
chain commits to the agreement. The second is the party limits: seven
values that versions 3 and 4 leave to each side (refund margins, the
re-anchor cap, the refusal budget, the envelope clock window, how many
flagged periods make a dispute, and how old the newest block header may
be). In version 5 both sides sign them, so neither can run the channel
under limits the other did not agree to. The vectors hold one:

```text
contract_hash  ccc01336c41c52db0db99db43e805fb724be3073390febe6f0128da936a7d132
terms
  agreement       bfcc76ef...  (SHA-256 of the agreement's bytes)
  service-levels  07c189f5...
settlement
  safety_blocks      1
  min_refund_blocks  6
  reanchor_cap_bp    1000
enforcement
  refusal_budget       3
  freshness_sec        300
  dispute_after_flags  3
  header_stale_sec     10800
```

A document that is not meant to be public carries random bytes of its
own (the vector's agreement has a 16-byte nonce line). Otherwise anyone
shown the contract without the document could confirm a guess at it from
its hash. `dispute_window_sec` says how long a settled period may still be
disputed. It is also part of the floor below which neither side may
discard the evidence (the contract, its agreement documents and both
sides' signed summaries); above that floor, how long each side keeps it is
its own setting.

### Keys and messages

Every key in a channel is derived (BRC-42) under the protocol
`[2, "metered channel"]`, from a party's identity key and a key id that
names its one use: `<channel_id> <seq>` for the output of commitment
`seq`, `<channel_id> fund <leg>` for a funding key,
`<channel_id> net <period>` for a net payment, and so on. No key id is used for two
outputs, so no address is ever reused, and an identity key never appears
on chain.

Messages travel in a signed envelope of canonical JSON, inside a
mutually authenticated session between the two stations (BRC-103). The
envelope carries the channel id, a strictly rising `lane_seq`, a random
nonce, the sender's identity key, a timestamp and a signature. A signed
envelope is evidence that outlives the session: a `METER_SUMMARY`
verifies from the sender's identity key alone, long after.

## 7.4 Two meters, and the lower one settles

Both parties count. The payer counts what it received; the payee counts
what it carried. Each reports its own **cumulative** count for every
period, and the rule that joins them is one line:

```text
settled_cum(n)   = max(settled_cum(n-1), min(payer_cum(n), payee_cum(n)))
settled_delta(n) = settled_cum(n) - settled_cum(n-1)
```

![Four periods with both meters and the settled count](figures/fig-07-two-meters.svg)

*Figure 7-3. Two meters over four periods. The settled count is the
lower of the two cumulatives and never falls.*

Walk the figure.

| Period | Payer says | Payee says | Settled | Why |
|---|---|---|---|---|
| 1 | 100 | 100 | 100 | they agree |
| 2 | 210 | 200 | 200 | the payee's is lower |
| 3 | 300 | 330 | 300 | the payer's is lower |
| 4 | 420 | 420 | 420 | they meet again |

Three properties follow.

**The lower settles, never the average.** A payee cannot bill for
carriage the payer did not see arrive. A payer cannot be made to pay for
what the payee did not count either. Each side is protected by its own
meter.

**Cumulatives heal.** Because each report is a running total, a lost or
late report is repaired by the next one. Nothing depends on every period
being reported.

**Each key settles on its own.** A usage record has a key (section
7.6), and the rule is applied to each key, not only to the total. So
counting more on one flow cannot hide counting less on another.

### The flag rule

A period is **flagged** when the two meters disagree by more than the
contract's tolerance. There are two tests.

| Test | Flagged when |
|---|---|
| Totals | the payer's delta and the payee's delta differ by more than the tolerance, measured against the larger |
| Shortfall | summed over the payee's keys, what the payee counted above the payer on each key exceeds the tolerance of the payee's delta. A key where the payer counted more earns no credit |

In the figure, with a tolerance of one percent, period 2 is flagged
because the payer counted 110 against the payee's 100, and period 3 is
flagged because the payee counted 130 against the payer's 100. Period 4
is clean: both count 120 from the settled 300.

A flag is evidence, and nothing else. The lower count still settles in a
flagged period. Several flagged periods in a row (three in the first
implementation, a local setting) are recorded as a dispute, with proofs
of the usage records that differ. No gate, lapse or settlement reads a
flag or a dispute. An operator reads them, and decides whether to keep
the neighbor.

Why not make the flag a gate? Because then either side could stop the
other's traffic by misreporting. The gate of section 7.9 reads only
the payee's own meter and the commitments it holds.

## 7.5 One period

![Ladder of one period of a prepaid channel](figures/fig-07-period-ladder.svg)

*Figure 7-4. One period: two reports, one reconciliation, one
commitment, one answer.*

1. At the end of the period, each party sends `METER_SUMMARY`: its own
   view: its usage records, up to 1,024 a message. Under a version 5
   contract a period with more goes in pages of 1,024, up to 65,536
   records, and is read only once every page is in.
2. Both reconcile with the rule of section 7.4. Both must arrive at
   the same **usage summary**, byte for byte, because the next step
   signs its hash.
3. The payer rates the summary under the pinned schedule. The result is
   the **floor**: the cumulative amount owed through this period.
4. The payer sends a `COMMITMENT`: its signature on a transaction that
   spends the leg and pays the payee a cumulative amount, with

```text
floor <= cumulative_sat <= floor + prepay_cap_sat
```

5. The payee checks it and answers `COMMITMENT_RESULT`.

The amount above the floor is **headroom**. It is how payment leads
service: the first commitment of a channel, before any traffic, is pure
headroom. The cap bounds what a payee could ever hold beyond what was
used.

The rating formula is in the specification and has one property worth
knowing: it rounds up, per priced dimension, from the cumulative units.
Because it works on cumulatives, rounding does not accumulate from
period to period.

The payee's checks run in a fixed order, cheapest first and the
signature last, so that a flood of bad commitments costs little:

| Step | Check | Refused as |
|---|---|---|
| 1 | the same bytes as the leg's best commitment: answered `accepted` again, nothing else done | |
| 2 | the channel is open | `channel_closed` |
| 3 | the channel has not used up its refusals for this period | `ban_budget_exhausted` |
| 4 | the channel id is this channel's | `unknown_channel` |
| 5 | the leg is known, funded to depth, and the active one | `leg_inactive`, `leg_frozen`, `leg_not_funded` |
| 6 | the leg's refund lock time is still safely ahead | `leg_refund_window` |
| 7 | `seq` is above the best taken | `seq_not_increasing` |
| 8 | the cumulative amount is not below the best taken | `cumulative_decreased` |
| 9 | the amount is above what earlier settlements paid | `output0_not_positive` |
| 10 | the payment fits in the deposit, less the fee | `above_deposit` |
| 11 | the signature is in its one strict encoding | `sig_encoding` |
| 12 | the summary hash is that of a reconciled summary the payee holds | `summary_mismatch` |
| 13 | the amount is at least the floor of that summary | `below_floor` |
| 14 | the amount is at most the floor plus the cap | `above_prepay_cap` |
| 15 | the signature is the payer's fund key's, over the transaction the payee rebuilds | `bad_signature` |

Each commitment replaces the one before. Only the best is ever
completed and broadcast, so an old commitment is simply worth less to
the payee than a new one. This is why the channel needs no revocation
machinery: there is no old state that either side would prefer.

## 7.6 Usage records, the tree and one hash

A **leaf** is one usage record: a flat canonical JSON object of at most
2,048 bytes, in the schema the contract names. Every unit field carries
both the period's delta and its cumulative.

| Schema | Key fields | Units | Counted by |
|---|---|---|---|
| `gateway-v1` | `dst_class`, `policy`, `publisher`, `topic` | `batches`, `bytes`, `packets` | a gateway's usage tap: inner packets forwarded for a publisher's checked key |
| `flow5-v1` | `src`, `dst`, `proto`, `sport`, `dport`, `link` | `bytes_ab`, `bytes_ba`, `packets_ab`, `packets_ba` | a site gateway's link meter: inner packets on a sealed link |

Refused traffic is never counted. The first schema bills by who
published; the second is the familiar flow record, keyed by the five
fields a router's flow export uses plus a link id.

A period may hold thousands of leaves. The chain holds 32 bytes for
them.

![From usage leaves to the usage root in a settlement](figures/fig-07-tree.svg)

*Figure 7-5. From usage records to one hash on chain. The amber path is
what is shown to disclose one leaf.*

| Step | Rule |
|---|---|
| Order | leaves sorted by SHA-256 of the leaf key's canonical JSON; two leaves with one key are refused |
| Leaf node | SHA-256(`0x00`, then SHA-256 of the leaf's canonical bytes) |
| Interior node | SHA-256(`0x01`, then left, then right), split as in RFC 6962 |
| Empty tree | SHA-256 of the empty string |
| Usage root | SHA-256(`0x02`, then each metered direction's root, `egress` before `ingress`) |
| Bound | 65,536 leaves per tree |

This is the Merkle tree of Certificate Transparency, with one extra
level that joins the two directions. The prefixes `0x00`, `0x01` and
`0x02` keep a leaf from being passed off as an interior node.

**Worked example.** The vector file `d-usage-gateway.json` holds three
`gateway-v1` leaves of one period, the payer's own count. In tree order
they are the leaves for `ipv6_unicast`, `ipv6_multicast` and
`2001:db8:b::/48`:

```text
leaf nodes     bb6310c8...   6b9df06b...   ed57f3af...
interior (0,1) b126561f...
egress root    996a3dd4...
usage root     cea69e39...   (one metered direction)
disclosure of leaf 2: its node, index 2 of 3,
                      audit path [interior (0,1)] gives the root
```

The same file holds the payee's count, the three reconciled leaves and
the usage summary both sides commit to; `d-usage-flow5.json` does the
same for five `flow5-v1` leaves, with a disclosure proof. The
specification lists every member of both schemas (section 3.7), of the
proof (3.8) and of the two summaries (3.9).

> **Privacy and provenance.** A party that wants to prove one usage
> record to an auditor shows that leaf, its position and its audit path.
> The auditor recomputes the usage root and finds it in a mined
> settlement. The other leaves stay private: the proof reveals their
> number and nothing of their content. Neither party can later deny a
> record, and neither needs to publish its traffic to prove a single
> line of it.

## 7.7 The commitment on chain

A settlement puts 104 bytes of record on chain.

![Anatomy of the 104-byte payload](figures/d-payload.svg)

*Figure 7-6. The commitment payload, 104 bytes.*

| Offset | Size | Field | Meaning |
|---|---|---|---|
| 0 | 3 | tag | `MCH` |
| 3 | 1 | payload version | `0x03` |
| 4 | 32 | contract hash | which agreement this settles |
| 36 | 4 | seq | the commitment's number; the period, in a net settlement |
| 40 | 32 | usage root | the root of section 7.6 |
| 72 | 32 | summary hash | the hash of the reconciled usage summary |

The payload does not sit in a data output. It rides inside the lock of
the output that pays.

![Anatomy of the 142-byte token lock](figures/d-token.svg)

*Figure 7-7. The token: the 142-byte lock of output 0 of every
settlement.*

| Bytes | Meaning |
|---|---|
| `21`, then 33 bytes | push the recipient's one-time key |
| `ac` | `OP_CHECKSIG` |
| `4c 68`, then 104 bytes | `OP_PUSHDATA1`, length 104, the payload |
| `75` | `OP_DROP` |

The lock is exactly 142 bytes. The value of the output is the payment.
The recipient spends it alone, with one signature, when it collects; the
payload is pushed and dropped and takes no part in the check. So the
record of what was settled is carried by the coin that settled it, and
it leaves the set of unspent outputs when the recipient moves the coin.

**Worked example.** The payload and token of the vectors:

```text
0000  4d 43 48 03 1d 77 44 11 64 b4 1d 3e f3 4c 71 52
0010  4d a3 aa bc 9c ba 52 e1 8b e8 a0 8d c7 b7 1e 0f
0020  9c 87 ee b0 00 00 00 05 9d d9 9a bf fb 5d 59 a9
0030  2e 73 b7 d7 57 95 d9 d2 04 e1 6f 82 67 00 31 81
0040  af 1e 32 99 32 1a 8b 1b 22 6b 0b 9f 84 72 48 16
0050  cd 55 30 49 7b e9 4b cf 9d c1 e6 df 95 61 f6 8d
0060  91 bf 71 b1 ba 78 5b d0

tag           MCH
version       0x03
contract hash 1d774411...9c87eeb0      (the contract of section 7.3)
seq           5
usage root    9dd99abf...321a8b1b
summary hash  226b0b9f...ba785bd0
```

The contract hash at offset 4 is the hash worked out in section 7.3.
The vectors also list tokens a reader refuses: one of 141 bytes, one
with payload version 2, one with the tag `MCX`, and one that uses a
direct push in place of `OP_PUSHDATA1`. The lock has exactly one form.

The transactions of a channel:

| Transaction | Shape |
|---|---|
| Funding | a bare 2-of-2 of the two parties' fund keys |
| Commitment on a leg | input: the leg. Output 0: the token, for the cumulative amount less what earlier settlements paid. Output 1: change to the payer |
| Refund of a leg | timelocked to a block height; returns the deposit to the payer |
| Re-anchor | a commitment whose output 1 is the 2-of-2 of the next leg |
| Net settlement | section 7.8 |

> **Privacy and provenance.** An observer of the chain sees a contract
> hash, a number, two hashes, an amount and one-time keys. It sees no
> units, no rates, no flows and no identity key. Every output pays a
> fresh derived key, so settlements of one channel are tied together by
> the contract hash only, and the two parties are not named.

## 7.8 Settlement, re-anchor, refund and close

A deposit is finite and a refund matures, so a prepaid channel settles
from time to time. The triggers, in order:

| Trigger | Fires when |
|---|---|
| Refund safety | the leg's refund lock time is getting close |
| Deposit | the commitments approach the deposit |
| Elapsed periods | the contract's number of periods has passed |
| Amount, units | the contract's thresholds are reached |

The last three are jittered by the contract's `interval_jitter_pct`.

There are two ways on from a settlement. The channel may **roll** to a
newly funded leg. Or it may **re-anchor**: the settlement's own change
output becomes the next leg's 2-of-2, and the channel continues without
a new funding transaction. In a re-anchor the payer broadcasts first and
carries at most a capped share of the deposit (10% by default) into the
next leg.

A **close** is a commitment with the highest `seq`, `0xFFFFFFFF`, paying
the payee's close key over the final reconciled summary.

**Credit is the payer's.** A commitment is the settled floor plus
headroom, and a settlement pays the floor. Whatever a settlement takes
above the floor is returned:

| Settlement | Credit above the floor |
|---|---|
| Close | returned in a credit refund |
| The payee settles on its own | returned in a credit refund |
| Re-anchor | stays in the next leg's 2-of-2 |
| Roll to a new leg | carried as the next leg's base |

The payer checks a credit refund on chain, by SPV, before it accepts the
payee's `LEG_SETTLED`. Credit not returned at once is recorded by both
as owed. What a payee could ever fail to return is bounded by the cap,
and the record of it is the payer's evidence.

The refund is the other safety. If the payee stops answering, the payer
waits for the refund's lock time and takes the deposit back alone. If
the payer stops answering, the refund-safety trigger makes the payee
settle before the refund can be used.

## 7.9 Net settlement between two stations

Two stations that carry for each other in both directions have two
half-channels. With prepaid halves each would fund a deposit and pay the
other. **Net settlement** removes the deposits: once per period, one
payment pays the difference.

![Net settlement of one period between stations A and B](figures/fig-07-net-settlement.svg)

*Figure 7-8. Net settlement of one period.*

| Rule | Value |
|---|---|
| Contract | version 4, `net-settle`, mode `sovereign` |
| Deposits | none |
| Sides | side `a` is the station whose identity key sorts first; `b` is the other |
| Position | through period n: the cumulative floor of the half in which `a` pays, less that of the half in which `b` pays |
| Payment | the change in the position since the last payment. Positive: `a` pays. Negative: `b` pays. Zero: nothing |
| Minimum | a change below the contract's minimum is carried forward; under version 5, in the final period it is written off by both |
| Deadlines | counted in blocks, never by the clock: the gate's on the payee's headers, the re-pay's on the payer's |
| One coin per try | every version of a period's transaction on one try spends the same coin, so at most one of them is mined |
| Re-pay | under version 5, a period not mined `settle_blocks` blocks after the payer put it out is paid again from a fresh coin, at most four tries; a held try that mines later is credit to the payer's next payment, and credit left after the final period is returned on chain |
| Credit return | credit left after the final period is returned by the station that owes it, each station's separately and never netted: one transaction paying the open credit in full, its fee paid by the owing station from its own coins, within `settle_blocks` x (1 + `stale_windows`) blocks; open credit below 20 satoshis is stated once and then written off by both |
| Retention | each side keeps a period's evidence as long as it chooses, and may discard it only once the period is past the floor: the dispute window has passed, the transaction that settled the period is buried at the confirmation depth plus the side's own reorg margin (at least 6 blocks, counted in blocks, so slow blocks only delay it), no try is still unmined or late, and no credit, return, dispute or flag still refers to it. What it discards, it replaces with a record of the amounts and transactions it counted |

**Worked example.** Period 5 of the vectors:

```text
position before this period (a over b):   4000
cumulative floor, a pays b:               9000
cumulative floor, b pays a:               2500
position now:      9000 - 2500 =          6500
change:            6500 - 4000 =          2500     a pays 2500
```

Both stations build the same **net period document**, in canonical
JSON, from the reconciled summaries they both hold:

```text
schema   "channel-net-v1"
period   5
a, b     the two identity keys
a_to_b   channel_id, owed_sat 9000, summary_hash, usage_root
b_to_a   channel_id, owed_sat 2500, summary_hash, usage_root
payer    "a"
net_sat  2500
SHA-256 of the document  226b0b9f...ba785bd0
```

That hash is the summary hash at offset 72 of the payload in section
7.7, and its `seq` field is the period, 5. The net transaction of the
vectors is 343 bytes: one final input of the payer's, output 0 the
142-byte token for 2,500 satoshis to the payee's key for
`<channel_id> net 5`, and output 1 the payer's change.

The payee counts the period paid only after six checks on the
`NET_SETTLEMENT` message, in order:

| Step | Check |
|---|---|
| 1 | the message holds one transaction with a Merkle proof |
| 2 | the proof checks against the payee's own block headers |
| 3 | every input of the transaction is final |
| 4 | it has one or two outputs |
| 5 | output 0's lock is, byte for byte, the token the payee builds itself: its own derived key and the payload from its own net period document |
| 6 | output 0 pays at least `net_sat` |

Step 5 is the whole agreement in one comparison. The payee does not
parse what it was sent and decide whether it looks right. It builds the
142 bytes it expects and compares. A mined period is final once it is
buried 6 blocks.

### Where the peering analogy holds, and where it stops

| Familiar arrangement | Here | Where it differs |
|---|---|---|
| Settlement-free peering | two stations whose position stays near zero pay almost nothing | the position is still computed and recorded each period; "free" is an outcome, not a term |
| Paid peering, transit | one station's position grows, and it pays the change each period | paid per period, not per month; the payee holds proof of payment, not a receivable |
| 95th-percentile billing | usage is metered per period and rated | the channel settles what was carried, in units both sides counted. It does not sample a rate and discard the top five percent. How units are priced is the rate schedule's business, which is outside the channel |
| The provider's counters decide | both meter, and the lower count settles | a disagreement is flagged with proofs, and settles nothing by itself |
| Customer, provider, peer (RFC 9234) | the relation to a neighbor chooses the discipline | the relation is a term of the contract, not a BGP role |

Be honest about what the channel does not do. It does not set a price,
find a route or guarantee delivery. It does not arbitrate: a dispute
record is evidence for the operators, and what they do with it is
outside the protocol. And net settlement extends credit: a period is paid after it ends,
with no deposit behind it.

## 7.10 The gate: an unfunded or slow neighbor

The channel produces one answer for the forwarding plane: may this
neighbor's traffic pass?

```text
funded  <=>  best commitment's cumulative >= owed + lookahead
```

Here "owed" is rated from the payee's own meter, not from the
reconciled summary. A payer that reports low is underpaying by the gap
and is flagged; it does not thereby keep its gate open.

![The four gate states and what a station does in each](figures/fig-07-gate.svg)

*Figure 7-9. The gate. This is what a gateway or a transit station
reads before it forwards.*

| Gate state | When | What the station does |
|---|---|---|
| `funded` | the test holds | forwards |
| `lapsed` | it does not | throttles or drops, as the contract's `lapse_action` says |
| `delinquent` | lapsed for `max_unsettled_periods` periods | `notify` keeps the lapse; `suspend` and `close` drop |
| `closed` | the channel is closed | drops |

Under net settlement the same gate is driven by blocks. It throttles
`settle_blocks` blocks after the end of an unpaid period and lapses at
`settle_blocks` x (1 + `stale_windows`) blocks. With the vectors'
contract that is 6 blocks and 18 blocks.

Two details matter in operation.

**Staleness never drops by itself.** If the gate's input stops arriving
(the metering process is down, say), the gate holds its last state for
`stale_windows` credit windows and then throttles a funded neighbor. A
fault in one's own plant must not cut a paying neighbor off.

**The most restrictive wins.** The gate publishes its state per
channel, per payer and per subject. A gateway or station that reads it
takes the most restrictive state across the payers of a subject.

At a paying transit station (chapter 6) the gate is asked twice for
each frame: for the neighbor it came from, before anything else is
looked at, and for the neighbor it goes to. Then the meter must be able
to count it. The refusals land in three counters:

| Counter | Condition |
|---|---|
| `transit_refused_unfunded` | either neighbor's channel is dropped in the gate's feed, or the feed does not list it |
| `transit_refused_slow` | either neighbor's channel is throttled, or the station holds no fresh feed, and that neighbor's allowance is used up |
| `transit_refused_unmetered` | both neighbors pass and the meter cannot count the frame's two links |

A frame that cannot be metered is not carried.

The open questions are stated in the specification, and an operator
should know them:

| Case | State |
|---|---|
| A payee that signs a re-anchor twice | open: the capped remainder can be held |
| A payee whose block headers lag | open: deadlines are counted on its own headers, so nothing becomes late and nothing paid |
| More keys than a period carries (1,024 in versions 3 and 4, 65,536 in version 5) | open: use on a key past the bound is not metered on that side |

## Summary

| Idea | What to remember |
|---|---|
| The channel | one contract between a payer and a payee, settled period by period |
| The contract | canonical JSON; its SHA-256 is in every settlement; it holds no rate, only the schedule's hash |
| Versions | 3 is prepaid; 4 adds net settlement and its terms. A version 3 contract with a version 4 term is refused |
| Refund first | the payer holds a counter-signed, timelocked refund before it funds |
| Two meters | both sides report cumulatives; the lower settles, per key, and never falls |
| The flag | disagreement beyond the tolerance. Evidence only; it gates nothing |
| Commitment | floor <= cumulative <= floor + cap; only the best is ever completed |
| The tree | leaves to a usage root, RFC 6962 style; one leaf can be disclosed alone |
| On chain | a 104-byte payload inside a 142-byte token that is the payment itself |
| Net settlement | no deposit; the change in position is paid once a period; proven by a Merkle proof against the payee's own headers |
| The gate | funded, lapsed, delinquent, closed; reads the payee's own meter; staleness never drops |

## Review questions

1. Why does the payer obtain the payee's signature on the refund before
   it broadcasts the funding?
2. In one period the payer's cumulative count is 5,000 and the payee's
   is 5,400. The settled cumulative was 4,000. What settles, and is the
   period flagged at a tolerance of 100 basis points?
3. A payee receives a commitment for less than the floor of the summary
   it names. Which check refuses it, and does it come before or after
   the signature check?
4. Why does the channel need no way to revoke an old commitment?
5. What does an observer of the chain learn from one settlement?
6. Through period 8 station `a` owes `b` a cumulative 12,000 and `b`
   owes `a` 10,500. At the last payment the position was 2,000. Who
   pays, and how much?
7. In a net settlement, what does the payee compare output 0 against?
8. A payer consistently reports 10% less than the payee counts. What
   happens to the settlement, to the flags and to the gate?
9. A station's metering process stops for a while. Does it drop a
   funded neighbor's traffic?
10. Name two ways this differs from 95th-percentile billing.

### Answers

1. So that it can never lose the deposit. The funding output needs both
   signatures. With the counter-signed refund the payer can take the
   deposit back alone after the lock time, whatever the payee does.
2. 5,000 settles: the lower of the two, and above 4,000. The deltas are
   1,000 and 1,400. They differ by 400, which is far more than one
   percent of 1,400, so the period is flagged. The lower count still
   settles.
3. Step 13, `below_floor`. It comes before the signature check, which
   is last: the cheap checks run first.
4. Every commitment pays a cumulative amount that is not below the one
   before, and only the payee can complete one. The payee always
   prefers the best, so an old one is never worth broadcasting.
5. A contract hash, a number, a usage root, a summary hash, an amount
   and one-time keys. No units, rates, flows or identities.
6. The position is 12,000 - 10,500 = 1,500. The change is 1,500 - 2,000
   = -500. It is negative, so `b` pays 500, provided that is not below
   the contract's minimum; otherwise it is carried forward.
7. Against the 142-byte token it builds itself, from its own derived
   key and the payload made from its own net period document. The
   comparison is byte for byte.
8. Each key settles at the lower count, so the payee is paid 10% less.
   The period is flagged in every period until the counts meet. The
   gate reads the payee's own meter, so once the gap is larger than the
   headroom the commitments no longer cover what the payee counts, and
   the gate lapses.
9. No. A stale input holds the last state for `stale_windows` credit
   windows and then throttles. Staleness alone never drops.
10. Any two of: both sides meter and the lower settles; it settles
    every period and holds proof of payment; it bills units carried and
    does not sample a rate or discard a top percentile; a disagreement
    leaves signed evidence.

## Specifications

| Document | Used for |
|---|---|
| BRC-287, Payment channel (document D of the set) | the whole chapter |
| BRC-286, IP over BEEF (document E) | the meters and the transit station's gate checks (chapter 6) |
| BRC-42, BRC-43 | derived keys and protocol ids |
| BRC-48 | the PushDrop form of the token |
| BRC-95 | Atomic BEEF, for funding and net settlement proofs |
| BRC-103 | the authenticated session between stations |
| RFC 6962, RFC 9162 | the tree and the disclosure proof |
| RFC 9234 | the customer, provider and peer relations |
| RFC 3339 | time in canonical JSON |

The specification is in the [docs directory](../) of this repository. Vectors
from an independent generator exist for the version 4 contract, the net
key, the net period, the payload, the token and the net transaction
(`vectors/`). Leaves, trees, usage summaries and whole commitment,
re-anchor and refund transactions have no published vectors yet.
`tools/examples-ch06-08` builds the worked examples of this chapter. The
first implementation of the channel is bflow.
