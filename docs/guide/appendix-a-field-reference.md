# Appendix A: Field reference

> **Status:** draft, unpublished.

Every frame, message and record of Part II, one entry each: its figure, a
compact field table, the section of the guide that teaches it and the
specification that defines it. Nothing here is new. The tables are
written from the same sources as the figures in chapters 4 to 12, and the
specification is the authority for every byte.

How to read an entry: for a format with fixed offsets the table gives each
field's offset and size in bytes (bits where the entry says so); a field
of size "varies" has no fixed length, and offsets after it are counted
from it (`+n`). For a record with keys the table gives each key, its type
and its rule.

## Contents

| Chapter | Entries |
|---|---|
| [4 Transaction frames and fragmentation](04-transaction-frames.md) | Transaction frame; Extended Format payload: how it is told apart; Fragment frame; Legacy transaction frame |
| [5 Block, subtree, header, manifest and bundle frames](05-block-and-control-frames.md) | Block frame; Block object; Block header; Subtree data frame; Subtree data payload; Subtree object; Anchor transaction frame; Block header frame; Subtree group announcement; Shard manifest; Shard manifest flags, byte 7; Shard manifest successor block; Bundle frame; Bundle member |
| [6 The object plane, gaps and repair](06-object-plane-and-repair.md) | BEEF object frame; Submission record; Delivery record; ADVERT, the repair beacon; ADVERT flags, bytes 30 and 31; NACK, the repair request; MISS, ACK and THROTTLED, the repair answers |
| [7 Topic interest](07-topic-interest.md) | Interest message header; ANNOUNCE record; DIGEST body; ACK body; Extension; Delivery address value, IPv6; Scope value; Signature value |
| [8 Postage](08-postage.md) | Stamp locking script; Carrier transaction; Record locking script (interest profile); Interest payload; Host payload; Ownership payload; A door's terms; Mode bits of Accepts and Requires; PROOF message, after the BRC-223 header |
| [9 Certified addresses](09-certified-addresses.md) | First byte of the interface identifier; Registration output; What the acceptance signs; Certificate |
| [10 IP over BEEF](10-ip-over-beef.md) | The batch record; Associated data of a sealed body (suite 1); Key offer body; Link frame; Handover of a period secret; The static file: envelope and table; Hop carrier |
| [11 The payment channel](11-payment-channel.md) | The contract; Settlement payload; Commitment token |
| [12 Virtual network records](12-virtual-network-records.md) | Network record; Member grant; Prefix and locator; Route record; Transit record; Peering record |

## Transaction frame

![The 92-byte header of a multicast transaction frame: network magic, versions, the transaction ID, the per-flow hash key and sequence number, the subtree ID and the payload length, followed by the raw transaction](figures/brc-124-frame.svg)

Taught in [Chapter 4, *Transaction frames and fragmentation*](04-transaction-frames.md), section 4.2 (Figure 4-1). Defined by BRC-124.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Network magic | 0xE3E1F3E8 |
| 4 | 2 | Proto |  |
| 6 | 1 | Ver |  |
| 7 | 1 | Rsv |  |
| 8 | 32 | Transaction ID | picks the shard group |
| 40 | 8 | HashKey | flow |
| 48 | 8 | SeqNum | gap detection |
| 56 | 32 | Subtree ID | batch; zeros = unset |
| 88 | 4 | Payload length |  |
| 92 | varies | Transaction | payload length bytes; raw serialized transaction |

Fixed part: 92 bytes.

## Extended Format payload: how it is told apart

![The first ten bytes of a transaction payload in Extended Format: the 4-byte version, then the 6-byte marker 00 00 00 00 00 EF at payload bytes 4 to 9, then inputs, outputs and lock time](figures/brc-128-ef-payload.svg)

