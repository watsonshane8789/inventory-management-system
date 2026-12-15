/**
 * Test cases:
 * 1. createExecution posts the campaign id to /executions and returns the execution.
 * 2. listExecutions requests /executions.
 * 3. getExecution requests the encoded execution URL.
 * 4. stopExecution posts an empty body to the encoded stop URL.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { createExecution, getExecution, listExecutions, stopExecution } from '../../src/api/executions';
import { apiGet, apiPost } from '../../src/api/http_client';

vi.mock('../../src/api/http_client', () => ({
    apiGet: vi.fn(),
    apiPost: vi.fn(),
}));

const options = { token: 'caller-token' };

describe('executions api', () => {
    beforeEach(() => {
        vi.resetAllMocks();
    });

    it('should create an execution for a campaign', async () => {
        const created = { id: 'e-1' };
        vi.mocked(apiPost).mockResolvedValue(created);

        await expect(createExecution({ campaignId: 'c-1' }, options)).resolves.toBe(created);
        expect(apiPost).toHaveBeenCalledWith('/executions', { campaignId: 'c-1' }, options);
    });

    it('should list the executions', async () => {
        await listExecutions(options);

        expect(apiGet).toHaveBeenCalledWith('/executions', undefined, options);
    });

    it('should get one execution by its encoded id', async () => {
        await getExecution('a/b', options);

        expect(apiGet).toHaveBeenCalledWith('/executions/a%2Fb', undefined, options);
    });

    it('should stop an execution with an empty body', async () => {
        await stopExecution('a/b', options);

        expect(apiPost).toHaveBeenCalledWith('/executions/a%2Fb/stop', {}, options);
    });
});
