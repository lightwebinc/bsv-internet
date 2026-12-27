# Filing the drafts as BRCs

> **Status:** a plan. Nothing has been filed. Filing makes the drafts
> public, and that is the owner's decision, one document at a time or all
> six together.

The six drafts in this directory are written in the form the
[BRCs repository](https://github.com/bsv-blockchain/BRCs) uses, so that
filing is a mechanical step: choose the numbers, run one command, copy
six files and add twelve index lines. This page says how.

## The form

Read from three recently merged proposals upstream (BRC-266, BRC-268,
BRC-270), from BRC-223 as merged, and from the upstream `README.md`
("How It Works") and `EXAMPLE.md`.

| Part | Upstream | In the drafts |
|---|---|---|
| Title | `# BRC-NNN: Title` | `# BRC-TBD: Title`; the number is set at export |
| Author | one line under the title | `Lightweb Inc.` |
| Status note | none | a blockquote under the author, removed at export |
| `## Abstract` | first section | the same |
| `## Copyright` | as BRC-223: "This BRC is licensed under the Apache License 2.0." The repository's `LICENSE`, `NOTICE` and `PATENTS` cover every file | the same sentence |
| `## Motivation` | after the abstract | the same |
| `## Specification` | numbered subsections (`### 1.`, `#### 1.1`), as BRC-266 and BRC-270; terms and key words first; security considerations inside, as BRC-223 | the same; section numbers are the ones the guide and the vector notes cite |
| `## Implementations` | after the specification | the same |
| `## Test Vectors` | after the implementations, as BRC-223 | the same |
| `## References` | last | the same |
| Links to other BRCs | relative: `./0268.md`, `../scripts/0267.md` | written at export |

## Numbers

Upstream's rule (its `AGENTS.md`, "Numbering New Proposals") is that a new
proposal takes the **lowest available** positive number: one that is not a
file on `master`, not a row of the root `README.md`, not withdrawn or once
assigned, and not claimed by an open pull request. A convenient higher
number is not allowed, and the check is repeated just before pushing and
just before merging.

Run the hunt on the day:

```sh
git clone https://github.com/bsv-blockchain/BRCs && cd BRCs

# numbers that are files, with the gaps
git ls-tree -r --name-only origin/master | grep -oE '/[0-9]{4}\.md$' | tr -d '/.md' | sort -n

# rows of the root index
grep -oE '^[0-9]+ +\|' README.md | tr -d ' |' | sort -n

# numbers once assigned to a file that is gone
git log --diff-filter=D --name-only --format= origin/master | grep -E '/[0-9]{4}\.md$' | sort -u

# numbers claimed by open pull requests: read every title and branch name
gh pr list -R bsv-blockchain/BRCs --state open --limit 200 \
  --json number,title,headRefName --jq '.[] | "\(.number)\t\(.headRefName)\t\(.title)"'
```

The result on 2026-12-27:

| Source | Numbers |
|---|---|
| Files on `master` | 1 to 270 without 146 and 236; and 300, 325, 326, 369, 370 |
| Once assigned, now gone | 146 (deleted), 236 (added, then removed); 156 is withdrawn and its file remains |
| Open pull requests | 271, 272, 273, 274, 275, 276 and 280 |
| Lowest available | **277, 278, 279, 281, 282, 283**, then 284 onward |

| Draft | Title | Category upstream | Number by the rule | A block of six in a row |
|---|---|---|---|---|
| A | Internet Postage | `transactions` | 277 | 281 |
| T | BEEF over IP | `peer-to-peer` | 278 | 282 |
| C | Certified Addresses on BSV | `peer-to-peer` | 279 | 283 |
| E | IP over BEEF | `transactions` | 281 | 284 |
| D | Payment Channel for Metered Service | `payments` | 282 | 285 |
| F | Virtual Networks | `overlays` | 283 | 286 |

The order A, T, C, E, D, F is the reading order of the set. Two choices are
shown because they differ. The rule's numbers skip 280, which an open
pull request claims. The block 281 to 286 keeps the set together and was
the plan before the rule was read; it leaves 277 to 279 unused, which the
rule forbids ("do not select a convenient higher number"). **Use the
rule's numbers** unless the maintainers agree to a block.

Why each category:

| Draft | Category | Because |
|---|---|---|
| A | `transactions` | a stamp, a carrier and a stamp proof are transaction forms, and it extends BRC-223, which is there. `payments` is the other fit |
| T | `peer-to-peer` | it moves signed objects between two stations over a link or a topic, independent of what they hold; sessions (BRC-103) are there. `transactions` is the other fit |
| C | `peer-to-peer` | it certifies an address to an identity key; identity certificates (BRC-52) and sessions (BRC-103) are there |
| E | `transactions` | it carries data in BEEF objects on the multicast network, beside BRC-124 to BRC-143 and BRC-223 |
| D | `payments` | a payment channel |
| F | `overlays` | its records live on an overlay topic and are served by a lookup service |

## One command

```sh
python3 tools/brc-export.py --out /var/tmp/brc-out \
    --number A=277 --number T=278 --number C=279 --number E=281 \
    --number D=282 --number F=283 \
    --upstream /path/to/BRCs
```

`--dir A=payments` moves a draft to another category. `--upstream` is a
checkout of upstream `master`: with it the tool refuses a number already
in use, checks every link to another BRC against that tree, and links the
first mention of each BRC a draft names. `--vectors-url` says where the
vector notes are public (below).

What it changes in each file:

| In the draft | In the output |
|---|---|
| `docs/brc-tbd-internet-postage.md` and the five others | `<category>/NNNN.md` |
| `# BRC-TBD: Title` | `# BRC-NNN: Title` |
| the status note under the author | removed |
| `[document A](brc-tbd-internet-postage.md)` and any other link to a draft of the set | `[BRC-NNN](./NNNN.md)` in the same category, `[BRC-NNN](../<category>/NNNN.md)` in another |
| "document E", "Documents A, C, D and F of this repository" | "BRC-NNN", the first mention in a file as a link |
| `[vectors.md](vectors.md)` | a link to `--vectors-url` |
| `BRC-42` and other BRCs named in the text | linked once a file, with `--upstream` |

It also writes `INDEX-LINES.md`: the row for the root `README.md` (in
number order, in the form `number | [title](./path.md)` that the upstream
short-link check reads), the row for each category `README.md`, and the
line for `SUMMARY.md` under the category's heading.

Then it checks its own output and exits 1 on any of: a relative link that
leads nowhere; a file, path or repository of the drafting side; a link to
a repository that is not public; a tracker, lane or question id; a host
name; an address outside the documentation ranges; an em dash; a number
still to be assigned.

## Where the vectors live

The drafts cite `vectors.md` and files under `vectors/`. Upstream BRCs
either hold their vectors inline (BRC-223, BRC-266) or point to a public
repository. The files here are about 230 KiB of JSON and a generator, too
large to inline, so they are cited by link.

| Choice | Effect |
|---|---|
| This repository is public when the drafts are filed (the default of the tool) | `--vectors-url` stays `https://github.com/lightwebinc/bsv-internet/blob/main/docs/vectors.md`; nothing is copied |
| The vectors move to a public repository of their own | pass its address as `--vectors-url` |

Either way the link must resolve on the day of filing. The first
implementations' own vector files are already public in bcommon and bvpc.

## Before a draft is filed

| Check | How |
|---|---|
| The owner has said this draft goes public | not a tool's decision |
| The numbers are still free | run the hunt again, just before pushing |
| The export passes | `tools/brc-export.py` exits 0 |
| No private reference | the export's check; bgateway and bflow may be named, never linked while they are not public |
| No tracker, lane or question id, no host name | the export's check |
| Documentation addresses only | the export's check |
| The vectors are public | the address given as `--vectors-url` opens without signing in |
| The vectors are current | `python3 vectors/gen.py` changes no file; `python3 vectors/check.py` passes |
| Every draft the filed one links to is filed with it | the six link to each other; file them in one pull request, or A first and each later one after what it cites |
| The index lines are added | `INDEX-LINES.md`, then `python3 scripts/brc_redirect_map.py check` in the upstream checkout |
| The pull request says what it is | upstream's template: "Proposes a new standard" |

## After filing

Rename each draft here to its number (`docs/brc-NNN-<name>.md`), replace
`BRC-TBD` in its title, and change the links in `DESIGN.md`,
`docs/README.md`, the guide and `vectors.md`. The guide's appendix D maps
the set to its BRC numbers.
