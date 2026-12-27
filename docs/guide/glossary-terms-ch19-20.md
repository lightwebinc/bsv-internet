# Glossary terms from chapters 19 and 20

A working list for the glossary appendix. Each term is defined where the
chapter first uses it.

| Term | Meaning | Chapter |
|---|---|---|
| Assertion file | a file of prefix and AS number pairs in the format of RFC 8416, built from grants, that a validator cache serves to a site's routers | 20 |
| Binding | a short record the owner writes naming a gateway key, an AS number and prefixes, for the holder of registry resources to sign over | 20 |
| Border grant | a grant with the border role, given to one gateway by each of two peered networks | 20 |
| CNI | Container Network Interface: the plugin that builds a Kubernetes cluster's pod network | 19 |
| DaemonSet | a Kubernetes workload that runs one pod on every selected node | 19 |
| Declared space | the address space a network record says the network uses; "outside the network" is measured against it | 20 |
| Delivery listener | a listener that joins no group and takes frames over unicast from a receiving listener | 19 |
| Derived space | a /48 of unique local addresses computed from a network's name | 20 |
| Egress cost | what a cloud bills for bytes that leave a zone, a region or the provider | 19 |
| Export list | the prefixes of its own that a network lets a peer reach; closed by default | 20 |
| Geneve | Generic Network Virtualization Encapsulation (RFC 8926): an overlay that wraps Ethernet frames in UDP, with options | 19 |
| Host networking | a pod using its node's network stack and interfaces instead of the pod network | 19 |
| Import list | the prefixes of a peer that a network accepts routes for | 20 |
| Inside segment | an interface or overlay a tenant makes in a cloud so that group traffic and MLD reports can pass | 19 |
| Internet mark | the field of a grant by which the owner makes a member's gateway an Internet border | 20 |
| Landing pattern | one listener per node takes the trees and hands frames to ordinary pods by unicast | 19 |
| Load balancer (layer 4) | a service that spreads flows over several servers by addresses and ports | 19 |
| Multi-homing | reaching one site through more than one provider or gateway | 20 |
| Network access list | a stateless cloud filter: each direction needs its own rule | 19 |
| Overlay | a network built by wrapping packets in other packets between tunnel ends | 19 |
| Pod network | the unicast network a Kubernetes cluster gives its pods | 19 |
| Private-use AS number | an AS number from 64512 to 65534, used between a gateway and its site router | 20 |
| Region | a group of cloud zones close together | 19 |
| RPKI Signed Checklist (RSC) | a signed list of file digests from the holder of registry resources (RFC 9323) | 20 |
| Second interface | an extra pod interface attached directly to a node's network, beside the pod network | 19 |
| Security group | a stateful cloud filter attached to an interface: answers to allowed flows pass | 19 |
| Source and destination check | a cloud setting that drops packets an instance forwards for other addresses | 19 |
| Transit station | a third party that carries two gateways' link in hop carriers, holding no key of it | 20 |
| Underlay | the network that carries an overlay's or a tunnel's outer packets | 19 |
| Via locator | a locator in a route record that names a transit station through which the gateway is reached | 20 |
| Virtual private cloud | a tenant's software-built network inside a cloud provider | 19 |
| VXLAN | Virtual Extensible LAN (RFC 7348): an overlay that wraps Ethernet frames in UDP | 19 |
| Withdrawal | a record reissued at a higher sequence and already expired | 20 |
| Zone | one or more cloud data centers with their own power and network | 19 |
