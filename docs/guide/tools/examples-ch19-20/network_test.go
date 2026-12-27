// Chapter 20's worked network, run through the bvpc command.
//
// This file is not part of a module here. It runs inside a checkout of
// bvpc (https://github.com/lightwebinc/bvpc), because it uses that
// repository's test chain and overlay hosts:
//
//	cp network_test.go <bvpc>/engine/guide_ch20_test.go
//	cd <bvpc>/engine
//	GUIDE_OUT=/tmp/ch20.txt GOWORK=off go test -count=1 -run '^TestGuideChapter20$' .
//
// It writes every command and what the command printed to GUIDE_OUT.
// Keys, overlay host addresses and topic names are made up afresh on each
// run, so the transcript replaces them with names (<gateway-a>, $X, ...).
package engine_test

import (
	"bytes"
	"context"
	"crypto/sha256"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"github.com/bsv-blockchain/go-sdk/chainhash"
	"github.com/lightwebinc/bcommon/bca"
	"github.com/lightwebinc/overlay-engine/pkg/hosttest"

	"github.com/lightwebinc/bvpc/engine"
	"github.com/lightwebinc/bvpc/internal/vcli"
	"github.com/lightwebinc/bvpc/internal/vtest"
	"github.com/lightwebinc/bvpc/vrec"
)

