/**
 * Test cases:
 * 1. createCampaign posts the whole input to /campaigns and returns the created campaign.
 * 2. updateCampaign patches the encoded campaign URL.
 * 3. listCampaigns and getCampaign send GET requests with the caller's options.
 * 4. deleteCampaign sends DELETE to the encoded campaign URL.
 * 5. deleteCampaignTestCase encodes both ids and repeats removeRequirementIds in the query.
 * 6. deleteCampaignTestCase adds no query without requirement ids.
 * 7. deleteCampaignTestCase passes the options as request options, not as the request body.
 * 8. A failed request is passed on to the caller.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest';
import {
    createCampaign,
    deleteCampaign,
    deleteCampaignTestCase,
    getCampaign,
    listCampaigns,
    updateCampaign,
    type CreateCampaignInput,
} from '../../src/api/campaigns';
import { apiDelete, apiGet, apiPatch, apiPost } from '../../src/api/http_client';

vi.mock('../../src/api/http_client', () => ({
    apiGet: vi.fn(),
    apiPost: vi.fn(),
    apiPatch: vi.fn(),
    apiDelete: vi.fn(),
}));

const input: CreateCampaignInput = {
    name: 'Regression',
    targetEnvironment: 'GATT',
    templateId: 'template-1',
    templateVersion: '1.0.0',
    secrets: {
        JFROG_DEVSTACK_TOKEN: 'a',
        JFROG_HUB_TOKEN: 'b',
        GIT_HUB_TOKEN: 'c',
        GHE_GIT_TOKEN: 'd',
        WTAMU_ID: 'e',
    },
    selectedRequirementIds: ['REQ-1'],
    selectedTestCaseIds: ['TC-1'],
    createdBy: 'tester',
};

const options = { token: 'caller-token' };

describe('campaigns api', () => {
    beforeEach(() => {
        vi.resetAllMocks();
    });

    it('should post the input and return the created campaign', async () => {
        const created = { id: 'c-1' };
        vi.mocked(apiPost).mockResolvedValue(created);

        await expect(createCampaign(input, options)).resolves.toBe(created);
        expect(apiPost).toHaveBeenCalledWith('/campaigns', input, options);
    });

    it('should patch the encoded campaign URL', async () => {
        const update = { name: 'Renamed', targetEnvironment: 'GATT' };

        await updateCampaign('a/b c', update, options);

        expect(apiPatch).toHaveBeenCalledWith('/campaigns/a%2Fb%20c', update, options);
    });

    it('should list the campaigns', async () => {
        await listCampaigns(options);

        expect(apiGet).toHaveBeenCalledWith('/campaigns', undefined, options);
    });

    it('should get one campaign by its encoded id', async () => {
        await getCampaign('a/b', options);

        expect(apiGet).toHaveBeenCalledWith('/campaigns/a%2Fb', undefined, options);
    });

    it('should delete the encoded campaign URL', async () => {
        await deleteCampaign('a/b', options);

        expect(apiDelete).toHaveBeenCalledWith('/campaigns/a%2Fb', options);
    });

    it('should encode both ids and repeat removeRequirementIds in the query', async () => {
        await deleteCampaignTestCase('c/1', 't/2', ['REQ-1', 'REQ 2']);

        expect(apiPatch).toHaveBeenCalledWith(
            '/campaigns/c%2F1/test-cases/t%2F2?removeRequirementIds=REQ-1&removeRequirementIds=REQ+2',
            undefined,
            undefined,
        );
    });

    it('should add no query without requirement ids', async () => {
        await deleteCampaignTestCase('c-1', 't-1');

        expect(apiPatch).toHaveBeenCalledWith('/campaigns/c-1/test-cases/t-1', undefined, undefined);
    });

    it('should pass options as request options, not as the body', async () => {
        await deleteCampaignTestCase('c-1', 't-1', [], options);

        expect(apiPatch).toHaveBeenCalledWith('/campaigns/c-1/test-cases/t-1', undefined, options);
    });

    it('should pass a failed request on to the caller', async () => {
        const error = new Error('boom');
        vi.mocked(apiGet).mockRejectedValue(error);

        await expect(listCampaigns()).rejects.toBe(error);
    });
});
