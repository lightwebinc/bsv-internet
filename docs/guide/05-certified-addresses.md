# Chapter 5: Certified addresses

## In this chapter

After this chapter you will be able to:

- say what an IPv6 source address proves today, and what reverse path
  filtering, route origin validation and generated addresses each add
- read a certified address bit by bit and name the five inputs its last
  64 bits are hashed from
- follow a registration from an identity key to a mined output, an
  acceptance, a certificate and an address
- decode a registration output and a certificate
- walk the twelve checks in order and name the refusal each one gives
- compute a network's derived prefix from its name
- say where the check sits on a gateway's forwarding path
- state what a certified address proves and what it leaves to a grant

All integers are big-endian unless a field says otherwise. Transactions
and block headers keep their own little-endian encoding.

## 5.1 What a source address proves today

A packet arrives with a source address. A router forwards it because it
arrived. Nothing in the packet shows that the sender may use that
address.

Networks have built checks around this gap. Each one answers a different
question, and it helps to see them side by side before adding another.

![What a source address can prove](figures/fig-05-what-a-source-proves.svg)

*Figure 5-1. Four checks, from the prefix toward the interface. Amber is
the one this chapter adds.*

| Check | Question it answers | What it proves | What it leaves open |
|---|---|---|---|
| Reverse path filtering (uRPF, BCP 38) | do I have a route back to this source through the interface it came in on? | the prefix is plausible at this point in the topology | which host sent it; anything beyond the first networks that filter |
| Route origin validation (RPKI) | may this AS originate this prefix? | the origin of a route, from certificates issued down the registry tree | the path beyond the origin; the sender of any packet |
| Generated addresses (SEND, CGA; RFC 3971, RFC 3972) | does the interface identifier hash from this public key? | the last 64 bits belong to the holder of a key | the prefix; and how much it cost to make the address |
| Certified addresses | the same, over a mined registration | the last 64 bits belong to the holder of a key, at the cost of a block's proof of work | the prefix |

Three points from the table shape the rest of the chapter.

**The first two are about prefixes, the last two about interfaces.**
They do not compete. A network that wants both halves of an address
proven uses a grant or a registry for the first 64 bits and a certified
address for the last 64.

**Reverse path filtering and route origin validation need someone
else's cooperation.** A filter works only where it is deployed. A
registry certificate is checked against the registry's trust anchors.
Both are valuable and both live beside the network, in configuration and
in repositories.

**A generated address needs no one.** RFC 3972 showed how to bind an
address to a key with no authority at all: hash the key into the
interface identifier. That idea is the starting point here. Section 5.9
compares the two constructions field by field.

A **certified address** is an IPv6 address that only one key can claim.
Its interface identifier is a hash over a registration of that key that
was mined in a block. A checker needs a certificate, the key and block
headers. It asks no one.

The construction is from the paper "IPv6 Bitcoin-Certified Addresses"
(IEEE FNWF 2023), which adapts RFC 3972. The paper leaves the on-chain
form open. The specification this chapter draws on fixes it.

## 5.2 The address

![How a certified address is computed](figures/fig-05-address.svg)

*Figure 5-2. Five inputs, one hash, 64 bits. The prefix is carried, not
proven.*

```text
Hash1        = leftmost 64 bits of
               SHA-256(modifier | header | prefix | collision count | tx)
interface id = Hash1, with its three leftmost bits set to sec
               and the u and g bits cleared
address      = prefix | interface id
```

| Input | Size | What it is | What it binds the address to |
|---|---|---|---|
| Modifier | 16 bytes | random bytes chosen by the registrant | one of up to 32 addresses of a registration |
| Header | 80 bytes | the header of the block that mined the registration | one block, and its proof of work |
| Prefix | 8 bytes | the /64 the address sits in | one subnet |
| Collision count | 1 byte | 0, 1 or 2 | a retry after duplicate address detection found the address in use |
| Transaction | whole | the registering transaction, raw | one registration, and through it one key |

Nothing in the hash is secret. Anyone holding the certificate recomputes
it. What only the key's holder could have done is make the registration
that the transaction contains.

![The first byte of the interface identifier](figures/c-iid-first-byte.svg)

*Figure 5-3. The first byte of the interface identifier.*

