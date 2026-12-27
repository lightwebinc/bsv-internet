#!/usr/bin/env python3
"""Writes the five drafts as files ready for the BRCs repository.

    python3 tools/brc-export.py --out DIR \
        --number A=277 --number C=278 --number E=279 --number D=281 --number F=282 \
        [--dir A=transactions] [--upstream PATH] [--vectors-url URL]

For each draft it writes DIR/<category>/NNNN.md with the title numbered,
the status note removed, every reference to another draft of the set
turned into its BRC number and a relative link, and links to the vector
notes pointed at --vectors-url. It writes DIR/INDEX-LINES.md with the lines
to add to the root README, each category README and SUMMARY.md.

Then it checks what it wrote and exits 1 if anything is wrong: a relative
link that leads nowhere, a reference that is private to the drafting
repository, an address outside the documentation ranges, an em dash, or a
number still to be assigned. With --upstream (a checkout of the BRCs
repository) it also refuses a number already in use there, checks links to
other BRCs against that tree, and links the first mention of each BRC.

docs/filing.md says how the numbers and categories are chosen.
"""
import argparse
import ipaddress
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(HERE, "..", "docs")

# letter: (source file, default category upstream)
SET = {
    "A": ("brc-tbd-internet-postage.md", "transactions"),
    "T": ("brc-tbd-beef-over-ip.md", "peer-to-peer"),
    "C": ("brc-tbd-certified-addresses.md", "peer-to-peer"),
    "E": ("brc-tbd-ip-over-beef.md", "transactions"),
    "D": ("brc-tbd-payment-channel.md", "payments"),
    "F": ("brc-tbd-virtual-networks.md", "overlays"),
}
CATEGORIES = ("apps", "wallet", "transactions", "scripts", "tokens", "overlays", "payments",
              "peer-to-peer", "key-derivation", "outpoints", "opinions", "state-machines")
SUMMARY_HEADING = {"transactions": "Transactions", "peer-to-peer": "Peer-to-Peer", "payments": "Payments",
                   "overlays": "Overlays"}
DEFAULT_VECTORS = "https://github.com/lightwebinc/bsv-internet/blob/main/docs/vectors.md"

# What must not reach a public file. Names of the first implementations may
# appear; links to repositories that are not public may not.
PRIVATE = [
    (r"brc-tbd|BRC-TBD|\bTBD\b", "a number or a file name still to be assigned"),
    (r"DESIGN\.md|docs/guide|guide/\d\d-", "a file of the drafting repository"),
    (r"1bsv-ops|SyncWork|/home/|/var/tmp", "a private repository or path"),
    (r"github\.com/lightwebinc/(bgateway|bflow)\b", "a link to a repository that is not public"),
    (r"\b[RLO]\d{2,3}\b(?!\.)", "a tracker, lane or question id"),
    (r"\b(lab-\d+|aax|gha-lax)\b", "a host name"),
    (r"usage-v1", "the commercial leaf schema"),
    (r"\u2014", "an em dash"),
    (r"Status:\*\* draft, unpublished", "the drafting status note"),
    (r"of this repository|this repository\b", "a reference to the drafting repository"),
    (r"\b[Dd]ocuments? [ACDEFT]\b", "a draft letter that was not turned into a BRC number"),
]
DOC_NETS = [ipaddress.ip_network(n) for n in (
    "192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24", "0.0.0.0/8", "2001:db8::/32", "3fff::/20",
    "fc00::/7", "fe80::/10", "ff00::/8", "::/127", "::ffff:192.0.2.0/120",
    # special-purpose ranges a specification may name (IANA registry), never anyone's host
    "2001:20::/28", "2002::/16", "64:ff9b::/96", "100::/64")]


def fail(msg):
    print("brc-export: " + msg, file=sys.stderr)
    sys.exit(2)


def outside_code(text, fn):
    """Applies fn to the text outside code fences and inline code."""
    out, fence = [], False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            fence = not fence
            out.append(line)
            continue
        if fence:
            out.append(line)
            continue
        parts = line.split("`")
        for i in range(0, len(parts), 2):
            parts[i] = fn(parts[i])
        out.append("`".join(parts))
    return "\n".join(out)


def rel(from_dir, to_dir, number):
    name = "%04d.md" % number
    return "./" + name if from_dir == to_dir else "../%s/%s" % (to_dir, name)


