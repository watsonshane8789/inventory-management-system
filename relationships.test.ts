/**
 * Test cases:
 * 1. getRelationships requests the encoded item URL and returns the view.
 * 2. A failed request is passed on to the caller.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { getRelationships } from '../../src/api/relationships';
import { apiGet } from '../../src/api/http_client';

vi.mock('../../src/api/http_client', () => ({
    apiGet: vi.fn(),
}));

describe('relationships api', () => {
    beforeEach(() => {
        vi.resetAllMocks();
    });

    it('should request the encoded item and return its relationships', async () => {
        const view = { testCases: [] };
        const options = { token: 'caller-token' };
        vi.mocked(apiGet).mockResolvedValue(view);

        await expect(getRelationships('a/b', options)).resolves.toBe(view);
        expect(apiGet).toHaveBeenCalledWith('/relationships/a%2Fb', undefined, options);
    });

    it('should pass a failed request on to the caller', async () => {
        const error = new Error('boom');
        vi.mocked(apiGet).mockRejectedValue(error);

        await expect(getRelationships('REQ-1')).rejects.toBe(error);
    });
});
