// Builds the worked examples of guide chapters 4 and 5 from the public
// vector files of the reference implementation (bcommon) and checks each
// one with the reference verifier before it is printed.
//
//	go run . <path to bcommon>/testdata/vectors
package main

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"net/netip"
	"os"
	"path/filepath"

	"github.com/bsv-blockchain/go-sdk/block"
	ec "github.com/bsv-blockchain/go-sdk/primitives/ec"
	"github.com/bsv-blockchain/go-sdk/script"
	"github.com/bsv-blockchain/go-sdk/transaction"
	"github.com/bsv-blockchain/go-sdk/wallet"
	"github.com/lightwebinc/bcommon/bca"
	"github.com/lightwebinc/bcommon/door"
	"github.com/lightwebinc/bcommon/goldentest"
	"github.com/lightwebinc/bcommon/headerwork"
	"github.com/lightwebinc/bcommon/postage"
)

func must(err error) {
	if err != nil {
		panic(err)
	}
}
func unhex(s string) []byte { b, err := hex.DecodeString(s); must(err); return b }
func dump(title string, b []byte) {
	fmt.Printf("\n### %s (%d bytes)\n", title, len(b))
	for i := 0; i < len(b); i += 16 {
		j := min(i+16, len(b))
		fmt.Printf("%04x  % x\n", i, b[i:j])
	}
}
func load(dir, name string, v any) {
	raw, err := os.ReadFile(filepath.Join(dir, name))
	must(err)
	must(json.Unmarshal(raw, v))
}

type blockRoot struct {
	Height  uint32 `json:"height"`
	RootHex string `json:"rootHex"`
}
type pcase struct {
	Name     string `json:"name"`
	Kind     string `json:"kind"`
	Step     int    `json:"step"`
	ProofHex string `json:"proofHex"`
	Code     string `json:"code"`
	Profile  string `json:"profile"`
	WantHex  string `json:"wantHex"`
	Policy   struct {
		MinValue uint64 `json:"minValue"`
		MaxAge   uint32 `json:"maxAge"`
		MinConf  uint32 `json:"minConf"`
		To       bool   `json:"to"`
		Seen     any    `json:"seen"`
		Spends   any    `json:"spends"`
	} `json:"policy"`
}
type pvec struct {
	DoorKeyHex string      `json:"doorKeyHex"`
	Originator string      `json:"originator"`
	Blocks     []blockRoot `json:"blocks"`
	Tip        uint32      `json:"tip"`
	Cases      []pcase     `json:"cases"`
	Names      []struct {
		Name      string `json:"name"`
		Valid     bool   `json:"valid"`
		SheetTxid string `json:"sheetTxid"`
		N         uint32 `json:"n"`
		TopicHex  string `json:"topicHex"`
	} `json:"names"`
}

func tracker(v *pvec) *goldentest.Tracker {
	tr := &goldentest.Tracker{Roots: map[uint32]string{}, Tip: v.Tip}
	for _, b := range v.Blocks {
		tr.Roots[b.Height] = b.RootHex
	}
	return tr
}

// split parses a stamp proof (Atomic BEEF) into its carrier and its sheet.
func split(proof []byte) (carrier, sheet *transaction.Transaction) {
	beef, subject, err := transaction.NewBeefFromAtomicBytes(proof)
	must(err)
	carrier = beef.FindTransaction(subject.String())
	sheet = beef.FindTransaction(carrier.Inputs[0].SourceTXID.String())
	return
}

func chunks(title string, s *script.Script) {
	cs, err := s.Chunks()
	must(err)
	fmt.Printf("\n%s (%d bytes): %x\n", title, len(*s), []byte(*s))
	for _, c := range cs {
		if len(c.Data) > 0 {
			fmt.Printf("  push %3d  %x\n", len(c.Data), c.Data)
		} else {
			fmt.Printf("  op   0x%02x %s\n", c.Op, script.OpCodeValues[c.Op])
		}
	}
}

