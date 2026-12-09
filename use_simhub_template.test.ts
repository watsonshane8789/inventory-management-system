/**
 * #   Test case                         What we're verifying
 *
 * 1   Loading state                     isLoading is true until the request settles
 * 2   Request on mount                  listSimHubTemplates is called once, with a flow id and an abort signal
 * 3   Group by name                     One entry per template name, sorted alphabetically
 * 4   Keep every version                Each version of a name keeps its own id
 * 5   Version order                     Versions are sorted newest first, numerically ("10.0.0" before "9.0.0")
 * 6   Empty project                     No templates gives empty names and no versions
 * 7   Request fails                     error is exposed, nothing is listed
 * 8   No retry                          A failed request is not repeated
 * 9   Login watcher                     watchSimHubLogin gets the flow id and stops once the request finishes
 * 10  Sign-in tab                       A sign-in URL opens a new tab
 * 11  Popup blocked                     loginUrl is set when the tab is blocked and cleared when the request ends
 * 12  Cache                             Reopening within the stale time does not call the API again
 */

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act, renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import type { ReactNode } from 'react';

import { useSimHubTemplates } from '../../src/hooks/use_simhub_templates';
import { listSimHubTemplates, newSimHubLoginFlowId, watchSimHubLogin } from '../../src/api';
import type { SimHubTemplate } from '../../src/api';

// Mock only the API layer. The real React Query provider is used.
vi.mock('../../src/api', () => ({
    listSimHubTemplates: vi.fn(),
    newSimHubLoginFlowId: vi.fn(),
    watchSimHubLogin: vi.fn(),
}));

const mockTemplates: SimHubTemplate[] = [
    { id: 'id-gatt-1', name: 'GATT', version: '0.0.1' },
    { id: 'id-dev-1', name: 'GATT_dev', version: '1.0.1' },
    { id: 'id-dev-2', name: 'GATT_dev', version: '2.0.0' },
];

function createQueryClient() {
    return new QueryClient({ defaultOptions: { queries: { retry: false } } });
}

function renderTemplatesHook(queryClient = createQueryClient()) {
    const wrapper = ({ children }: { children: ReactNode }) => (
        <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
    );
    return renderHook(() => useSimHubTemplates(), { wrapper });
}

// A promise that the test settles by hand, to look at the hook while the request is still running.
function deferred<T>() {
    let resolve!: (value: T) => void;
    let reject!: (reason: unknown) => void;
    const promise = new Promise<T>((res, rej) => {
        resolve = res;
        reject = rej;
    });
    return { promise, resolve, reject };
}

