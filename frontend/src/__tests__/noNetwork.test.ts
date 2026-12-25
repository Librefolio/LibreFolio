// @vitest-environment jsdom
import {afterEach, expect, it, vi} from 'vitest';
import {axiosInstance} from '$lib/api';

afterEach(() => vi.restoreAllMocks());

it('a request no test stands in for fails before the next timer, not when the network answers', async () => {
    vi.spyOn(console, 'error').mockImplementation(() => {});
    const request = axiosInstance.get('/api/v1/system/ready').then(
        () => 'answered',
        (error: {code?: string}) => error.code,
    );
    const timer = new Promise((done) => setTimeout(done, 0, 'still open'));
    expect(await Promise.race([request, timer])).toBe('ERR_NETWORK');
});