Taught in [Chapter 4, *Transaction frames and fragmentation*](04-transaction-frames.md), section 4.6 (Figure 4-3). Defined by BRC-128.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Tx version | little-endian |
| 4 | 6 | EF marker | 00 00 00 00 00 EF |
| 10 | varies | Inputs (each with the spent output's value and script), outputs, lock time | rest of the transaction |

Fixed part: 10 bytes.

## Fragment frame

![The 104-byte header of a fragment frame](figures/brc-130-fragment.svg)

Taught in [Chapter 4, *Transaction frames and fragmentation*](04-transaction-frames.md), section 4.8 (Figure 4-6). Defined by BRC-130.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Network magic | 0xE3E1F3E8 |
| 4 | 2 | Proto |  |
| 6 | 1 | Ver 0x03 |  |
| 7 | 1 | Msg |  |
| 8 | 32 | Transaction ID | the same on every fragment |
| 40 | 8 | HashKey | flow |
| 48 | 8 | SeqNum | one per fragment |
| 56 | 32 | Subtree ID | from the original frame |
| 88 | 4 | Payload length | this fragment |
| 92 | 4 | Orig payload length | whole object |
| 96 | 2 | FragIndex |  |
| 98 | 2 | FragTotal |  |
| 100 | 1 | OVer |  |
| 101 | 3 | Reserved |  |
| 104 | varies | Fragment data | payload length bytes; a slice of the original payload |

Fixed part: 104 bytes.

## Legacy transaction frame

![The 44-byte header of the legacy transaction frame: network magic, versions, the transaction ID and the payload length, followed by the raw transaction](figures/brc-12-legacy-frame.svg)

Taught in [Chapter 4, *Transaction frames and fragmentation*](04-transaction-frames.md), section 4.9 (Figure 4-7). Defined by BRC-12 framing, BRC-124.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Network magic | 0xE3E1F3E8 |
| 4 | 2 | Proto |  |
| 6 | 1 | Ver 0x01 |  |
| 7 | 1 | Rsv |  |
| 8 | 32 | Transaction ID |  |
| 40 | 4 | Payload length |  |
| 44 | varies | Transaction | payload length bytes; raw serialized transaction |

Fixed part: 44 bytes.

## Block frame

![The 92-byte header of a block frame: the transaction frame layout with frame version 0x04, a message type at byte 7, the block hash in the content ID slot and 32 bytes of padding where the subtree ID would be](figures/brc-131-block-frame.svg)

Taught in [Chapter 5, *Block, subtree, header, manifest and bundle frames*](05-block-and-control-frames.md), section 5.3 (Figure 5-2). Defined by BRC-131.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Network magic | 0xE3E1F3E8 |
| 4 | 2 | Proto |  |
| 6 | 1 | Ver 0x04 |  |
| 7 | 1 | Msg |  |
| 8 | 32 | ContentID | the block hash |
| 40 | 8 | HashKey | flow |
| 48 | 8 | SeqNum | gap detection |
| 56 | 32 | LayoutPad32 | all zeros |
| 88 | 4 | Payload length |  |
| 92 | varies | Block object | payload length bytes; BRC-144, carried as it is |

Fixed part: 92 bytes.

## Block object

![The block object: the 80-byte block header, three 8-byte counts, the ordered subtree roots, the full coinbase transaction with no length prefix, the block height, and the length and bytes of the coinbase Merkle path](figures/brc-144-block-object.svg)

Taught in [Chapter 5, *Block, subtree, header, manifest and bundle frames*](05-block-and-control-frames.md), section 5.3 (Figure 5-3). Defined by BRC-144.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 80 | Block header | carries the proof of work |
| 80 | 8 | TransactionCount |  |
| 88 | 8 | SizeInBytes |  |
| 96 | 8 | SubtreeCount (M) |  |
| 104 | varies | SubtreeHashes | 32 x M bytes; subtree roots, in order |
| +0 | varies | Coinbase | variable, no length prefix; the full coinbase transaction, parsed by its own structure |
| +0 | 8 | Height |  |
| +8 | 8 | CoinbaseBUMPLen |  |
| +16 | varies | CoinbaseBUMP | CoinbaseBUMPLen bytes; Merkle path of the coinbase (BRC-74); absent when the length is 0 |

Fixed part: 120 bytes.

## Block header

![The 80-byte block header: version, previous block hash, Merkle root, time, difficulty bits and nonce](figures/block-header-80.svg)

Taught in [Chapter 5, *Block, subtree, header, manifest and bundle frames*](05-block-and-control-frames.md), section 5.3 (Figure 5-4). Defined by BSV consensus layout.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Version |  |
| 4 | 32 | Previous block hash | links the chain |
| 36 | 32 | Merkle root | commits to every transaction |
| 68 | 4 | Time |  |
| 72 | 4 | Bits | target |
| 76 | 4 | Nonce | work |

Fixed part: 80 bytes.

## Subtree data frame

![The 92-byte header of a subtree data frame: frame version 0x05, a message type at byte 7, the subtree's Merkle root in the ID slot, flow fields, 32 bytes of padding and the payload length](figures/brc-132-subtree-frame.svg)

Taught in [Chapter 5, *Block, subtree, header, manifest and bundle frames*](05-block-and-control-frames.md), section 5.5 (Figure 5-5). Defined by BRC-132.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Network magic | 0xE3E1F3E8 |
| 4 | 2 | Proto |  |
| 6 | 1 | Ver 0x05 |  |
| 7 | 1 | Msg |  |
| 8 | 32 | SubtreeID | the subtree's Merkle root |
| 40 | 8 | HashKey | one flow per subtree |
| 48 | 8 | SeqNum | gap detection |
| 56 | 32 | LayoutPad32 | all zeros |
| 88 | 4 | Payload length |  |
| 92 | varies | Subtree data payload | payload length bytes |

Fixed part: 92 bytes.

## Subtree data payload

![The subtree data payload: a 24-byte prefix of total fees, total size and node count, then the nodes (32 bytes each for hashes only, 48 bytes each for full nodes), an 8-byte conflict count and the conflict hashes](figures/brc-132-payload.svg)

Taught in [Chapter 5, *Block, subtree, header, manifest and bundle frames*](05-block-and-control-frames.md), section 5.5 (Figure 5-6). Defined by BRC-132.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 8 | TotalFees | satoshis |
| 8 | 8 | TotalSizeBytes |  |
| 16 | 8 | NodeCount (N) |  |
| 24 | varies | Nodes | 32 x N bytes (hashes only) or 48 x N bytes (full nodes); full node = hash 32, fee 8, size 8 |
| +0 | 8 | ConflictCount (M) |  |
| +8 | varies | ConflictHashes | 32 x M bytes |

Fixed part: 32 bytes.

## Subtree object

![The subtree object used on push links: the subtree's Merkle root, an 8-byte node count and the ordered node hashes](figures/brc-143-subtree-object.svg)

Taught in [Chapter 5, *Block, subtree, header, manifest and bundle frames*](05-block-and-control-frames.md), section 5.5 (Figure 5-7). Defined by BRC-143.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 32 | SubtreeMerkleRoot | identity, and what the receiver checks against |
| 32 | 8 | NodeCount (N) |  |
| 40 | varies | NodeHashes | 32 x N bytes; in order; 32 bytes of 0xFF stand for the coinbase |

Fixed part: 40 bytes.

## Anchor transaction frame

![The 92-byte header of an anchor transaction frame: the transaction frame layout with frame version 0x06 and 32 bytes of padding where the subtree ID would be, followed by the raw anchor transaction](figures/brc-134-anchor-frame.svg)

Taught in [Chapter 5, *Block, subtree, header, manifest and bundle frames*](05-block-and-control-frames.md), section 5.7 (Figure 5-9). Defined by BRC-134.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Network magic | 0xE3E1F3E8 |
| 4 | 2 | Proto |  |
| 6 | 1 | Ver 0x06 |  |
| 7 | 1 | Rsv |  |
| 8 | 32 | Transaction ID | not used to pick a group |
| 40 | 8 | HashKey | anchor flow |
| 48 | 8 | SeqNum | gap detection |
| 56 | 32 | LayoutPad32 | all zeros |
| 88 | 4 | Payload length |  |
| 92 | varies | Anchor transaction | payload length bytes; raw serialized transaction |

Fixed part: 92 bytes.

## Block header frame

![The block header frame, always 172 bytes: the 92-byte header with frame version 0x07, the block hash, flow fields stamped by the emitter, padding and a payload length of 80, then the 80-byte block header](figures/brc-135-header-frame.svg)

Taught in [Chapter 5, *Block, subtree, header, manifest and bundle frames*](05-block-and-control-frames.md), section 5.8 (Figure 5-10). Defined by BRC-135.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Network magic | 0xE3E1F3E8 |
| 4 | 2 | Proto |  |
| 6 | 1 | Ver 0x07 |  |
| 7 | 1 | Rsv |  |
| 8 | 32 | BlockHash | hash of the 80 bytes below |
| 40 | 8 | HashKey | emitter's flow |
| 48 | 8 | SeqNum |  |
| 56 | 32 | LayoutPad32 | all zeros |
| 88 | 4 | Payload length | always 80 |
| 92 | 80 | Block header | carries the proof of work |

Fixed part: 172 bytes.

## Subtree group announcement

![The 64-byte subtree group announcement: magic, protocol version, message type 0x30, flags, a subtree ID, a 128-bit group ID, an epoch, a time to live and two reserved bytes](figures/brc-127-subtree-group-announce.svg)

Taught in [Chapter 5, *Block, subtree, header, manifest and bundle frames*](05-block-and-control-frames.md), section 5.9 (Figure 5-11). Defined by BRC-127.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Network magic | 0xE3E1F3E8 |
| 4 | 2 | Proto |  |
| 6 | 1 | Msg 0x30 |  |
| 7 | 1 | Flg |  |
| 8 | 32 | SubtreeID | the subtree being placed in a group |
| 40 | 16 | GroupID | 128-bit group of subtrees |
| 56 | 4 | Epoch | Unix seconds |
| 60 | 2 | TTL |  |
| 62 | 2 | Rsv |  |

Fixed part: 64 bytes.

## Shard manifest

![The 64-byte header of a shard manifest: magic, protocol version, message type 0x40, flags, the announcer's address and instance, epoch, time to live, announce interval, shard bits, role, three counts, a checksum and a generation ID, followed by the groups, sources, successor and domains sections](figures/brc-139-manifest.svg)

Taught in [Chapter 5, *Block, subtree, header, manifest and bundle frames*](05-block-and-control-frames.md), section 5.10 (Figure 5-12). Defined by BRC-139.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Network magic | 0xE3E1F3E8 |
| 4 | 2 | Proto |  |
| 6 | 1 | Msg 0x40 |  |
| 7 | 1 | Flags |  |
| 8 | 16 | SrcIPv6 | the announcer's address |
| 24 | 4 | InstanceID |  |
| 28 | 4 | Epoch | Unix seconds |
| 32 | 2 | TTL |  |
| 34 | 2 | Interval |  |
| 36 | 1 | Bits |  |
| 37 | 1 | Role |  |
| 38 | 2 | GroupCount |  |
| 40 | 2 | BitmapBytes |  |
| 42 | 2 | SourceCount |  |
| 44 | 4 | ManifestCRC | CRC32c |
| 48 | 16 | GenerationID | changes when the shard bits change |
| 64 | varies | Groups | 2 x N bytes (list) or M bytes (bitmap); the shard groups joined |
| +0 | varies | Sources | 16 x K bytes; publisher source addresses, for (S,G) joins |
| +0 | varies | Successor, then domains | 24 bytes when present; domains follow; a pending change of shard bits; object planes |

Fixed part: 64 bytes.

## Shard manifest flags, byte 7

![The eight flag bits of a shard manifest, most significant first: DomainsValid, SuccessorValid, PilotOnly, SourcesValid, SourceModeSSM, Shutdown, Authoritative, GroupsValid](figures/brc-139-flags.svg)

Taught in [Chapter 5, *Block, subtree, header, manifest and bundle frames*](05-block-and-control-frames.md), section 5.10 (Figure 5-13). Defined by BRC-139.

| Offset | Size (bits) | Field | Note |
|---|---|---|---|
| bit 7 | 1 | DomainsValid |  |
| bit 6 | 1 | SuccessorValid |  |
| bit 5 | 1 | PilotOnly |  |
| bit 4 | 1 | SourcesValid |  |
| bit 3 | 1 | SourceModeSSM |  |
| bit 2 | 1 | Shutdown |  |
| bit 1 | 1 | Authoritative |  |
| bit 0 | 1 | GroupsValid |  |

## Shard manifest successor block

![The 24-byte successor block of a shard manifest: the next generation ID, the next shard bits, flags, two reserved bytes and the epoch at which the change takes effect](figures/brc-139-successor.svg)

Taught in [Chapter 5, *Block, subtree, header, manifest and bundle frames*](05-block-and-control-frames.md), section 5.10 (Figure 5-14). Defined by BRC-139.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 16 | SuccessorGenerationID | the generation that takes over |
| 16 | 1 | Bits |  |
| 17 | 1 | Flags |  |
| 18 | 2 | Rsv |  |
| 20 | 4 | TransitionEpoch | Unix seconds |

Fixed part: 24 bytes.

## Bundle frame

![The 66-byte header of a bundle frame: magic, protocol version, frame version 0x08, flags, the shared subtree ID, flow fields, the group index and shard bits the bundle was built for, a member count and the length of the member section](figures/brc-142-bundle.svg)

Taught in [Chapter 5, *Block, subtree, header, manifest and bundle frames*](05-block-and-control-frames.md), section 5.11 (Figure 5-15). Defined by BRC-142.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Network magic | 0xE3E1F3E8 |
| 4 | 2 | Proto |  |
| 6 | 1 | Ver 0x08 |  |
| 7 | 1 | Flg |  |
| 8 | 32 | Subtree ID | shared by every member |
| 40 | 8 | HashKey | flow |
| 48 | 8 | SeqNum | one per bundle |
| 56 | 2 | GroupIdx |  |
| 58 | 1 | Bits |  |
| 59 | 1 | Rsv |  |
| 60 | 2 | TxCount |  |
| 62 | 4 | Payload length |  |
| 66 | varies | Member section | payload length bytes; TxCount members |

Fixed part: 66 bytes.

## Bundle member

![One member of a bundle: a 2-byte transaction length, a 32-byte transaction ID that is present only when the bundle's TxIDsPresent flag is set, and the transaction](figures/brc-142-member.svg)

Taught in [Chapter 5, *Block, subtree, header, manifest and bundle frames*](05-block-and-control-frames.md), section 5.11 (Figure 5-16). Defined by BRC-142.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 2 | TxLen |  |
| 2 | 32 | TxID (only when the TxIDsPresent flag is set) |  |
| 34 | varies | Transaction | TxLen bytes; raw or Extended Format |

Fixed part: 34 bytes.

## BEEF object frame

![The 92-byte header of a BEEF object frame: network magic, protocol version, frame version 0x09, the deliver count, the content ID, the per-flow hash key and sequence number, the topic ID and the payload length, followed by a submission record or a bare BEEF object](figures/brc-149-object-frame.svg)

Taught in [Chapter 6, *The object plane, gaps and repair*](06-object-plane-and-repair.md), section 6.2 (Figure 6-2). Defined by BRC-149.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Network magic | 0xE3E1F3E8 |
| 4 | 2 | Proto |  |
| 6 | 1 | 0x09 |  |
| 7 | 1 | DeliverCount |  |
| 8 | 32 | ContentID | SHA-256d of the payload |
| 40 | 8 | HashKey | flow |
| 48 | 8 | SeqNum | gap detection |
| 56 | 32 | TopicID | SHA-256 of the first topic name; picks the group |
| 88 | 4 | Payload length |  |
| 92 | varies | Payload | payload length bytes; a submission record, or a bare BEEF object |

Fixed part: 92 bytes.

## Submission record

![The submission record: a 2-byte tag 0xBEEF, a record version, a topic count, the topic names each with a 1-byte length, a 4-byte object length and the BEEF object](figures/brc-149-submission-record.svg)

Taught in [Chapter 6, *The object plane, gaps and repair*](06-object-plane-and-repair.md), section 6.3 (Figure 6-3). Defined by BRC-149.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 2 | 0xBEEF |  |
| 2 | 1 | Ver |  |
| 3 | 1 | Topics |  |
| 4 | varies | Topic names | TopicCount entries; each: 1-byte length (1 to 64), then the name in UTF-8 |
| +0 | 4 | ObjectLen |  |
| +4 | varies | Object | ObjectLen bytes; the BEEF object, starting with its version word |

Fixed part: 8 bytes.

## Delivery record

![The delivery record an edge writes to a subscriber's stream: the 32-byte TopicID that matched, a 4-byte payload length and the frame payload unchanged](figures/brc-149-delivery-record.svg)

Taught in [Chapter 6, *The object plane, gaps and repair*](06-object-plane-and-repair.md), section 6.3 (Figure 6-4). Defined by BRC-149.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 32 | TopicID | the elected topic that matched |
| 32 | 4 | PayloadLen |  |
| 36 | varies | Payload | PayloadLen bytes; the frame payload, unchanged |

Fixed part: 36 bytes.

## ADVERT, the repair beacon

![The 56-byte ADVERT beacon: magic, protocol version, message type 0x20, scope, the 16-byte address and 2-byte port that take NACKs, tier, preference, beacon interval, flags, instance ID and 20 reserved bytes](figures/brc-126-advert.svg)

Taught in [Chapter 6, *The object plane, gaps and repair*](06-object-plane-and-repair.md), section 6.7 (Figure 6-7). Defined by BRC-126.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Network magic | 0xE3E1F3E8 |
| 4 | 2 | Proto |  |
| 6 | 1 | Type |  |
| 7 | 1 | Scope |  |
| 8 | 16 | NACKAddr | where to send a NACK |
| 24 | 2 | Port |  |
| 26 | 1 | Tier |  |
| 27 | 1 | Pref |  |
| 28 | 2 | Interval |  |
| 30 | 2 | Flags |  |
| 32 | 4 | InstanceID |  |
| 36 | 4 | Reserved |  |
| 40 | 16 | Reserved |  |

Fixed part: 56 bytes.

## ADVERT flags, bytes 30 and 31

![The sixteen flag bits of an ADVERT, most significant first: eleven reserved bits, then MulticastRetransmit, UnicastRetransmit, Draining, HasParent and one reserved bit](figures/brc-126-advert-flags.svg)

Taught in [Chapter 6, *The object plane, gaps and repair*](06-object-plane-and-repair.md), section 6.7 (Figure 6-8). Defined by BRC-126.

| Offset | Size (bits) | Field | Note |
|---|---|---|---|
| bits 15 to 5 | 11 | Reserved |  |
| bit 4 | 1 | Multicast |  |
| bit 3 | 1 | Unicast |  |
| bit 2 | 1 | Draining |  |
| bit 1 | 1 | Parent |  |
| bit 0 | 1 | Rsv |  |

## NACK, the repair request

![The 64-byte NACK: magic, protocol version, message type 0x10, flags, the flow's hash key, the first and last missing sequence numbers and a 32-byte subtree ID that is zero on the object plane](figures/brc-126-nack.svg)

Taught in [Chapter 6, *The object plane, gaps and repair*](06-object-plane-and-repair.md), section 6.7 (Figure 6-9). Defined by BRC-126.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Network magic | 0xE3E1F3E8 |
| 4 | 2 | Proto |  |
| 6 | 1 | Type |  |
| 7 | 1 | Flags |  |
| 8 | 8 | HashKey | the flow |
| 16 | 8 | StartSeq | first missing |
| 24 | 8 | EndSeq | last missing |
| 32 | 32 | SubtreeID | informational; zeros on the object plane |

Fixed part: 64 bytes.

## MISS, ACK and THROTTLED, the repair answers

![The 16-byte answer to a NACK: magic, protocol version, a message type of 0x11 MISS, 0x12 ACK or 0x13 THROTTLED, a flags byte whose meaning depends on the type, and a sequence number](figures/brc-126-response.svg)

Taught in [Chapter 6, *The object plane, gaps and repair*](06-object-plane-and-repair.md), section 6.7 (Figure 6-10). Defined by BRC-126.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Network magic | 0xE3E1F3E8 |
| 4 | 2 | Proto |  |
| 6 | 1 | Type |  |
| 7 | 1 | Flags |  |
| 8 | 8 | SeqNum | the frame answered for; 0 in a MISS |

Fixed part: 16 bytes.

## Interest message header

![The 40-byte header that starts every topic interest message: magic, protocol version, message type, flags, wire version, hops, result, a reserved byte, count, two reserved bytes, the sender ID, the token and the sequence number](figures/brc-223-header.svg)

Taught in [Chapter 7, *Topic interest*](07-topic-interest.md), section 7.3 (Figure 7-2). Defined by BRC-223.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Network magic | 0xE3E1F3E8 |
| 4 | 2 | Proto |  |
| 6 | 1 | Type |  |
| 7 | 1 | Flags |  |
| 8 | 1 | Version |  |
| 9 | 1 | Hops |  |
| 10 | 1 | Result |  |
| 11 | 1 | Rsv |  |
| 12 | 2 | Count |  |
| 14 | 2 | Rsv |  |
| 16 | 8 | SenderID | one sender at its address |
| 24 | 8 | Token | issued by the receiver |
| 32 | 8 | Seq | never 0 |

Fixed part: 40 bytes.

## ANNOUNCE record

![One record of an ANNOUNCE: the 32-byte TopicID, a 4-byte lifetime in seconds, a 2-byte extension length and the record's extensions](figures/brc-223-record.svg)

Taught in [Chapter 7, *Topic interest*](07-topic-interest.md), section 7.4 (Figure 7-3). Defined by BRC-223.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 32 | TopicID | SHA-256 of the topic name |
| 32 | 4 | Lifetime | seconds |
| 36 | 2 | ExtLen |  |
| 38 | varies | Extensions | ExtLen bytes; for this record only |

Fixed part: 38 bytes.

## DIGEST body

![The 48 bytes after the header of a DIGEST: an 8-byte Since sequence number, a 4-byte set count, 4 reserved bytes and the 32-byte set digest, followed in version 1 by the message extension area](figures/brc-223-digest.svg)

Taught in [Chapter 7, *Topic interest*](07-topic-interest.md), section 7.4 (Figure 7-4). Defined by BRC-223.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 40 | 8 | Since | 0: the whole set |
| 48 | 4 | SetCount |  |
| 52 | 4 | Reserved |  |
| 56 | 32 | SetDigest | XOR of the TopicIDs |
| 88 | varies | Extensions | to the end of the datagram; version 1: the signature |

Fixed part: 48 bytes.

## ACK body

![The 60 bytes after the header of an ACK that carries a body: the last sequence number applied, the set count, the scope generation, the set digest and the minimum, default and maximum lifetimes, followed by 4-byte statuses and the answer's extensions](figures/brc-223-ack.svg)

Taught in [Chapter 7, *Topic interest*](07-topic-interest.md), section 7.4 (Figure 7-5). Defined by BRC-223.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 40 | 8 | LastSeq | last applied |
| 48 | 4 | SetCount |  |
| 52 | 4 | ScopeGen |  |
| 56 | 32 | SetDigest | of the topics held for this sender |
| 88 | 4 | LifetimeMin |  |
| 92 | 4 | LifetimeDefault |  |
| 96 | 4 | LifetimeMax |  |
| 100 | varies | Statuses | Count x 4 bytes; each: record index (2), status (1), reserved (1) |
| +0 | varies | Extensions | to the end of the datagram; scope, notices, assignments |

Fixed part: 60 bytes.

## Extension

![An extension: a 1-byte type whose top bit is the critical bit, a 2-byte length and the value](figures/brc-223-extension.svg)

Taught in [Chapter 7, *Topic interest*](07-topic-interest.md), section 7.8 (Figure 7-8). Defined by BRC-223.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 1 | Type |  |
| 1 | 2 | Length |  |
| 3 | varies | Value | Length bytes |

Fixed part: 3 bytes.

## Delivery address value, IPv6

![The value of a delivery extension for IPv6: kind, encoding, family, a reserved byte, a 2-byte port, the 16-byte address of the host or group, and for kind 3 only the 16-byte source of the group](figures/brc-223-delivery.svg)

Taught in [Chapter 7, *Topic interest*](07-topic-interest.md), section 7.8 (Figure 7-9). Defined by BRC-223.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 1 | Kind |  |
| 1 | 1 | Enc |  |
| 2 | 1 | Fam |  |
| 3 | 1 | Rsv |  |
| 4 | 2 | Port |  |
| 6 | 16 | Address | the host, or the group |
| 22 | 16 | Source (kind 3 only) | the group's source |

Fixed part: 38 bytes.

## Scope value

![The value of a scope extension: domain, shard bits, flags, a reserved byte, the 16-byte generation ID, a 2-byte count and the groups as a list of 16-bit indexes or a bitmap](figures/brc-223-scope.svg)

Taught in [Chapter 7, *Topic interest*](07-topic-interest.md), section 7.8 (Figure 7-10). Defined by BRC-223.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 1 | Domain |  |
| 1 | 1 | Bits |  |
| 2 | 1 | Flags |  |
| 3 | 1 | Rsv |  |
| 4 | 16 | GenerationID | the plane's generation |
| 20 | 2 | N |  |
| 22 | varies | Groups | 2N bytes as a list, or N bytes as a bitmap; nothing when the All flag is set |

Fixed part: 22 bytes.

## Signature value

![The value of the signature extension 0x87: a 4-byte version 0x42423301, the signer's 33-byte compressed public key, a verifier byte of zero meaning anyone, a 32-byte key ID chosen at random, and the DER-encoded ECDSA signature of 8 to 72 bytes](figures/brc-223-signature.svg)

Taught in [Chapter 7, *Topic interest*](07-topic-interest.md), section 7.10 (Figure 7-12). Defined by BRC-223, BRC-77.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Version | 0x42423301 |
| 4 | 33 | Signer | the interest key, compressed |
| 37 | 1 | Verifier |  |
| 38 | 32 | KeyID | random, per signature |
| 70 | varies | DER signature | 8 to 72 bytes; ECDSA over SHA-256 of every byte before the extension |

Fixed part: 70 bytes.

## Stamp locking script

![The 40-byte locking script of a stamp: a push of the 33-byte derived key, OP_CHECKSIG, a push of the 3-byte profile tag, OP_DROP](figures/a-stamp-script.svg)

Taught in [Chapter 8, *Postage*](08-postage.md), section 8.4 (Figure 8-3). Defined by Internet Postage.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 1 | 0x21 |  |
| 1 | 33 | Key | derived from the minter's identity |
| 34 | 1 | OP_CHECKSIG |  |
| 35 | 1 | 0x03 |  |
| 36 | 3 | Tag | 746902 |
| 39 | 1 | OP_DROP |  |

Fixed part: 40 bytes.

## Carrier transaction

![A carrier: version, one input that spends a stamp of the sheet with a single signature and sequence 0, one output holding the record with the stamp's whole value, and the lock time 4102444800](figures/a-carrier.svg)

Taught in [Chapter 8, *Postage*](08-postage.md), section 8.5 (Figure 8-4). Defined by Internet Postage.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Version |  |
| 4 | 1 | In |  |
| 5 | 32 | Sheet txid | the sheet, as hashed |
| 37 | 4 | Output index | which stamp |
| 41 | 1 | Len |  |
| 42 | varies | Unlocking script | one push: a DER signature and the byte 0x41, 71 to 73 bytes; signs the whole carrier |
| +0 | 4 | Sequence | 0 |
| +4 | 1 | Out |  |
| +5 | 8 | Value | the stamp's value |
| +13 | 1 | Len |  |
| +14 | varies | Record locking script | key, payload, signature; figure 8-5 |
| +0 | 4 | Lock time | 4102444800 |

## Record locking script (interest profile)

![The record's locking script for the interest profile: a push of the 33-byte record key, OP_CHECKSIG, a push of the 122-byte payload, a push of the DER signature over the payload's SHA-256, OP_2DROP](figures/a-record-script.svg)

Taught in [Chapter 8, *Postage*](08-postage.md), section 8.5 (Figure 8-5). Defined by Internet Postage.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 1 | 0x21 |  |
| 1 | 33 | Record key | derived, counterparty anyone |
| 34 | 1 | OP_CHECKSIG |  |
| 35 | 2 | PUSHDATA1 122 |  |
| 37 | varies | Payload | 122 bytes; figure 8-6 |
| +0 | 1 | Push |  |
| +1 | varies | Signature | DER, 70 to 72 bytes; by the record key over SHA-256 of the payload |
| +0 | 1 | OP_2DROP |  |

## Interest payload

![The 122-byte interest payload: magic tir and version 1, the topic, the minter's identity key, the door's key, the sheet key id and NotAfter](figures/a-interest-payload.svg)

Taught in [Chapter 8, *Postage*](08-postage.md), section 8.6 (Figure 8-6). Defined by Internet Postage.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 3 | Magic | tir |
| 3 | 1 | Ver |  |
| 4 | 32 | Topic | the TopicID the stamp buys |
| 36 | 33 | Identity | the minter's key |
| 69 | 33 | Door | the door's key |
| 102 | 16 | SheetKeyID | one per sheet |
| 118 | 4 | NotAfter | unix s |

Fixed part: 122 bytes.

## Host payload

![The 89-byte host payload: magic tih and version 1, the topic, the host's identity key, the sheet key id and NotAfter](figures/a-host-payload.svg)

Taught in [Chapter 8, *Postage*](08-postage.md), section 8.9 (Figure 8-10). Defined by Internet Postage.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 3 | Magic | tih |
| 3 | 1 | Ver |  |
| 4 | 32 | Topic | the TopicID the host wants |
| 36 | 33 | Identity | the host's key |
| 69 | 16 | SheetKeyID | one per sheet |
| 85 | 4 | NotAfter | unix s |

Fixed part: 89 bytes.

## Ownership payload

![The 73-byte ownership payload: magic tio and version 1, the sheet's txid as hashed, N and the owner's identity key](figures/a-owner-payload.svg)

Taught in [Chapter 8, *Postage*](08-postage.md), section 8.9 (Figure 8-11). Defined by Internet Postage.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 3 | Magic | tio |
| 3 | 1 | Ver |  |
| 4 | 32 | Sheet | the sheet's txid, as hashed |
| 36 | 4 | N |  |
| 40 | 33 | Identity | the owner's key |

Fixed part: 73 bytes.

## A door's terms

![The 59-byte terms value: version, the door's key, the accepted and required modes, flags, the face value floor, the period, the maximum sheet age, the largest proof object and the channel lane port](figures/a-terms.svg)

Taught in [Chapter 8, *Postage*](08-postage.md), section 8.10 (Figure 8-12). Defined by Internet Postage.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 1 | Ver |  |
| 1 | 33 | Door | the door's key |
| 34 | 1 | Accepts |  |
| 35 | 1 | Requires |  |
| 36 | 1 | Flags |  |
| 37 | 8 | Floor | satoshis |
| 45 | 4 | Period | s |
| 49 | 4 | MaxAge | blocks |
| 53 | 4 | MaxObject | bytes |
| 57 | 2 | LanePort |  |

Fixed part: 59 bytes.

## Mode bits of Accepts and Requires

![The mode byte, most significant bit first: four unassigned bits, then channel, postage, signed and open](figures/a-terms-modes.svg)

Taught in [Chapter 8, *Postage*](08-postage.md), section 8.10 (Figure 8-13). Defined by Internet Postage.

| Offset | Size (bits) | Field | Note |
|---|---|---|---|
| bits 7 to 4 | 4 | unassigned |  |
| bit 3 | 1 | Channel |  |
| bit 2 | 1 | Postage |  |
| bit 1 | 1 | Signed |  |
| bit 0 | 1 | Open |  |

## PROOF message, after the BRC-223 header

![A PROOF message after the 40-byte BRC-223 header: the object kind, three reserved bytes, the object's total length, this piece's offset, the SHA-256 of the whole object, the piece length and the piece](figures/a-proof-piece.svg)

Taught in [Chapter 8, *Postage*](08-postage.md), section 8.11 (Figure 8-15). Defined by Internet Postage.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 40 | 1 | Kind |  |
| 41 | 3 | Reserved |  |
| 44 | 4 | Total |  |
| 48 | 4 | Offset |  |
| 52 | 32 | Hash | SHA-256 of the whole object |
| 84 | 2 | PieceLen |  |
| 86 | varies | Piece | PieceLen bytes; then extensions, the signature last |

## First byte of the interface identifier

![The first byte of a certified address's interface identifier, most significant bit first: three bits of sec, three bits of Hash1, then the u and g bits, both zero](figures/c-iid-first-byte.svg)

Taught in [Chapter 9, *Certified addresses*](09-certified-addresses.md), section 9.2 (Figure 9-3). Defined by Certified Addresses.

| Offset | Size (bits) | Field | Note |
|---|---|---|---|
| bits 7 to 5 | 3 | sec | work claimed |
| bits 4 to 2 | 3 | Hash1 bits | compared |
| bit 1 | 1 | u = 0 |  |
| bit 0 | 1 | g = 0 |  |

## Registration output

![The registration's locking script: the registration key and OP_CHECKSIG, then pushes of the tag, the identity hash, the modifier root, the /64 prefix and the field signature, then OP_2DROP OP_2DROP OP_DROP](figures/c-registration-output.svg)

Taught in [Chapter 9, *Certified addresses*](09-certified-addresses.md), section 9.4 (Figure 9-5). Defined by Certified Addresses.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 1 | 0x21 |  |
| 1 | 33 | Registration key | derived from the identity key |
| 34 | 1 | OP_CHECKSIG |  |
| 35 | 1 | 0x03 |  |
| 36 | 3 | Tag | 636101 |
| 39 | 1 | 0x20 |  |
| 40 | 32 | Identity hash | SHA-256 of the identity key |
| 72 | 1 | 0x20 |  |
| 73 | 32 | Modifier root | commits to 1 to 32 modifiers |
| 105 | 1 | 0x08 |  |
| 106 | 8 | Prefix | the /64 |
| 114 | 1 | Push |  |
| 115 | varies | Field signature | DER, up to 72 bytes; by the registration key over SHA-256 of fields 1 to 4 |
| +0 | 3 | Drops | 6d 6d 75 |

## What the acceptance signs

![The 40-byte message the registration key signs to accept an outpoint: caa and 0x01, the registration's txid as hashed, and the output index little-endian](figures/c-acceptance-message.svg)

Taught in [Chapter 9, *Certified addresses*](09-certified-addresses.md), section 9.4 (Figure 9-6). Defined by Certified Addresses.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Magic | caa 0x01 |
| 4 | 32 | Txid | of the registering transaction, as hashed |
| 36 | 4 | Index | LE |

Fixed part: 40 bytes.

## Certificate

![The certificate: magic, modifier, identity key, prefix, collision count, the 80-byte block header, the registering transaction, its Merkle path, the modifier's index, count and audit path, and the acceptance](figures/c-certificate.svg)

Taught in [Chapter 9, *Certified addresses*](09-certified-addresses.md), section 9.5 (Figure 9-7). Defined by Certified Addresses.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Magic | cac 0x02 |
| 4 | 16 | Modifier | 16 random bytes |
| 20 | 33 | Identity key | compressed |
| 53 | 8 | Prefix | the /64 |
| 61 | 1 | CC |  |
| 62 | 80 | Block header | of the block that mined the registration |
| 142 | varies | Registering transaction | VarInt length, then the raw transaction |
| +0 | varies | Transaction proof | VarInt length, then the Merkle path (BRC-74) |
| +0 | 1 | Index |  |
| +1 | 1 | Count |  |
| +2 | 1 | Path length |  |
| +3 | varies | Modifier path | 0 to 5 hashes of 32 bytes |
| +0 | 1 | Len |  |
| +1 | varies | Acceptance | DER signature, 8 to 72 bytes; the registration key accepts this outpoint |

## The batch record

![The ten keys of a batch record: magic, publisher, network, seq, sheet key, payload type, suite, key reference, body and created](figures/e-batch-record.svg)

Taught in [Chapter 10, *IP over BEEF*](10-ip-over-beef.md), section 10.4 (Figure 10-2). Defined by document E 3.2. Deterministic CBOR map, unsigned integer keys; any other encoding of the same value is refused; at most 1 MiB.

| Key | Field | Type | Rule |
|---|---|---|---|
| 0 | magic | bytes 4 | gwr 0x02; another version is refused, not passed over |
| 1 | publisher | bytes 33 | the sending gateway's identity key, in its one canonical encoding |
| 2 | network | bytes 32 | the network's TopicID: SHA-256 of the data topic's name |
| 3 | seq | uint | 1 or more; never repeats for a publisher and network in one run. The nonce of the seal, and nothing else |
| 4 | sheet key | bytes 16 | what the stamp's key is derived from |
| 5 | payload type | uint 0 to 255 | 1 packets, 2 key offer, 3 handover, 4 probe, 5 hop carrier; 0 refused |
| 6 | suite | uint 0 to 255 | 0 not sealed, 1 one-time keys (link), 2 period key (topic) |
| 7 | key reference | bytes 0 to 64 | 49 bytes under suite 1, 20 under suite 2, empty under suite 0 |
| 8 | body | bytes 1+ | the payload: sealed under suites 1 and 2 |
| 9 | created | uint | publisher clock, Unix microseconds; advisory, except on the first offer of a stream |
| 10 | probe interval (optional) | uint, ms | on an offer's record only; a reader may ignore it |
| 11-63 | (later fields) (optional) | any | kept, written back, ignored by a reader that does not know them |
| 64+ | (later fields) (optional) | any | a reader that does not know one refuses the record |

## Associated data of a sealed body (suite 1)

![The 120 bytes bound to a sealed body under suite 1: the record magic, the publisher, the network, the payload type, the suite and the 49-byte key reference](figures/e-seal-aad.svg)

Taught in [Chapter 10, *IP over BEEF*](10-ip-over-beef.md), section 10.6 (Figure 10-4). Defined by document E 3.6.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Magic | gwr 0x02 |
| 4 | 33 | Publisher |  |
| 37 | 32 | Network | TopicID |
| 69 | 1 | PT |  |
| 70 | 1 | Suite |  |
| 71 | 33 | Sender one-time key | key reference, part 1 |
| 104 | 16 | Offer reference | key reference, part 2 |

Fixed part: 120 bytes.

## Key offer body

![The 87-byte body of a key offer: a version byte, a fresh one-time public key, the identity key of the one gateway it is made out to, the reference of the peer one-time key it answers, and the time it ends](figures/e-offer.svg)

Taught in [Chapter 10, *IP over BEEF*](10-ip-over-beef.md), section 10.7 (Figure 10-5). Defined by document E 3.5.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 1 | Ver |  |
| 1 | 33 | One-time key | fresh; private half in memory only |
| 34 | 33 | Receiver | the one gateway it is made out to |
| 67 | 16 | Answers | reference of the peer's one-time key, or zero |
| 83 | 4 | Not after | Unix seconds |

Fixed part: 87 bytes.

## Link frame

![A link frame: a 4-byte big-endian length that counts the kind byte and the object, the kind byte, then the object](figures/e-link-frame.svg)

Taught in [Chapter 10, *IP over BEEF*](10-ip-over-beef.md), section 10.8 (Figure 10-6). Defined by document T section 2; kinds 4 and 5 by document E 3.7.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 4 | Length | kind + object |
| 4 | 1 | Kind |  |
| 5 | varies | Object | length - 1 bytes; 1 a sheet, 2 a carrier, 3 a sheet request, 4 a certificate, 5 show certificates again |

Fixed part: 5 bytes.

## Handover of a period secret

![The 57-byte body of a handover: version, the sender's run id, the period number, the 32-byte period secret and the time the period ends](figures/e-handover.svg)

Taught in [Chapter 10, *IP over BEEF*](10-ip-over-beef.md), section 10.8 (Figure 10-8). Defined by document E 3.9.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 1 | Ver |  |
| 1 | 16 | Run id | one run of the sender |
| 17 | 4 | Period | 1 or more |
| 21 | 32 | Secret | the period's secret |
| 53 | 4 | Not after | Unix seconds |

Fixed part: 57 bytes.

## The static file: envelope and table

![A static file is a signed envelope of five keys around a table of seven keys](figures/e-static-file.svg)

Taught in [Chapter 10, *IP over BEEF*](10-ip-over-beef.md), section 10.9 (Figure 10-9). Defined by document E 3.8. Deterministic CBOR map, unsigned integer keys; any other encoding of the same value is refused; at most 1 MiB; nesting at most 16.

| Key | Field | Type | Rule |
|---|---|---|---|
| | **Envelope (the same envelope carries every record of chapter 12)** | | |
| 0 | magic | bytes 4 | gwf 0x01 |
| 1 | kind | uint | 1 a table; 2 to 6 single records |
| 2 | body | bytes 1+ | the table below, encoded |
| 3 | signer | bytes 33 | the owner's identity key |
| 4 | signature | DER, 8 to 72 bytes | by the signer's "grants" child key, over SHA-256 of magic, kind (2 bytes) and body |
| | **Table (envelope kind 1)** | | |
| 0 | magic | bytes 4 | gwt 0x01 |
| 1 | network | bytes 32 | the TopicID |
| 2 | sequence | uint | 1 or more; a gateway refuses one below the highest it took |
| 3 | issued | uint | Unix seconds; no more than five minutes ahead of the clock |
| 4 | expiry | uint | Unix seconds, after issued; no slack |
| 5 | grants | list, 0 to 1,024 | member grants as nested maps, in ascending order of their encodings |
| 6 | routes | list, 0 to 1,024 | route records as nested maps, in ascending order of their encodings |

## Hop carrier

![The 110-byte header of a hop carrier: version, hop limit, the origin, destination and previous keys, the stream number and the frame kind, followed by one frame of the end-to-end link](figures/e-hop-carrier.svg)

Taught in [Chapter 10, *IP over BEEF*](10-ip-over-beef.md), section 10.12 (Figure 10-12). Defined by document E 3.10.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 1 | Ver |  |
| 1 | 1 | Hop |  |
| 2 | 33 | Origin | the gateway the stream is from |
| 35 | 33 | Destination | the gateway it is for |
| 68 | 33 | Previous | who sent it to the station now sending |
| 101 | 8 | Stream | not zero |
| 109 | 1 | Kind |  |
| 110 | varies | Object | 1 or more bytes; a sheet, a carrier, or a 32-byte sheet request: checked from headers, never opened |

Fixed part: 110 bytes.

## The contract

![The members of a channel contract grouped as identity, arrangement, pricing, settlement and enforcement](figures/d-contract.svg)

Taught in [Chapter 11, *The payment channel*](11-payment-channel.md), section 11.3 (Figure 11-2). Defined by document D 3.2. Canonical JSON, at most 32 KiB; contract_hash is SHA-256 of these bytes; an unknown key is refused.

| Key | Field | Type | Rule |
|---|---|---|---|
| version |  | integer | 3 (prepaid) or 4 (adds net settlement and block deadlines) |
| channel_id |  | hex, 32 bytes | random; names the channel |
| parties | payer, payee | keys and roles | two different identity keys |
| arrangement | mode, discipline | strings | bound or sovereign; prepay or net-settle |
| arrangement | directions | arrays | what is metered and what is billed, relative to the payee |
| arrangement | leaf_schema, subjects | string, array | what one usage record looks like, and what it is counted for |
| pricing | rate_schedule_ref | hex, 32 bytes | SHA-256 of the rate schedule: the only thing the contract says about price |
| settlement | interval_sec | integer | the period |
| settlement | lookahead_periods | integer | how far ahead the payer must be paid |
| settlement | prepay_cap_sat | integer | the most a commitment pays above its floor |
| settlement | tolerance_bp | integer | how far two meters may differ before a period is flagged |
| settlement | confirmation_depth | integer | blocks before a transaction counts |
| enforcement | lapse_action | string | throttle or drop |
| enforcement | stale / settle_blocks | integers | version 4: how long a gate holds its last state; block deadline of a net period |
| effective_from | expires_at | times | periods are counted from effective_from |

## Settlement payload

![The 104-byte record in every settlement: the tag MCH, a version byte, the contract hash, the commitment number, the usage root and the summary hash](figures/d-payload.svg)

Taught in [Chapter 11, *The payment channel*](11-payment-channel.md), section 11.7 (Figure 11-6). Defined by document D 3.10.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 3 | MCH |  |
| 3 | 1 | Ver |  |
| 4 | 32 | Contract hash | what was agreed |
| 36 | 4 | Seq | or the period |
| 40 | 32 | Usage root | Merkle root of the period's usage |
| 72 | 32 | Summary hash | the reconciled summary |

Fixed part: 104 bytes.

## Commitment token

![The 142-byte lock of output 0 of a settlement: a push of the recipient's one-time key, OP_CHECKSIG, a push of the 104-byte payload and OP_DROP](figures/d-token.svg)

Taught in [Chapter 11, *The payment channel*](11-payment-channel.md), section 11.7 (Figure 11-7). Defined by document D 3.10.

| Offset | Size (bytes) | Field | Note |
|---|---|---|---|
| 0 | 1 | Push |  |
| 1 | 33 | Recipient key | a one-time key, derived for this payment |
| 34 | 1 | CHECKSIG |  |
| 35 | 2 | PUSHDATA1 104 |  |
| 37 | 104 | Payload | the 104-byte commitment payload |
| 141 | 1 | DROP |  |

Fixed part: 142 bytes.

## Network record

![The eleven keys of a network record: magic, network, control topic, group, inner size limit, period, clear topic, prefix derivation, expiry, sequence and space](figures/f-network.svg)

Taught in [Chapter 12, *Virtual network records*](12-virtual-network-records.md), section 12.3 (Figure 12-2). Defined by document F 3.4. Deterministic CBOR map, unsigned integer keys; any other encoding of the same value is refused; envelope kind 4, signed by the owner.

| Key | Field | Type | Rule |
|---|---|---|---|
| 0 | magic | bytes 4 | gwn 0x01 |
| 1 | network | bytes 32 | the TopicID |
| 2 | control topic | text | the topic the network's records travel on; its owner is proven on chain |
| 3 | group | map | the organization record on chain that lists the members |
| 4 | inner size limit | uint | 1280 to 9000 bytes: the largest inner packet |
| 5 | period | uint, seconds | how long an offer and a topic key live; a gateway runs by 120 to 86,400 |
| 6 | clear topic | uint | 0 never, 1 allowed |
| 7 | prefix derivation | uint | 0 none, or the version of the derived prefix rule (chapter 9) |
| 8 | expiry | uint | Unix seconds |
| 9 | sequence | uint | 1 or more |
| 10 | space (optional) | list, 1 to 64 | the address space the owner declares; never a default route. Needed for an Internet border |

## Member grant

![The twelve keys of a member grant: magic, network, member, prefixes, role, evidence kind, evidence, AS number, expiry, sequence, site and the Internet mark](figures/f-grant.svg)

Taught in [Chapter 12, *Virtual network records*](12-virtual-network-records.md), section 12.4 (Figure 12-3). Defined by document F 3.2. Deterministic CBOR map, unsigned integer keys; any other encoding of the same value is refused; envelope kind 2, signed by the owner.

| Key | Field | Type | Rule |
|---|---|---|---|
| 0 | magic | bytes 4 | gwg 0x01 |
| 1 | network | bytes 32 | the data topic's TopicID |
| 2 | member | bytes 33 | the key the grant is given to |
| 3 | prefixes | list, 1 to 64 | each with a maximum length. Never a default route; never shorter than /16 (IPv6) or /8 (IPv4) |
| 4 | role | uint, 1 byte | 1 gateway, 2 border gateway |
| 5 | evidence kind | uint, 1 byte | 1 the owner's grant; 2 a binding and its RSC; 3 origin validation |
| 6 | evidence | bytes 0 to 4,096 | empty for kind 1 |
| 7 | AS number (optional) | uint 32 bits | the gateway's AS number at its site router |
| 8 | expiry | uint | Unix seconds |
| 9 | sequence | uint | 1 or more; a higher one replaces, a lower one is refused |
| 10 | site (optional) | bytes 1 to 32 | gateways whose grants name the same site are one site |
| 11 | Internet mark (optional) | uint | 1: the member's gateway is an Internet border |

## Prefix and locator

![A prefix is a map of family, address, length and, in grants and lists, a maximum length](figures/f-prefix-locator.svg)

Taught in [Chapter 12, *Virtual network records*](12-virtual-network-records.md), section 12.4 (Figure 12-4). Defined by document F 3.6. Nested CBOR maps inside a record; neither holds key 0.

| Key | Field | Type | Rule |
|---|---|---|---|
| | **Prefix** | | |
| 1 | family | uint | 1 IPv4, 2 IPv6 |
| 2 | address | bytes | only the bytes the length needs; no bit set past the length |
| 3 | length | uint | 0 to 32, or 0 to 128 |
| 4 | maximum length (optional) | uint | in grants, import and export lists; refused in a route record |
| | **Locator** | | |
| 1 | family | uint | 1 IPv4, 2 IPv6 |
| 2 | address | bytes 4 or 16 | an outer address |
| 3 | port | uint | 1 to 65535 |
| 4 | priority | uint 0 to 255 | lower first |
| 5 | weight | uint 0 to 255 | among equal priorities, chosen at random in proportion |
| 6 | transport | uint | 1 the link, over TCP |
| 7 | via (optional) | bytes 33 | route records only: the transit station the gateway is reached through |

## Route record

![The thirteen keys of a route record: magic, network, gateway, prefixes, locators, origin AS, site, preference, tags, authority, terms, expiry and sequence](figures/f-route.svg)

Taught in [Chapter 12, *Virtual network records*](12-virtual-network-records.md), section 12.5 (Figure 12-5). Defined by document F 3.3. Deterministic CBOR map, unsigned integer keys; any other encoding of the same value is refused; envelope kind 3, signed by its gateway.

| Key | Field | Type | Rule |
|---|---|---|---|
| 0 | magic | bytes 4 | gwo 0x01 |
| 1 | network | bytes 32 | the TopicID |
| 2 | gateway | bytes 33 | the gateway that signs the record and holds the prefixes |
| 3 | prefixes | list, 1 to 64 | no maximum length; each inside a prefix its grant gives |
| 4 | locators | list, 1 to 16 | outer addresses the gateway is reached at; a locator may name a transit station (via) |
| 5 | origin AS (optional) | uint 32 bits |  |
| 6 | site (optional) | bytes 1 to 32 | must equal the grant's site |
| 7 | preference | uint 32 bits | higher wins; 100 by default |
| 8 | tags | list, 0 to 32 | each 1 to 32 bytes |
| 9 | authority | list | one entry in a record that travels alone: kind 1 (the grant) or kind 4 (peering, with the peer's TopicID) |
| 10 | terms (optional) | map | admission terms and a channel endpoint |
| 11 | expiry | uint | Unix seconds |
| 12 | sequence | uint | 1 or more |

## Transit record

![The eleven keys of a transit record: magic, topic, station, locators, relations, terms, AS number, evidence kind, evidence, expiry and sequence](figures/f-transit.svg)

Taught in [Chapter 12, *Virtual network records*](12-virtual-network-records.md), section 12.5 (Figure 12-6). Defined by document F 3.10. Deterministic CBOR map, unsigned integer keys; any other encoding of the same value is refused; envelope kind 6, signed by its station.

| Key | Field | Type | Rule |
|---|---|---|---|
| 0 | magic | bytes 4 | gws 0x01 |
| 1 | topic | bytes 32 | the transit operator's own topic |
| 2 | station | bytes 33 | the station's key |
| 3 | locators | list, 1 to 16 | where the station is reached; no via key |
| 4 | relations | list, 1 to 8 | 1 customer (carries a neighbor's traffic onward, for pay), 2 peer |
| 5 | terms | map | admission terms and a channel endpoint |
| 6 | AS number (optional) | uint 32 bits |  |
| 7 | evidence kind (optional) | uint | with an AS number only, and then required: 2 or 3 |
| 8 | evidence (optional) | bytes 1 to 4,096 | with an AS number only |
| 9 | expiry | uint | Unix seconds |
| 10 | sequence | uint | 1 or more |

## Peering record

![The eight keys of a peering record: magic, network, peer, import list, borders, expiry, sequence and export list](figures/f-peering.svg)

Taught in [Chapter 12, *Virtual network records*](12-virtual-network-records.md), section 12.8 (Figure 12-9). Defined by document F 3.5. Deterministic CBOR map, unsigned integer keys; any other encoding of the same value is refused; envelope kind 5, signed by the owner.

| Key | Field | Type | Rule |
|---|---|---|---|
| 0 | magic | bytes 4 | gwp 0x01 |
| 1 | network | bytes 32 | the signer's network |
| 2 | peer | bytes 32 | the other network |
| 3 | import | list, 1 to 64 | prefixes of the peer this network accepts as sources, each with a maximum length |
| 4 | borders | list, 1 to 16 | the gateway keys allowed to carry between the two |
| 5 | expiry | uint | Unix seconds |
| 6 | sequence | uint | 1 or more |
| 7 | export (optional) | list, 1 to 64 | prefixes of this network opened to the peer. Absent opens nothing |
