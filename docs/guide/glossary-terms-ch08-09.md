# Glossary terms defined in chapters 8 and 9

A working list for the glossary appendix. Each term is defined where the
chapter number says.

| Term | Chapter | Short meaning |
|---|---|---|
| Acceptance | 9 | the registration key's signature over the outpoint of its registration |
| Atomic BEEF | 8 | a BEEF object that names one transaction as its subject |
| Canonical signature | 8 | one push of a strict DER signature with a low S and the byte `0x41`, nothing after it |
| Certificate | 9 | what a registrant hands a checker to prove one certified address |
| Checker | 9 | whoever verifies a certified address: a router, a gateway, a host |
| Counterparty | 8 | the other key in a key derivation: a named key, or the public one called anyone |
| Derived key | 8 | a child of an identity key under a protocol, a key ID and a counterparty, which anyone with the same inputs recomputes |
| ERROR | 8 | no verdict: a source the check needs did not answer; never a refusal, never a pass |
| Evidence (host) | 8 | a host carrier passed upward to show that a host with coin committed wants a topic |
| Face value | 8 | the amount of a stamp's output |
| Floor | 8 | the least face value a door takes |
| Generated address (CGA) | 9 | an address whose interface identifier is a hash of a public key (RFC 3972) |
| Hash1 | 9 | the leftmost 64 bits of the hash a certified address is made from |
| Header source | 8, 9 | a station's own view of the chain's block headers, by height |
| Host stamp | 8 | an open stamp shown as evidence that a host wants a topic; it buys nothing |
| Identity (identity key) | 8, 9 | a party's long-lived public key, 33 bytes compressed |
| Interest stamp | 8 | a stamp made out to one door that buys one topic there for one period |
| Made out | 8 | derived with one door as counterparty, so only that door can check it |
| Merkle path | 8 | the sibling hashes from a transaction ID up to the Merkle root in a block header |
| Minter | 8 | the party that made a sheet |
| Modifier | 9 | 16 random bytes; each gives one address under a registration |
| Open stamp | 8 | a stamp derived with counterparty anyone, which every station can check |
| Ownership proof | 8 | a stamp proof showing that a provable topic belongs to a key |
| Period | 8 | how long one stamp holds a topic at a door |
| Profile | 8 | what makes a stamp an application's: derivations, tag, payload layout |
| PROOF | 8 | the BRC-223 wire version 1 message that carries one piece of a proof object |
| Record | 8 | a carrier's one output: a key, a payload, a signature over the payload |
| Record of stamps used | 8 | a door's memory of which carrier it took on which stamp |
| Registration | 9 | one mined output that commits a key to a /64 and a set of modifiers |
| Registration key | 9 | the child of an identity key that locks and signs a registration |
| sec | 9 | three bits of a certified address stating how much work its block carried |
| Sheet | 8 | a mined transaction whose outputs include stamps |
| Sheet object | 8 | a sheet alone with its own Merkle path, handed to a door once |
| Stamp | 8 | one output of a sheet, locked to a key its minter derives |
| Stamp proof | 8 | the carrier, its sheet and the sheet's Merkle path, as one Atomic BEEF |
| Terms | 8 | a door's 59-byte statement of what it accepts and asks |
| View of spends | 8, 9 | a source that says whether an output has been spent |
| Withdrawn | 9 | a registration whose output has been spent |
| Work rule | 9 | how many leading zero bits a header's hash must have for the sec an address claims |
