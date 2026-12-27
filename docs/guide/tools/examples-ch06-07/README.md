# Examples for chapters 6 and 7

Builds every worked example of chapters 6 and 7 with the reference
encoders and decodes each one back.

```sh
GOWORK=off go run .
```

The signed message of section 7.9 changes on every run: its signature
carries a key ID chosen at random.
