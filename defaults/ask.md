fresheyes asks: is this subagent a review of work? Its task says {words}.

If yes, do not start it: fresheyes is the review system here (fresh reviewers, the pass bar set first, an end). Run:

    {bin} review --work <file> [--work <file>…] --ask "<what was asked>" --level light|medium|strong --why "<risk>"

fresheyes reads the request from the person's own messages; `--ask` is only your summary. Pick the level by risk: how far a mistake spreads, how long the work lives, who relies on it; unsure means one up.

If no, start the subagent again with its description starting "Not a review:".