Five of the 64 bits do not come from the hash.

| Bits of the first byte | Name | Value |
|---|---|---|
| 7 to 5 | **sec** | how much work the block carried, 0 to 7 |
| 4 to 2 | | taken from Hash1 |
| 1 | u | 0 (the universal/local bit of an interface identifier) |
| 0 | g | 0 (the individual/group bit) |

So 59 bits of the interface identifier are compared with the hash. This
is RFC 3972's layout, unchanged.

**sec** is computed from the header's difficulty:

```text
sec = floor(log2(difficulty) / 16), from 0 to 7
```

The generator ran the reference implementation over the vector file's
table of compact difficulty values:

```text
bits 1d00ffff  sec 0      difficulty 1
bits 1c00ffff  sec 0      difficulty 2^8
bits 1b00ffff  sec 1      difficulty 2^16
bits 1a00ffff  sec 1      difficulty 2^24
bits 1800ffff  sec 2      difficulty 2^40
```

A checker reads sec from the address it is given and asks the header to
meet it (section 5.6, step 9). Claiming a higher sec asks for more work,
never less.

An address with a zone (`%eth0`) is refused: a zone is local to one host
and proves nothing.

> **Privacy and provenance.** A certified address is provenance at
> layer 3: the address itself is evidence of which key may use it. It is
> also pseudonymous. The key is one its holder made; nothing in the
> address or the certificate names a person or an organization.

## 5.3 From a key to an address

![From a key to an address](figures/fig-05-registration.svg)

*Figure 5-4. One mined output, one signature made off chain, then as
many certificates as there are modifiers.*

Six terms.

| Term | Meaning |
|---|---|
| **Identity key** | the registrant's long-lived public key, 33 bytes compressed |
| **Registration key** | a child of the identity key (BRC-42) under protocol `[1, "certified address"]`, key ID `registration`, counterparty *anyone*. Anyone computes it from the identity key |
| **Registration** | one transaction output that commits the key to a /64 prefix and a set of modifiers |
| **Acceptance** | the registration key's signature over the outpoint of its registration |
| **Certificate** | what a registrant hands a checker to prove one address |
| **Checker** | whoever verifies an address: a router, a gateway, a host |

The registration key is kept apart from every payment key. A station can
show its registration key to the world without showing any key that
holds coin.

Read figure 9-4 from the lower left.

1. **Derive.** The registrant derives its registration key.
2. **Register.** It has one transaction mined that holds a registration
   output. Any transaction of its own will do, at any output index, with
   any value. A station registers once, apart from its other payments.
3. **Accept.** Once the transaction is mined, the registration key signs
   the outpoint (the transaction ID and the output index). This is done
   off chain, once.
4. **Certify.** For each modifier the registrant writes a certificate:
   the modifier, the header, the transaction, two Merkle paths and the
   acceptance.
5. **Use.** It configures the address and hands the certificate to
   whoever must check it.
6. **Withdraw.** To give the addresses up, it spends the registration
   output.

## 5.4 The registration output

