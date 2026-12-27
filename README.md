# Round Ledger

**Which "ace" belongs in the final reel?** A referee voids a round, the replacement airs, and a second ruling wipes out both the replacement and an earlier round. Two different teams have a clip called `ace`. Keep **c3 / ace** for amber. Cut **a3 / ace** and both versions of **clutch**.

Round Ledger gives an editing assistant five searchable Knolo rules and a local reference program. The rules explain *why* an edit is valid. The program processes the complete event sequence. All examples use fictional teams and a small, original match format. No replay files, accounts or model access are required.

## Follow the rulings

| Event in [the final](fixtures/final.json) | Active attempts after the event | Change to the reel |
| --- | --- | --- |
| Four plays | a1 · a2 · a3 · a4 | Both the ace and clutch are provisional |
| Rewind to a4 | a1 · a2 · a3 | Remove a4 itself |
| Replay as b4 | a1 · a2 · a3 · b4 | Replacement clutch belongs to amber |
| Rewind to a3 | a1 · a2 | Discard a3 and b4. The original a4 stays void |
| Play c3, c4 and ot1, then seal | a1 · a2 · c3 · c4 · ot1 | Keep six clips, score amber 2, blue 3 |

The score includes a2, a round with no kills. In ot1 the losing team still gets credit for `hold`. The [expected edit sheet](fixtures/expected.json) lists the official round number, attempt, kill ID and team for every clip. Join footage by **attempt and kill ID together**.

## Run the edit check

Use Python 3.10 or later with the standard library. From the repository root run

```sh
python -B tools/ledger.py fixtures/final.json
python -B -m unittest discover -s tests
```

The importer also accepts `-` for standard input. Invalid data exits with status 2 and produces no partial edit sheet. Try [stale-target.json](fixtures/stale-target.json). The second rewind names a discarded attempt. Guessing the intended replacement would remove a valid play.

The [event contract](skills/input/SKILL.md) defines the accepted fields. A seal ends the log even when it immediately follows a rewind, provided a round survives. Real productions must supply the rulings, event order and footage identifiers. This example cannot infer them from a broadcast or authenticate a referee.

## Verify the knowledge pack

Use Node.js 24 with npm. The initial install downloads the locked dependencies. The tests run locally, without a registry request, a model or an external server.

```sh
npm ci --ignore-scripts --no-audit --no-fund
npm test
```

The [proof runner](tools/proof.mjs) creates an isolated publisher and receiver. It builds only the five public cards with Knolo Box, checks the exported bytes against the committed image, mounts the image over MCP and calls `knolo_search` and `knolo_get`. Each query must locate its own card and the expected answer. The runner independently verifies a fresh receipt and its saved counterpart, then compares the saved CLI verification and citation outputs. Fresh receipts get new IDs.

To check a single saved example without rebuilding, run

```sh
node node_modules/@knolo/cli/bin/knolo.mjs receipt verify evidence/replay.receipt.json --pack evidence/skills.v5
node node_modules/@knolo/cli/bin/knolo.mjs receipt cite evidence/replay.receipt.json --pack evidence/skills.v5
```

| Ask the editor | Search terms | Evidence |
| --- | --- | --- |
| [Does a rewind include the named round?](skills/replay/SKILL.md) | inclusive rewind | [Bundle](evidence/replay.receipt.json) · [Verify](evidence/replay.verify.json) · [Cite](evidence/replay.cite.json) |
| [Which ace survives?](skills/identity/SKILL.md) | reused kill identifiers | [Bundle](evidence/identity.receipt.json) · [Verify](evidence/identity.verify.json) · [Cite](evidence/identity.cite.json) |
| [Who owns a losing-side highlight?](skills/sides/SKILL.md) | side swaps | [Bundle](evidence/sides.receipt.json) · [Verify](evidence/sides.verify.json) · [Cite](evidence/sides.cite.json) |
| [Does a round with no clips count?](skills/finality/SKILL.md) | score reconciliation | [Bundle](evidence/finality.receipt.json) · [Verify](evidence/finality.verify.json) · [Cite](evidence/finality.cite.json) |
| [When must the importer stop?](skills/input/SKILL.md) | event contract | [Bundle](evidence/input.receipt.json) · [Verify](evidence/input.verify.json) · [Cite](evidence/input.cite.json) |

### Image pin

[Image](evidence/skills.v5) · [Policy](evidence/policy.json) · [Pin](evidence/pin.json)

```text
sha256     fbaa6fc110cf92bee5826bb6a6cace15f81c422fb5a76797268fb3b3de8b22ea
stateRoot  sha256-32fd302f9606d10f7ff8e07f87fd15136db83eb8582ca3354edddd7b0e23d846
```

A successful receipt establishes that the query and authorization decision replay against this pinned image. Match correctness is a separate check. The Python suite compares the active stack with a second algorithm that marks the union of invalidated event intervals across 150 seeded examples.

## Submission and license

Lane 3 entry for the [Knolo Open-Source Challenge](https://github.com/HiveForensics-AI/knolo-core/issues/294). OpenAI Codex produced and tested the original pack, synthetic examples, reference code and documentation with the entrant's authorization. This entry may receive a prize. The repository is released under [Apache-2.0](LICENSE). Dependencies retain their own licenses.

The [pinned challenge entry](https://github.com/Ru1BB/round-ledger/tree/aae5ddcda94f75394895f3de6a550e409c8d12f8) remains available under [Apache-2.0](LICENSE). For original work owned by Ru1BB, you may alternatively choose [MITNC-1.1](LICENSE-MITNC). This option adds no conditions to use under Apache-2.0.