func showCarrier(c, sheet *transaction.Transaction) []byte {
	dump("carrier, raw transaction", c.Bytes())
	in := c.Inputs[0]
	fmt.Printf("\nversion %d, inputs %d, outputs %d, lock time %d\n", c.Version, len(c.Inputs), len(c.Outputs), c.LockTime)
	fmt.Printf("input 0 spends %s output %d, sequence %d\n", in.SourceTXID, in.SourceTxOutIndex, in.SequenceNumber)
	chunks("unlocking script", in.UnlockingScript)
	st := sheet.Outputs[in.SourceTxOutIndex]
	fmt.Printf("\nthe stamp: sheet output %d, %d satoshis\n", in.SourceTxOutIndex, st.Satoshis)
	chunks("stamp locking script", st.LockingScript)
	fmt.Printf("\nthe record: output 0, %d satoshis (fee %d)\n", c.Outputs[0].Satoshis, st.Satoshis-c.Outputs[0].Satoshis)
	chunks("record locking script", c.Outputs[0].LockingScript)
	cs, _ := c.Outputs[0].LockingScript.Chunks()
	fmt.Printf("\ncarrier txid %s\nsheet txid   %s, %d outputs\n", c.TxID(), sheet.TxID(), len(sheet.Outputs))
	return cs[2].Data
}

func postageExamples(dir string) {
	var v pvec
	load(dir, "postage-v1.json", &v)
	dk, err := ec.PrivateKeyFromHex(v.DoorKeyHex)
	must(err)
	dw, err := wallet.NewCompletedProtoWallet(dk)
	must(err)
	ctx := context.Background()

	fmt.Println("\n## 8.A  An interest carrier (vector case \"interest: pass\")")
	for _, c := range v.Cases {
		if c.Name != "interest: pass" {
			continue
		}
		proof := unhex(c.ProofHex)
		fmt.Printf("stamp proof: %d bytes of Atomic BEEF, prefix %x\n", len(proof), proof[:4])
		car, sheet := split(proof)
		pay := showCarrier(car, sheet)
		dump("interest payload", pay)
		i, err := postage.ParseInterest(pay)
		must(err)
		fmt.Printf("\nmagic %q version %d\ntopic      %x\nidentity   %x\ndoor       %x\nsheetKeyID %x\nnotAfter   %d\n",
			pay[:3], pay[3], i.Topic, i.Identity, i.Door, i.SheetKeyID, i.NotAfter)
		ver := &postage.Verifier{Headers: tracker(&v), Policy: postage.Policy{To: postage.WalletBinder(dw, v.Originator)}}
		st, code, why := ver.Check(ctx, proof, postage.InterestProfile())
		fmt.Printf("\nreference verifier: %s %s\n", code, why)
		fmt.Printf("stamp: minter %x, value %d, sheet height %d, made out %v\n", st.Minter, st.Value, st.Height, st.MadeOut)
	}

	fmt.Println("\n## 8.B  Refusals, one per step (the general cases of the vector file)")
	for _, c := range v.Cases {
		if c.Profile != "" || c.Policy.Seen != nil || c.Policy.Spends != nil || c.Kind == "standing" {
			continue
		}
		fmt.Printf("step %2d  %-22s %s\n", c.Step, c.Code, c.Name)
	}

	fmt.Println("\n## 8.C  A host carrier (host-v1.json, case \"pass with an end\")")
	var h pvec
	load(dir, "host-v1.json", &h)
	for _, c := range h.Cases {
		if c.Name != "pass with an end" {
			continue
		}
		proof := unhex(c.ProofHex)
		car, sheet := split(proof)
		cs, _ := car.Outputs[0].LockingScript.Chunks()
		pay := cs[2].Data
		_ = sheet
		dump("host payload", pay)
		hp, err := postage.ParseHost(pay)
		must(err)
		fmt.Printf("\nmagic %q version %d\ntopic      %x\nidentity   %x\nsheetKeyID %x\nnotAfter   %d\n", pay[:3], pay[3], hp.Topic, hp.Identity, hp.SheetKeyID, hp.NotAfter)
		ver := &postage.Verifier{Headers: tracker(&h)}
		_, code, why := ver.Check(ctx, proof, postage.HostProfile())
		fmt.Printf("reference verifier, no door named: %s %s\n", code, why)
	}

	fmt.Println("\n## 8.D  A provable topic and its ownership proof (topic-v1.json)")
	var t pvec
	load(dir, "topic-v1.json", &t)
	n0 := t.Names[0]
	sum := sha256.Sum256([]byte(n0.Name))
	fmt.Printf("name    %s\nTopicID %x (SHA-256 of the name; vector says %s)\n", n0.Name, sum, n0.TopicHex)
	for _, c := range t.Cases {
		if c.Name != "pass" {
			continue
		}
		proof := unhex(c.ProofHex)
		car, _ := split(proof)
		cs, _ := car.Outputs[0].LockingScript.Chunks()
		pay := cs[2].Data
		dump("ownership payload", pay)
		o, err := postage.ParseOwner(pay)
		must(err)
		fmt.Printf("\nmagic %q version %d\nsheet (as hashed) %x\nn        %d\nidentity %x\n", pay[:3], pay[3], o.Sheet[:], o.N, o.Identity)
		ver := &postage.Verifier{Headers: tracker(&t)}
		tp, code, why := ver.ProveTopic(ctx, proof, nil)
		fmt.Printf("reference verifier: %s %s\n", code, why)
		fmt.Printf("topic %s\nid    %x\nowner %x\n", tp.Name, tp.ID, tp.Owner)
	}

	fmt.Println("\n## 8.E  A door's terms")
	var tm door.Terms
	copy(tm.Door[:], dk.PubKey().Compressed())
	tm.Accepts = door.ModeSigned | door.ModePostage | door.ModeChannel
	tm.Requires = door.ModeSigned
	tm.Flags = door.FlagMadeOut
	tm.Floor, tm.Period, tm.MaxAge, tm.MaxObject, tm.LanePort = 1000, 3600, 144, 1<<20, 0
	b := tm.Bytes()
	dump("terms", b)
	back, err := door.ParseTerms(b)
	must(err)
	fmt.Printf("\nparsed back: accepts %04b requires %04b flags %02b floor %d period %d maxAge %d maxObject %d lanePort %d equal=%v\n",
		back.Accepts, back.Requires, back.Flags, back.Floor, back.Period, back.MaxAge, back.MaxObject, back.LanePort, back == tm)
}

