/**
 * storageLimit.ts — a refusal of the space limit, as a screen says it (release 1.3, lot C8).
 *
 * The backend answers 507 with `detail: {code: 'storage_limit_exceeded', required_mb, disk_missing_bytes, limit_locked, …}`.
 * Here: the numbers are read from a `detail` (and from an axios-like error) only when the code is that one and the numbers
 * are usable; the message is built from them in the translator's language, with the limit to raise (or whom to ask, when the
 * hosting provider fixes it) and, only when the disk lacks room, how much more it needs free.
 *
 * CLD-3a (release 1.5): the backend also refuses a write that would leave the disk below its reserve, also under the limit or
 * without one. `reason` (`detail.reason`: `'disk'`, anything else `'limit'`) says which: a refusal of the disk is worded by
 * `storage.limit.exceeded.diskFull` (an administrator) or `diskFullMember` (a member), with the room missing, never with the
 * limit to raise and never with the `.disk` sentence added.
 *
 * `translate` is a stub that echoes the key it is asked for with its values, so the sentence asserted is the key and the
 * numbers the function passed, never a phrase from a catalogue.
 */
import {describe, expect, it} from 'vitest';
import {STORAGE_LIMIT_CODE, storageLimitMessage, storageLimitMessageOfError, storageLimitNumbersOf, storageLimitNumbersOfError} from './storageLimit';

const translate = (key: string, options?: {values?: Record<string, string | number>}): string =>
    options?.values
        ? `${key}(${Object.entries(options.values)
              .map(([name, value]) => `${name}=${value}`)
              .join(',')})`
        : `[[${key}]]`;

const detail = (extra: Record<string, unknown> = {}) => ({code: STORAGE_LIMIT_CODE, message: 'The space limit would be passed', limit_mb: 100, used_bytes: 1, required_bytes: 1, required_mb: 120, disk_missing_bytes: 0, limit_locked: false, ...extra});
const refused = (extra: Record<string, unknown> = {}) => ({isAxiosError: true, response: {status: 507, data: {detail: detail(extra)}}});

describe('storageLimitNumbersOf — only a refusal of the space limit with usable numbers', () => {
    it('reads the numbers of a refusal', () => {
        expect(storageLimitNumbersOf(detail({required_mb: 120, disk_missing_bytes: 5, limit_locked: true, limit_mb: 100, required_bytes: 120 * 1024 * 1024}))).toEqual({requiredMb: 120, diskMissingBytes: 5, limitLocked: true, excessBytes: 20 * 1024 * 1024, reason: 'limit'});
    });

    it.each([
        ['another code', {...detail(), code: 'backup_no_space'}],
        ['no required_mb', {...detail(), required_mb: undefined}],
        ['a required_mb that is not a number', {...detail(), required_mb: '120'}],
        ['a negative required_mb', {...detail(), required_mb: -1}],
        ['a string', 'The space limit would be passed'],
        ['null', null],
        ['an array', [detail()]],
    ])('is no refusal: %s', (_case, value) => {
        expect(storageLimitNumbersOf(value)).toBeNull();
    });

    it('a missing disk_missing_bytes is 0, a missing limit_locked is false', () => {
        expect(storageLimitNumbersOf({code: STORAGE_LIMIT_CODE, required_mb: 7})).toEqual({requiredMb: 7, diskMissingBytes: 0, limitLocked: false, excessBytes: 0, reason: 'limit'});
    });

    it('reads an error the way axios carries it, and nothing else', () => {
        expect(storageLimitNumbersOfError(refused({required_mb: 9}))?.requiredMb).toBe(9);
        expect(storageLimitNumbersOfError(new Error('boom'))).toBeNull();
        expect(storageLimitNumbersOfError(null)).toBeNull();
        expect(storageLimitNumbersOfError({response: {status: 500, data: {detail: {code: 'backup_failed'}}}})).toBeNull();
    });
});

describe('storageLimitMessage — what to raise, whom to ask, how much room to free', () => {
    it('an administrator who can raise the limit: the sentence of the raise, the limit written as a size', () => {
        expect(storageLimitMessage({requiredMb: 120, diskMissingBytes: 0, limitLocked: false, excessBytes: 0, reason: 'limit'}, translate)).toBe('storage.limit.exceeded.raise(required=120.0 [[common.megabytes]],missing=0 [[common.bytes]],free=0 [[common.bytes]])');
    });

    it('a limit fixed by the hosting provider: the sentence that asks whoever hosts it, never «raise it here»', () => {
        const message = storageLimitMessage({requiredMb: 120, diskMissingBytes: 0, limitLocked: true, excessBytes: 0, reason: 'limit'}, translate);
        expect(message.startsWith('storage.limit.exceeded.locked(')).toBe(true);
        expect(message).not.toContain('exceeded.raise');
    });

    it('the room the disk lacks is added only when it lacks some', () => {
        const without = storageLimitMessage({requiredMb: 120, diskMissingBytes: 0, limitLocked: false, excessBytes: 0, reason: 'limit'}, translate);
        const withDisk = storageLimitMessage({requiredMb: 120, diskMissingBytes: 5 * 1024 * 1024, limitLocked: false, excessBytes: 0, reason: 'limit'}, translate);
        expect(without).not.toContain('exceeded.disk');
        expect(withDisk.startsWith(without.replace('missing=0 [[common.bytes]]', 'missing=5.0 [[common.megabytes]]'))).toBe(true);
        expect(withDisk).toContain('storage.limit.exceeded.disk(required=120.0 [[common.megabytes]],missing=5.0 [[common.megabytes]],free=0 [[common.bytes]])');
    });

    it('of an error: the message of a refusal, null for any other failure', () => {
        expect(storageLimitMessageOfError(refused(), translate)).toContain('storage.limit.exceeded.raise');
        expect(storageLimitMessageOfError(new Error('boom'), translate)).toBeNull();
    });
});

