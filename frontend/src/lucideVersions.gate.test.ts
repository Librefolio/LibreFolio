/**
 * Gate: the two lucide packages stay on one version.
 *
 * `lucide-svelte` draws the icons of the components; `lucide-static` holds the same drawings as SVG files, for the
 * markup built as a string (`$lib/utils/icons/iconSvg.ts`). Lucide releases the two together and redraws icons between
 * versions, so a bump of one alone gives the same icon two drawings in the app. The versions are read from the lock,
 * which says what gets installed.
 */
import {readFileSync} from 'node:fs';
import {describe, expect, it} from 'vitest';

type LockPackages = Record<string, {version?: string} | undefined>;

/** What is wrong with the two versions of a lock, or `null`. A missing entry is a problem: two `undefined` are equal. */
function lucideVersionProblem(packages: LockPackages): string | null {
    const svelte = packages['node_modules/lucide-svelte']?.version;
    const files = packages['node_modules/lucide-static']?.version;
    if (!svelte || !files) return `lock entry missing: lucide-svelte ${svelte ?? 'none'}, lucide-static ${files ?? 'none'}`;
    return svelte === files ? null : `lucide-svelte ${svelte} and lucide-static ${files} differ: bump both together`;
}

const lock = (svelte?: string, files?: string): LockPackages => ({
    'node_modules/lucide-svelte': svelte ? {version: svelte} : undefined,
    'node_modules/lucide-static': files ? {version: files} : undefined,
});

describe('lucide versions gate', () => {
    it('control: the check refuses different versions and a missing package', () => {
        expect(lucideVersionProblem(lock('0.559.0', '0.560.0'))).toContain('differ');
        expect(lucideVersionProblem(lock('0.559.0'))).toContain('missing');
        expect(lucideVersionProblem(lock(undefined, '0.559.0'))).toContain('missing');
        expect(lucideVersionProblem(lock())).toContain('missing');
        expect(lucideVersionProblem(lock('0.559.0', '0.559.0'))).toBeNull();
    });

    it('package-lock.json installs lucide-svelte and lucide-static at the same version', () => {
        const {packages} = JSON.parse(readFileSync(new URL('../package-lock.json', import.meta.url), 'utf8')) as {packages: LockPackages};
        expect(lucideVersionProblem(packages)).toBeNull();
    });
});