type bvec struct {
	Identity    string `json:"identityHex"`
	LockHex     string `json:"lockHex"`
	LabZeroBits int    `json:"labZeroBits"`
	Blocks      []struct {
		Height    uint32 `json:"height"`
		HeaderHex string `json:"headerHex"`
	} `json:"blocks"`
	Cases []struct {
		Name    string `json:"name"`
		CertHex string `json:"certHex"`
		Address string `json:"address"`
		KeyHex  string `json:"keyHex"`
		Rule    string `json:"rule"`
		Want    string `json:"want"`
	} `json:"cases"`
	Sec []struct {
		Bits uint32 `json:"bits"`
		Sec  uint8  `json:"sec"`
	} `json:"sec"`
}

func addressExamples(dir string) {
	var v bvec
	load(dir, "bca-v1.json", &v)
	store := headerwork.NewStore()
	for _, b := range v.Blocks {
		h, err := block.NewHeaderFromBytes(unhex(b.HeaderHex))
		must(err)
		store.RegisterHeader(b.Height, h)
	}
	ctx := context.Background()
	fmt.Println("\n## 9.A  A certificate (bca-v1.json, first accepted case)")
	for _, c := range v.Cases {
		if c.Want != "VERIFIED" {
			continue
		}
		raw := unhex(c.CertHex)
		cert, err := bca.ParseCert(raw, 0)
		must(err)
		fmt.Printf("case %q, address claimed %s, rule %q\n", c.Name, c.Address, c.Rule)
		dump("certificate, first 144 bytes", raw[:144])
		fmt.Printf("\ncertificate %d bytes\nmagic      %x\nmodifier   %x\nidentity   %x\nprefix     %x\ncollision  %d\nheader     %x\n",
			len(raw), raw[:4], cert.Modifier, cert.PublicKey, cert.Prefix, cert.CollisionCount, cert.Header)
		hh := sha256.Sum256(cert.Header[:])
		hh = sha256.Sum256(hh[:])
		for i, j := 0, 31; i < j; i, j = i+1, j-1 {
			hh[i], hh[j] = hh[j], hh[i]
		}
		fmt.Printf("header hash %x, bits %x\n", hh, cert.Header[72:76])
		tx, err := transaction.NewTransactionFromBytes(cert.Tx)
		must(err)
		fmt.Printf("registering tx %d bytes, txid %s, %d outputs\n", len(cert.Tx), tx.TxID(), len(tx.Outputs))
		reg, vout, err := bca.FindRegistration(tx)
		must(err)
		_ = reg
		chunks(fmt.Sprintf("registration output %d", vout), tx.Outputs[vout].LockingScript)
		fmt.Printf("\ntx proof: height %d, %d levels\nmodifier index %d of %d, path %d hashes\nacceptance %d bytes\n",
			cert.TxProof.BlockHeight, len(cert.TxProof.Path), cert.ModifierProof.Index, cert.ModifierProof.Size, len(cert.ModifierProof.Path), len(cert.Acceptance))
		h1 := bca.Hash1(cert)
		dg := bca.Digest(cert)
		sec := bca.AddressSec(netip.MustParseAddr(c.Address))
		iid := bca.InterfaceID(h1, sec)
		addr, err := bca.Generate(cert)
		must(err)
		fmt.Printf("\nSHA-256(modifier|header|prefix|count|tx) %x\nHash1        %x\nsec          %d\ninterface id %x\naddress      %s\n", dg, h1, sec, iid, addr)
		key, err := ec.PublicKeyFromString(c.KeyHex)
		must(err)
		p := bca.Lab(bca.FromStore(store), v.LabZeroBits)
		fmt.Printf("reference verifier (test work rule, %d zero bits): err=%v\n", v.LabZeroBits, bca.Verify(ctx, netip.MustParseAddr(c.Address), key, cert, p))
		fmt.Printf("reference verifier (mainnet work rule): err=%v\n", bca.Verify(ctx, netip.MustParseAddr(c.Address), key, cert, bca.Mainnet(bca.FromStore(store))))
		// the same certificate, one bit of the address changed
		a := netip.MustParseAddr(c.Address).As16()
		a[15] ^= 1
		fmt.Printf("one bit of the address flipped (%s): err=%v\n", netip.AddrFrom16(a), bca.Verify(ctx, netip.AddrFrom16(a), key, cert, p))
		break
	}
	fmt.Println("\n## 9.B  Refusals in the vector file, by name")
	for _, c := range v.Cases {
		if c.Want != "VERIFIED" {
			fmt.Printf("%-16s %s\n", c.Want, c.Name)
		}
	}
	fmt.Println("\n## 9.C  sec from a header's compact bits")
	for _, s := range v.Sec {
		got, err := bca.Sec(s.Bits)
		must(err)
		fmt.Printf("bits %08x  sec %d (vector %d)\n", s.Bits, got, s.Sec)
	}
	fmt.Println("\n## 9.D  A derived prefix")
	name := "tm_example_network"
	id := sha256.Sum256([]byte(name))
	nw, err := bca.PrefixV1.Network(id)
	must(err)
	fmt.Printf("name %q\nTopicID %x\nnetwork %s\n", name, id, nw)
	for _, n := range []uint64{0, 1, 0x2a, 0xffff} {
		sn, err := bca.Subnet(nw, n)
		must(err)
		fmt.Printf("subnet %5d  %x  (%s/64)\n", n, sn, bca.Address(sn, [8]byte{}))
	}
}

func main() {
	if len(os.Args) != 2 {
		fmt.Fprintln(os.Stderr, "usage: go run . <bcommon>/testdata/vectors")
		os.Exit(2)
	}
	fmt.Println("# Worked examples for chapters 4 and 5")
	postageExamples(os.Args[1])
	addressExamples(os.Args[1])
}