describe('C9-1 — the member, and the refusal wrapped by uploadFile', () => {
    const member = (extra = {}) => ({requiredMb: 120, diskMissingBytes: 5 * 1024 * 1024, limitLocked: false, excessBytes: 20 * 1024 * 1024, reason: 'limit' as const, ...extra});

    it('a member reads how much to free, never the limit to raise nor the disk', () => {
        expect(storageLimitMessage(member(), translate, 'member')).toBe('storage.limit.exceeded.member(required=120.0 [[common.megabytes]],missing=5.0 [[common.megabytes]],free=20.0 [[common.megabytes]])');
    });

    it('a limit the hosting provider fixes reads the same for a member', () => {
        expect(storageLimitMessage(member({limitLocked: true}), translate, 'member').startsWith('storage.limit.exceeded.locked(')).toBe(true);
    });

    it('excessBytes: what the action would take past the limit, never negative, 0 without the numbers', () => {
        expect(storageLimitNumbersOf(detail({limit_mb: 100, required_bytes: 100 * 1024 * 1024 + 7}))?.excessBytes).toBe(7);
        expect(storageLimitNumbersOf(detail({limit_mb: 100, required_bytes: 10}))?.excessBytes).toBe(0);
        expect(storageLimitNumbersOf({code: STORAGE_LIMIT_CODE, required_mb: 7})?.excessBytes).toBe(0);
    });

    it('the numbers are read from the error that wraps the refusal as its cause', () => {
        const wrapped = new Error('the sentence', {cause: refused({required_mb: 9})});
        expect(storageLimitNumbersOfError(wrapped)?.requiredMb).toBe(9);
        expect(storageLimitNumbersOfError(new Error('other', {cause: new Error('deeper')}))).toBeNull();
    });
});

describe('CLD-3a — a refusal of the disk, under the limit or without one', () => {
    const MIB = 1024 * 1024;
    const disk = (extra = {}) => ({requiredMb: 120, diskMissingBytes: 5 * MIB, limitLocked: false, excessBytes: 0, reason: 'disk' as const, ...extra});

    it('reads the reason: disk when the detail says so, limit otherwise', () => {
        expect(storageLimitNumbersOf(detail({reason: 'disk'}))?.reason).toBe('disk');
        expect(storageLimitNumbersOf(detail({reason: 'limit'}))?.reason).toBe('limit');
        expect(storageLimitNumbersOf(detail())?.reason, 'a detail without a reason is a refusal of the limit').toBe('limit');
        expect(storageLimitNumbersOf(detail({reason: 'quota'}))?.reason, 'an unknown reason is the limit').toBe('limit');
    });

    it('a refusal of the disk without a limit (limit_mb null) still reads, nothing past a limit', () => {
        expect(storageLimitNumbersOf(detail({reason: 'disk', limit_mb: null, required_bytes: 120 * MIB, disk_missing_bytes: 5 * MIB}))).toEqual({requiredMb: 120, diskMissingBytes: 5 * MIB, limitLocked: false, excessBytes: 0, reason: 'disk'});
    });

    it('an administrator reads the disk sentence with the room missing, never the limit to raise nor the .disk sentence added', () => {
        const message = storageLimitMessage(disk(), translate);
        expect(message.startsWith('storage.limit.exceeded.diskFull(')).toBe(true);
        expect(message).toContain('missing=5.0 [[common.megabytes]]');
        expect(message).not.toContain('exceeded.raise');
        expect(message).not.toContain('exceeded.disk(');
        expect(message).not.toContain('diskFullMember');
    });

    it('a member reads the disk sentence of a member, with the room missing', () => {
        const message = storageLimitMessage(disk(), translate, 'member');
        expect(message.startsWith('storage.limit.exceeded.diskFullMember(')).toBe(true);
        expect(message).toContain('missing=5.0 [[common.megabytes]]');
        expect(message).not.toContain('exceeded.member(');
        expect(message).not.toContain('exceeded.disk(');
    });

    it('of an error: a refusal of the disk is worded as one', () => {
        expect(storageLimitMessageOfError(refused({reason: 'disk', limit_mb: null, disk_missing_bytes: 5 * MIB}), translate)?.startsWith('storage.limit.exceeded.diskFull(')).toBe(true);
    });

    it('a refusal of the limit reads as before, the disk sentence added when the disk lacks room too', () => {
        const message = storageLimitMessage(disk({reason: 'limit'}), translate);
        expect(message.startsWith('storage.limit.exceeded.raise(')).toBe(true);
        expect(message).toContain('storage.limit.exceeded.disk(');
        expect(message).not.toContain('diskFull');
    });
});
