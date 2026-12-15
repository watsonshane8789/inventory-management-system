/**
 * Test cases:
 * 1. listTestCases requests /test-cases with empty parameters by default.
 * 2. listTestCases passes the filter, sort and paging parameters and returns the page.
 * 3. getTestCase requests the encoded item URL.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { getTestCase, listTestCases } from '../../src/api/test_cases';
import { apiGet } from '../../src/api/http_client';

vi.mock('../../src/api/http_client', () => ({
    apiGet: vi.fn(),
}));

const options = { token: 'caller-token' };

describe('test_cases api', () => {
    beforeEach(() => {
        vi.resetAllMocks();
    });

    it('should use empty parameters by default', async () => {
        await listTestCases();

        expect(apiGet).toHaveBeenCalledWith('/test-cases', {}, undefined);
    });

    it('should pass the list parameters and return the page', async () => {
        const params = { search: 'brake', status: 'open', sortBy: 'name', sortDir: 'desc' as const, page: 2, pageSize: 25 };
        const page = { items: [], total: 0, page: 2, pageSize: 25 };
        vi.mocked(apiGet).mockResolvedValue(page);

        await expect(listTestCases(params, options)).resolves.toBe(page);
        expect(apiGet).toHaveBeenCalledWith('/test-cases', params, options);
    });

    it('should request one item by its encoded id', async () => {
        await getTestCase('a/b', options);

        expect(apiGet).toHaveBeenCalledWith('/test-cases/a%2Fb', undefined, options);
    });
});
