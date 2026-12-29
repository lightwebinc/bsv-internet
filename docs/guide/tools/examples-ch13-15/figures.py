#!/usr/bin/env python3
"""Draws the table and map figures of chapters 13 to 15 and appendix D.

    python3 figures.py ../../figures

Each figure is rendered and looked at before it is kept:
rsvg-convert NAME.svg -o NAME.png
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from svg import Fig  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
STEP = 15.5


def table(name, title, desc, cols, rows, foot):
    """A table in picture form: cols is [(x, heading)], rows is
    [(box class, [heading lines], [(text class, [lines]), ...])]."""
    heights = [max(len(r[1]), *(len(c[1]) for c in r[2])) * STEP + 29 for r in rows]
    f = Fig(int(78 + sum(heights) + 5 * len(rows) + 30), title, desc)
    f.heading(title, y=36)
    for x, head in cols:
        f.text("lab", x + 10, 70, head)
    y = 78
    for (cls, head, cells), h in zip(rows, heights):
        f.rect(cls, 32, y, 896, h, 6)
        for i, line in enumerate(head):
            f.text("h", 42, y + 19 + i * 16, line)
        for (x, _), (tc, lines) in zip(cols[1:], cells):
            f.path("dash", f"M{x} {y + 4} L{x} {y + h - 4}", end=False)
            for i, line in enumerate(lines):
                f.text(tc, x + 10, y + 19 + i * STEP, line)
        y += h + 5
    f.text("lab", 32, y + 14, foot)
    f.save(os.path.join(OUT, name))


def three(name, title, desc, clear, provable, hidden):
    f = Fig(232, title, desc)
    f.heading(title, y=36)
    for i, (cls, head, lines) in enumerate((("box", "In the clear", clear), ("proof", "Provable", provable),
                                            ("seal", "Hidden", hidden))):
        x = 32 + i * 304
        f.rect(cls, x, 56, 290, 150)
        f.text("h", x + 12, 78, head)
        for j, line in enumerate(lines):
            f.text("s", x + 12, 96 + j * STEP, line)
    f.save(os.path.join(OUT, name))


def mark(f, x, y, n):
    f.raw(f'<circle class="bad" cx="{x}" cy="{y}" r="11"/>')
    f.text("rl", x, y + 4, str(n), "middle")



# --- chapter 13 ----------------------------------------------------------
table("fig-13-observer-matrix.svg", "Seven observers: what each can see, prove, and not see",
      "A table of seven observers, from the network underneath to a later reader of the chain. For each: what it "
      "can see, what it can prove from block headers alone, and what it cannot see.",
      [(32, "Observer"), (222, "Can see"), (472, "Can prove (from block headers alone)"), (718, "Cannot see or prove")],
      [("box", ["The network", "underneath: switch,", "tunnel, edge"],
        [("s", ["groups, frames, topics and interest,", "as the multicast guide sets out"]),
         ("pl", ["an object is what its frame names.", "Nothing about who sent it"]),
         ("gl", ["the body of a sealed batch"])]),
       ("proof", ["Door (checks stamps)"],
        [("s", ["the asking key, the sheet, the", "topic, the stamp used"]),
         ("pl", ["to anyone, later: key K committed", "coin in a mined sheet and signed", "for this use"]),
         ("gl", ["who K is; without a view of", "spends, whether the coin is", "still unspent"])]),
       ("box", ["Transit network", "carrying sealed", "batches"],
        [("s", ["the carrier: publisher key, network,", "sequence, sheet; sizes and timing"]),
         ("pl", ["a key with coin committed in a", "mined sheet signed this batch"]),
         ("gl", ["inner addresses, ports,", "protocols, payload; which", "hosts talk"])]),
       ("proof", ["Paid transit station"],
        [("s", ["the above, plus origin and", "destination gateways and its own", "meter"]),
         ("pl", ["the above, plus usage records both", "sides signed"]),
         ("gl", ["any inner packet. It cannot", "sign as the origin or reuse", "its stamp"])]),
       ("node", ["Border gateway"],
        [("s", ["every inner packet it passes: it", "opens the batch and signs the next"]),
         ("pl", ["which member signed the batch that", "came in; that the owner allowed", "this border"]),
         ("gl", ["who first sent a packet that", "came from the Internet"])]),
       ("seal", ["Receiving gateway"],
        [("s", ["everything: the inner packets are", "for its site"]),
         ("pl", ["sender key, that the source is", "inside the sender's live grant, the", "network"]),
         ("gl", ["which person or host stands", "behind the sending gateway"])]),
       ("box", ["A reader of the chain,", "forever"],
        [("s", ["sheets, registrations, records'", "sheets, settlements: outputs,", "amounts, heights, one-time keys,", "hashes"]),
         ("pl", ["that each existed at its height"]),
         ("gl", ["carriers (never mined by", "default), traffic, rates,", "flows, channel parties'", "identity keys"])])],
      "Amber: provable. Green: closed to this observer. Every proof ends at a key, never at a named person.")

# --- chapter 14 ----------------------------------------------------------
f = Fig(412, "Where each attack lands",
        "Site hosts send plain IPv6 to gateway A, which seals and signs batches that cross a transit station to "
        "gateway B and a border. Below: a door that checks stamps, the chain and block headers, and the network "
        "underneath. Numbered marks show where the attack of each section lands.")
f.heading("Where each attack lands", y=36)
f.text("s", 32, 58, "Numbers are the sections of this chapter: mark 3 is Section 14.3.")
f.zone(24, 76, 912, 136, "IP in sealed batches (Chapters 6 to 8)")
f.box("node", 40, 108, 130, 86, "Site hosts", ["plain IPv6", "inside the site"])
f.box("seal", 200, 108, 130, 86, "Gateway A", ["checks source,", "seals, signs"])
f.box("proof", 372, 108, 150, 86, "Transit station", ["checks stamp,", "meters"])
f.box("seal", 564, 108, 130, 86, "Gateway B", ["checks stamp,", "grant; opens"])
f.box("node", 736, 108, 184, 86, "Border", ["to a peered network or", "the Internet"])
f.arrow("line", 170, 151, 200, 151)
f.arrow("gline", 330, 151, 372, 151)
f.arrow("gline", 522, 151, 564, 151)
f.arrow("gline", 694, 151, 736, 151)
f.box("proof", 40, 240, 250, 92, "Door", ["checks a stamp before it acts on", "a request: topic interest, a", "record, a batch"])
f.box("proof", 320, 240, 300, 92, "The chain and block headers", ["every proof ends here; sheets,", "registrations and settlements are", "public and permanent"])
f.box("box", 650, 240, 278, 92, "The network underneath", ["fabric, repair, manifests, joins:", "the multicast guide"])
for x, y, n in [(105, 202, 1), (351, 128, 2), (120, 240, 3), (210, 240, 4), (410, 202, 5), (600, 202, 6),
                (660, 202, 7), (828, 202, 8), (484, 202, 9), (265, 202, 10), (400, 340, 11), (540, 340, 12),
                (789, 340, 15)]:
    mark(f, x, y, n)
f.text("lab", 32, 372, "Not on the map because they are everywhere: 14.13, traffic analysis, and 14.14, a station that drops or delays.")
f.text("lab", 32, 392, "Green: sealed. Amber: provable. Red marks: where an attacker stands.")
f.save(os.path.join(OUT, "fig-14-attack-surface.svg"))

def columns(name, title, desc, cols, foot):
    """Three columns of boxes: cols is [(label class, heading, box class, [[lines], ...])]."""
    hs = []
    for _, _, _, items in cols:
        hs.append(sum(len(i) * 15.5 + 19 + 5 for i in items))
    f = Fig(int(78 + max(hs) + 34), title, desc)
    f.heading(title, y=36)
    for k, (lc, head, bc, items) in enumerate(cols):
        x = 32 + k * 303
        f.text(lc, x + 4, 66, head)
        y = 78
        for lines in items:
            h = len(lines) * 15.5 + 19
            f.rect(bc, x, y, 290, h, 6)
            for i, line in enumerate(lines):
                f.text("s", x + 12, y + 19 + i * 15.5, line)
            y += h + 5
    f.text("lab", 32, 78 + max(hs) + 16, foot)
    f.save(os.path.join(OUT, name))



columns("fig-14-refused-bounded-open.svg", "Each attack, sorted by what the system does about it",
        "Three columns: attacks refused by a check, attacks bounded and not prevented, and attacks open today, "
        "each with the number of its section in this chapter.",
        [("gl", "REFUSED by a check", "seal",
          [["1 a source outside the sender's grant"],
           ["2 a batch, offer or handover shown again;", "a rolled-back file or record"],
           ["3 a stamp shown twice at one door; a", "stamp made out to another door"],
           ["6 a grant shorter than the floor; a", "default route without the mark"],
           ["8 a route outside a grant; a default", "route by peering; a destination imported", "from a third network"],
           ["9 a payer that pads one key to hide a", "shortfall on another"],
           ["11 a certificate or sheet whose block was", "replaced"]]),
         ("pl", "BOUNDED, not prevented", "proof",
          [["3 an open stamp shown at several doors:", "each door counts it once"],
           ["4 a flood at a door: each request needs a", "stamp; work per request is bounded"],
           ["5 a flood through a funded channel: the", "gate, read from the station's own meter"],
           ["7 a revoked member: until the lag ends"],
           ["9 meter fraud: the lower count settles;", "a flag is evidence"],
           ["10 key theft: nothing on a link; at most", "two periods on a topic"],
           ["12 a lying header source: several", "independent sources"],
           ["15 attacks on the network underneath:", "they stop delivery, never forge or open"]]),
         ("rl", "OPEN today", "bad",
          [["3 a stamp taken back right after use, at", "a door with no view of spends"],
           ["7 withdrawing a certified address from", "checkers with no view of spends"],
           ["9 a re-anchor signed twice; a net", "payment held and never mined; a payee", "whose headers lag; a lost close notice;", "more than 1,024 keys in a period"],
           ["13 traffic analysis: padding is a seam,", "not yet a rule"],
           ["14 a station in the middle that drops or", "delays"]])],
        "Numbers are sections of this chapter. An attack can sit in two columns: one part of it is refused and another is open.")

# --- chapter 15 ----------------------------------------------------------
table("fig-15-signals.svg", "A few signals per plane, saturation and errors first",
      "A table of three rows: IP over BEEF, the payment channel, and records and headers. For each: the signal "
      "that says it is working, the signals that say it is saturated or failing, and where to read them.",
      [(32, "Plane"), (182, "Is it working"), (402, "Is it saturated or failing"), (652, "Where to read it")],
      [("box", ["IP over BEEF"],
        [("s", ["batches opened against refused"]),
         ("rl", ["refusals by family; double use; no", "path"]),
         ("s", ["in_source, out_source, stale,", "double_use, out_no_path,", "transit_refused_*"])]),
       ("box", ["Payment channel"],
        [("s", ["covered against owed"]),
         ("rl", ["periods flagged; disputes; the gate", "not funded"]),
         ("s", ["the gate state per channel; flags and", "disputes (names are the", "implementation's)"])]),
       ("box", ["Records and", "headers"],
        [("s", ["records admitted against", "refused"]),
         ("rl", ["header tip age; header sources that", "disagree"]),
         ("s", ["bvpc_admitted_total, bvpc_refused_total,", "bvpc_dropped_total; the header service's",
                "tip height"])])],
      "Counter names are those of the public daemons and the specifications. Gateway counters are per network.")

# --- appendix D ----------------------------------------------------------
f = Fig(400, "The specifications, in reading order",
        "Seven steps: the multicast network underneath, then Internet Postage, BEEF over IP, certified addresses, "
        "IP over BEEF, the payment channel and virtual networks, each with its proposed number and the chapters "
        "that teach it.")
f.heading("The specifications, in reading order", y=36)
steps = [("node", "The multicast network", ["BRC-124 to 149, BRC-223", "the multicast guide"]),
         ("proof", "1 Internet Postage", ["BRC-283", "chapter 4"]),
         ("proof", "2 BEEF over IP", ["BRC-284", "chapters 6, 10 and 12"]),
         ("proof", "3 Certified addresses", ["BRC-285", "chapters 3 and 5"]),
         ("proof", "4 IP over BEEF", ["BRC-286", "chapters 6 and 12"]),
         ("proof", "5 Payment channel", ["BRC-287", "chapters 7 and 10"]),
         ("proof", "6 Virtual networks", ["BRC-288", "chapters 8 and 12"])]
for i, (cls, head, lines) in enumerate(steps):
    x, y = 32 + (i % 4) * 230, 64 + (i // 4) * 120
    f.box(cls, x, y, 206, 90, head, lines)
    if i % 4:
        f.arrow("line", x - 24, y + 45, x, y + 45)
f.path("line", "M825 154 L825 169 L135 169 L135 184")
f.text("s", 32, 304, "A network moves numbered objects and a receiver says what it wants; a sender shows it answers for what it")
f.text("s", 32, 321, "sends; carriers cross IP; an address is provably its owner's; packets ride in the same objects; carrying is")
f.text("s", 32, 338, "paid as it is metered; networks are built from those parts.")
f.text("bl", 32, 366, "Blue: published, and taught in the multicast guide.")
f.text("pl", 400, 366, "Amber: proposed, in a pull request to the BRC repository.")
f.save(os.path.join(OUT, "fig-d-reading-order.svg"))
