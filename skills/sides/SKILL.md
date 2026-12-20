# Side swaps and team attribution

Side numbers are local to a play. Read sides[0] or sides[1] from that play for each kill. Resolve the winner separately. Preserve the set of two team IDs across the whole log, including discarded plays. The two teams must be distinct. A side index must be the integer 0 or 1.

In c3 the sides are blue, amber. The kill ace on side 1 belongs to amber, and trade on side 0 belongs to blue. In ot1 they are amber, blue. The kill hold on side 0 goes to amber even though blue wins that round. A highlights reel can contain losing-side plays.

Treat the ID ot1 as an opaque label. The data producer supplies the side order, including overtime. No assumed halftime interval, overtime length or win threshold can replace the per-play mapping.
