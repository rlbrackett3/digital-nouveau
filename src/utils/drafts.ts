// Draft gating single source of truth (Post Studio spec: docs/post-studio-spec.md).
// Clean builds exclude draft posts entirely. `INCLUDE_DRAFTS=1 npm run build:preview`
// renders draft pages at their normal URLs for staging review — feeds never include them.

// getStaticPaths bodies run in Node at build time, so process.env is read there.
// eslint-disable-next-line
const INCLUDE_DRAFTS = typeof process !== 'undefined' && process.env.INCLUDE_DRAFTS === '1';

/** Page-route predicate: includes drafts only in preview builds. */
export function includeDraftsNow() {
	return INCLUDE_DRAFTS;
}

/** Feed/list predicate: drafts never appear in feeds, categories, recent, RSS. */
export function notDraft(post: { data?: { draft?: boolean } }): boolean {
	return !post.data?.draft;
}
