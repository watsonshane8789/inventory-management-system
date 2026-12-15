/**
 * Test cases:
 * 1. Every request method sends the provider's token as bearer Authorization header.
 * 2. Without a registered provider no Authorization header is sent.
 * 3. A failing token provider rejects the call without sending the request.
 * 4. Each method builds the URL, method, body and signal, and returns the parsed JSON.
 * 5. apiGet builds the query string and leaves out undefined values.
 * 6. Caller headers are sent with GET and POST requests.
 * 7. Error responses throw ApiError with status, message and body.
 * 8. apiDelete resolves without reading a body.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { ApiError, apiDelete, apiGet, apiPatch, apiPost, setAccessTokenProvider } from '../../src/api/http_client';

const fetchMock = vi.fn<typeof fetch>();

function sentHeaders(): Record<string, string> {
    return (fetchMock.mock.calls[0][1]?.headers ?? {}) as Record<string, string>;
}

describe('http_client authorization', () => {
    beforeEach(() => {
        fetchMock.mockReset();
        fetchMock.mockImplementation(async () => new Response('{}', { status: 200 }));
        vi.stubGlobal('fetch', fetchMock);
    });

    afterEach(() => {
        setAccessTokenProvider(undefined);
        vi.unstubAllGlobals();
    });

    it.each([
        ['GET', () => apiGet('/campaigns')],
        ['POST', () => apiPost('/campaigns', {})],
        ['PATCH', () => apiPatch('/campaigns/1', {})],
        ['DELETE', () => apiDelete('/campaigns/1')],
    ])('%s sends the access token as bearer header', async (_, call) => {
        setAccessTokenProvider(async () => 'api-token');

        await call();

        expect(sentHeaders()).toMatchObject({ Authorization: 'Bearer api-token' });
    });

    it('sends no Authorization header without a token provider', async () => {
        await apiGet('/campaigns');

        expect(sentHeaders()).not.toHaveProperty('Authorization');
    });

    it('does not send the request when the token cannot be acquired', async () => {
        const error = new Error('interaction_required');
        setAccessTokenProvider(async () => {
            throw error;
        });

        await expect(apiPost('/campaigns', {})).rejects.toBe(error);
        expect(fetchMock).not.toHaveBeenCalled();
    });
});

describe('http_client requests and responses', () => {
    const base = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? '/api/v1';
    const { signal } = new AbortController();

    beforeEach(() => {
        fetchMock.mockReset();
        fetchMock.mockImplementation(async () => new Response('{"id":"1"}', { status: 200 }));
        vi.stubGlobal('fetch', fetchMock);
    });

    afterEach(() => {
        vi.unstubAllGlobals();
    });

    it('should send a GET request and return the JSON', async () => {
        await expect(apiGet('/items', undefined, { signal })).resolves.toEqual({ id: '1' });

        expect(fetchMock).toHaveBeenCalledWith(`${base}/items`, {
            method: 'GET',
            headers: {},
            signal,
            credentials: 'include',
        });
    });

    it.each([
        ['POST', apiPost],
        ['PATCH', apiPatch],
    ])('should send a %s request with a JSON body', async (method, send) => {
        await expect(send('/items', { name: 'x' }, { signal })).resolves.toEqual({ id: '1' });

        expect(fetchMock).toHaveBeenCalledWith(`${base}/items`, {
            method,
            headers: { 'Content-Type': 'application/json' },
            body: '{"name":"x"}',
            signal,
            credentials: 'include',
        });
    });

    it('should send a DELETE request and resolve without a body', async () => {
        fetchMock.mockImplementation(async () => new Response(null, { status: 204 }));

        await expect(apiDelete('/items/1', { signal })).resolves.toBeUndefined();

        expect(fetchMock).toHaveBeenCalledWith(`${base}/items/1`, { method: 'DELETE', headers: {}, signal });
    });

    it.each([
        ['builds the query and skips undefined values', { search: 'a b', page: 0, status: undefined }, '?search=a+b&page=0'],
        ['adds no question mark when every value is undefined', { status: undefined }, ''],
    ])('%s', async (_, params, query) => {
        await apiGet('/items', params);

        expect(fetchMock.mock.calls[0][0]).toBe(`${base}/items${query}`);
    });

    it.each([
        ['GET', () => apiGet('/items', undefined, { headers: { 'X-Test': '1' } })],
        ['POST', () => apiPost('/items', {}, { headers: { 'X-Test': '1' } })],
    ])('%s should send the caller headers', async (_, call) => {
        await call();

        expect(sentHeaders()).toMatchObject({ 'X-Test': '1' });
    });

    const methods: [string, () => Promise<unknown>][] = [
        ['GET', () => apiGet('/items')],
        ['POST', () => apiPost('/items', {})],
        ['PATCH', () => apiPatch('/items', {})],
        ['DELETE', () => apiDelete('/items')],
    ];

    it.each(methods)('%s should throw ApiError with the backend detail', async (_, call) => {
        fetchMock.mockImplementation(async () => new Response('{"detail":"Not found"}', { status: 404 }));

        const error = await call().catch((reason: unknown) => reason);

        expect(error).toBeInstanceOf(ApiError);
        expect(error).toMatchObject({ name: 'ApiError', status: 404, message: 'Not found', body: { detail: 'Not found' } });
    });

    it.each([
        ['the body is not JSON', 'oops', undefined],
        ['detail is not a string', '{"detail":[1]}', { detail: [1] }],
    ])('should fall back to the status text when %s', async (_, text, body) => {
        fetchMock.mockImplementation(async () => new Response(text, { status: 500, statusText: 'Server Error' }));

        const error = await apiGet('/items').catch((reason: unknown) => reason);

        expect(error).toMatchObject({ status: 500, message: 'Server Error', body });
    });
});