func TestGuideChapter20(t *testing.T) {
	outPath := os.Getenv("GUIDE_OUT")
	if outPath == "" {
		t.Skip("GUIDE_OUT is not set")
	}
	dir := t.TempDir()
	roots := map[uint32]chainhash.Hash{}
	names := []string{"owner-x", "owner-y", "gateway-a", "gateway-b", "gateway-c", "gateway-p"}
	homes := map[string]*cliHome{}
	for i, n := range names {
		homes[n] = newCLIHome(t, filepath.Join(dir, n), uint32(201+i), roots)
	}
	netX := vtest.NewNet(t, homes["owner-x"].party(t), 1, 100)
	netY := vtest.NewNet(t, homes["owner-y"].party(t), 1, 101)
	roots[netX.Height], roots[netY.Height] = *netX.Sheet.TxID(), *netY.Sheet.TxID()
	hdrs := hosttest.NewHeaders(t, 300, roots)
	proofX, proofY := filepath.Join(dir, "x.proof"), filepath.Join(dir, "y.proof")
	for path, b := range map[string][]byte{proofX: netX.Proof, proofY: netY.Proof} {
		if err := os.WriteFile(path, b, 0o600); err != nil {
			t.Fatal(err)
		}
	}
	for _, n := range names {
		h := homes[n]
		in := h.dir + ".sheet"
		if err := os.WriteFile(in, h.sheet, 0o600); err != nil {
			t.Fatal(err)
		}
		bvpc(t, 0, "sheet", "add", "-home", h.dir, "-in", in, "-headers", hdrs.URL())
	}
	host := func() *hosttest.Host {
		return hosttest.New(t, hosttest.Options{Modules: []string{engine.Name}, Headers: hdrs, Settings: map[string]string{
			"OVERLAY_TOPICS": vrec.CarryName(netX.ID) + "," + vrec.CarryName(netY.ID),
			"BVPC_NETWORKS":  netX.Topic + "=" + proofX + "," + netY.Topic + "=" + proofY, "BVPC_STATE_DIR": t.TempDir()}})
	}
	h1, h2 := host(), host()
	hosts := []string{"-host", h1.URL(), "-host", h2.URL()}
	x := append([]string{"-topic", netX.Topic, "-topic-proof", proofX, "-headers", hdrs.URL()}, hosts...)
	y := append([]string{"-topic", netY.Topic, "-topic-proof", proofY, "-headers", hdrs.URL()}, hosts...)

	// The derived prefixes of the two example names (document C, 3.6).
	derived := func(name string) string {
		p, err := bca.PrefixV1.Network(sha256.Sum256([]byte(name)))
		if err != nil {
			t.Fatal(err)
		}
		return p.String()
	}
	spaceX, spaceY := derived("tm_example_network"), derived("tm_example_peer")
	sub := func(space, hex4 string) string { // the /64 numbered hex4 of a /48
		return strings.TrimSuffix(space, "::/48") + ":" + hex4 + "::/64"
	}

	var log strings.Builder
	repl := []string{strings.Join(x, " "), "$X", strings.Join(y, " "), "$Y", netX.Topic, "<network x>", netY.Topic, "<network y>",
		proofY, "y.proof", proofX, "x.proof", h1.URL(), "https://overlay-1.example", h2.URL(), "https://overlay-2.example", dir + "/", "homes/"}
	for _, n := range names {
		repl = append(repl, homes[n].id, "<"+n+">")
	}
	repl = append(repl, fmt.Sprintf("%x", netX.ID), "<topic id of x>", fmt.Sprintf("%x", netY.ID), "<topic id of y>")
	r := strings.NewReplacer(repl...)
	run := func(want int, nw []string, args ...string) string {
		t.Helper()
		all := append(append([]string{}, args...), nw...)
		var out, errOut bytes.Buffer
		got := vcli.Run(context.Background(), all, &out, &errOut)
		shown := strings.Join(args, " ")
		if nw != nil {
			shown += " " + strings.Join(nw, " ")
		}
		fmt.Fprintf(&log, "$ bvpc %s\n%s%s", r.Replace(shown), r.Replace(out.String()), r.Replace(errOut.String()))
		if got != 0 {
			fmt.Fprintf(&log, "(exit %d)\n", got)
		}
		log.WriteString("\n")
		if got != want {
			_ = os.WriteFile(outPath, []byte(log.String()), 0o644)
			t.Fatalf("bvpc %s: exit %d, want %d\n%s%s", shown, got, want, out.String(), errOut.String())
		}
		return out.String() + errOut.String()
	}
	section := func(s string) { fmt.Fprintf(&log, "## %s\n\n", s) }
	home := func(n string) string { return homes[n].dir }
	id := func(n string) string { return homes[n].id }

	section("derived prefixes")
	fmt.Fprintf(&log, "tm_example_network -> %s\ntm_example_peer    -> %s\n\n", spaceX, spaceY)

	section("1 the network")
	run(0, x, "network", "create", "-home", home("owner-x"), "-group-hall", "example_network_hall",
		"-group-origin", strings.Repeat("ab", 36), "-group-id", strings.Repeat("cd", 16), "-space", spaceX)

	section("2 grants")
	run(0, x, "grant", "-home", home("owner-x"), "-member", id("gateway-a"), "-prefix", sub(spaceX, "a")+",64", "-as", "64512", "-site", "site-a")
	run(0, x, "grant", "-home", home("owner-x"), "-member", id("gateway-b"), "-prefix", sub(spaceX, "b")+",64", "-as", "64513", "-site", "site-b", "-internet")
	run(0, x, "grant", "-home", home("owner-x"), "-member", id("gateway-c"), "-prefix", sub(spaceX, "c")+",64", "-as", "64514", "-site", "site-c")
	run(1, x, "grant", "-home", home("gateway-a"), "-member", id("gateway-a"), "-prefix", sub(spaceX, "d")+",64")
	run(1, x, "grant", "-home", home("owner-x"), "-member", id("gateway-c"), "-prefix", "8000::/1")

	section("3 routes")
	run(0, x, "route", "publish", "-home", home("gateway-a"), "-prefix", sub(spaceX, "a"),
		"-locator", "[2001:db8:1001::a]:8750,1,10", "-locator", "[2001:db8:2001::a]:8750,2,10")
	run(0, x, "route", "publish", "-home", home("gateway-b"), "-prefix", sub(spaceX, "b"), "-prefix", "::/0",
		"-locator", "[2001:db8:1002::b]:8750,1,10", "-locator", "[2001:db8:2002::b]:8750,2,10")
	run(0, x, "route", "publish", "-home", home("gateway-c"), "-prefix", sub(spaceX, "c"), "-locator", "[2001:db8:2003::c]:8750")
	run(1, x, "route", "publish", "-home", home("gateway-c"), "-prefix", sub(spaceX, "a"), "-locator", "[2001:db8:2003::c]:8750")
	run(1, x, "route", "publish", "-home", home("gateway-c"), "-prefix", sub(spaceX, "c"), "-prefix", "::/0", "-locator", "[2001:db8:2003::c]:8750")

	section("4 peering")
	run(0, x, "grant", "-home", home("owner-x"), "-member", id("gateway-p"), "-prefix", sub(spaceX, "f")+",64", "-role", "border", "-site", "meet")
	run(0, y, "network", "create", "-home", home("owner-y"), "-group-hall", "example_peer_hall",
		"-group-origin", strings.Repeat("12", 36), "-group-id", strings.Repeat("34", 16), "-space", spaceY)
	run(0, y, "grant", "-home", home("owner-y"), "-member", id("gateway-p"), "-prefix", sub(spaceY, "f")+",64", "-role", "border", "-site", "meet")
	run(0, x, "peer", "-home", home("owner-x"), "-peer", netY.Topic, "-import", sub(spaceY, "1")+",64", "-export", sub(spaceX, "a")+",64", "-border", id("gateway-p"))
	run(0, y, "peer", "-home", home("owner-y"), "-peer", netX.Topic, "-import", sub(spaceX, "a")+",64", "-export", sub(spaceY, "1")+",64", "-border", id("gateway-p"))
	run(0, x, "route", "publish", "-home", home("gateway-p"), "-prefix", sub(spaceY, "1"), "-locator", "[2001:db8:fe::50]:8750",
		"-peer", netY.Topic, "-peer-topic-proof", proofY)
	run(0, y, "route", "publish", "-home", home("gateway-p"), "-prefix", sub(spaceX, "a"), "-locator", "[2001:db8:fe::50]:8750",
		"-peer", netX.Topic, "-peer-topic-proof", proofX)
	run(1, x, "route", "publish", "-home", home("gateway-p"), "-prefix", sub(spaceY, "2"), "-locator", "[2001:db8:fe::50]:8750",
		"-peer", netY.Topic, "-peer-topic-proof", proofY)

	section("5 the view")
	run(0, x, "show")
	run(0, x, "verify")
	run(0, y, "show")

	section("6 stock routers")
	run(0, x, "export", "assertions")

	section("7 revocation")
	run(0, x, "grant", "withdraw", "-home", home("owner-x"), "-member", id("gateway-c"))
	run(0, x, "show")
	run(0, x, "export", "assertions")

	if err := os.WriteFile(outPath, []byte(log.String()), 0o644); err != nil {
		t.Fatal(err)
	}
}
