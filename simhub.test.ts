/**
 * Test cases:
 * 1. listSimHubTemplates sends no extra header without a flow id.
 * 2. listSimHubTemplates adds the flow id header and keeps the caller's headers and options.
 * 3. newSimHubLoginFlowId uses crypto.randomUUID, with a fallback when it is unavailable.
 * 4. getSimHubLoginFlow requests the encoded flow URL.
 * 5. watchSimHubLogin does not poll when already finished.
 * 6. watchSimHubLogin reports each distinct sign-in URL once.
 * 7. watchSimHubLogin ignores other states and a missing sign-in URL.
 * 8. watchSimHubLogin keeps polling after a failed poll.
 * 9. watchSimHubLogin waits the given interval between polls.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import {
    getSimHubLoginFlow,
    listSimHubTemplates,
    newSimHubLoginFlowId,
    SIMHUB_LOGIN_FLOW_HEADER,
    watchSimHubLogin,
    type SimHubLoginFlow,
} from '../../src/api/simhub';
import { apiGet } from '../../src/api/http_client';

vi.mock('../../src/api/http_client', () => ({
    apiGet: vi.fn(),
}));

function flow(status: SimHubLoginFlow['status'], authUrl?: string): SimHubLoginFlow {
    return { flowId: 'flow-1', status, authUrl };
}

// Returns an isFinished function that allows the given number of polls.
function finishAfter(polls: number) {
    let count = 0;
    return () => count++ >= polls;
}

describe('simhub api', () => {
    beforeEach(() => {
        vi.resetAllMocks();
    });

    afterEach(() => {
        vi.unstubAllGlobals();
        vi.useRealTimers();
    });

    it('should list templates without an extra header when there is no flow id', async () => {
        await listSimHubTemplates();

        expect(apiGet).toHaveBeenCalledWith('/simhub/templates', undefined, { headers: undefined });
    });

    it('should add the flow id header and keep the caller options', async () => {
        await listSimHubTemplates('flow-1', { token: 't', headers: { 'X-Test': '1' } });

        expect(apiGet).toHaveBeenCalledWith('/simhub/templates', undefined, {
            token: 't',
            headers: { 'X-Test': '1', [SIMHUB_LOGIN_FLOW_HEADER]: 'flow-1' },
        });
    });

    it('should create the flow id with crypto.randomUUID', () => {
        vi.stubGlobal('crypto', { randomUUID: () => 'uuid-1' });

        expect(newSimHubLoginFlowId()).toBe('uuid-1');
    });

    it('should create a flow id without crypto.randomUUID', () => {
        vi.stubGlobal('crypto', {});

        expect(newSimHubLoginFlowId()).toMatch(/^\d+-[a-z0-9]+$/);
    });

    it('should request the encoded login flow', async () => {
        await getSimHubLoginFlow('a/b');

        expect(apiGet).toHaveBeenCalledWith('/simhub/login-flows/a%2Fb');
    });

    it('should not poll when already finished', async () => {
        await watchSimHubLogin('flow-1', () => true, vi.fn(), 0);

        expect(apiGet).not.toHaveBeenCalled();
    });

    it('should report each distinct sign-in URL once', async () => {
        vi.mocked(apiGet)
            .mockResolvedValueOnce(flow('login_required', 'https://login/1'))
            .mockResolvedValueOnce(flow('login_required', 'https://login/1'))
            .mockResolvedValueOnce(flow('login_required', 'https://login/2'));
        const onLoginRequired = vi.fn();

        await watchSimHubLogin('flow-1', finishAfter(3), onLoginRequired, 0);

        expect(onLoginRequired.mock.calls).toEqual([['https://login/1'], ['https://login/2']]);
    });

    it('should ignore other states and a missing sign-in URL', async () => {
        vi.mocked(apiGet)
            .mockResolvedValueOnce(flow('running', 'https://login/1'))
            .mockResolvedValueOnce(flow('login_required'));
        const onLoginRequired = vi.fn();

        await watchSimHubLogin('flow-1', finishAfter(2), onLoginRequired, 0);

        expect(onLoginRequired).not.toHaveBeenCalled();
    });

    it('should keep polling after a failed poll', async () => {
        vi.mocked(apiGet)
            .mockRejectedValueOnce(new Error('404'))
            .mockResolvedValueOnce(flow('login_required', 'https://login/1'));
        const onLoginRequired = vi.fn();

        await watchSimHubLogin('flow-1', finishAfter(2), onLoginRequired, 0);

        expect(onLoginRequired).toHaveBeenCalledWith('https://login/1');
    });

    it('should wait the given interval between polls', async () => {
        vi.useFakeTimers();
        vi.mocked(apiGet).mockResolvedValue(flow('running'));

        const watching = watchSimHubLogin('flow-1', finishAfter(2), vi.fn(), 500);
        await vi.advanceTimersByTimeAsync(499);
        expect(apiGet).toHaveBeenCalledTimes(1);

        await vi.advanceTimersByTimeAsync(1);
        expect(apiGet).toHaveBeenCalledTimes(2);

        await vi.advanceTimersByTimeAsync(500);
        await watching;
    });
});

