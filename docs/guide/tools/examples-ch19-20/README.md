# Examples for chapters 19 and 20

| File | What it is | How it was checked |
|---|---|---|
| `overlay_mtu.py` | the overlay arithmetic of Section 19.4 | run; its output is the table in the chapter |
| `listener-host.yaml`, `listener-multus.yaml`, `listener-delivery.yaml` | values for the public `shard-listener` chart (`oci://ghcr.io/lightwebinc/charts/shard-listener`, chart 0.9.0) | `helm template` renders each; the output parses with `kubectl apply --dry-run=client --validate=false`. Not applied to a cluster |
| `consumer-service.yaml` | the Service a listener hands frames to | parses with `kubectl apply --dry-run=client --validate=false`. Not applied to a cluster |
| `network_test.go` | chapter 20's worked network, run through the `bvpc` command against two overlay hosts on a test chain | run inside a checkout of bvpc (see the file's header) |
| `ch20-transcript.txt` | what that run printed | keys, overlay host addresses and topic names are replaced by names; dates and stamp ids are the run's own |

```sh
python3 overlay_mtu.py
helm template listener oci://ghcr.io/lightwebinc/charts/shard-listener --version 0.9.0 \
  -n bsv-mcast -f listener-host.yaml | kubectl apply --dry-run=client --validate=false -f -
```
