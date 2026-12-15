/**
 * Test cases:
 * 1. listRequirements requests /requirements with empty parameters by default.
 * 2. listRequirements passes the filter, sort and paging parameters and returns the page.
 * 3. getRequirement requests the encoded item URL.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { getRequirement, listRequirements } from '../../src/api/requirements';
import { apiGet } from '../../src/api/http_client';

vi.mock('../../src/api/http_client', () => ({
    apiGet: vi.fn(),
}));

const options = { token: 'caller-token' };

describe('requirements api', () => {
    beforeEach(() => {
        vi.resetAllMocks();
    });

    it('should use empty parameters by default', async () => {
        await listRequirements();

        expect(apiGet).toHaveBeenCalledWith('/requirements', {}, undefined);
    });

    it('should pass the list parameters and return the page', async () => {
        const params = { folder: 'ADAS', search: 'brake', status: 'open', sortBy: 'name', sortDir: 'desc' as const, page: 2, pageSize: 25 };
        const page = { items: [], total: 0, page: 2, pageSize: 25 };
        vi.mocked(apiGet).mockResolvedValue(page);

        await expect(listRequirements(params, options)).resolves.toBe(page);
        expect(apiGet).toHaveBeenCalledWith('/requirements', params, options);
    });

    it('should request one item by its encoded id', async () => {
        await getRequirement('a/b', options);

        expect(apiGet).toHaveBeenCalledWith('/requirements/a%2Fb', undefined, options);
    });
});