def upstream_map(root):
    """BRC number to path, from a checkout of the BRCs repository."""
    found = {}
    for cat in CATEGORIES:
        d = os.path.join(root, cat)
        if not os.path.isdir(d):
            continue
        for f in os.listdir(d):
            if re.fullmatch(r"\d{4}\.md", f):
                found[int(f[:4])] = "%s/%s" % (cat, f)
    return found


def convert(letter, text, numbers, dirs, vectors_url, known):
    here = dirs[letter]
    by_file = {SET[k][0]: k for k in SET}

    m = re.match(r"# BRC-TBD: (.+)\n", text)
    if not m:
        fail("%s: the first line is not '# BRC-TBD: <title>'" % SET[letter][0])
    title = m.group(1).strip()
    text = "# BRC-%d: %s\n" % (numbers[letter], title) + text[m.end():]
    # the drafting status note, a blockquote between the author and the abstract
    text, n = re.subn(r"\n> \*\*Status:\*\*[^\n]*\n(?:>[^\n]*\n)*", "\n", text, count=1)
    if n != 1:
        fail("%s: no status note to remove" % SET[letter][0])
    text = re.sub(r"\n{3,}## Abstract", "\n\n## Abstract", text, count=1)

    def brc(k):
        return "BRC-%d" % numbers[k]

    def link(k):
        return "[%s](%s)" % (brc(k), rel(here, dirs[k], numbers[k]))

    # links to another draft of the set, whatever their text
    def sibling(mm):
        k = by_file[mm.group(2)]
        label = mm.group(1)
        if re.fullmatch(r"[Dd]ocument [ACDEFT]", label) or label == mm.group(2):
            label = brc(k)
        return "[%s](%s)" % (label, rel(here, dirs[k], numbers[k]))
    text = re.sub(r"\[([^\]]+)\]\((brc-tbd-[a-z-]+\.md)\)", sibling, text)
    text = re.sub(r"\[([^\]]+)\]\(vectors\.md\)",
                  lambda mm: "[%s](%s)" % ("the vector notes" if mm.group(1) == "vectors.md" else mm.group(1), vectors_url),
                  text)

    first = set()

    def prose(s):
        def many(mm):
            letters = re.findall(r"[ACDEFT]", mm.group(2))
            names = [brc(k) for k in letters]
            joined = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
            return joined
        s = re.sub(r"\b([Dd])ocuments ((?:[ACDEFT](?:, | and )?)+)(?: of this repository)?", many, s)

        def single(mm):
            k = mm.group(1)
            if k not in first and k != letter:
                first.add(k)
                return link(k)
            return brc(k)
        s = re.sub(r"(?<!\[)\b[Dd]ocument ([ACDEFT])\b(?: of this repository)?", single, s)
        return s
    text = outside_code(text, prose)
    # one line in the references of each draft
    text = re.sub(r"(?m)^- (BRC-\d+(?:, BRC-\d+)* and BRC-\d+)$", r"- \1", text)

    if known:
        linked = set()

        def others(s):
            def one(mm):
                n = int(mm.group(1))
                if n in linked or n not in known or n in numbers.values():
                    return mm.group(0)
                linked.add(n)
                cat, name = known[n].split("/")
                return "[BRC-%d](%s)" % (n, "./" + name if cat == here else "../" + known[n])
            # not inside a link's text or target
            return re.sub(r"(?<![\[\w/-])BRC-(\d+)\b(?![\]\w])(?![^\[\]]*\]\()", one, s)
        head, sep, tail = text.partition("\n## Abstract")
        text = head + sep + outside_code(tail, others)
    return title, text