![The registration output's locking script](figures/c-registration-output.svg)

*Figure 5-5. The registration output: a key, a signature check, five
pushed fields, and three drops.*

| # | Field | Bytes | Value |
|---|---|---|---|
| | key | 33 | the registration key, followed by `OP_CHECKSIG` |
| 1 | tag | 3 | `63 61 01` (`ca` and `0x01`) |
| 2 | identity hash | 32 | SHA-256 of the compressed identity key |
| 3 | modifier root | 32 | the root of a small Merkle tree over the modifiers |
| 4 | prefix | 8 | the /64 the addresses sit in |
| 5 | signature | DER | the registration key's signature over SHA-256 of fields 1 to 4 |
| | drops | 3 | `6d 6d 75`: the five fields are data |

The registration from the vector file, as the generator prints it:

```text
push  33  034a1ca88049c0973c07f61d590254a5eacf8485434902d774b3e14415c0f8273a
op   0xac OP_CHECKSIG
push   3  636101
push  32  e1e8c53782b2806f11568854d2dcb68c93587fe0be895c920a9ba5aeb3710bd3
push  32  de6c7caf499ddc543dd386b7ed8c64ab762420733c005dc549086ef10030fe86
push   8  20010db80000002a
push  71  30450221009dc5...822ac63d
op   0x6d OP_2DROP
op   0x6d OP_2DROP
op   0x75 OP_DROP
```

The prefix field reads `2001:db8:0:2a::/64`. The script is 189 bytes.

Four rules keep one output from being read two ways.

| Rule | Why |
|---|---|
| A transaction holds at most one registration | one outpoint to accept, one to spend |
| An output that claims the tag but is written any other way makes the whole transaction refused | no second reading of one output |
| A data output that begins `OP_RETURN` is not a claim, whatever follows | data outputs are left alone |
| Every push is minimal | one byte string per registration |

### The modifiers

A registration commits to between 1 and 32 modifiers through one 32-byte
root, in the tree shape of Certificate Transparency (RFC 6962):

```text
leaf = SHA-256(0x00 | modifier)
node = SHA-256(0x01 | left | right)
```

A certificate for one address carries that modifier, its index, the
count, and the hashes beside its path to the root: at most five. To
rotate to a fresh address under the same registration, the station
moves to its next modifier. No new transaction is needed until the
modifiers run out.

### The acceptance

The field signature covers the fields, not the transaction. So anyone
can copy a registration's locking script, byte for byte, into a
transaction of their own. If that copy certified anything, a stranger
could mint addresses bound to your key that you never made.

It certifies nothing, because a certificate must also carry the
**acceptance**: the registration key's signature over the outpoint.

![What the acceptance signs](figures/c-acceptance-message.svg)

*Figure 5-6. The 40 bytes the registration key signs.*

| Offset | Size | Field |
|---|---|---|
| 0 | 4 | `63 61 61 01` (`caa` and `0x01`) |
| 4 | 32 | the registration's transaction ID, as hashed |
| 36 | 4 | the output index, little-endian |

The signature is strict DER with a low S, 8 to 72 bytes. A registrant
accepts the outpoint of the registration it made and no other. The copy
sits at another outpoint and has no acceptance.

## 5.5 The certificate

![The certificate](figures/c-certificate.svg)

*Figure 5-7. The certificate. Amber fields are proofs: a header, a
transaction, two paths and a signature.*

One binary encoding. Lengths marked VarInt use the transaction format's
variable-length integer, in its shortest form. Nothing may follow the
last field.

| Field | Bytes |
|---|---|
| magic `63 61 63 02` (`cac` and `0x02`) | 4 |
| modifier | 16 |
| identity key, compressed | 33 |
| prefix | 8 |
| collision count | 1 |
| header of the block that mined the transaction | 80 |
| registering transaction | VarInt length, then the raw transaction |
| transaction proof | VarInt length, then the Merkle path (BRC-74) |
| modifier index | 1 |
| modifier count, 1 to 32 | 1 |
| path length, 0 to 5, then that many hashes | 1, then 32 each |
| acceptance | 1 length byte (8 to 72), then the signature |

Version 1 of the certificate (`cac` and `0x01`) had no acceptance and
must be refused.

A certificate arrives from a stranger, so a reader holds it to bounds
*while* it decodes, before it allocates memory for any field.

| Part | Bound |
|---|---|
| Registering transaction | at most 4 MiB; a checker may set a lower bound of its own |
| Transaction proof | at most 64 KiB; a path of at most 28 levels, every offset inside its level |
| Identity key | 33 bytes, first byte `0x02` or `0x03`, a point on the curve |
| Collision count | 0 to 2 |
| Modifier index, count, path length | index below count; count 1 to 32; path length 0 to 5 |
| Acceptance | 8 to 72 bytes, strict DER, low S |

### A worked example

The first accepted case of the public vector file `bca-v1.json`, on a
test chain. The certificate is 673 bytes. Its first 144 bytes:

```text
0000  63 61 63 02 63 63 63 63 63 63 63 63 63 63 63 63
0010  63 63 63 63 03 ba f7 68 9c 0a 35 58 fb 60 45 89
0020  03 6a 8d 1e 4b 68 5d 90 9f 6e 0e 2c 60 18 a1 40
0030  49 ae 64 ec 26 20 01 0d b8 00 00 00 2a 00 01 00
0040  00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00
0050  00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00
0060  00 00 2a b3 b1 c8 ce 4e a1 c0 63 b1 15 0f 74 7b
0070  f3 c4 e0 6f e7 e9 55 9c b8 a1 48 91 d7 e4 a4 cc
0080  b8 3f d8 9c 57 65 ff ff 7f 20 22 01 00 00 fd 1b
```

| Offset | Bytes | Field | Reading |
|---|---|---|---|
| `0000` | `63 61 63 02` | magic | `cac`, version 2 |
| `0004` | `63` x 16 | modifier | a test value |
| `0014` | `03 ba f7 .. ec 26` (33) | identity key | |
| `0035` | `20 01 0d b8 00 00 00 2a` | prefix | `2001:db8:0:2a::/64` |
| `003d` | `00` | collision count | 0 |
| `003e` | `01 00 00 00 .. 22 01 00 00` (80) | block header | version 1; previous hash all zero on this test chain; Merkle root; time; bits `ff ff 7f 20`; nonce |
| `008e` | `fd 1b 01` | VarInt | 283: the registering transaction follows |

The rest of the certificate holds the 283-byte transaction, a 73-byte
transaction proof at height 401, modifier index 3 of 5 with a path of
three hashes, and a 71-byte acceptance.

The address it certifies:

```text
SHA-256(modifier | header | prefix | 00 | tx) = 6d4b61e83fedbafb 5516...e181
Hash1         6d 4b 61 e8 3f ed ba fb
first byte    6d = 0110 1101
  sec = 0     000. ....
  keep 4 to 2 ...0 11..
  clear u, g  .... ..00
              0000 1100 = 0c
interface id  0c 4b 61 e8 3f ed ba fb
address       2001:db8:0:2a:c4b:61e8:3fed:bafb
```

The reference verifier accepts this address under the test work rule.
Flip the last bit of the address and it answers that the interface
identifier does not match Hash1.

## 5.6 The checks, in order

![Checking a certified address](figures/fig-05-verify-ladder.svg)

*Figure 5-8. Twelve steps. The first failure ends the check and names
itself.*

A checker is given an address, an identity key and a certificate. It
runs these steps in this order and stops at the first failure.

| Step | Check | Refused as |
|---|---|---|
| 0 | the certificate parses: every length bounded, VarInts in shortest form, nothing after the last field | encoding |
| 1 | the collision count is 0 to 2 | collision count |
| 2 | the address is IPv6 with no zone, and the certificate's prefix is its /64 | prefix |
| 3 | the key is the certificate's identity key | key |
| 4 | the transaction parses within the checker's bound and holds exactly one registration; its identity hash is SHA-256 of the key; it registers the certificate's prefix | malformed, registration, key, prefix |
| 5 | the registration is locked to the key's registration key and signed by it; the certificate carries that key's acceptance of this outpoint | consent, acceptance |
| 6 | the Merkle path takes the transaction to the header's root | transaction proof |
| 7 | the header is the checker's own chain's header at the path's height, byte for byte | chain |
| 8 | the modifier's proof reaches the registered root | modifier proof |
| 9 | the header's work meets the rule for the sec the address carries | work |
| 10 | Hash1 equals the interface identifier, ignoring sec, u and g | mismatch |
| 11 | optional, where the checker has a view of spends: the registration output is unspent | withdrawn |

**What each step needs.** Steps 0 to 6 and 8 to 10 need nothing but the
certificate, the key and the address. Step 7 asks the checker's own
**header source** for one header. Step 11 is the only one that needs a
view of spends, and it is optional. As in chapter 4, *Postage*,
everything cheap comes first: a certificate that cannot pass costs the
header source nothing.

**Step 7 is the one that differs from the paper.** A certificate carries
a whole header, and steps 6 and 9 check the Merkle path against it and
its proof of work. That is not enough. An attacker could grind out a
header of their own over the real Merkle root, with whatever other
fields give a convenient hash. Step 7 refuses it: the header must be the
one the checker's own chain holds at that height, byte for byte.
Chapter 4, section 4.3, explained how a checker comes to hold headers
and why that is all it needs.

**The work rule** at step 9:

| Rule | Asks | Used |
|---|---|---|
| Mainnet | the header's hash has at least 16 x (sec + 2) leading zero bits | everywhere, by default |
| Test | at least a stated number of leading zero bits | only by explicit setting, on a test chain whose headers carry almost no work |

The example of section 5.5 shows both. Its header's hash has 8 leading
zero bits. Under the test rule of 8 bits it passes. Under the mainnet
rule the reference verifier answers: too few leading zero bits, 8, where
sec 0 needs 32. An address under the test rule costs a transaction and
nothing more, which is why it is never the default.

The vector file holds a refusal for every step. Some of them, by the
name the checker reports:

```text
prefix           a zoned address
key              another key
registration     two registrations
registration     the tag as the first push, fields before the key
consent          locked to another wallet's registration key
acceptance       a copy of the lock, with the first registration's acceptance
acceptance       a copy of the lock, accepted by a stranger's key
tx-proof         the Merkle path of another transaction
chain            a reground header, with the address it gives
modifier-proof   a modifier outside the tree
work             the mainnet rule on a difficulty-1 header, the address claiming sec 1
mismatch         another interface id
```

(The vector file writes `tx-proof` and `modifier-proof` where the
specification says transaction proof and modifier proof. They mean the
same.)

## 5.7 Derived network prefixes

A certified address proves the last 64 bits. The first 64 come from
somewhere else. One place they can come from is the network's own name.

Chapter 3 showed that a network is named by a topic, and a topic has a
32-byte TopicID. A network's inner prefix may be computed from it:

```text
network = fd00::/8, then the first 40 bits of the TopicID     (a /48)
subnet  = the network, then a 16-bit subnet number            (a /64)
```

This is the unique local address layout of RFC 4193, with the TopicID
standing where that RFC puts a random Global ID.

| Version | Root | Network bits | Result |
|---|---|---|---|
| 1 | `fd00::/8` | the TopicID's first 40 | a /48, with room for 65,536 subnets of /64 |

Worked, with the reference implementation:

```text
name     tm_example_network
TopicID  a9f134533e6539e6e34f24f4f84dd4a51d1f9099b7887884f2f6c328c2a9d577
network  fda9:f134:533e::/48
subnet 0      fda9:f134:533e::/64
subnet 1      fda9:f134:533e:1::/64
subnet 42     fda9:f134:533e:2a::/64
subnet 65535  fda9:f134:533e:ffff::/64
```

Two things follow.

**Nothing is configured.** Every station that knows the network's name
computes the same /48. There is no allocation request and no registry.

**A rule on the prefix is a rule on a key.** Where the network's topic
is a provable topic (chapter 4, section 4.9), its owner is proven from
the chain, and so the /48 is tied to that owner's key. An access list
entry for `fda9:f134:533e::/48` then means "the network owned by this
key", and anyone can verify that reading.

Version 1 is the only assigned parameter set. A reader derives nothing
under a version it does not know. The version, the root and the bit
count are one set, so a different root would change no other format in
this chapter.

Assigned address space works just as well. A certified address fits
under an operator's own allocation or under a derived prefix: it proves
the last 64 bits either way.

## 5.8 On the forwarding path

Where does a twelve-step check fit in a device that forwards packets?
Not in the per-packet path.

![Where the check sits on the forwarding path](figures/fig-05-on-the-path.svg)

*Figure 5-9. The certificate is checked once. Each packet then costs a
table lookup.*

| When | Use of a certified address |
|---|---|
| A host is itself a station | its own address is certified: its packets carry a source that its key provably owns |
| The network's policy asks for per-host proof | each host in a marked prefix needs a certificate for its exact address |
| Otherwise | hosts behind a gateway use ordinary addresses inside the gateway's granted /64. The grant proves the /64; nothing more is asked |

Between two gateways (chapter 6, *IP over BEEF*), a certificate is
handed over as a frame of its own on the link, at most 16 KiB. A gateway
may ask its peer to show its certificates again. Certificates describe
the two ends of a link and are not passed on through a transit station.

The first implementation, bgateway, splits the work the way figure 9-9
shows:

- **Once per certificate.** The gateway runs the twelve steps and keeps
  the result: this address belongs to this key. A certificate that does
  not verify stops the gateway from starting when it was configured, so
  a broken configuration is found at once.
- **Per packet.** Its policy lists inner source prefixes, and a prefix
  may be marked as needing a certified source. For a packet whose source
  falls in such a prefix, the gateway asks one question of its table: is
  this exact address certified to the key that signed this batch? Yes
  forwards. No refuses and counts.

- **On a link.** A link end set to deliver packets from certified
  addresses only takes the certificates its peer shows on the link,
  runs the twelve steps on each against the peer's key, and drops a
  packet whose source is not among the addresses that passed. A site
  gateway may do the same: it is an option, off by default. Off, a site
  gateway judges a source by grants alone. On, it must refuse a packet
  whose source sits in the signer's own grant unless the signer showed a
  certificate for that exact address on its current stream (chapter 6).

A verdict can be kept for as long as the checker's header at that height
is unchanged. After a chain reorganization that replaces the block, the
old certificate fails step 7, and the registrant issues new certificates
once its transaction is mined again.

**Translation.** Stateless prefix translation (RFC 6296) between
prefixes of /48 or shorter leaves the interface identifier alone. A
checker verifies against the registered prefix, so a translated address
is mapped back before it is checked.

## 5.9 Generated addresses and certified addresses compared

![A generated address and a certified address](figures/fig-05-cga-compare.svg)

*Figure 5-10. The same address layout, a different source of cost.*

| | Generated address (RFC 3972) | Certified address |
|---|---|---|
| Hashed into the identifier | modifier, prefix, collision count, public key | modifier, block header, prefix, collision count, registering transaction |
| Where the key is | inside the hash | in the registration, which only that key could lock and sign |
| What makes an address cost something | a second hash puzzle that the owner solves: 16 x sec leading zero bits | the proof of work of the block that mined the registration |
| Who sets the cost | the owner, by choosing sec when the address is made | the chain: sec follows the block's difficulty |
| Verified with | the address parameters, and a signature on each protected message (SEND) | a certificate, the key, and the checker's own block headers |
| Authority needed | none | none |
| Giving an address up | not possible: the binding holds for as long as the key does | spend the registration output |
| Proves the prefix | no | no |

Three differences matter in practice.

**The cost is not paid by the owner alone, in advance, at a fixed
level.** In RFC 3972 the owner picks sec once and solves a puzzle of
that size. Computers get faster and the puzzle does not. Here the work
is the block's, and difficulty follows the network that produces the
blocks.

**The address is tied to a public record.** A registration is a mined
transaction. Its existence, its time and its key are there for anyone to
verify, and there is one place to look to see whether it was withdrawn.

**It can be withdrawn.** A key that should stop using an address spends
the registration output. A checker with a view of spends refuses the
address from then on.

Neither proves the prefix. That is true of every scheme in this family
and is why section 5.1 put them in the right-hand half of figure 9-1.

## 5.10 What it costs to forge

Suppose an attacker wants an address that is already another key's, with
a certificate that names the attacker's own key. Work through what the
checks allow.

| The attacker tries | Stopped at |
|---|---|
| presenting the victim's certificate with its own key | step 3: the key is not the certificate's |
| copying the victim's registration lock into its own transaction | step 5: no acceptance of that outpoint by the victim's registration key |
| a header ground out to give a convenient hash | step 7: not the chain's header at that height |
| a header from a low-work chain of its own | step 7, and step 9 if its checker's headers were also fooled |
| claiming a lower sec than the block had | pointless: a lower sec asks for less work, and the hash must still match |
| claiming a higher sec | step 9: the header fails the rule |

What is left is brute force: make registrations of its own until one
hashes to the victim's interface identifier. The rules bound how fast
that can go.

- 59 bits of the identifier are compared, so a given identifier is hit
  once in about 2^59 tries.
- A try is one combination of modifier, header, prefix, collision count
  and transaction. The prefix is the victim's. The header is whatever
  block mined the transaction, and step 7 means the attacker does not
  choose it. The collision count has three values. The modifiers are
  committed in the transaction: at most 32.
- So **one mined registration gives at most 96 tries** (32 modifiers
  times 3 collision counts). A new set of tries needs a new transaction
  mined.

Forging one address therefore takes on the order of 2^59 / 96 mined
registrations. The cost is counted in mined transactions, and step 9
ensures the blocks that mine them carry real work.

The specification states the same bound in its security section. It
shows where the strength comes from: the chain's own header at step 7,
and the commitment of the modifiers inside the mined transaction. Two
limits of the bound: it is counted in mined transactions, each paying its
fee, not in block work (a miner meets the work rule once for a whole
block); and an attacker content with any one of N addresses needs N times
fewer.

**What a stranger can ask of a checker.** A checker facing strangers is
itself a target. The work one certificate can cause is bounded: at most
4 MiB and 64 KiB parsed, one transaction hashed twice, two signature
checks, at most 28 and 5 hashes for the two paths, and one header asked
for. A checker should lower its own transaction bound to what its
network's registrations need, limit how many certificates it checks per
peer and at once, cache headers by height, and remember a refusal as
briefly as an acceptance.

## 5.11 What a certified address proves, and what it does not

| It proves | It does not prove |
|---|---|
| the last 64 bits of the address are the ones this key's mined registration gives | the right to the /64: that is a grant (chapter 8, *Virtual network records*) or an assignment |
| the registration was made and accepted by the holder of the key | who the holder is |
| the registration sits in a block of the checker's own chain with the claimed work | that the registration is still unspent, unless the checker has a view of spends |
| | that a packet with this source was sent by the key: that takes a signature on the traffic (chapter 6) |

The last row is the one most often missed. A certificate binds an
address to a key. It does not sign packets. On a gateway link the batch
is signed by the sender's key, and the certified address ties the inner
source address to that same key. Both halves are needed: the signature
says who sent the batch, and the certificate says that sender may use
this source.

> **Privacy and provenance.** All addresses of one registration share a
> transaction and a key, so they are linked to each other by anyone who
> sees two of their certificates. Rotating modifiers gives fresh
> addresses, not unlinkable ones. A station that wants unlinked
> addresses registers again under another identity. On the provenance
> side, a registration commits its holder to every address its modifiers
> give, at collision counts 0 to 2, in whichever block holds the
> transaction.

**Reorganizations.** The address depends on the header. If the
registering transaction is mined again in a different block, the old
certificates fail step 7 and the addresses change. A checker may ask for
a number of confirmations before it trusts a new registration; that is
its policy, not part of the format.

**Withdrawal is only as prompt as the view of spends.** A checker
without one never learns that a registration was spent. A network that
needs prompt withdrawal must give its checkers that view. A checker that
keeps a verdict, as a link end does for a stream, checks it again on a
bound (once a minute on a link, chapter 6) and drops what fails.

## Summary

| Item | Value |
|---|---|
| Address | prefix (64 bits, not proven) and interface identifier (64 bits, proven) |
| Hash1 | leftmost 64 bits of SHA-256(modifier, header, prefix, collision count, transaction) |
| Bits compared | 59: all but sec (3), u and g |
| sec | floor(log2(difficulty) / 16), 0 to 7, in the three leftmost bits |
| Registration key | BRC-42 child of the identity key: protocol `[1, "certified address"]`, key ID `registration`, counterparty anyone |
| Registration output | key, `OP_CHECKSIG`, tag `63 61 01`, identity hash, modifier root, /64 prefix, field signature, three drops |
| Modifiers | 1 to 32 per registration, committed by one root (RFC 6962 tree) |
| Acceptance | the registration key's signature over `caa` `0x01`, the transaction ID and the output index |
| Certificate | magic `63 61 63 02`; modifier, key, prefix, count, header, transaction, two paths, acceptance |
| Checks | twelve, in order; step 7 asks the checker's own chain for one header; step 11 is optional |
| Work rule | mainnet: 16 x (sec + 2) leading zero bits of the header's hash |
| Derived prefix | version 1: `fd00::/8`, then the TopicID's first 40 bits: a /48 |
| Withdrawn by | spending the registration output |
| Does not prove | the /64; who holds the key; who sent a packet |

## Review questions

1. Which of reverse path filtering, route origin validation and a
   certified address would catch a host that uses a neighbor's address
   inside the same /64? Why not the other two?
2. Name the five inputs to Hash1 and say what each one binds the address
   to.
3. An interface identifier begins with the byte `0x4c`. What sec does
   the address claim, and what are its u and g bits?
4. Hash1 begins with the byte `0xf7` and the block's sec is 1. What is
   the first byte of the interface identifier?
5. Why does a certificate carry an acceptance when the registration
   already holds a signature by the same key?
6. A certificate carries a header with enough proof of work, and a valid
   Merkle path from the transaction to that header's root. Which step
   can still refuse it on the header alone, and what attack does that
   stop?
7. A station wants a new address every day without a new transaction.
   How many days does one registration last, and what does it do then?
8. Compute the derived /48 for a network whose TopicID begins
   `b9 10 f6 25 ec a3`.
9. A gateway's policy marks `2001:db8:0:2a::/64` as needing a certified
   source. A batch signed by key K holds a packet from
   `2001:db8:0:2a::5`. What must be true for the gateway to forward it?
10. In what way is the cost of a generated address (RFC 3972) set
    differently from the cost of a certified address?
11. A registration is spent. Which checkers stop accepting its
    addresses, and which do not?
12. An operator says "our addresses are certified, so our prefix is
    protected". What is wrong with that sentence?

### Answers

1. A certified address, where the policy asks for per-host proof: the
   neighbor's address is bound to the neighbor's key. Reverse path
   filtering sees a plausible prefix on the right interface. Route
   origin validation is about which AS originates the prefix and says
   nothing about hosts.
2. The modifier (one of up to 32 addresses of the registration), the
   block header (one block and its work), the prefix (one /64), the
   collision count (a retry after a duplicate was found) and the
   registering transaction (one registration, and through it one key).
3. `0x4c` is `0100 1100`. The three leftmost bits are `010`, so sec is
   2. Bits 1 and 0 are both 0.
4. `0xf7` is `1111 0111`. Keep bits 4 to 2 (`101`), set the three
   leftmost bits to sec 1 (`001`), clear u and g: `0011 0100` = `0x34`.
5. The field signature covers only the fields, so the whole locking
   script can be copied into a stranger's transaction. The acceptance is
   over the outpoint, which a copy cannot share.
6. Step 7: the header must be the checker's own chain's header at that
   height, byte for byte. It stops a header ground out over the real
   Merkle root to give a convenient hash.
7. Up to 32 days, one modifier each (more if it also uses collision
   counts, which are meant for duplicates). Then it registers again.
8. `fd` then the first 40 bits: `fdb9:10f6:25ec::/48`.
9. The gateway must hold a verified certificate that binds exactly
   `2001:db8:0:2a::5` to key K. The sender's grant must also cover the
   /64.
10. For a generated address the owner chooses sec and solves a puzzle of
    that size once, alone. For a certified address the cost is the proof
    of work of the block that mined the registration, and sec follows
    the chain's difficulty.
11. Checkers with a view of spends refuse them at step 11. Checkers
    without one keep accepting, because block headers alone do not show
    a spend.
12. A certificate proves the last 64 bits under a key. It never proves
    the right to a prefix. The prefix is protected by a grant or an
    assignment, and by the filters and route validation that go with
    them.

## Specifications

| Document | Used for |
|---|---|
| [Certified Addresses on BSV](../brc-285-certified-addresses.md) (proposed), sections 1 to 3.5 | sections 5.2 to 5.5 |
| Certified Addresses, section 3.6 | section 5.7 |
| Certified Addresses, section 4 | section 5.6 |
| Certified Addresses, sections 6 and 7 | sections 5.8, 5.10 and 5.11 |
| [IP over BEEF](../brc-286-ip-over-beef.md) (proposed), section 3.7 | the certificate frames of section 5.8 (chapter 6 covers the link in full) |
| RFC 3972, Cryptographically Generated Addresses; RFC 3971, SEND | sections 5.1 and 5.9 |
| RFC 4193, Unique Local IPv6 Unicast Addresses | section 5.7 |
| RFC 6962, RFC 9162 | the modifier tree and its proof |
| RFC 6296 | translation, section 5.8 |
| "IPv6 Bitcoin-Certified Addresses", IEEE FNWF 2023 | the construction |
| BRC-42, BRC-74 | key derivation; the Merkle path |

The reference implementation is
[bcommon](https://github.com/lightwebinc/bcommon), package `bca`. Its
vector file `bca-v1.json` holds every case quoted in this chapter. The
worked examples are printed by `tools/examples-ch04-05/`, which runs the
reference verifier on each before it prints it.
