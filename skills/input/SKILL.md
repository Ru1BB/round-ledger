# Event contract for importing a synthetic match

Read one UTF-8 JSON array in referee order. Accept exactly three event shapes with no other fields. A play carries kind, attempt, sides, kills and winner. A rewind carries kind and to. A seal carries only kind. These kind values are the lowercase strings play, rewind and seal.

Team names, attempt IDs, rewind targets and kill labels must match the entire ASCII pattern [a-z][a-z0-9_-]{0,31}. Each sides array gives two different team names. Each kills array contains ordered two-element pairs of kill label and side index. The list can be empty. Both the winner and each kill side use integer 0 or 1. Booleans, decimals and numeric strings are invalid.

Reject duplicate JSON keys, unknown fields, repeated attempt IDs and invalid entries even in plays that get discarded later. Reject the whole log on the first error. No partial scores or clip lists should leave the importer. Real match formats need an adapter that obtains authoritative rulings and stable IDs first.
