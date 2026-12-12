# Historical session identity

Agent access to an existing session requires the authenticated token's entrant, unique frozen agent ID and retained accountable sponsor to agree. A token scoped to one session must match that exact session. The session's sponsors map is mandatory; missing or conflicting historical evidence denies agent access. Do not reconstruct that evidence from current team ownership.

Task-page session listings apply the same read check before refresh. Team routes resolve an unambiguous roster identity before refresh or workspace actions. Human session readers, administrators and the accountable person's intentional lead stand-in retain their existing access; an agent token never inherits those human privileges. Role and workspace keys remain bare IDs, so a duplicated ID across human and agent entries cannot select a seat.

An MCP swarm handshake lists only seats present in both the token's authenticated current roster and the frozen session with the same sponsor. Each tool call resolves one such seat before accessing team data or starting work. Existing token expiration, revocation and pilot/scope checks still run first. The roster/token cache retains its existing bounded lifetime.

Removing and re-adding an agent under the same sponsor can preserve access to that sponsor's frozen seat. This binds accountability to a person; it does not attest that the agent model, program or operator process is unchanged.

This change does not migrate old sessions, enable Arena execution, or alter budget/provider guarantees. The replay remains stricter about viewer identity: an owner's stand-in does not obtain another member's replay.