def check(path, text, out, upstream, problems):
    name = os.path.relpath(path, out)
    for n, line in enumerate(text.split("\n"), 1):
        for pattern, what in PRIVATE:
            mm = re.search(pattern, line)
            if mm:
                problems.append("%s:%d: %s (%r)" % (name, n, what, mm.group(0)))
        for mm in re.finditer(r"(?<![\w.:])(\d{1,3}(?:\.\d{1,3}){3})(?:/\d+)?(?![\w.])", line):
            if re.search(r"[Ss]ections? $", line[:mm.start()]):
                continue    # a section number of four parts
            try:
                a = ipaddress.ip_address(mm.group(1))
            except ValueError:
                continue
            if not any(a in net for net in DOC_NETS if net.version == 4):
                problems.append("%s:%d: an IPv4 address outside the documentation ranges (%s)" % (name, n, a))
        for mm in re.finditer(r"(?<![\w:.])([0-9a-f]{0,4}(?::[0-9a-f]{0,4}){2,7}(?:\.\d{1,3}){0,3})(?:/\d+)?(?![\w:])", line):
            try:
                a = ipaddress.ip_address(mm.group(1))
            except ValueError:
                continue
            if a.version == 6 and not any(a in net for net in DOC_NETS if net.version == 6):
                problems.append("%s:%d: an IPv6 address outside the documentation ranges (%s)" % (name, n, a))
    for mm in re.finditer(r"\]\(([^)\s]+)\)", text):
        target = mm.group(1)
        if re.match(r"[a-z]+://|#|mailto:", target):
            continue
        target = target.split("#")[0]
        want = os.path.normpath(os.path.join(os.path.dirname(path), target))
        if os.path.exists(want):
            continue
        if upstream and os.path.exists(os.path.normpath(os.path.join(upstream, os.path.relpath(want, out)))):
            continue
        problems.append("%s: a link that leads nowhere (%s)" % (name, mm.group(1)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, help="the directory to write into; it must be empty or not exist")
    ap.add_argument("--number", action="append", default=[], metavar="LETTER=N", help="a draft's BRC number; all five")
    ap.add_argument("--dir", action="append", default=[], metavar="LETTER=CATEGORY", help="another category for a draft")
    ap.add_argument("--upstream", help="a checkout of the BRCs repository, to check numbers and links against")
    ap.add_argument("--vectors-url", default=DEFAULT_VECTORS, help="where the vector notes are public")
    a = ap.parse_args()

    numbers, dirs = {}, {k: v[1] for k, v in SET.items()}
    for item in a.number:
        k, _, v = item.partition("=")
        if k not in SET or not v.isdigit() or int(v) < 1:
            fail("--number takes LETTER=N with a letter of %s" % ", ".join(SET))
        numbers[k] = int(v)
    for item in a.dir:
        k, _, v = item.partition("=")
        if k not in SET or v not in CATEGORIES:
            fail("--dir takes LETTER=CATEGORY with a category of %s" % ", ".join(CATEGORIES))
        dirs[k] = v
    if set(numbers) != set(SET) or len(set(numbers.values())) != len(SET):
        fail("give each of %s its own number" % ", ".join(SET))
    if os.path.exists(a.out) and os.listdir(a.out):
        fail("%s is not empty" % a.out)

    known = upstream_map(a.upstream) if a.upstream else {}
    taken = sorted(n for n in numbers.values() if n in known)
    if taken:
        fail("already in use upstream: %s" % ", ".join("BRC-%d" % n for n in taken))

    written, lines = [], {"readme": [], "summary": {}, "category": {}}
    for k in sorted(SET, key=lambda x: numbers[x]):
        src = os.path.join(DOCS, SET[k][0])
        title, text = convert(k, open(src, encoding="utf-8").read(), numbers, dirs, a.vectors_url, known)
        dest = os.path.join(a.out, dirs[k], "%04d.md" % numbers[k])
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "w", encoding="utf-8") as f:
            f.write(text)
        written.append((dest, text))
        n = numbers[k]
        lines["readme"].append("%-4d | [%s](./%s/%04d.md)" % (n, title, dirs[k], n))
        lines["category"].setdefault(dirs[k], []).append("%-4d | [%s](./%04d.md)" % (n, title, n))
        lines["summary"].setdefault(dirs[k], []).append("* [%s](./%s/%04d.md)" % (title, dirs[k], n))

    index = ["# Lines to add upstream", "",
             "Root `README.md`, under Standards, in number order:", "", "```text"] + lines["readme"] + ["```", ""]
    for cat in sorted(lines["category"]):
        index += ["`%s/README.md`, at the end of its table:" % cat, "", "```text"] + lines["category"][cat] + ["```", ""]
    for cat in sorted(lines["summary"]):
        index += ["`SUMMARY.md`, at the end of the list under `## %s`:" % SUMMARY_HEADING.get(cat, cat), "", "```text"] + \
            lines["summary"][cat] + ["```", ""]
    with open(os.path.join(a.out, "INDEX-LINES.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(index))

    problems = []
    for dest, text in written:
        check(dest, text, a.out, a.upstream, problems)
    for dest, _ in written:
        print("wrote " + os.path.relpath(dest, a.out))
    print("wrote INDEX-LINES.md")
    if problems:
        print("\n%d problem(s):" % len(problems))
        for p in problems:
            print("  " + p)
        sys.exit(1)
    print("checked: no dangling link, no private reference, documentation addresses only")


if __name__ == "__main__":
    main()