describe('useSimHubTemplates', () => {
    beforeEach(() => {
        vi.resetAllMocks();
        vi.mocked(newSimHubLoginFlowId).mockReturnValue('flow-123');
        vi.mocked(watchSimHubLogin).mockResolvedValue(undefined);
        vi.mocked(listSimHubTemplates).mockResolvedValue(mockTemplates);
    });

    afterEach(() => {
        vi.restoreAllMocks();
    });

    it('should be loading until the request settles', async () => {
        const request = deferred<SimHubTemplate[]>();
        vi.mocked(listSimHubTemplates).mockReturnValue(request.promise);

        const { result } = renderTemplatesHook();

        expect(result.current.isLoading).toBe(true);
        expect(result.current.templateNames).toEqual([]);

        await act(async () => {
            request.resolve(mockTemplates);
        });

        await waitFor(() => expect(result.current.isLoading).toBe(false));
    });

    it('should request the templates once on mount with a flow id and an abort signal', async () => {
        const { result } = renderTemplatesHook();

        await waitFor(() => expect(result.current.isLoading).toBe(false));

        expect(listSimHubTemplates).toHaveBeenCalledTimes(1);
        expect(listSimHubTemplates).toHaveBeenCalledWith('flow-123', { signal: expect.any(AbortSignal) });
    });

    it('should list each template name once, sorted alphabetically', async () => {
        vi.mocked(listSimHubTemplates).mockResolvedValue([
            { id: 'c', name: 'Zeta', version: '1.0.0' },
            { id: 'a', name: 'Alpha', version: '1.0.0' },
            { id: 'b2', name: 'Beta', version: '2.0.0' },
            { id: 'b1', name: 'Beta', version: '1.0.0' },
        ]);

        const { result } = renderTemplatesHook();

        await waitFor(() => expect(result.current.templateNames).toEqual(['Alpha', 'Beta', 'Zeta']));
    });

    it('should keep every version of a template with its own id', async () => {
        const { result } = renderTemplatesHook();

        await waitFor(() => expect(result.current.isLoading).toBe(false));

        expect(result.current.versionsByName.get('GATT_dev')).toEqual([
            { id: 'id-dev-2', name: 'GATT_dev', version: '2.0.0' },
            { id: 'id-dev-1', name: 'GATT_dev', version: '1.0.1' },
        ]);
        expect(result.current.versionsByName.get('GATT')).toEqual([
            { id: 'id-gatt-1', name: 'GATT', version: '0.0.1' },
        ]);
    });

    it('should sort versions newest first, comparing numbers rather than text', async () => {
        vi.mocked(listSimHubTemplates).mockResolvedValue([
            { id: '1', name: 'GATT', version: '2.0.0' },
            { id: '2', name: 'GATT', version: '10.0.0' },
            { id: '3', name: 'GATT', version: '9.0.0' },
        ]);

        const { result } = renderTemplatesHook();

        await waitFor(() => expect(result.current.isLoading).toBe(false));

        const versions = result.current.versionsByName.get('GATT')?.map((template) => template.version);
        expect(versions).toEqual(['10.0.0', '9.0.0', '2.0.0']);
    });

    it('should return no names and no versions when the project has no templates', async () => {
        vi.mocked(listSimHubTemplates).mockResolvedValue([]);

        const { result } = renderTemplatesHook();

        await waitFor(() => expect(result.current.isLoading).toBe(false));

        expect(result.current.templateNames).toEqual([]);
        expect(result.current.versionsByName.size).toBe(0);
        expect(result.current.error).toBeNull();
    });

    it('should expose the error and list nothing when the request fails', async () => {
        vi.mocked(listSimHubTemplates).mockRejectedValue(new Error('boom'));

        const { result } = renderTemplatesHook();

        await waitFor(() => expect(result.current.error).toBeInstanceOf(Error));

        expect((result.current.error as Error).message).toBe('boom');
        expect(result.current.isLoading).toBe(false);
        expect(result.current.templateNames).toEqual([]);
    });

    it('should not repeat a failed request', async () => {
        vi.mocked(listSimHubTemplates).mockRejectedValue(new Error('boom'));

        const { result } = renderTemplatesHook();

        await waitFor(() => expect(result.current.error).not.toBeNull());

        expect(listSimHubTemplates).toHaveBeenCalledTimes(1);
    });

    it('should watch the login flow while the request runs and stop when it ends', async () => {
        const request = deferred<SimHubTemplate[]>();
        vi.mocked(listSimHubTemplates).mockReturnValue(request.promise);

        const { result } = renderTemplatesHook();

        await waitFor(() => expect(watchSimHubLogin).toHaveBeenCalledTimes(1));
        const [flowId, isFinished] = vi.mocked(watchSimHubLogin).mock.calls[0];
        expect(flowId).toBe('flow-123');
        expect(isFinished()).toBe(false);

        await act(async () => {
            request.resolve(mockTemplates);
        });
        await waitFor(() => expect(result.current.isLoading).toBe(false));

        expect(isFinished()).toBe(true);
    });

    it('should open a new tab when SimHub asks the user to sign in', async () => {
        const request = deferred<SimHubTemplate[]>();
        vi.mocked(listSimHubTemplates).mockReturnValue(request.promise);
        const openSpy = vi.spyOn(window, 'open').mockReturnValue({} as Window);

        const { result } = renderTemplatesHook();
        await waitFor(() => expect(watchSimHubLogin).toHaveBeenCalled());
        const onLoginRequired = vi.mocked(watchSimHubLogin).mock.calls[0][2];

        act(() => onLoginRequired('https://login.example/auth'));

        expect(openSpy).toHaveBeenCalledWith('https://login.example/auth', '_blank');
        expect(result.current.loginUrl).toBeNull();

        await act(async () => {
            request.resolve(mockTemplates);
        });
    });

    it('should expose loginUrl when the browser blocks the tab, and clear it once the request ends', async () => {
        const request = deferred<SimHubTemplate[]>();
        vi.mocked(listSimHubTemplates).mockReturnValue(request.promise);
        vi.spyOn(window, 'open').mockReturnValue(null);

        const { result } = renderTemplatesHook();
        await waitFor(() => expect(watchSimHubLogin).toHaveBeenCalled());
        const onLoginRequired = vi.mocked(watchSimHubLogin).mock.calls[0][2];

        act(() => onLoginRequired('https://login.example/auth'));

        expect(result.current.loginUrl).toBe('https://login.example/auth');

        await act(async () => {
            request.resolve(mockTemplates);
        });

        await waitFor(() => expect(result.current.loginUrl).toBeNull());
    });

    it('should serve a second mount from the cache without calling the API again', async () => {
        const queryClient = createQueryClient();

        const first = renderTemplatesHook(queryClient);
        await waitFor(() => expect(first.result.current.isLoading).toBe(false));
        first.unmount();

        const second = renderTemplatesHook(queryClient);

        expect(second.result.current.templateNames).toEqual(['GATT', 'GATT_dev']);
        expect(listSimHubTemplates).toHaveBeenCalledTimes(1);
    });
});
          
