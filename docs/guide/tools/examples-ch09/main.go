// Command guidegen09 builds the worked example of chapter 9: the two
// topics of the example virtual network (its packets and its control
// records), their TopicIDs and the multicast groups those pick at the
// example site, with the reference functions of the public repositories.
//
//	GOWORK=off go run .
package main

import (
	"fmt"

	"github.com/lightwebinc/bvpc/vrec"
	"github.com/lightwebinc/shard-common/objfmt"
	"github.com/lightwebinc/shard-common/shard"
)

func main() {
	const shardBits = 4
	plane, err := shard.NewPlane(0xFF05, shard.DefaultGroupID, shardBits, 1)
	if err != nil {
		panic(err)
	}
	network := objfmt.TopicID("tm_example_network")

	rows := []struct{ unit, topic string }{
		{"bvpc control topic", vrec.CarryName(network)},
		{"virtual network (packets)", "tm_example_network"},
	}
	fmt.Printf("%-26s %-66s %-10s %-7s %s\n", "unit", "topic", "TopicID", "index", "group")
	for _, r := range rows {
		id := objfmt.TopicID(r.topic)
		gi := plane.GroupIndex(&id)
		fmt.Printf("%-26s %-66s %x   0x%04x  %s\n", r.unit, r.topic, id[:4], gi, plane.Addr(gi, 0).IP)
		if len(r.topic) > 64 {
			panic("topic name over 64 bytes: " + r.topic)
		}
	}
}
