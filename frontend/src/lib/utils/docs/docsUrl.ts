/**
 * The one way the app links into the user guide: the guide's mount, the language folder (none for English), the page's
 * path. The path is taken from the guide's root, with or without the mount already on it (a backend `docs_url` carries
 * it); its end (slash, `#anchor`) is the caller's.
 *
 * A fixed page is best written with the mount, `docsUrl('/mkdocs/user/…', lang)`: the guide's link check
 * (`scripts/docs_links.py`) finds those literals in the source and verifies the page and its anchor exist.
 *
 * @module utils/docs/docsUrl
 */
export function docsUrl(path: string, lang: string): string {
    const prefix = lang && lang !== 'en' ? `${lang}/` : '';
    return `/mkdocs/${prefix}${path.replace(/^\/?(?:mkdocs\/)?/, '')}`;
}
