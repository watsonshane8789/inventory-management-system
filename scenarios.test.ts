/**
 * Test cases:
 * 1. listScenarios requests /scenarios with empty parameters by default.
 * 2. listScenarios passes the filter, sort and paging parameters and returns the page.
 * 3. getScenario requests the encoded item URL.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { getScenario, listScenarios } from '../../src/api/scenarios';
import { apiGet } from '../../src/api/http_client';

vi.mock('../../src/api/http_client', () => ({
    apiGet: vi.fn(),
}));

const options = { token: 'caller-token' };

describe('scenarios api', () => {
    beforeEach(() => {
        vi.resetAllMocks();
    });

    it('should use empty parameters by default', async () => {
        await listScenarios();

        expect(apiGet).toHaveBeenCalledWith('/scenarios', {}, undefined);
    });

    it('should pass the list parameters and return the page', async () => {
        const params = { domain: 'highway', tag: 'smoke', search: 'brake', status: 'open', sortBy: 'name', sortDir: 'desc' as const, page: 2, pageSize: 25 };
        const page = { items: [], total: 0, page: 2, pageSize: 25 };
        vi.mocked(apiGet).mockResolvedValue(page);

        await expect(listScenarios(params, options)).resolves.toBe(page);
        expect(apiGet).toHaveBeenCalledWith('/scenarios', params, options);
    });

    it('should request one item by its encoded id', async () => {
        await getScenario('a/b', options);

        expect(apiGet).toHaveBeenCalledWith('/scenarios/a%2Fb', undefined, options);
    });
});
