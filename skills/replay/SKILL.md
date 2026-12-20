# Inclusive rewind and replay ancestry

A producer needs the official reel after a referee orders a replay. Use the supplied event order, even when an overlay still shows an earlier result. Keep an ordered stack of active attempts. Each play appends a new attempt. Each rewind removes its named target AND every later attempt on that stack. A replacement round is a new attempt.

Example from the synthetic final. After a1, a2, a3 and a4, rewinding to a4 leaves a1, a2, a3. Playing b4 and then rewinding to a3 leaves only a1, a2. The second ruling voids b4 as well, even though b4 was itself a replacement. The official void list follows play order, so report a3, a4, b4. Popping order would put a4 first.

A target must still be active. Reject a second rewind to the same discarded attempt even if a different attempt occupies that round number. Never infer the target from a tie, a repeated kill label or a broadcast timestamp. If the event order or ruling is unknown, ask for the official log before selecting clips.
